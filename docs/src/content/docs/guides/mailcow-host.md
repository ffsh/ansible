---
title: Mailcow host
description: Rebuild, restore, and operate the Freifunk Südholstein mail host.
---

The mail host is `mail.freifunk-suedholstein.de` at `159.69.248.251`. It is a
dedicated Mailcow host on Debian 13. Mailcow directly owns the public mail and
HTTP/HTTPS ports; no host nginx or Certbot installation is used.

## Provisioning

Deploy only the mail host:

```sh
ansible-playbook --vault-id=fastd_key@prompt setup.yml --limit services_mail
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

## Restore after rebuilding the host

1. Take a current Hetzner backup of the old host.
2. Run Mailcow's backup helper on the old host:

   ```sh
   MAILCOW_BACKUP_LOCATION=/path/to/backup \
     /opt/mailcow-dockerized/helper-scripts/backup_and_restore.sh backup all
   ```

3. Copy the `mailcow-<timestamp>` directory to the new host.
4. Reinstall the host with Debian 13 and run the `services_mail` play.
5. Confirm that the freshly initialized Mailcow stack is running.
6. Run the restore helper from `/opt/mailcow-dockerized`:

   ```sh
   MAILCOW_BACKUP_LOCATION=/path/to/backup \
     /opt/mailcow-dockerized/helper-scripts/backup_and_restore.sh restore
   ```

7. Select the backup and restore all components. The restore helper changes
   the active database credentials to match the backup.
8. (optional) Run the Ansible play again after the restore. This re-applies direct ports,
   ACME, ClamAV and FTS policy without replacing generated secrets.

The helper script is interactive and must remain in the Mailcow checkout. Do
not copy it elsewhere.

## Port and TLS ownership

Mailcow owns:

- TCP 25, 465 and 587
- TCP 110, 995, 143 and 993
- TCP 4190
- TCP 80 and 443

The host has no separate nginx or Certbot package. Mailcow's `acme-mailcow`
container performs HTTP-01 validation over port 80 and supplies the resulting
certificate to nginx, Postfix and Dovecot.

After restoration, verify:

```sh
cd /opt/mailcow-dockerized
docker compose ps
docker compose logs --tail=200 acme-mailcow
ss -ltnp
```

Also verify HTTPS, SMTP submission, IMAP, webmail, autodiscovery, and outbound
mail delivery before returning the old VM to service.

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

Hetzner snapshots are the primary rollback mechanism for this host. Take a
snapshot before:

- the first cutover;
- a major Mailcow release;
- changes affecting mail storage or database configuration.

Do not add `update.sh --force` to unattended automation. Review release notes,
take a snapshot, run the updater manually, and verify container and database
health before considering the update complete.
