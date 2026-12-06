## Argus 1.9.0

- [x] Publish and verify the [GitHub release](https://github.com/Khamel83/argus/releases/tag/v1.9.0), [PyPI wheel and source archive](https://pypi.org/project/argus-search/1.9.0/), and [MCP Registry entry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.Khamel83%2Fargus/versions/1.9.0). The installed Registry launch listed 15 tools.
- [ ] Deferred by Omar on December 6. Run the native [Glama build test](https://glama.ai/mcp/servers/Khamel83/argus/admin/dockerfile) from release source and publish 1.9.0. Local frozen setup and discovery pass. Native testing needs a working maintainer browser connection.
- [x] Verify the 1.9.0 OCI manifest against the [main build receipt](https://github.com/Khamel83/argus/actions/runs/47637032459).
- [x] Verify the guarded Homelab promotion. Homelab reports Argus 1.9.0 from source `6ea5a75` at 11:07 AM PT. The authenticated API, both healthy containers, current, and known-good agreed after the soak. A free-only MCP extraction of PEP 257 returned 1,509 words. Omar approved a temporary 98% scorecard CPU limit. The original 70% limit was restored and its checksum verified at 10:32 AM PT. [Promotion attempt 3](https://github.com/Khamel83/argus/actions/runs/47637032459/attempts/3).

## Argus simplification — December 5, 2026

- [x] Remove unused provider code and duplicate budget setup. [PR #319](https://github.com/Khamel83/argus/pull/319).
- [x] Consolidate extraction quality checks and stage execution. [PR #320](https://github.com/Khamel83/argus/pull/320).
- [x] Share retrieval transport across CLI, MCP, and Python. [PR #321](https://github.com/Khamel83/argus/pull/321).
- [x] Use the planner's provider deadline in both broker paths. [PR #322](https://github.com/Khamel83/argus/pull/322).
- [x] Remove unused settings from the examples and update the extraction guides. [PR #323](https://github.com/Khamel83/argus/pull/323).
- [x] Promote the refactor. Live and known-good report `2fc2b82` after the full soak. One free-only MCP extraction returned 1,509 words. [Release attempt](https://github.com/Khamel83/argus/actions/runs/47627246310/attempts/2) and [overnight report](https://reports.khamel.com/argus/bed-2026-12-06/).

## Third Street caller faults (#259) — November 26, 2026

- [x] Ship the accepted-extraction fixes for https://github.com/Khamel83/argus/issues/259 (#260). Live on Homelab since 9:39 PM PT Nov 26 (source `1b4b5ad`, image `5760ffd5`). Rerun https://github.com/Khamel83/third-street/actions/runs/45948253498: 0 cache-read timeouts, but 16 `persistence_failed` from `AcceptanceConflictError` on cache replay of pre-#260 archive mirror rows.
- [x] Promote #267 and #269. Live: source `dbbea122`, known-good 7:43 AM PT Nov 27 (third release; two earlier scorecard runs failed under CPU pressure). Third Street run 46028235147: 0 `persistence_failed`. #259 closed.
- [x] #264 effect: live in production since 1:21 PM PT Nov 27, 2026. A config-only recreate of `argus` with the same image `dbbea122` added `ARGUS_PUBLIC_BROWSER_DOMAINS=lausd.org`. The promoter could not admit at 99.7% host CPU; record and restore steps: https://github.com/Khamel83/infra/issues/1928#issuecomment-7228475684. Production gates passed. Third Street run https://github.com/Khamel83/third-street/actions/runs/46070479061: `extraction_failed` 11 → 3, degraded 14 → 19, success 4. Evidence: https://github.com/Khamel83/argus/issues/264#issuecomment-7228874180.
- [x] Ship calendar-feed parsing and guarded acquisition for [#278](https://github.com/Khamel83/argus/issues/278). [PR #329](https://github.com/Khamel83/argus/pull/329) reached production at `2fc2b82`. Live LAUSD feed retrieval remains unverified.
- [x] #277 archive selection source reached production. The loaded source `ba188df` contains [PR #316](https://github.com/Khamel83/argus/pull/316). Its tests cover the live-page comparison. [Issue #277](https://github.com/Khamel83/argus/issues/277) is closed.
- [ ] Indexed URL identity column for the accepted-extraction cache read (owner Nov 26: PR only, no production schema change). Low priority: the rerun had no cache-read timeouts.

## November 8 — ARG-QS-02 release proof complete

Reviewed exact-source handoff is installed and a genuinely new digest passed
the guarded release gates: source `bd7dded90d4378ee6dba516b114738cb81a474a7`,
image `sha256:c9275a40142e452c31c0aa40bf9e57d9da83431855a72e33f632b777b337da56`.
Native promotion/full1,800-second soak completed23:04:32UTC. Current/known-good
agree; healthy API/MCP load that digest and baked source; live200 verified.
Hosted run42187925242 attempt3 is SUCCESS (promote128900892858), returning
existing known-good proof after attempt2 cancelled. Original failed retries
remain retained. [Bounded operator evidence](https://github.com/Khamel83/argus/issues/151#issuecomment-6728505607).

ARG-QS-03/04/05 remain open: uncertain provider settlement, restore/ordinary
reader proof and broader monitoring qualification are independent. No claim of
whole-host zero-timeout acceptance. Detailed private receipts remain in Argus-ops.
Records only; no further deployment is needed for this documentation.
Own `.worktrees/nov8-todo-closeout` is isolated from the protected primary and
other sessions; retain through exact-head review/CI and normal merge, then remove
if clean. Next: verify that records PR's native gates and merge receipt.

## PR245 records repair — November 6, 2026 UTC

Owner-authorized [Engage campaign](https://github.com/Khamel83/engage/issues/96) applies only to this tested-PR repair. Dot prepared a spacing correction against c49791bf; Engage verified native head, original-file and patch hashes, dry-run application and unchanged non-whitespace bytes. Identifiers, dates and quantities are readable again; operational facts are unchanged. Earlier ARG quickstrike caps/checkpoints below are historical for their own scope; this does not restart parked browser/cleanup work or authorize provider/runtime actions.

Source candidate only: fresh exact-head trusted review, native CI and normal merge/readback are pending. Existing runtime, soak, restore, grants and downstream acceptance remain separate. Recheck `gh pr view 245 --repo Khamel83/argus --json state,headRefOid,reviews,statusCheckRollup,mergeCommit`.

## Release path — November 25, 2026

- [ ] Find why `promote` fails on main: the November 18 runs exited 78; the November 9 run's exit code is unknown (its log expired). Read the newest Homelab attempt log, fix the cause, and promote the current main digest through the full gates.
- [x] Merge the docs-only skip for the release workflow after trusted review and CI. Done: https://github.com/Khamel83/argus/pull/253

## Approved Quickstrike reliability work — November 5, 2026

- [x] ARG-QS-01 reconcile current records and existing PR226/238; PR238 closed as superseded by https://github.com/Khamel83/argus/pull/242 with branch/history retained. PR226 awaits151/154 runtime evidence. Done: https://github.com/Khamel83/argus/pull/242
- [x] ARG-QS-02 install reviewed exact-source handoff (https://github.com/Khamel83/infra/pull/1851), then prove one genuinely new digest through all release gates. Verified November8: sourcebd7dded9/imagec9275a40, complete1,800-second soak and hosted run42187925242 attempt3 SUCCESS. [Operator evidence](https://github.com/Khamel83/argus/issues/151#issuecomment-6728505607).
- [ ] ARG-QS-03 preserve the Brave uncertain parse-error attempt until authoritative settlement; distinguish expired observations from failures and budget estimates from balances.
- [ ] ARG-QS-04 publish derived registry evidence and qualify a fresh disposable restore plus ordinary producer/reader observations.
- [ ] ARG-QS-05 qualify the existing guard against five-second Baywatch evidence during real scorecard activity and exact resource cleanup; existing151/154 remain acceptance authority.

## Glama catalog startup follow-up — October 22, 2026

- [x] Reproduce the reported catalog startup failure, correct the saved adapter
  settings, and publish Glama 1.6.5 after a passing native discovery test.
  [Successful test](https://glama.ai/mcp/servers/Khamel83/argus/admin/dockerfile/tests/01a1650d-da73-725e-926d-0b3cabecf580).
- [x] Merge the checked Glama settings, corrected metadata and release-contract version guard after trusted review and native CI. https://github.com/Khamel83/argus/pull/221 Done: https://github.com/Khamel83/argus/pull/221

## Legacy worker security patch — October 22, 2026

- [x] Confirm and repair missing-secret authentication bypass, default to loopback,
  require explicit development opt-in and preserve paid-provider denial.
  [PR217](https://github.com/Khamel83/argus/pull/217), trusted exact-head PASS and
  [all eight native checks](https://github.com/Khamel83/argus/actions/runs/39737027592).
- [x] Enable private vulnerability reporting and verify GitHub `enabled=true`.
- [x] Publish1.6.5 to PyPI/MCP Registry and verify the installed PyPI package rejects
  the reported PoC. [Release](https://github.com/Khamel83/argus/releases/tag/v1.6.5),
  [successful publication](https://github.com/Khamel83/argus/actions/runs/39737816197).
- [x] Send the verified release acknowledgment with reporter credit and request
  disclosure coordination; independent original-thread readback confirms SENT.

## Shared PostgreSQL backup consistency — October 20 UTC

- [x] Preserve the completed isolated-restore migration opt-in and the bounded
  Infra verifier. The first real drills cleaned up exactly and left canonical
  evidence unchanged when they refused ENOSPC and then an inventory mismatch.
- [x] Prepare manifest v2 and per-database exported-snapshot capture so each
  dump and its source inventory use the same PostgreSQL snapshot and bind the
  tenant, method and exact archive SHA. Legacy v1 sets remain readable but are
  explicitly unproven; old manifests are never rewritten.
- [x] Require exact-head review and native PostgreSQL CI for the concurrent
  writer proof. PR [209](https://github.com/Khamel83/argus/pull/209) merged as
  `175a7a39aefdc43e3c08a1885974f571bef0cccd`; trusted review
  `5580007693` and required CI run `39357846393` passed. The native PostgreSQL
  ledger completed 323 tests, including the concurrent-writer snapshot test.
- [x] Adopt the reviewed source through the separately guarded immutable
  backup-tool capsule. The previous `175a7a39` source remains a rollback anchor;
  the current capsule is source `66365a661abcfa6ccb4a10dfe5e4b251eaf339ff`
  with 225 files and its sealed manifest. The fixed Infra wrapper from merge
  `13c7f97` is installed and the protected 01:45 cron row remains unchanged.
- [x] Complete the first fixed producer run. The bounded manual run completed
  02:30:52–02:34:20 UTC, published schema-2 set `20261020T023056Z`, and bound
  both tenants to their exported-snapshot provenance. This was a functional
  run, not a natural recurrence.
- [x] Publish and validate the restore-reader v2 projection repair. PR
  [211](https://github.com/Khamel83/argus/pull/211) merged as
  `e7ee75a9193615beb12137467aa9b4104164fdb0`; trusted review `5580171742`,
  required CI `39360416459`, and the native 323-test ledger passed. The repair
  strips only the known, already-validated `snapshot_provenance` metadata key;
  unknown fields and count/schema/constraint drift remain rejected.
- [x] Canonicalize the inventory function order found by the second restore.
  PR [213](https://github.com/Khamel83/argus/pull/213) merged as
  `66365a661abcfa6ccb4a10dfe5e4b251eaf339ff`; trusted review `5580366828`,
  required CI `39363477632`, and the native 324-test ledger passed. The
  diagnosis matched all 36 tables, 350 columns, 115 constraints, 106 indexes
  and 46 functions; only Atlas function ordering differed.
- [x] Complete the matching bounded isolated restore and downstream readback.
  The first strict restore of the previous set `20261020T023056Z` failed at
  02:36:52 UTC; its inner log was not retained, cleanup completed and
  canonical state stayed unchanged. A subsequent bounded reproduction
  identified the reader projection defect. The
  second attempt of that same set failed at 02:52:27 UTC after the independent observer matched both database
  table sets, row counts and constraints; Argus schema matched, but Atlas had a
  function-order-only schema-fingerprint mismatch. A fresh source-`66365a6`
  producer run published schema-2 set `20261020T032858Z`; the strict isolated
  restore verified integrity, row counts, schema, the Argus read path and
  migration compatibility at 03:34:47 UTC. Its source and backup identity
  matched. This is a bounded manual acceptance, not a natural 01:45 recurrence.

The first test of the new installed producer was deliberately run as root and
failed its backup-root identity preflight before any dump was made. Its failure
receipt and logs are retained. The corrected test runs as ordinary
  `khamel83` with the same caps; do not count the root preflight failure as a
  backup attempt. The corrected run and strict restore are now accepted under
  the bounded gates above; the root preflight remains historical evidence.

## Public share extraction / issue159


# Argus operational follow-up

Archived October 31, 2026: [backlog](docs/archive/backlog-2026-10-31.md).

## Issue177/179 development environment

- [x] Accept the retained mise/uv foundation through [PR198](https://github.com/Khamel83/argus/pull/198):
  normal merge `c1016bf`, exact trusted PASS and all eight native jobs. Actual
  3.11/3.12/3.13 lanes each completed2995 tests/31 skips; locks and rollback preserved.
- [x] Reassess nonexistent generic lint/typecheck/format/clean wrappers explicitly:
  no tools/no-ops invented; the separate existing governance TODO remains open.
- [x] Complete native [179](https://github.com/Khamel83/argus/issues/179#issuecomment-6227508234)
  and [177](https://github.com/Khamel83/argus/issues/177#issuecomment-6227511571)
  at00:44:30/00:44:43 UTC, October17. Independent readback verified acceptance,
  unchanged bodies/labels and22 retained state/link identities; no attempt,
  grant, retained candidate or stop label was reset.

## Homelab H26 — bounded credential observation

The former generated projection is preserved byte for byte with its expanded
PR173/source notes in [the publisher prerequisite evidence](docs/evidence/2026-10-10-publisher-todo-pointer.md).
Source eligibility does not close the release or natural-consumer gates below.

- [x] Implement and independently review the Tavily-only opt-in observer,
  including filesystem/input and integer-attempt admission regressions.
  69 combined observer/configuration/API lifecycle tests and focused Ruff pass.
- [ ] Homelab separately owns protected source binding, credential-free reader
  acceptance, durable health-log admission and notification evidence. No raw
  credential is exported and overall readiness remains unknown.
  [Contract](docs/operations/tavily-credential-observation.md).

The remaining Argus application backlog below is separate from this scoped
Homelab credential-health change.

- [x] Repair PR #166's terminal spend test clock race. Local Python 3.12
  provider-spend tests: 56 passed, 6 skipped.
- [x] Confirm required CI on source/test commit `b8642be`: all eight checks
  passed, including Python 3.11, 3.12, and 3.13. This test-only change has no
  deployment or provider-effect claim.

- [x] Retire the old `oci-ts` AI Review workflow. PR #163 merged as `bdca7fb`.
  Keep public/fork CI on GitHub-hosted runners. Its separate image failed
  exact scorecard admission; issue triage from the old workflow has no
  replacement proven here.

Updated September 7, 2026. The current dated capability evidence belongs in
[public status](docs/STATUS.md); the private audit preserves raw receipts.
A checked source task does not imply every provider has passed a live call.

- [x] Bound authenticated admin provider canaries to one uncached result and one consumed authorization, with no fallback.
- [x] Restore canonical vault projection, Wolfram naming, explicit account registration and retained scoped caller/Maya configuration.
- [x] Repair native HTTP POST framing and test actual socket bytes.
- [x] Bind new paid/free probe spend records to the validated baked release identity.
- [x] Repair DDG's framing ownership and credential-free redirect policy without weakening public-address checks.
- [x] Verify disposable PostgreSQL migrations, all production metadata, no drift and canonical restore.
- [x] Repair temporary scorecard network allocation, evidence schema and current accepted-operation promotion accounting.
- [x] Complete authenticated MCP, extraction and one-attempt Maya capture checks on the corrected image.
- [x] Finish the automatic corrected-image promotion soak and restore Valyu disablement.
- [x] Correct extraction release configuration/binding and preserve full source URL; existing receipts remain unchanged. Done (model-matched): https://github.com/Khamel83/argus/pull/138
- [ ] Reconcile uncertain provider charges only with authoritative provider evidence. Never convert an HTTP rejection into assumed zero spend.

SearchAPI has no configured key. Valyu must remain account-blocked if it rejects
the bounded request; this checklist does not authorize billing changes, quota
resets, credential rotation or repeated provider tests.
## Publisher source prerequisite — October 10, 2026

- [x] Reconcile the managed TODO pointer after G2K High; original generated
  bytes and all task intents are preserved in the dated evidence above.

<!-- janitor:begin:todo -->
The project-owned task list in this TODO.md is authoritative. Janitor does not duplicate its checkboxes.
<!-- janitor:end:todo -->

## Owning repository plan

Use [the ordered reconciliation](docs/REPO_PLAN.md) and [coordinator #191](https://github.com/Khamel83/argus/issues/191). It maps every observed open source record. Existing incomplete acceptance and holds remain in force.
## Fleet CI cancellation - source checkpoint (October 16, 2026)

- [x] PR-only concurrency cancellation source merged October 16 as `e5380c7f03d577f4bda3e081c1d69d4c30a2d5d3`; the old CI/review/merge instruction is retired. No runtime qualification is claimed. Source: https://github.com/Khamel83/argus/pull/195

## Search-and-summarize receipt projection repair — November 5 UTC

Live PR239 source061f5c2/image73f5ff35 serves healthy API/MCP and passed doctor.
A fresh tier-capped discovery search returned10results; Exa, Tavily, Linkup,
Parallel, SearXNG, Yahoo and GitHub succeeded. Brave was skipped; DuckDuckGo
failed. Spend totals remain uncertain and overall readiness remains degraded.
Workflow e98f4e950f6a failed before extraction/model inference: its public
search projection added retrieved_at/source_date/source_type absent from the
receipt-bound results. Read-only database comparison confirmed exactly those
three differences. The real broker/presenter regression reproduced UNREADY.

The repair recognizes only that exact presentation shape, verifies every stored
field, and uses the original stored results for both claim and composition.
Existing strict receipt binding remains unchanged; changed URLs/content, unknown
fields or malformed presentation context remain rejected. Public response shape
and accepted historical rows are untouched. Focused workflow checks61passed
before expanded tamper cases; native CI/review, immutable image, admission and
actual gateway workflow remain required. The existing061f5c2 guarded promotion
is in its mandatory1800ssoak, with healthy runtime; do not interrupt it.

Worktree `.worktrees/deploy-latest` now owns `fix/workflow-receipt-projection`;
prior records/source are retained on `ops/pr239-rollout-checkpoint` atab679bf.
Next: finish source gates, then promote only the accepted built digest with
normal scorecard/recovery/rollback/soak and retry one actual workflow after repair.
No model request occurred in the failed workflow.

## Workflow finalization repair — November 5 UTC

ArgusPR240 sourcea335e289/imagef966565f is serving healthy API/MCP, with its
required soak still active underargus-promote-a335e28.service. Doctor passed
and a fresh discovery returned10results; Exa/Tavily/Linkup/Parallel/SearXNG/
GitHub succeeded. Brave skipped; DuckDuckGo/Yahoo failed. Readiness remains
degraded and spend totals uncertain. Actual workflowa49653dc1c18 extracted
one source and generated a cited Answer. OCI durable row707713 at07:22:42 UTC
records successfulagy/primary/gemini-3.8-flash-medium inference, authenticated
workloadargus/callerargus-workflows. This proves inference, not workflow completion.

Finalization then failed because nested accepted cache-age metadata remained
MappingProxyType inside StoredDocument. dataclasses.asdict cannot deep-copy it;
report publication and durable completion did not occur. The regression using
the real accepted extraction/composition authority reproduced the exactTypeError.
A copy at the existing document-storage boundary now preserves all metadata
values in plain containers; immutable accepted evidence remains unchanged.
73focused tests pass, including complete report+manifest publication, disk
reload and authenticated artifact read. Full native source gates and guarded
deployment remain required. Keep failed run and successful inference receipt;
no model retry is authorized merely to conceal that finalization failure.
Next: publish reviewed repair, deploy its exact accepted image after the active
soak ends, and verify one complete workflow/report with a new inference receipt.
Reuse the now-idle Homelabdeploy-latest compiler tree for this source; keep
activea335compilerdeploy-workflow unchanged. Preserve protected primaries.
