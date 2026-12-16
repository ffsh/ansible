# Ansible

[![Ansible Lint](https://github.com/ffsh/ansible/actions/workflows/ansible-lint.yml/badge.svg?branch=main)](https://github.com/ffsh/ansible/actions/workflows/ansible-lint.yml)

Ansible playbooks for deploying Freifunk Südholstein gateways and service
hosts.

## Docs

https://ffsh.github.io/ansible/

## Requirements

- Ansible installed ([installation guide](https://docs.ansible.com/ansible/latest/installation_guide/intro_installation.html#selecting-an-ansible-package-and-version-to-install))
- Access to the Ansible Vault password for the `fastd_key` vault ID

The repository includes a devcontainer with Ansible and ansible-lint. Open it
with **Dev Containers: Reopen in Container**. To lint locally, run:

```bash
ansible-lint
```

## Dependency updates

Software versions and downloaded-artifact checksums are pinned in
`group_vars/versions.yml`. Check all upstreams without changing the lock file:

```bash
python3 scripts/dependency_updates.py check
```

Limit the check or emit machine-readable output with:

```bash
python3 scripts/dependency_updates.py check --dependency node_exporter
python3 scripts/dependency_updates.py check --json
```

Set `GITHUB_TOKEN` to increase GitHub API rate limits. CI can use
`--fail-on-updates` to return exit code 1 when a newer version is available;
exit code 2 always indicates a lock-file or upstream-query error.

## Quick deployment

From the repository root, deploy to the inventory:

```bash
ansible-playbook --vault-id=fastd_key@prompt gateways.yml
ansible-playbook --vault-id=fastd_key@prompt map.yml
ansible-playbook --vault-id=fastd_key@prompt web.yml
ansible-playbook --vault-id=fastd_key@prompt monitoring.yml
ansible-playbook --vault-id=fastd_key@prompt mail.yml
ansible-playbook --vault-id=fastd_key@prompt dns.yml
```

Limit a run to common inventory groups:

```bash
ansible-playbook --vault-id=fastd_key@prompt gateways.yml --limit <hostname>
ansible-playbook --vault-id=fastd_key@prompt web.yml --limit web-ffsh
ansible-playbook --vault-id=fastd_key@prompt monitoring.yml --limit prometheus
ansible-playbook --vault-id=fastd_key@prompt mail.yml --limit mail-ffsh
```

Preview a targeted run before applying it:

```bash
ansible-playbook --vault-id=fastd_key@prompt <playbook>.yml --limit <host> --check
```

For role tags, host setup, service-specific procedures, and operational
caveats, see the [deployment guide](docs/src/content/docs/guides/deploying.md)
and the [full documentation](docs/).

## Documentation site

The [documentation site](https://ffsh.github.io/ansible/) contains detailed
guides and reference material; its source is in [docs/](docs/). To preview it
locally:

```bash
cd docs
npm ci
npm run dev
```

See [docs/README.md](docs/README.md) for build and publishing details.
