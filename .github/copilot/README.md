# Copilot project overview

This repository manages the FFSH network infrastructure with Ansible.

## What this repo does

This project provisions Freifunk Südholstein gateways and related services. The automation covers:

- mesh networking with batman-adv
- fastd and WireGuard endpoints
- DHCP, DNS, routing, and IPv6 services
- SSH hardening, service setup, and monitoring
- map and service hosts
- Prometheus and Grafana infrastructure monitoring

## Main files

- README.md: deployment, usage, and vault guidance
- docs/: detailed project documentation built with Astro and Starlight
- `gateways.yml`, `map.yml`, `web.yml`, `monitoring.yml`, `mail.yml`, `dns.yml`: standalone service playbooks
- hosts.yml: inventory for gateways, split service groups, and monitoring hosts
- group_vars/versions.yml: shared software versions
- group_vars/secrets.yml: shared encrypted vars
- host_vars/: host-specific secret and config values
- roles/: functional deployment modules

## Host groups

- gateways: complete production router deployment
- services_map: map service host roles
- services_web: web service host roles
- monitoring: Prometheus/Grafana stack

## Typical workflow

```bash
ansible-playbook --vault-id=fastd_key@prompt gateways.yml
ansible-playbook --vault-id=fastd_key@prompt map.yml
ansible-playbook --vault-id=fastd_key@prompt web.yml
ansible-playbook --vault-id=fastd_key@prompt monitoring.yml
ansible-playbook --vault-id=fastd_key@prompt mail.yml
ansible-playbook --vault-id=fastd_key@prompt dns.yml
ansible-playbook --vault-id=fastd_key@prompt gateways.yml --limit beste --check
ansible-lint
```

## When editing this repo

- follow the established role layout in roles/
- prefer templates and handlers over ad-hoc shell logic
- keep host-specific data in host_vars/
- keep shared config in group_vars/
- validate with ansible-lint before broader deployment
- keep the README and the relevant Starlight pages current in the same change

## Documentation guidelines

- Keep the root README a quick-start and quick-reference page: prerequisites,
  common playbook commands, and the most-used inventory limits or check mode.
- Put detailed procedures, role and service behavior, architecture, migrations,
  troubleshooting, Vault workflows, and extensive examples in `docs/`.
- When a change affects deployment behavior, inventory, variables, or operations,
  update the relevant guide or reference page. Add new pages under
  `docs/src/content/docs/guides/` or `docs/src/content/docs/reference/`; those
  sections are added to the sidebar automatically.
- Keep any README explanation short and link to the detailed docs rather than
  duplicating them. If a detailed procedure changes, update its short README
  command or summary too when applicable.
- Docs build and deployment checks should run only for changes under `docs/` or
  to the docs publishing workflow, not for unrelated Ansible changes.

## High-level structure

```text
ansible/
├── README.md
├── docs/
├── gateways.yml
├── map.yml
├── web.yml
├── monitoring.yml
├── mail.yml
├── dns.yml
├── hosts.yml
├── ansible.cfg
├── group_vars/
├── host_vars/
├── roles/
├── .github/
└── ...
```

This is a deployment repository for infrastructure, so changes should be operationally safe, idempotent, and consistent with the existing host inventory and role approach.
