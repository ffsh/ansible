#!/usr/bin/env python3

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import yaml
from packaging.version import InvalidVersion, Version


ROOT = Path(__file__).resolve().parents[1]
VERSIONS_FILE = ROOT / "group_vars" / "versions.yml"
KEA_LOCK_FILE = ROOT / "roles" / "kea_exporter" / "files" / "requirements.lock.txt"
USER_AGENT = "ffsh-ansible-version-check"


class CheckError(Exception):
    pass


@dataclass(frozen=True)
class Result:
    dependency: str
    current: str
    latest: str
    update_available: bool
    source: str


def request_json(url: str, timeout: float) -> Any:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USER_AGENT,
    }
    if os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise CheckError(f"{url}: HTTP {error.code}: {detail[:200]}") from error
    except urllib.error.URLError as error:
        raise CheckError(f"{url}: {error.reason}") from error


def request_text(url: str, timeout: float) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        raise CheckError(f"{url}: HTTP {error.code}") from error
    except urllib.error.URLError as error:
        raise CheckError(f"{url}: {error.reason}") from error


def github_latest_release(repository: str, timeout: float) -> tuple[str, str]:
    payload = request_json(
        f"https://api.github.com/repos/{repository}/releases/latest",
        timeout,
    )
    tag = str(payload.get("tag_name", "")).removeprefix("v")
    if not tag:
        raise CheckError(f"{repository}: latest release has no tag_name")
    return tag, str(payload.get("html_url") or f"https://github.com/{repository}/releases/latest")


def pypi_latest(package: str, timeout: float) -> tuple[str, str]:
    payload = request_json(f"https://pypi.org/pypi/{package}/json", timeout)
    version = str(payload.get("info", {}).get("version", ""))
    if not version:
        raise CheckError(f"{package}: PyPI response has no version")
    return version, f"https://pypi.org/project/{package}/{version}/"


def open_mesh_latest(timeout: float) -> tuple[str, str]:
    base_url = "https://downloads.open-mesh.org/batman/releases/"
    page = request_text(base_url, timeout)
    versions = set(re.findall(r"batman-adv-([0-9]+(?:\.[0-9]+)+)/", page))
    if not versions:
        raise CheckError(f"{base_url}: no release versions found")
    try:
        latest = max(versions, key=Version)
    except InvalidVersion as error:
        raise CheckError(f"{base_url}: invalid release version: {error}") from error
    return latest, f"{base_url}batman-adv-{latest}/"


def github_branch_head(
    repository: str,
    branch: str,
    timeout: float,
) -> tuple[str, str]:
    payload = request_json(
        f"https://api.github.com/repos/{repository}/commits/{branch}",
        timeout,
    )
    revision = str(payload.get("sha", ""))
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise CheckError(f"{repository}@{branch}: response has no valid commit SHA")
    return revision, f"https://github.com/{repository}/commit/{revision}"


Source = tuple[str, Callable[[float], tuple[str, str]]]
SOURCES: dict[str, Source] = {
    "batman": (
        "open-mesh releases",
        open_mesh_latest,
    ),
    "node_exporter": (
        "prometheus/node_exporter",
        lambda timeout: github_latest_release("prometheus/node_exporter", timeout),
    ),
    "bootstrap": (
        "twbs/bootstrap",
        lambda timeout: github_latest_release("twbs/bootstrap", timeout),
    ),
    "meshviewer": (
        "freifunk/meshviewer",
        lambda timeout: github_latest_release("freifunk/meshviewer", timeout),
    ),
    "alertmanager": (
        "prometheus/alertmanager",
        lambda timeout: github_latest_release("prometheus/alertmanager", timeout),
    ),
    "bind_exporter": (
        "prometheus-community/bind_exporter",
        lambda timeout: github_latest_release("prometheus-community/bind_exporter", timeout),
    ),
    "kea_exporter": (
        "PyPI",
        lambda timeout: pypi_latest("kea-exporter", timeout),
    ),
    "mailcow": (
        "mailcow/mailcow-dockerized@master",
        lambda timeout: github_branch_head(
            "mailcow/mailcow-dockerized",
            "master",
            timeout,
        ),
    ),
}

EXPECTED_CHECKSUMS = {
    "batman": {"batman_adv", "batctl"},
    "node_exporter": {"386", "amd64", "arm64", "armv6", "armv7"},
    "bootstrap": {"dist"},
    "meshviewer": {"build"},
    "alertmanager": {"amd64"},
    "bind_exporter": {"amd64"},
}


