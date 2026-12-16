# Copilot repository guidance

This repository contains the Ansible automation for provisioning and maintaining the Freifunk Südholstein network stack.

## Project purpose

- Deploy and configure FFSH gateway hosts
- Provision service-only hosts and mesh infrastructure
- Manage routing, DHCP, DNS, fastd, batman-adv, SSH, monitoring, and web services
- Keep per-host values and secrets separate from shared configuration
- Support repeatable, idempotent deployments across multiple network nodes

## Repository layout

- README.md: project overview, setup requirements, and common commands
- standalone playbooks: gateways.yml, map.yml, web.yml, monitoring.yml, mail.yml, dns.yml
- hosts.yml: inventory and host groups
- ansible.cfg: Ansible configuration
- group_vars/versions.yml: shared software versions and pinned versions
- group_vars/secrets.yml: shared encrypted values
- host_vars/: host-specific inventory values and encrypted secrets
- roles/: role-based service configuration, one role per feature area

## Deployment model

The standalone playbooks target these inventory groups:

- gateways.yml: `gateways`, full router/gateway stack
- map.yml: `services_map`, map infrastructure
- web.yml: `services_web`, website and firmware services
- monitoring.yml: `monitoring`, Grafana, Prometheus, and Alertmanager
- mail.yml: `services_mail`, Mailcow
- dns.yml: `dns`, DNS exporter services

Each playbook uses serial deployment by default and checks OS compatibility where applicable.

## Role conventions

Most roles in roles/ follow this structure:

- tasks/main.yml
- handlers/main.yml
- templates/*.j2
- files/
- defaults/main.yml
- vars/

When working in this repository:

- keep changes Ansible-native and idempotent
- prefer templates for generated config files
- use handlers for service restarts or reloads
- keep host-specific config under host_vars/
- keep shared defaults in group_vars/ and role defaults
- respect the existing role naming and role tags in the standalone playbooks

## Important workflow patterns

### Common commands

```bash
ansible-playbook --vault-id=fastd_key@prompt gateways.yml
ansible-playbook --vault-id=fastd_key@prompt map.yml
ansible-playbook --vault-id=fastd_key@prompt web.yml
ansible-playbook --vault-id=fastd_key@prompt monitoring.yml
ansible-playbook --vault-id=fastd_key@prompt mail.yml
ansible-playbook --vault-id=fastd_key@prompt dns.yml
ansible-playbook --vault-id=fastd_key@prompt gateways.yml --check
ansible-lint
```

### Secrets and vaults

- use ansible-vault for encrypted values
- do not hardcode secrets in templates or task files
- align secret naming with existing host_vars and group_vars patterns
- follow the guidance in README.md for vault access and per-host credentials

### Adding or changing roles

- create or modify the role under roles/<name>/
- implement logic in tasks/main.yml
- add handler logic if a restart is needed
- add templates for generated configuration files
- update the relevant standalone playbook to include the role and tag it appropriately
- validate with ansible-lint and targeted playbook checks

## Key files to reference first

- README.md
- gateways.yml
- map.yml
- web.yml
- monitoring.yml
- mail.yml
- dns.yml
- hosts.yml
- group_vars/versions.yml
- roles/

## Guidance for AI assistance

When making changes in this repo:

- treat the project as infrastructure automation, not a generic app codebase
- prefer minimal, safe, idempotent modifications
- preserve the deployment model and role structure already used by the repo
- validate YAML and Ansible conventions before claiming a change is complete
- be careful with host-specific variables and secrets when adding new nodes or services

This repository is optimized around repeatable network provisioning across gateway hosts, so changes should be consistent with the existing structure and operational patterns.
