---
title: Mailcow host
description: Provision and operate the Freifunk Südholstein mail host.
---

The mail host is `mail.freifunk-suedholstein.de` at `159.69.248.251`. It is a
dedicated Mailcow host on Debian 13. Mailcow directly owns the public mail and
HTTP/HTTPS ports; no host nginx or Certbot installation is used.

## Provisioning

Deploy only the mail host:

```sh
ansible-playbook --vault-id=fastd_key@prompt mail.yml
```

The `mailcow` role:

- installs Docker Engine and the Compose plugin from Docker's Debian
  repository;
- checks out the Mailcow commit configured in `group_vars/versions.yml`;
- generates `mailcow.conf` only when it does not already exist;
- preserves Mailcow-generated secrets and existing database settings;
- configures Mailcow to use ports 80 and 443 directly;
- enables Mailcow's own ACME client;
- disables ClamAV and full-text search for the 4 GB host;
- starts an empty, initialized stack.

Normal Ansible runs do not execute Mailcow's `update.sh`. Mailcow updates can
change its database and configuration, so they remain an explicit maintenance
operation.

## Port and TLS ownership

Mailcow owns:

- TCP 25, 465 and 587
- TCP 110, 995, 143 and 993
- TCP 4190
- TCP 80 and 443

The host has no separate nginx or Certbot package. Mailcow's `acme-mailcow`
container performs HTTP-01 validation over port 80 and supplies the resulting
certificate to nginx, Postfix and Dovecot.

To verify the stack:

```sh
cd /opt/mailcow-dockerized
docker compose ps
docker compose logs --tail=200 acme-mailcow
ss -ltnp
```

Also verify HTTPS, SMTP submission, IMAP, webmail, autodiscovery, and outbound
mail delivery.

## Configuration ownership

Do not template the whole `mailcow.conf`. Mailcow creates random database,
Redis, API and SOGo values, while `update.sh` adds and migrates options.
Ansible intentionally manages only infrastructure policy:

- host name and timezone
- public HTTP/HTTPS bindings
- ACME enablement and account address
- ClamAV and full-text search settings

Mailcow owns generated secrets, database options and migration of newly
introduced settings.

## Snapshots and upgrades

Take a Hetzner snapshot before:

- a major Mailcow release;
- changes affecting mail storage or database configuration.

Do not add `update.sh --force` to unattended automation. Review release notes,
take a snapshot, run the updater manually, and verify container and database
health before considering the update complete.
