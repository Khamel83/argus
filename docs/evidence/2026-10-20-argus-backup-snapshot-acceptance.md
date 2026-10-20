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

## Runtime transport and producer proof

The exact merged source was sealed into the private Homelab immutable
backup-tool capsule. The capsule contains 225 files totaling 4,714,908 bytes
and manifest
`dc5359415adff5cb46c0b0cab4b7cedf6bac2408d7e07c33b43405f2877aa992`.
The private installation receipt records the exact source identity and
installation time. The source capsule's sealed hashes and imports passed
read-only validation.

The fixed Infra wrapper from merge `13c7f97` is installed. Its one-row cron CAS
preserved the 01:45 schedule, job identity and log path. A bounded manual run
completed 02:30:52–02:34:20 UTC in 208 seconds with the client unit capped at
50% CPU, 768 MiB memory and no swap. It published schema-2 set
`20261020T023056Z`, manifest SHA
`6159fa92cc9e367af008d56f467b98919b429a759f302f5ae88dc8a3c8da3dfc`, and
bound both tenants to `pg-exported-snapshot-v1` provenance. The job receipt SHA
was `856b8d3b7ca3186a072c695c7b595b042a3608166603b649a0ba9621967f6e99`.
This was a manual functional run, not a natural recurrence.

The first strict restore of this set failed at 02:36:52 UTC because the reader
compared the already-validated `snapshot_provenance` metadata as restored
database inventory. Cleanup completed and canonical state stayed unchanged. PR
[211](https://github.com/Khamel83/argus/pull/211) merged as
`e7ee75a9193615beb12137467aa9b4104164fdb0` after trusted review
`5580171742` and required CI `39360416459`; its native ledger completed 323
tests with the full v2 entry. The second restore attempt failed at 02:52:27 UTC;
helpers were cleaned and canonical state remained unchanged. An independent
observer matched both database table sets, all row counts and all constraints.
Argus's schema fingerprint matched. Atlas alone differed: expected
`90b7374e2cfc21723b0f282db0bc343cad9535f3c82d953030967a67a0156b4d` versus
actual `19f824669aa6e35c5eecedd49f2b898a6121bf50c5c547241391916a70b4b711`.
The mismatch is under a bounded schema-only diagnosis. No bad-backup or
sole-cause claim is made, and no application cutover is claimed. The private
observer receipt SHA is
`37a68ade509af4c45477b7fbe17fd3438e1ff58f4976662b9944c17312c75038`; the
failure receipt SHA is
`880b3fef40b7a326b6b7f34d8786657df3685b0aa5cf13d1ef62ec35c0950265`.

## Open acceptance gate

The matching bounded isolated restore and downstream readback are still
required. The October 20 01:45 UTC v1 backup remains immutable and cannot
satisfy this gate. The earlier v1 inventory mismatch, first v2 reader failure
and second Atlas schema mismatch remain preserved. Do not call recovery proven
until the schema diagnosis is resolved by a bounded reviewed change, the
restore passes cleanup and downstream readback, and the installed source
identity is independently confirmed. The producer's future natural recurrence
remains a separate observation from this manual run.