def load_versions() -> dict[str, Any]:
    try:
        document = yaml.safe_load(VERSIONS_FILE.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise CheckError(f"cannot read {VERSIONS_FILE}: {error}") from error
    versions = document.get("software_versions") if isinstance(document, dict) else None
    if not isinstance(versions, dict):
        raise CheckError(f"{VERSIONS_FILE}: missing software_versions mapping")
    return versions


def validate_lock(versions: dict[str, Any]) -> None:
    missing = set(SOURCES) - set(versions)
    unexpected = set(versions) - set(SOURCES)
    if missing or unexpected:
        raise CheckError(
            "software_versions keys differ from checker sources: "
            f"missing={sorted(missing)}, unexpected={sorted(unexpected)}"
        )

    for dependency, expected_keys in EXPECTED_CHECKSUMS.items():
        config = versions[dependency]
        checksums = config.get("checksums") if isinstance(config, dict) else None
        if not isinstance(checksums, dict) or set(checksums) != expected_keys:
            raise CheckError(
                f"{dependency}: expected checksum keys {sorted(expected_keys)}, "
                f"found {sorted(checksums) if isinstance(checksums, dict) else []}"
            )
        for name, checksum in checksums.items():
            if not isinstance(checksum, str) or not re.fullmatch(r"[0-9a-f]{64}", checksum):
                raise CheckError(f"{dependency}.{name}: invalid SHA-256 checksum")

    kea_version = str(versions["kea_exporter"].get("version", ""))
    try:
        lock = KEA_LOCK_FILE.read_text(encoding="utf-8")
    except OSError as error:
        raise CheckError(f"cannot read {KEA_LOCK_FILE}: {error}") from error
    if f"kea-exporter=={kea_version}" not in lock:
        raise CheckError(
            f"{KEA_LOCK_FILE}: lock does not contain kea-exporter=={kea_version}"
        )
    if "--hash=sha256:" not in lock:
        raise CheckError(f"{KEA_LOCK_FILE}: no package hashes found")


def compare_versions(current: str, latest: str) -> bool:
    if re.fullmatch(r"[0-9a-f]{40}", current):
        return current != latest
    try:
        return Version(latest) > Version(current)
    except InvalidVersion as error:
        raise CheckError(f"cannot compare versions {current!r} and {latest!r}: {error}") from error


def check_versions(
    versions: dict[str, Any],
    selected: set[str],
    timeout: float,
) -> tuple[list[Result], list[str]]:
    results: list[Result] = []
    errors: list[str] = []
    for dependency in versions:
        if dependency not in selected:
            continue
        source_name, fetch_latest = SOURCES[dependency]
        current = str(versions[dependency].get("version", ""))
        if not current:
            errors.append(f"{dependency}: no current version configured")
            continue
        try:
            latest, source_url = fetch_latest(timeout)
            results.append(
                Result(
                    dependency=dependency,
                    current=current,
                    latest=latest,
                    update_available=compare_versions(current, latest),
                    source=source_url,
                )
            )
        except CheckError as error:
            errors.append(f"{dependency} ({source_name}): {error}")
    return results, errors


def print_results(results: list[Result], errors: list[str]) -> None:
    if results:
        dependency_width = max(len("dependency"), *(len(item.dependency) for item in results))
        current_width = max(len("current"), *(len(item.current) for item in results))
        latest_width = max(len("latest"), *(len(item.latest) for item in results))
        print(
            f"{'dependency':<{dependency_width}}  "
            f"{'current':<{current_width}}  "
            f"{'latest':<{latest_width}}  status"
        )
        for item in results:
            status = "update available" if item.update_available else "current"
            print(
                f"{item.dependency:<{dependency_width}}  "
                f"{item.current:<{current_width}}  "
                f"{item.latest:<{latest_width}}  {status}"
            )
    for error in errors:
        print(f"ERROR: {error}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Check pinned software versions.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    check_parser = subparsers.add_parser("check", help="fetch and compare upstream versions")
    check_parser.add_argument(
        "--dependency",
        action="append",
        choices=sorted(SOURCES),
        help="only check this dependency; may be repeated",
    )
    check_parser.add_argument("--json", action="store_true", help="emit JSON")
    check_parser.add_argument("--timeout", type=float, default=30.0)
    check_parser.add_argument(
        "--fail-on-updates",
        action="store_true",
        help="return exit code 1 when updates are available",
    )
    args = parser.parse_args()

    try:
        versions = load_versions()
        validate_lock(versions)
    except CheckError as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 2

    selected = set(args.dependency or SOURCES)
    results, errors = check_versions(versions, selected, args.timeout)
    if args.json:
        print(
            json.dumps(
                {
                    "results": [item.__dict__ for item in results],
                    "errors": errors,
                },
                indent=2,
            )
        )
    else:
        print_results(results, errors)

    if errors:
        return 2
    if args.fail_on_updates and any(item.update_available for item in results):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
