---
title: Repository layout
description: Where to find the Ansible playbook, inventory, variables, and roles.
---

| Path | Purpose |
| --- | --- |
| `gateways.yml` | Gateway deployment playbook. |
| `map.yml` | Map service deployment playbook. |
| `web.yml` | Web and firmware service deployment playbook. |
| `monitoring.yml` | Monitoring stack deployment playbook. |
| `mail.yml` | Mailcow deployment playbook. |
| `dns.yml` | DNS exporter deployment playbook. |
| `hosts.yml` | Inventory and host groups. |
| `group_vars/` | Shared group configuration and encrypted values. |
| `host_vars/` | Host-specific configuration and encrypted values. |
| `roles/` | Service configuration organized by Ansible role. |

Each play targets one inventory service group. See the repository's
[README](https://github.com/ffsh/ansible#readme) for deployment requirements
and operational commands.
