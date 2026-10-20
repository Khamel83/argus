# Infrastructure

This file contains repository-scoped infrastructure facts.
<!-- janitor:begin:catalog -->
## Repository identity
Infrastructure authority: `Khamel83/infra:config/project-catalog.yml`.
This INFRA.md is this project's projection of that authority. The owning
project declares its deploy, config, data and health evidence here;
shared machine/tool/environment policy stays in infra's registries.
- project_id: argus
- name: Argus
- state: managed
- lifecycle: active
- classification: unclassified
- repository: https://github.com/Khamel83/argus
<!-- janitor:end:catalog -->

## Shared PostgreSQL backup runtime — October 20, 2026 UTC

The project-owned backup tool is sealed under the Homelab root-owned namespace
`/opt/argus-backup-tooling/`. Its `current` link points to the immutable release
for source `175a7a39aefdc43e3c08a1885974f571bef0cccd`. The installed producer
entry point is `/usr/local/libexec/argus-backup/backup-argus-pg.sh`, called
through the existing `with-duration` wrapper. The producer reuses the existing
primary virtual environment and compares its dependency lock before running; it
does not auto-upgrade source or dependencies.

The protected Homelab cron schedule remains daily at 01:45 UTC with job ID
`backup.argus.daily`, its existing log path and its existing receipt path. The
fixed wrapper and the one-row CAS update preserve those identities. A bounded
manual run published schema-2 set `20261020T023056Z` with exported-snapshot
provenance for both tenants. This is functional runtime evidence, not proof of
a future natural recurrence.

The backup producer source identity is separate from the Argus application
source and image. The temporary isolated restore reader uses the repaired source
`e7ee75a9193615beb12137467aa9b4104164fdb0` and restore-only image
`sha256:23b254398f0fdefe488a7f750a9ee63906420446bb9c9d2dac6fcf13328c2110`;
it is not an application deployment or cutover. The matching isolated restore
failed a second time at 02:52:27 UTC after the independent observer matched both
database table sets, row counts and constraints; Argus's schema matched, while
Atlas had a schema-fingerprint mismatch. This remains under schema-only
diagnosis, with no bad-backup or sole-cause claim. Downstream readback and
restore acceptance remain open. See
[`docs/evidence/2026-10-20-argus-backup-snapshot-acceptance.md`](docs/evidence/2026-10-20-argus-backup-snapshot-acceptance.md)
for the source, receipts and acceptance boundary.
