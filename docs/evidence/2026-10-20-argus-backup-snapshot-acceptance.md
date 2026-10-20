# Argus backup snapshot source acceptance — 2026-10-20 UTC

## Source and test acceptance

The shared PostgreSQL backup repair merged in PR [209](https://github.com/Khamel83/argus/pull/209)
as `175a7a39aefdc43e3c08a1885974f571bef0cccd`. Trusted review
`5580007693` and required CI run `39357846393` passed. The native PostgreSQL
ledger completed 323 tests, including the concurrent-writer test that exports a
snapshot, writes after export, and verifies that the dump and inventory retain
the exported view.

Manifest v2 records per-database snapshot provenance and binds the tenant,
capture method and archive SHA. The exporter and inventory collector use the
same read-only repeatable-read snapshot for each database. Argus and Atlas are
captured independently; this repair does not claim cross-database atomicity.
Legacy v1 manifests remain readable and immutable, with no retroactive
consistency claim.

## Runtime transport

The exact merged source was sealed into the private Homelab immutable
backup-tool capsule. The capsule contains 225 files totaling 4,714,908 bytes
and manifest
`dc5359415adff5cb46c0b0cab4b7cedf6bac2408d7e07c33b43405f2877aa992`.
The private installation receipt records the exact source identity and
installation time. The source capsule's sealed hashes and imports passed
read-only validation.

This transport step did not change the application release, backup schedule,
stored backup sets or production data. The prior application source/image remain
the active release. A separately built image was pulled for the isolated restore
candidate only; its scorecard admission was held, so no application cutover was
performed. The fixed backup wrapper and cron entry remain uninstalled.

## Open acceptance gate

The first natural v2 backup and a bounded isolated restore are still required.
The October 20 01:45 UTC v1 backup remains immutable and cannot satisfy this
gate. The earlier v1 inventory mismatch and its evidence remain preserved. Do
not call recovery proven until a v2 backup completes all record and retention
steps, the matching isolated restore passes cleanup and downstream readback, and
the installed source identity is independently confirmed.
