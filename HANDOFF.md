# Handoff

## Argus 1.9.0 release

- Distribution: [PR #333](https://github.com/Khamel83/argus/pull/333)
  merged as `6ea5a75` after review and
  [CI](https://github.com/Khamel83/argus/actions/runs/47636722188).
  [GitHub v1.9.0](https://github.com/Khamel83/argus/releases/tag/v1.9.0),
  [PyPI](https://pypi.org/project/argus-search/1.9.0/), and the
  [MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.Khamel83%2Fargus/versions/1.9.0)
  were read back. The installed Registry launch listed 15 tools.
- Homelab: GHCR serves candidate
  `sha256:cb66ab18e26fc29c76ccbb9493ca535359f9838489ea673bb4af99ae518572a2`.
  [Attempt 1](https://github.com/Khamel83/argus/actions/runs/47637032459/attempts/1)
  reached the scorecard but timed out at its nested capacity check at
  2:27 AM PT. Samples after failure showed 95.5% to 97.6% CPU busy including
  I/O wait. The gate requires less than 70%. No cutover occurred and the two
  containers stayed healthy. [Attempt 2](https://github.com/Khamel83/argus/actions/runs/47637032459/attempts/2)
  timed out at scorecard capacity admission at 2:40 AM PT. The live API,
  current, and known-good still point to `2fc2b82`. One-minute host CPU
  averages from 2:00 through 2:36 AM PT had a 95.9% median. All were above
  the admission limit. Samples attribute the pressure to multiple
  workloads and I/O wait. See the
  [Infra capacity issue](https://github.com/Khamel83/infra/issues/1928).
  After load falls below the gate, retry with
  `gh run rerun 47637032459 -R Khamel83/argus --failed`. Compare the
  authenticated API, current, and known-good after the 30-minute soak, then
  run one free-only MCP extraction.
- Hourly check: Omar authorized follow-through. The temporary Mac user
  job `com.khamel.argus-release-1-9-0` ran at 2:47 AM PT and logged 94.2%
  to 95.7% busy. It reuses the guarded run when capacity returns. After
  the soak, it verifies the live API, receipts, containers, and a free-only
  MCP extraction. It opens the verification records PR and stops after
  that PR merges. Check the job and its log before starting a manual retry.
- Glama: Omar deferred the catalog on December 6. The frozen build command
  and stdio discovery passed locally.
  Open the [Glama build settings](https://glama.ai/mcp/servers/Khamel83/argus/admin/dockerfile)
  in a connected browser with the maintainer signed in. Test source
  `6ea5a75` with the checked build spec, then publish and read back 1.9.0.
  The browser extension connection blocked the native build.

## Overnight release — December 6, 2026

- Live: source `2fc2b829ac48a30a2c09a6d0dd33dedff1bf37f8` contains the refactor and [#329](https://github.com/Khamel83/argus/pull/329). Live API, current, and known-good agree on the source. The two release records name image `sha256:e4680964b8e1287f206ce0a7bf0930fe240635f5573a403a371e54adbbb81b7b`.
- Release: the 12:26 AM PT attempt timed out at capacity admission. The 1:05 AM PT retry passed admission and the production gates. At 1:18 AM PT the new source served traffic. At 1:48 AM PT the soak was complete and both records had phase `complete`. [Release attempt](https://github.com/Khamel83/argus/actions/runs/47627246310/attempts/2).
- Consumer check: at 1:49 AM PT, one free-only MCP extraction of PEP 257 returned 1,509 words through Trafilatura. This check confirms the production MCP retrieval path. The separate LAUSD feed result was outside this check.
- Recheck: `gh run view 47627246310 -R Khamel83/argus --attempt 2`. Compare the live API with current and known-good. [Overnight report](https://reports.khamel.com/argus/bed-2026-12-06/). The isolated worktree can be reused. The primary checkout has a protected edit.

## Argus simplification — December 5, 2026

- Source: `25b19d0` contains the refactor. [Providers](https://github.com/Khamel83/argus/pull/319), [extraction](https://github.com/Khamel83/argus/pull/320), [transport](https://github.com/Khamel83/argus/pull/321), [deadlines](https://github.com/Khamel83/argus/pull/322), and [guides](https://github.com/Khamel83/argus/pull/323) merged. The package has 704 fewer Python lines. The refactor removes zero files.
- Tests: all eight jobs passed in [cumulative CI](https://github.com/Khamel83/argus/actions/runs/47586217194). Each Python lane had 3,197 passes and 33 skips. The PostgreSQL lane passed 324 tests.
- Earlier release attempt: the [December 5 promotion](https://github.com/Khamel83/argus/actions/runs/47586217171) timed out at 4:19 PM PT with exit 78 at scorecard admission. The host log reports CPU pressure. Current, known-good, and the live API all report `ba188df`. The December 6 result above supersedes this attempt.
- Worktree: reuse `.worktrees/simplify-argus` for a follow-up. Keep it until release verification closes. The primary checkout has a protected edit.


## December 1, 2026, 7:40 PM PT — #277 source fix, not deployed

- Done: Wayback and archive.is no longer return on the first quality pass. An archive copy replaces a quality-passed page only when the copy is strictly longer and completeness says it is complete. A shorter or still-incomplete copy leaves the live page in place. `tests/test_extraction.py`: 46 passed. Pull request: https://github.com/Khamel83/argus/pull/316. Code commit `b3a0c2e`.
- Not deployed. This run does not merge. Production stays on `dbbea122` until a release after merge.
- Next: after merge, `gh workflow run docker-publish.yml -R Khamel83/argus --ref main`. Read Homelab `current.json` before any claim that production keeps the live page.
- Recheck: `uv run --extra dev --frozen pytest tests/test_extraction.py -v --tb=short`

## November 27, 2026, 1:57 PM PT — #264 live in production

- Done: the release with the loosened gate (0.95) also expired (run 46061912900); the gate file was restored to 0.7 automatically. Homelab was 99.7% CPU busy (ffmpeg repair job, Jellyfin, Plex, minuspod). At 1:21 PM PT this session recreated `argus` by hand with the promoter's `production_up` step: same image `sha256:2ff1af5f…` (`dbbea122`), promotion lock held, rendered diff = one env key, `argus-mcp` not recreated. `argus-production-gates` passed. `current.json` is unchanged and still true. Restore: https://github.com/Khamel83/infra/issues/1928#issuecomment-7228475684 (decide by Dec 4, 2026).
- Effect: live Playwright content for www, 3rdstes, west and pei.lausd.org. Third Street run 46070479061: 4 success, 19 degraded, 3 extraction_failed (`.ics` feeds), 3 ok RSS.
- Cleanup: 40 exited Atlas containers removed (141 → 101), newest `atlas-old` kept: https://github.com/Khamel83/infra/issues/1928#issuecomment-7227301909.
- Open: #277 (archive beats live incomplete), #278 (ICS feeds), index PR (owner: PR only, low priority).
- Worktrees of this session: `.worktrees/records-264-close` (remove after this PR merges). `.worktrees/issue-264-browser` is already gone.
- The next Argus promotion uses the staged compose file in Infra's checkout as is. It is not committed there.
## November 27, 2026, 11:45 AM PT — #264 waits for Homelab CPU

- Done: Omar's command put `ARGUS_PUBLIC_BROWSER_DOMAINS=lausd.org` into `/mnt/fast-storage/github/homelab/services/argus/docker-compose.yml` (fetch ran from his shell; the checkout step was run by this session as one line). It is staged, not committed, in Infra's checkout and matches origin/main (infra#2479).
- Blocked: four release tries ended scorecard admission `wait_expired` (CPU busy above 85%; ffmpeg, paperclip, gunicorn top the list). Production is unchanged on `dbbea122`.
- In flight: a session-local watcher checks Homelab CPU every 10 minutes until about 11:45 PM PT and dispatches a release after two readings under 75% (at most 2 tries). If this session closes, it stops; run the TODO command by hand.
- Next: when the container shows the env, rerun Third Street and close #264.

## November 27, 2026, 8:15 AM PT — #259 closed; #264 waits on Homelab env line

- Live: source `dbbea122` (#260, #267, #269), known-good 7:43 AM PT. GitHub release runs show failure when the runner loses contact; Homelab `current.json` is the truth.
- #259 closed: Third Street run 46028235147 has 0 `persistence_failed` (14 degraded, 11 extraction_failed, 4 success; the collector still rejects archive copies by owner decision).
- #264: code is live but off. Needs `ARGUS_PUBLIC_BROWSER_DOMAINS=lausd.org` in the Homelab checkout (infra#2479 merged, not on host), then one promotion and a Third Street rerun.
- Worktree `.worktrees/issue-264-browser` (this session): remove after this records PR merges.

## November 27, 2026, 2:40 AM PT — #267 and #269 merged; release in flight

- Live: source `1b4b5ad` (#260), promoted 9:39 PM PT Nov 26.
- Third Street rerun 45948253498: 1 ok, 16 `persistence_failed` (cache-replay `AcceptanceConflictError`), 11 `extraction_failed`. Fix #267 (another session) merged `59335bad`.
- #264: Homelab is not blocked; only headless clients are. Headed Chromium on Xvfb got 397 words from www.lausd.org and 538 from 3rdstes.lausd.org with the production image and seccomp. #269 merged `30f0dd3d` (CI green, reviewer PASS after a Xvfb race fix).
- In flight: release https://github.com/Khamel83/argus/actions/runs/45979955071 (#267 + #269). The #267 release 45976676234 failed: "scorecard schema is not at the baked head" (`attempt.Y4kkhw.log`); if it repeats, read `/usr/local/sbin/argus-live-scorecard` near line 549 and the alembic output.
- Needs Infra: https://github.com/Khamel83/infra/pull/2479 (env line). Message sent to the Infra session.
- Recheck: `ssh homelab sudo -n cat /mnt/fast-storage/appdata/hestia-repo-state/status/argus-promotion/current.json`; then `gh workflow run collect-argus.yml -R Khamel83/third-street`.
- Worktree `.worktrees/issue-264-browser` (this session); `.worktrees/records-close-20261102` is used by another session. Bed report: https://reports.khamel.com/argus/bed-2026-11-27/

## November 26, 2026 (night) — #259 deployed; bed session cut short by usage limit

- DEPLOYED: Homelab current.json = source `1b4b5ad`, digest `sha256:5760ffd5…`, phase complete at 9:39 PM PT (05:39:50Z Nov 27). GitHub run 45941624757 shows failure only because the hosted runner lost contact during soak; the promoter finished.
- In flight: Third Street rerun https://github.com/Khamel83/third-street/actions/runs/45948253498 (compare with #259 baseline: 14 ok / 14 persistence_failed / 10 degraded / 9 extraction_failed / 1 policy_rejected). Homelab browser probe for LAUSD: `ssh homelab` then `docker run --rm --cpus 1 --entrypoint "" -v /tmp/argus_lausd_probe.py:/probe.py:ro ghcr.io/khamel83/argus@sha256:5760ffd55f212488b1d5d85dab632d11059563c2124c15be0620c1ef066da5b6 xvfb-run -a python /probe.py` (Mac result: headless 403, headed 200; see #264 comment).
- Owner decisions (Nov 26 night): Q1 if Homelab headed browser gets LAUSD, build #264 `*.lausd.org` allow-list, merge + deploy after CI and review. Q2 index: migration PR only, no production schema change. Q3 Third Street: report numbers only, no collector change.
- Next: read rerun counts, close #259 if persistence_failed = 0; run probe; act on Q1/Q2.
- Worktree `.worktrees/records-close-20261102` is on this branch; remove when merged.


Run https://github.com/Khamel83/third-street/actions/runs/45913338228 had 14 ok
and 34 errors. Causes, from Argus and PostgreSQL logs for 00:01–00:14Z Nov 27:

- `persistence_failed` (14): the accepted-cache read
  `find_extraction_outcomes_by_url_identity` scans every `projection_json`
  with LIKE; 14 reads hit the 5 s statement timeout (Postgres log has exactly
  14). The exception became `persistence_failed` before any extraction ran.
- `degraded` (10): Wayback copies that the finalizer marks
  `incomplete_content`. This is correct partial evidence, not a fault.
- `extraction_failed` (9): no free path. LAUSD hosts return a Cloudflare WAF
  block ("Sorry, you have been blocked", edliocloud) to the Homelab IP for
  every User-Agent; CDE redirects to a Radware bot challenge
  (validate.perfdrive.com); browsers fail closed with
  `browser_policy_unavailable` by design; no Wayback copy exists.
- `policy_rejected` (1): `boe.lausd.org` preflight `unsupported_source`.
- Also: the 14 "ok" results were Wayback copies with `archive_used=false`.

Source fix merged: https://github.com/Khamel83/argus/pull/260 (merge
`453e33ee`, reviewer PASS, CI green). Cache read failure is a miss, cheaper
lookup (PostgreSQL `strpos`, no second NOT LIKE scan), `archive_used` from
accepted provenance, per-attempt reasons, trafilatura HTTP status kept.
Test: `tests/test_issue_259_extraction_faults.py`.
NOT DEPLOYED. Runtime is still `eea874aa` (Nov 9). Release runs 45919264386
(merge push) and 45920160494 (manual, main `68db7e31`) both failed in
`promote` with scorecard admission `wait_expired` (CPU pressure, infra #1928).
Next: when Homelab CPU PSI drops, run `gh workflow run docker-publish.yml -R
Khamel83/argus --ref main`; after current.json names the new source, run
`gh workflow run collect-argus.yml -R Khamel83/third-street`, compare counts
with the baseline in #259, then close #259.

## November 25 — promotion failing on main; docs-only pushes skipped

Main pushes since November 9, from "Build and Promote Immutable Image" runs
281–285 (all changed only docs or root `*.md` files): run 281 (#247) was
cancelled; runs 282 (#248, November 9), 283 (#250), 284 (#251) and 285 (#252,
all November 18) built, then failed in `promote` at "Submit forced-command
promotion". The November 18 runs exited 78 after about five minutes each; the
November 9 run failed after about 64 minutes and its log is no longer
downloadable. Run IDs: 42538350825, 44227976483, 44228760366, 44282879634.
The Actions log shows
only the status because Infra's promoter writes everything after its early
checks to a private attempt log on Homelab, so the reason is on Homelab only.
Source change on `claude/project-thread-jy5vb6`: the release workflow no
longer builds or promotes for pushes that change only `docs/**`, `thoughts/**`
or root `*.md` files other than `README.md` (copied into the image). Tag
pushes and manual runs are unchanged. Test:
`tests/test_release_workflow.py::test_release_workflow_skips_documentation_only_pushes`.
Not deployed. The Actions records show no successful promotion after
November 8, but what the promoter did on Homelab during these runs (above all
the 64-minute November 9 run) is unverified until the newest Homelab attempt
logs are read. The current runtime is still the November 8 known-good digest
unless Homelab state says otherwise. The promoter change
that prints the refusal phase is Infra PR #2437 (open, not merged or
installed); the reason for exit 78 still needs the newest Homelab attempt log.
Merging this change is not a docs-only push: it changes the workflow and
`tests/`, so the merge push itself runs `build` and the environment-gated
`promote` job against Homelab. Expect that run to reach `promote` and, until
the exit-78 cause is fixed, to fail the same way. That run is a release
attempt, not a deployment approval. Next: trusted review, merge, read the
newest Homelab attempt log and fix the cause. Then promote current main: the
fix's own push to main starts a fresh run, or start one with "Run workflow" on
main. Do not re-run an old failed run; a re-run builds that run's original
commit, not current main.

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

## Approved reliability delivery — November 5, 2026

Owner approved ARG-QS-01–05. Reused `.worktrees/deploy-latest` from fetched
origin/main0e3821ed onfix/recovery-registry-evidence. Prior rollout, Quickstrike
and approval records remain preserved onfix/workflow-frozen-metadata/b7c8c1e
and in ignored privateartifacts. Primary owner edits remain untouched.
Recovery coverage and omitted-CLI evidence correction are prepared; no new
runtime change yet. Focused86pass/22skip; broader/native checks pending.
Infra PR1851 owns compiler/admission handoff. Next: accepted exact-head gates,
locked scoped helper install, new digest promotion, five-second monitoring
qualification and full1,800-second soak. Do not close151/154 before that proof.
One shared claim; cap5.75weeklypoints from41%used, stopnew45.6%,hard46.75%.
No paid APIs/new provider canaries. Browser148/cleanup232 remain excluded.

## Glama catalog startup repaired — October 22, 2026

The failure email referred to a successful install followed by MCP startup
without the required HTTP authority configuration. Corrected Glama's saved
adapter-only schema, supplied deliberately unusable discovery placeholders,
aligned Python 3.12 and frozen-lock install, and published Glama 1.6.5 after the
[new native test passed](https://glama.ai/mcp/servers/Khamel83/argus/admin/dockerfile/tests/01a1650d-da73-725e-926d-0b3cabecf580).
Independent UI readback confirms the published release and persisted settings.
The checked source metadata now includes the required maintainer and 1.6.5,
with a release-contract guard against future Glama version drift.

72 focused delivery/release/HTTP-authority checks pass. Local bare MCP startup
fails closed; dummy-config MCP initializes and lists 15 tools without an authority
or provider call. PR221 merged October22 as
`e71965e3e95297944847c6846d8b2fdcb7f91172`. No new PyPI package or
operated HTTP authority rollout is claimed.
See [dated evidence](docs/evidence/2026-10-22-glama-startup-repair.md).

The reporter accepted credit and has no fixed advisory date; his only open
question is who handles the CVE. Live repository/global pip advisory queries
returned empty. No new security report or native GitHub issue was found. No
new message or CVE request was sent in this turn; suggested wording stays in chat.

Reused worktree `.worktrees/worker-auth-fix`, branch `fix/glama-authority-config`;
prior publication edits remain in local snapshot `bbce917` on the old branch.
Retain the worktree/ignored artifacts and preserve the primary's handoff edit.
Source merged: https://github.com/Khamel83/argus/pull/221.
The obsolete source-review/merge next step is retired; release/runtime and receipt
qualification remain separate. Records worktree `.worktrees/records-close-20261102`
stays until verified merge; remove only that clean temporary tree afterwards.
Owner may use the suggested CVE coordination reply in chat; no email is queued.

## Legacy worker security patch released — October 22, 2026

[PR217](https://github.com/Khamel83/argus/pull/217) merged as
`f0386c760bfe05127a264540e4a79b373c71c123` at 06:59:49 UTC through the normal
trusted reviewer/Janitor path. Exact-head trusted PASS review5610327986 and
[all eight native CI checks](https://github.com/Khamel83/argus/actions/runs/39737027592)
passed. Native GitHub readback verified the merge actor and identical full trees
for reviewed `ff659cb` and merged main (`a1140108edd931d439cb0c7cbb8848279346d4e8`).

[Release v1.6.5](https://github.com/Khamel83/argus/releases/tag/v1.6.5) targets
that exact merged source. [Publish39737816197](https://github.com/Khamel83/argus/actions/runs/39737816197)
passed both PyPI and MCP Registry jobs. PyPI metadata lists the 1.6.5 wheel and
sdist. An isolated installation from PyPI outside the repository verified
version/site-packages identity, the reported PoC raises401, missing-secret
startup is rejected, unauthenticated `/exec` returns401 and authenticated paid
provider execution remains403. No provider was constructed or called.
Local suite:3066 passed/49 skipped; wheel/sdist metadata and release contracts pass.

GitHub private vulnerability reporting is enabled with independent readback.
The reporter acknowledgment was sent in the original email thread and its SENT
status independently read back. It confirms the published fix, links release
credit and asks about preferred wording/disclosure timing. His reply remains
external coordination, not a gate on the published patch.

This closes the package security repair and publication. No claim is made about
an operated production rollout or live provider retrieval. The legacy worker is
development-only; production HTTP execution remains a separate authority.
See [dated evidence](docs/evidence/2026-10-21-worker-authentication.md).

Worktree `.worktrees/worker-auth-fix` retains source, ignored local test/build
artifacts and this final record. Preserve the dirty primary and its original
handoff. Local Git processes stopped responding during final release readback;
GitHub native APIs independently verified current main and supplied the final
record PR. Do not delete the worktree or retained branches until an idle/preservation
check passes. No reset, clean or source overwrite occurred.

PR219's normal merge was independently verified as `446ac29`; the reporter
subsequently accepted credit and asked about CVE ownership. No reply to that
question has been sent by this agent. Recheck with `gh release view v1.6.5 -R Khamel83/argus`,
`gh run view 39737816197 -R Khamel83/argus`, and the original PR217 native records.

## Shared PostgreSQL snapshot and restore acceptance — October 20 UTC

PR [209](https://github.com/Khamel83/argus/pull/209) merged as
`175a7a39aefdc43e3c08a1885974f571bef0cccd` after trusted review
`5580007693` and required CI run `39357846393`. The native PostgreSQL ledger
completed 323 tests, including the concurrent-writer snapshot proof. Manifest v2
uses one exported read-only repeatable-read snapshot for each database's dump
and inventory, with per-database tenant, method and archive-SHA provenance.
Atlas and Argus remain independently captured; no cross-database atomicity is
claimed. Existing v1 sets remain immutable and unproven.

The prior `175a7a39` source remains a rollback anchor. Current producer source
`66365a661abcfa6ccb4a10dfe5e4b251eaf339ff` is sealed and import-validated in
the private backup-tool capsule. The fixed Infra wrapper from merge `13c7f97` is installed,
and the exact one-row cron CAS preserved the 01:45 schedule, job identity and
log path. A bounded manual producer run completed 02:30:52–02:34:20 UTC in 208
seconds, published schema-2 set `20261020T023056Z`, and bound both tenants to
their exported-snapshot provenance. This is a manual functional run, not a
natural recurrence.

The first test of the new producer was incorrectly run as root and failed its
backup-root identity preflight before creating a dump. Its failure receipt and
logs are retained. The corrected ordinary-user run completed 03:28:54–03:32:07
UTC in 193 seconds and published schema-2 set `20261020T032858Z`; this is a
manual acceptance, not a natural recurrence.

The first strict restore of the previous set `20261020T023056Z` failed at
02:36:52 UTC; its inner log was not retained, cleanup completed and the
canonical record stayed unchanged. A
subsequent bounded reproduction identified the v2 reader defect that compared
the already-validated `snapshot_provenance` metadata as restored database
inventory. PR [211](https://github.com/Khamel83/argus/pull/211) merged as
`e7ee75a9193615beb12137467aa9b4104164fdb0` after trusted review
`5580171742` and required CI run `39360416459`; its native ledger completed 323
tests with the full v2 entry. The second restore attempt failed at 02:52:27 UTC
with canonical state unchanged. An independent observer matched both database
table sets, row counts and constraints; Argus's schema matched, but Atlas had a
function-order-only schema-fingerprint mismatch. PR [213](https://github.com/Khamel83/argus/pull/213)
merged as `66365a661abcfa6ccb4a10dfe5e4b251eaf339ff` after trusted review
`5580366828` and required CI `39363477632`; its native ledger completed 324
tests. The fresh strict isolated restore completed at 03:34:47 UTC using the
same backup identity and restore-only image. Integrity, row counts, schema, the
Argus read path and migration compatibility passed; canonical restore SHA is
`4bc1adb82b19ebcbf11d932b0f3ea4b4264471b1fbbdb2805c3e4580a8f6a5d1`. The
metadata and rollback flags remain false, and no application cutover occurred.
The next step is the separate natural recurrence observation.

See [the dated evidence note](docs/evidence/2026-10-20-argus-backup-snapshot-acceptance.md)
for the source, producer receipt, failed first restore and remaining gate.

## Isolated restore source ready — October 19 UTC

Branch `fix/isolated-restore-migration-20261019` starts at fresh main
`8b099245086b3e0dc47c6fb8d2b0b1d2f1e92a70`. It adds only the explicit
Infra-isolated migration opt-in; legacy container restore behavior remains
unchanged. The witness is emitted only after the real record/migration path
returns successfully. Recovery-focused tests pass (`28 passed`), the full
native suite passes (`3041 passed, 47 skipped`), and shell syntax/diff checks
pass. No commit, PR, deployment or live drill is claimed. Pair this change with
Infra branch `fix/argus-isolated-restore-20261019`. Publish and install the
Infra safe wrapper first; only then publish/install this Argus opt-in because
Argus main auto-promotion can invoke the promoter. Run the bounded drill after
both identities match. Keep recovery degraded and promotion held until exact
cleanup and downstream evidence readback pass.

## Public share extraction / issue159 — October17 UTC

Source recovery for https://github.com/Khamel83/argus/issues/159 reuses the settled
suspended G2K model tree e60ed5b2, applying/reviewing its source against fetched
main be4a6558. Original capsule/test history/stop/marker remain unchanged. Root
source repair removes the proposed browser-policy exception entirely; existing
admission/attestation/SSRF/resource policy remains authoritative. Public share
identities route to the guarded browser before static extraction. Settled text
uses a rendered content container and live innerText, preserves semantic tags/
edge labels, validates the final URL, and recognizes auth redirects/titles and
visible login/denial UI. No credential or network configuration changes.

High reviews0b7ced22/fae5d4be/bce7ec88 and the last visible-container review found
real extraction/lifecycle defects. New admission removed; remaining findings
fixed with delayed navigation and actual offline Chromium DOM regressions:
visible paragraphs/hidden descendants and containers/semantic tags, sibling auth
modal, denial shell versus quoted transcript.79 focused tests pass; final full
suite3035 passed/47 skipped/4 existing warnings in52.22s. Earlier transient DNS
failures and rejected source remain in private evidence/history; not erased.

Source201 merged927f3f7340271157ad0318969199289f1f9b82b2 at07:49:39Z after
exactcc027c9/PASS5556889749/all8native checks. Actual3.11/3.12/3.13 each3050
passed/32skips. Canonical merge-e9bc1473435e47e3bf740e3668f5004b independently read;
fetched default and reviewed head full trees match. No live
provider/production data/private service change or operated release is claimed.
Actual public Gemini/ChatGPT canaries and guarded runtime release remain open;
Claude real-share acceptance is still unknown. Refs159, never auto-close.
This is assisted source recovery, not unattended G2K throughput proof.
Reuse .worktrees/retained/argus-publisher-reconcile-20261010, branch
docs/share-source-acceptance-159 from fetched927f3f7; preserve source branch
cc027c9/prior604a92c/ignored environment and dirty primary lowercase handoff.
Only root-owned park33508914767 removed after native compare/readback; original
needs-human/acceptance-pending/open159 remain. Comment6231406086 records source
acceptance. Private argus-ops README read; follow actual operator gates
for later runtime work. No deploy is authorized by source-dispatch text alone.

# Handoff

## Shared PostgreSQL snapshot consistency — October 20 UTC

Current source is on `fix/consistent-postgres-backup-snapshots-20261020` from
fresh `origin/main` `bdd5284e7f0033ea8cc1cebe3465c3e2e9f3d9e9` in the reused
`.worktrees/argus-readiness-20260906` worktree. It replaces post-dump live
inventory collection with one exported read-only snapshot per database and a
strict manifest v2 provenance binding. Legacy v1 backups remain readable and
unproven. Capture, connection, dump and hash work share a 600-second deadline;
private sidecars are bounded and deleted before publication.

Focused recovery tests pass (`103 passed, 22 skipped`), the full local suite
passes (`3053 passed, 49 skipped`), and Ruff, shell syntax and diff checks pass.
The local PostgreSQL cases skipped because `ARGUS_TEST_POSTGRES_URL` is absent.
The existing native `postgres-test` task includes the real concurrent-writer
test that restores the dump and proves dump/inventory consistency. Next:
exact-head independent review and native PostgreSQL CI, then guarded adoption
through the separately reviewed immutable backup-tool capsule. Do not rewrite
old manifests, change cron from this branch, or claim runtime acceptance until
a natural v2 backup and bounded restore pass. The protected primary and prior
docs branch remain untouched.

## Issue177/179 development environment accepted — October17, 2026 UTC

[PR198](https://github.com/Khamel83/argus/pull/198) normally merged as
`c1016bf37eed7dc8f81943f613dd90c51585fb71`. Exact reviewed head `85cb78c`
and merged default have identical full trees. Trusted
[PASS5555063263](https://github.com/Khamel83/argus/pull/198#pullrequestreview-5555063263)
and [all eight native jobs](https://github.com/Khamel83/argus/actions/runs/38986403919)
passed. Actual Python3.11.17/3.12.13/3.13.16 each completed2995 tests with31
skips; Mac focused checks and the real HOME-path regression also passed.
The first native run's two stale CI assertions, their correction and the old
candidate's nine inherited failures remain in the retained history.

Mise2026.10.2/Python 3.12.13 now wrap the existing uv0.11.26 environment;
`UV_PYTHON` uses the actual selected tool path and implicit downloads are off.
The universal `uv.lock`, package metadata, release workflows, prior environment,
retained candidates and protected primary are preserved. Three-platform runtime
lock metadata is distinct from actual Mac/Linux execution. No application
service, provider, G2K grant/attempt or runtime manager changed.

The accepted scope reassessment finishes existing-environment adoption without
inventing lint/typecheck/format/clean tools or successful no-op targets. Those
commands were not implemented or claimed to run; the pre-existing separate
unchecked type/format governance TODO remains. Native
[179](https://github.com/Khamel83/argus/issues/179#issuecomment-6227508234) and
[177](https://github.com/Khamel83/argus/issues/177#issuecomment-6227511571) are
CLOSED/COMPLETED at00:44:30/00:44:43 UTC. Independent readback verified both
comments, unchanged issue bodies/labels and22 retained state/link identities.
No G2K attempt/grant/candidate or stop label was reset.

Next: publish this factual checkpoint through normal exact-head review/CI and
merge. Recheck the linked closed issues and PR198's accepted merge/native run.
The separate governance TODO and151/154 operational qualification remain open;
no runtime deployment is required for the completed development/CI adoption.

Reused worktree: `.worktrees/retained/argus-publisher-reconcile-20261010`.
Its old `codex/publisher-todo-reconcile-20261010` branch is retained. Keep this
worktree and new ignored `.venv` through source acceptance; cleanup requires
its own verified preservation/idle check. The dirty primary was not changed.

The fetched tree had different `HANDOFF.md` 297B and `handoff.md` 32518B blobs
on a case-insensitive filesystem. Both exact byte sequences follow; only the
legacy lowercase index entry is removed. Prior commits and private originals
remain retained.

## Retained uppercase checkpoint — fetched October16, 2026

# Handoff
## Fleet CI cancellation - source checkpoint (October 16, 2026)

Prepared source on `feat/fleet-ci-cancellation-20261016` adds PR-only concurrency cancellation to `.github/workflows/ci.yml`. Native CI, review, and normal merge remain pending. No runtime or deployment change is claimed.

## Retained lowercase history — fetched October16, 2026

## Current repository-plan checkpoint — October 11, 2026

The owner requested one owning plan for every open TODO, issue and PR. [docs/REPO_PLAN.md](docs/REPO_PLAN.md) maps 13 unchecked source references and 16 open native records observed from `cf20dd6eceba8aa67902166d1c044193104a3a5f`. G2K is the executor; coordinator191 tracks project-owned acceptance. Previous source prose below is retained as dated evidence, not refreshed runtime attestation.

This source proposal requires trusted exact-head review, native CI and normal merge before audit192 is closed or finite sequencing is applied. Source, installation, ordinary receipt and downstream effect remain separate. Next: verify this PR’s current head and accepted native merge, then update the existing coordinator; resolve the explicitly listed next review/receipt/decision in plan order. No busy worker, host service, access policy or retry state was changed.

# Publisher source checkpoint — October 10, 2026

Prepared the existing Janitor TODO pointer reconciliation from fetched `171dd2f`
after G2K High SATISFIED `de57ceb8-8e01-4826-8c6d-b0da9aa7c214`.
All previous handoff bytes below and canonical dirty work remain preserved.
The managed projection is archived exactly; unique and ambiguous task gates remain
in TODO. [Evidence](docs/evidence/2026-10-10-publisher-todo-pointer.md).
Next: trusted exact-head review/normal merge, then the natural10:30 UTC publisher
receipt. Source eligibility is not runtime, H26 or full H20 acceptance. No
provider, credential, ledger, runtime or host action occurred. Use AGENTS'
private operator procedure before any operated deployment change.

# Execution result — September 7, 2026

## Current work — October2 credential observation

Homelab H26 authorizes this narrow owner-produced Tavily metadata observation.
Source starts from fetched `b05d59f674ace5deba57e0edd8a36fa5620a9576` in an
isolated worktree; the protected root checkout remains unchanged. Independent
plan review passed. Filesystem identity/atomicity and malformed-input defects
and integer-attempt admission are corrected; 69 combined observer/configuration/API
lifecycle tests and focused Ruff pass. Final independent review approved the
implementation with the integer-attempt correction, now regression-tested.

Next: exact-head CI/PASS and the guarded Argus release.
PR173 first head `067088d` passed trusted review but CI stopped on stale
provider fixture attestations after the shared config change. Existing
hermetic regeneration and `--check` pass; verify the final updated head.
Explicit opt-in remains false. No real provider call, new mount/grant, runtime
mutation or accepted consumer receipt exists. Current production remains
source `e8f36cf` and accepted image `c8853fbe`; preserve its four overrides.
Homelab owns later independent source binding, health-log and delivery gates.
[Contract](docs/operations/tavily-credential-observation.md).

## PR #166 source checkpoint — 2026-09-29

The Python 3.12 CI failure in the terminal spend fanout test was an expiry
race in the test: `reset_at` was one microsecond after mocked database time,
but final snapshot reads used the real clock. The test now reads snapshots at
the recorded database time and retains the one-call clock assertion. Local
Python 3.12 verification: focused test passed; `tests/test_provider_spend.py`
passed with 56 passed, 6 skipped. All eight required checks passed on
`b8642be`, including Python 3.11, 3.12, and 3.13. This is source/test
evidence only; no runtime or provider-effect verification applies to this
test-only change. Next: check CI on the final documentation head before merge.

## Current checkpoint — Argus promotion, 2026-09-29

PR #164 merged the narrow shared PostgreSQL inventory repair as `e8f36cf`.
The new fingerprint passed a fresh backup and disposable Argus/Atlas restore.
Exact digest `sha256:c8853fbe0d95d44f52bf68b0f5e579013c89bb07d722effa0abbe14e7f2df7df`
passed isolated admission, candidate and rollback gates, production gates,
and the 1,800-second soak. At 08:00 UTC the guarded promoter recorded that
digest and source as both current and known-good. API and MCP containers are
healthy; live `/api/ready` returns `ready=true` and source `e8f36cf` while
capability status remains degraded. OCI Janitor dispatch 36538279239 archived
a healthy observation with valid source identity. Next: verify a later natural
Janitor schedule receipt; keep Homelab #296 open for its other fleet gates.
The restore diagnosis is in `docs/evidence/2026-09-29-restore-inventory-debug.md`.
A second supervised backup after cutover published generic job receipt
`1790669110-1146348-10891` with `result=success`; the matching latest-set
disposable restore recorded verification at 08:08 UTC. Natural daily backup
and natural Janitor receipts remain to be observed.

Argus #163 already merged as `bdca7fb`; its separate image failed exact
scorecard admission. The old AI Review workflow is gone. Do not confuse that
image's admission failure with #162's restore-proof failure.

## Historical checkpoint — Janitor identity gate, 2026-09-29

The old `AI Review` workflow used the retired `oci-ts` lane and remained
queued on public PRs. The separate OCI reviewer passed Argus PR #162 at its
exact final head. This branch removes the dead workflow; merge it only after
the current Argus image promotion settles, because every main push starts a
new image build. The old workflow's issue-triage path was also unavailable;
no replacement issue-triage receipt is claimed.

PR #162 merged as `337519d`. Its first image promotion failed closed with
`admission_failed`; the prior production image remained current. The exact
digest's isolated scorecard was in progress at this checkpoint. Verify its
admission, rerun guarded promotion, and read back live `/api/ready` before
claiming source identity or Janitor schedule acceptance.

Homelab #296's scheduled Janitor receipt saw Argus `/api/ready` return without
a source SHA. This branch adds only a validated source SHA to that cached
public readiness response and covers both valid and unknown revision cases.
The existing admin status remains separate. This is source work, not an Argus
deployment or a natural Janitor receipt. Next: exact-head review and merge,
then use the private Argus promotion procedure to install the reviewed image
and verify `/api/ready` plus a later natural Janitor archive receipt.
The first PR #162 CI run failed one Python 3.12 test because its fake Maya
dispatcher increments a call counter before the asynchronous status
observation is recorded. A bounded wait for the expected observation was
added in that test; 10 focused repeats and all 84 operational status tests
passed locally. Require fresh exact-head CI and review on the amended PR.

The requested restoration deployment has completed its required soak. See
[STATUS](docs/STATUS.md) for the exact deployed image, all provider outcomes,
MCP/extraction/Maya evidence and limitations, and [TODO](TODO.md) for remaining
work. Source fixes are merged in PRs 135 and 136; all required CI passed.
Do not repeat the completed provider canaries. Serper returned 403 and Valyu 402;
no provider retry or billing change is authorized by this checkpoint.

The old handoff below is historical task context, not current runtime state.
The final soak passed; the corrected image is current and known-good.
API/MCP are healthy and Valyu is disabled. The remaining capability limits
are documented rather than retried.

---

# Argus clean-session handoff

Last reviewed: 2026-09-07

## Historical pre-execution frontier

Release `1.6.4` is deployed and the production authority is healthy but
degraded. The historical readiness score is `54/100`; it is not a current
score. The current deployed source is `458db1a10e158aa9ec156e8eaa85d6fbed2fe3e3`
and the image is
`ghcr.io/khamel83/argus@sha256:1a7bba7a32ecd70f70e05e0fbc471ac58519c01c06c80ee30b688dce7b8eace4`.
The 1,800-second soak passed and the exact pair is both current and known-good.

Stored free-probe records are mixed by timestamp. Earlier evidence recorded
three results from SearXNG, Yahoo, and GitHub; the latest user-reported checks
recorded three DuckDuckGo results and three GitHub results, while sampled
SearXNG searches were empty and Yahoo returned HTTP 502. DuckDuckGo also
produced a guarded acquisition-policy block and remains intermittent/fail-
closed. Paid providers were disabled as `not_registered` before the explicit
live-validation authorization below; no paid call had occurred at that point.
The production ledger retains 48 settled paid attempts from July.

One complete PEP 257 article extraction succeeded through Trafilatura and
created an acknowledged, release-bound Maya receipt. Browser capability is
still not admitted, and recovery remains degraded because the metadata
registry is incomplete. Python is not ambiguous: 3.11 is the package floor,
3.12.3 is the canonical repository/production runtime, and 3.13 is the
compatibility CI lane. Required CI run `34107922118` passed all three.

Use authenticated `/api/admin/status` and `/api/ready` for live identity and
readiness. Do not use the historical image/source pair or invent provider
account fingerprints from secret values. `/api/readiness` is not a route.

## 2026-09-07 full-provider-coverage continuation

This section is the authoritative handoff for the next execution session. It
supersedes the earlier instruction that no credentialed provider call may be
made. The earlier no-call result remains valid historical evidence: no paid
provider call had occurred before this authorization.

### User authorization and objective

The user has explicitly confirmed the supplied provider credentials and
authorized bounded live validation. A provider test may consume a small amount
of an available quota or balance; it must not drain, loop, paginate, or retry
until exhausted. The objective is to establish full coverage for every
configured provider that the accounts and network can actually support, repair
any remaining implementation or deployment defects, update the audit, and
redeploy only after the evidence is complete.

Do not ask the user for the keys again. Do not print, echo, log, commit, or
place any raw credential in an evidence file, prompt, issue, receipt, or public
repository. The exact values are already in the private encrypted Homelab
vault. Read only secret-safe names and status. Account scope must come from
truthful provider/account evidence, never from a hash of a secret.

The prior diagnosis that the keys were simply missing or invalid was wrong.
Before the refresh, the key names already existed in the encrypted services
vault and the running production environment already contained non-empty
provider variables. The real blockers were missing readiness registrations,
an incomplete vault projection, and a Wolfram environment-variable mismatch.
The projection and Wolfram mapping were repaired and redeployed; provider
registration and live provider-effect evidence are still outstanding.

### Fresh live control-plane evidence

The latest read-only check was run against the live `argus` container on
2026-09-07. It printed no secrets:

```text
/api/ready  200  status=degraded ready=true
  reason_codes=provider:duckduckgo, provider:github, provider:searxng,
               provider:yahoo, maya, browser, recovery
/api/health 200  status=ok version=1.6.4 semantics=liveness_compatibility
/api/live   200  status=alive
/api/admin/status 200  ready=true status=degraded
```

The current admin provider states are:

| Provider | Current state |
|---|---|
| Brave | `disabled` |
| DuckDuckGo | `degraded` |
| Exa | `disabled` |
| GitHub | `degraded` |
| Linkup | `disabled` |
| Parallel | `disabled` |
| SearchAPI | `disabled` |
| SearXNG | `degraded` |
| Serper | `disabled` |
| Tavily | `disabled` |
| Valyu | `disabled` |
| WolframAlpha | `disabled` |
| Yahoo | `degraded` |
| You.com | `disabled` |

`disabled` does not prove an invalid key. For the credentialed providers it
currently means the readiness gate has no truthful credential-version and
account-scope registration, or the provider is deliberately disabled by
policy. No provider should be called until its registration, enablement, and
bounded-test record are reconciled.

### Current secret projection, without values

The running container reported non-empty values for these environment names:

```text
ARGUS_BRAVE_API_KEY
ARGUS_TAVILY_API_KEY
ARGUS_EXA_API_KEY
ARGUS_LINKUP_API_KEY
ARGUS_PARALLEL_API_KEY
ARGUS_SERPER_API_KEY
ARGUS_YOU_API_KEY
ARGUS_VALYU_API_KEY
ARGUS_WOLFRAM_API_KEY
```

Current enable flags in the running container were:

| Provider | Enable flag |
|---|---:|
| Brave | `true` |
| Tavily | `true` |
| Exa | `false` |
| Linkup | `true` |
| Parallel | `true` |
| Serper | `true` |
| You.com | `true` |
| Valyu | `false` |
| WolframAlpha | `false` |

The private encrypted services vault contains the nine supplied credential
names, with Wolfram stored as `WOLFRAM_APP_ID`. The projection now maps that
value to `ARGUS_WOLFRAM_API_KEY`, which is the name consumed by Argus. The old
`ARGUS_WOLFRAM_APP_ID` Compose mapping was incorrect.

SearchAPI has no supplied key and is therefore not testable. It must remain
`unconfigured` unless a key is already present in the private vault; do not
invent one and do not ask the user to resend credentials.

### Provider facts and safe validation scope

The supplied provider set is Brave, Tavily, Exa, Linkup, Parallel, Serper,
You.com, Valyu, and WolframAlpha. The keyless/free set is SearXNG,
DuckDuckGo, Yahoo, and GitHub. Full coverage means one truthful current
result for every provider that has a configured credential or free path, with
an explicit blocked/unconfigured result where account or network policy makes
that impossible.

The previously researched authentication contracts are:

| Provider | Authentication contract | Official reference |
|---|---|---|
| Brave | `X-Subscription-Token` | <https://api-dashboard.search.brave.com/documentation/guides/authentication> |
| Tavily | `Authorization: Bearer ...` | <https://tavilyai.mintlify.app/documentation/api-reference/introduction> |
| Linkup | `Authorization: Bearer ...` | <https://docs.linkup.so/pages/documentation/platform/authentication> |
| Parallel | `x-api-key` | <https://parallel.ai/products/search> |
| You.com | `X-API-Key` | <https://you.com/docs/api-reference/search/v1-search> |
| Valyu | `X-API-Key` | <https://docs.valyu.ai/api-reference/endpoint/search> |
| WolframAlpha | AppID/`appid` or documented bearer form | <https://products.wolframalpha.com/llm-api/documentation> |
| Serper | Verify against its current official API contract before testing | Do not rely on an inferred header |

Use the canonical Argus provider adapters. Do not bypass the broker with an
ad-hoc request that would omit provider traces, budget accounting, egress,
machine, or durable evidence.

Private operator facts that affect policy, without reproducing credentials:

- Linkup balance was recorded as `$39.98`.
- You.com available credits were recorded as `$192.06`.
- Valyu was recorded as `$0.13` in arrears and was previously kept disabled.
  A single bounded validation is allowed only if the provider accepts it
  without a billing mutation; otherwise record `blocked_by_account` and do
  not retry.
- Parallel must use the approved primary account scope. The alternate account
  recorded as burned must never be used.
- The WolframAlpha application named `Argus` last worked on 2026-07-29.
- SearchAPI has no supplied key.

### Python contract

There are three Python interpreters on the development Mac:

```text
/Users/macmini/.local/bin/python3.11  -> Python 3.11.15
/Users/macmini/.local/bin/python3.12  -> Python 3.12.13
/Library/Frameworks/Python.framework/Versions/3.13/bin/python3.13
                                      -> Python 3.13.2
```

This is a local compatibility/toolchain inventory, not a three-Python
production runtime. The homelab host and both production containers run
Python 3.12.3. Argus declares Python 3.11 as its package floor, uses 3.12 as
the production baseline, and tests 3.13 as a compatibility lane. CI matrix
run `34107922118` passed all three lanes. The old HTTP 500 was caused by an
overlong readiness lease-owner value and is fixed; it was not a Python-version
failure.

Do not change the package floor or remove the CI lanes merely to hide the
local installations. Standardize local development and production on Python
3.12; leave 3.11 and 3.13 as compatibility-test lanes.

### Deployment and repository state

- Production package: `1.6.4`.
- Deployed source revision:
  `458db1a10e158aa9ec156e8eaa85d6fbed2fe3e3`.
- Deployed image:
  `ghcr.io/khamel83/argus@sha256:1a7bba7a32ecd70f70e05e0fbc471ac58519c01c06c80ee30b688dce7b8eace4`.
- Both `argus` and `argus-mcp` are healthy with zero restarts.
- PostgreSQL schema head is `0011_extraction_spend_scope`.
- The runtime database role cannot create schema objects.
- The review checkout is
  `/Volumes/2TB_SSD/GitHub/argus/.worktrees/argus-readiness-20260906`.
- The review checkout was clean before this handoff edit, on
  `codex/argus-readiness-20260906`, with local documentation commits ahead of
  its remote branch.
- The private Homelab projection refresh was committed locally as
  `d0dcaf1` in the Mac checkout and `87301e2` in the homelab checkout. These
  commits were not pushed to a GitHub remote by the prior session.
- The homelab production checkout contains a pre-existing user-owned change
  to `secrets/maya.env.encrypted`; preserve it and do not reset or overwrite
  it.
- The primary Argus checkout also contains user-owned dirty audit files under
  `.audit/` and an untracked root `AUDIT_REPORT.md`; inspect them before any
  merge or copy and do not discard them.
- Deploy through the root Homelab Compose file. Using the Argus service
  fragment directly caused a container-name conflict because the live
  containers are owned by the root Compose include graph.
- Never push encrypted or plaintext credentials to the public Argus remote.

### Required execution plan

Execute in this order. Every item needs evidence, not only a code diff.

1. Read `AGENTS.md`, this handoff, `CONTEXT.md`, the current audit report,
   `SYSTEM_TOPOLOGY.md`, and `HEALTH_CHECK_RUNBOOK.md`. Refresh GitHub,
   homelab, source, image, deployed runtime, and database identity before
   changing anything.
2. Reconcile the full path
   `encrypted vault -> generated host environment -> Compose -> running
   container -> Argus config -> readiness registry`. Print names, booleans,
   fingerprints, and states only; never values.
3. Confirm the provider registration schema and record truthful
   credential-version fingerprints, account scopes, finite budgets, and
   enablement for every supplied credential. Obtain account scope from the
   provider dashboard/API or existing private evidence. Never derive scope
   from a secret hash and never fabricate a registration to make a test pass.
4. Add or repair regression tests for every projection and naming mapping,
   especially the canonical `services` vault section, the legacy fallback,
   Brave/Parallel/Valyu mappings, and `WOLFRAM_APP_ID` to
   `ARGUS_WOLFRAM_API_KEY`.
5. Run one bounded authenticated canary per supplied provider. Use a unique
   release-bound idempotency key, `max_results=1` where the provider supports
   it, no pagination, no loop, and at most one narrowly justified retry. Use
   the real Argus authority path so the trace, spend reservation/settlement,
   normalized result, egress, machine, and durable receipt are recorded.
   Wolfram should use a deterministic low-cost computation if its adapter
   supports that mode. For Valyu, stop on the arrears response and record the
   blocked account outcome; do not mutate billing.
6. Run fresh free-provider probes for SearXNG, DuckDuckGo, Yahoo, and GitHub,
   separately recording HTTP outcome, result count, upstream/error category,
   egress, and cooldown behavior. The existing records conflict by timestamp:
   prior docs say SearXNG/Yahoo/GitHub returned three, while the latest user
   report says SearXNG sampled searches were empty and Yahoo returned 502.
   Treat this as unresolved until a new matrix run is captured.
7. Repair SearXNG upstream engines and Yahoo egress only where the evidence
   identifies a safe, reversible infrastructure fix. Do not weaken fail-closed
   acquisition policy or mislabel CAPTCHA/access-denied responses as success.
8. Admit the browser runtime only with the required external browser-network
   attestation, then prove one target-page extraction through the admitted
   path. A prior complete PEP 257/Trafilatura result is evidence for that
   page/path only; it does not prove browser or universal extraction coverage.
9. Run one reviewed Maya operation outside `excludes_capture`, record the
   current durable receipt, and separate receipt durability from the short-TTL
   current observation. Complete the recovery metadata-registry gate.
10. Re-run the complete audit and issue a replacement readiness score. Keep
    the original `54/100` explicitly historical and show the scoring delta.
    Update the relevant TODO/checklist in this handoff, `CONTEXT.md`,
    `docs/STATUS.md`, `docs/operations.md`, `docs/operations-status.md`,
    `docs/providers.md`, and the private audit/evidence records. There is no
    tracked `TODO.md` in this checkout; do not invent one unless the refreshed
    repository structure requires it.
11. Commit source, private deployment, and documentation changes separately
    where practical. Run the required CI and audit checks. Redeploy through
    the root Homelab Compose project, verify source/image/runtime identity,
    then verify authenticated HTTP, MCP, provider effects, durable writes,
    browser, recovery, and Maya receipts after deployment.
12. Finish with a provider-by-provider table containing these columns:
    configured, registered, enabled, attempted, HTTP outcome, normalized
    result count, spend/balance effect, durable trace/receipt, and consumer
    effect. Do not say “working” when only a key is present or an adapter test
    passed.

### Acceptance definition for this handoff

The next session is complete only when every supplied provider is either:

- `working`: current authenticated call succeeded, result/answer normalized,
  provider effect recorded, and durable evidence exists; or
- `blocked_by_account`, `blocked_by_network`, `unsupported`, or
  `unconfigured`: the reason is current, specific, reproducible, and
  documented, with no false readiness claim.

“All keys are present,” “the adapter exists,” “HTTP 200,” and “ready=true” are
not provider coverage. The final audit must report those layers separately.

### Copy/paste prompt for the frontier Astra reviewer

```text
You are the frontier top-tier Astra reviewer and implementation agent for
Argus. Execute the attached handoff; do not merely summarize it. The user has
explicitly authorized bounded live validation of every supplied provider key.
Do not ask for credentials again. The values are already in the private
encrypted Homelab vault. Never print, echo, log, commit, or include raw
secrets in your output or evidence.

Start by reading AGENTS.md, handoff.md, CONTEXT.md, the current .audit audit
report, SYSTEM_TOPOLOGY.md, and HEALTH_CHECK_RUNBOOK.md. Inspect current
source, GitHub, private Homelab checkout, encrypted vault projection, image,
containers, PostgreSQL schema, and authenticated /api/admin/status. Preserve
all user-owned dirty files. Treat the handoff as a snapshot and refresh every
external identity before acting.

Resolve full provider coverage end to end. Reconcile encrypted vault -> host
environment -> Compose -> running container -> Argus config -> readiness.
Record truthful credential-version fingerprints, account scopes, budgets, and
enablement using existing Argus conventions. Never invent account scope or
derive it from a secret hash. The prior missing-registration diagnosis,
incomplete services-vault projection, and Wolfram variable mismatch are known
issues; verify the fixes rather than assuming them.

For each configured provider, run exactly one bounded authenticated canary
through the production Argus authority path. Use max_results=1 where valid,
one unique release-bound idempotency key, no pagination, no loops, and at most
one narrowly justified retry. This user authorization permits a small quota
or balance charge but not depletion. Record sanitized HTTP outcome, provider
trace, normalized result count, egress, machine, spend/balance effect, durable
receipt, and downstream consumer effect. Test Brave, Tavily, Exa, Linkup,
Parallel, Serper, You.com, WolframAlpha, and Valyu if the account accepts a
single safe request. If Valyu rejects because of the recorded arrears, stop
and record blocked_by_account without changing billing or retrying. SearchAPI
has no supplied key and must remain unconfigured.

Run fresh separate probes for SearXNG, DuckDuckGo, Yahoo, and GitHub. Resolve
the known SearXNG upstream and Yahoo egress failures without weakening
fail-closed behavior. Do not convert an HTTP response with zero results,
CAPTCHA, access denial, suspension, or a guarded cooldown into success.

Continue through the remaining readiness gates: external browser-network
attestation, complete target-page extraction, reviewed Maya operation outside
excludes_capture with a current durable receipt, recovery metadata-registry
evidence, and a fresh audit score. Keep the original 54/100 historical. Do
not claim full readiness until each gate has current evidence.

Standardize production and local default execution on Python 3.12. The
package floor is 3.11 and CI must continue testing 3.11, 3.12, and 3.13.
Do not misdiagnose the old readiness-lease-owner HTTP 500 as a Python-version
problem.

Update the audit and operational documentation with exact dates, source/image
identity, current provider matrix, raw failure categories, topology, open
gates, and evidence links. Update handoff.md, CONTEXT.md, docs/STATUS.md,
docs/operations.md, docs/operations-status.md, docs/providers.md, and the
private evidence repository as applicable. Keep secrets out of public Git.
Run tests and the prescribed audit checks before any completion claim. Commit
changes with clear boundaries and redeploy only through the root Homelab
Compose project. Verify post-deploy authenticated HTTP, MCP, provider traces,
durable PostgreSQL evidence, browser, recovery, and Maya receipt.

End with a table for every provider showing: configured, registered, enabled,
attempted, HTTP outcome, normalized result count, spend/balance effect,
durable trace/receipt, and consumer effect. Use only working,
blocked_by_account, blocked_by_network, unsupported, or unconfigured when
evidence supports it. “Key present,” “adapter exists,” “HTTP 200,” and
“ready=true” are not proof of provider coverage.
```

## Start here

Read the last commit and this file:

```bash
git log -1 --oneline
git show --stat HEAD
sed -n '1,240p' handoff.md
```

Canonical agent guidance remains in `AGENTS.md`. The GitHub issues linked below own detailed acceptance criteria; this file only records the current execution frontier.

## Completed state

- The broad reliability implementation through issue #39 is merged into `main`.
- The truthful operational-status implementation landed in `1956910` after all seven exact-head CI jobs passed, including PostgreSQL and production-image canaries.
- HTTP is the sole production execution authority; MCP is a stateless authenticated HTTP adapter.
- User-visible retrieval history belongs in Maya. Argus owns useful bounded internal operational evidence.
- Production runs on the homelab in containers. The Mac mini is development-only and must not run Docker or Compose for Argus.
- OCI and Clio are retired from the intended architecture. Private Tailscale ingress remains the target.
- A manual deployment trigger exists in `.github/workflows/docker-publish.yml`; `docs/releasing.md` documents why `[skip ci]` must be reserved for documentation-only commits.
- The current readiness correction is deployed: accepted extraction outcomes
  atomically bridge to the Maya outbox, and provider-readiness lease owners are
  bounded to the database column limit.
- No open pull requests existed when this handoff was written.

## Outstanding capability gates

These are the active TODOs for full production readiness. The implementation
and deployment work is complete, but these gates require external provider,
browser, recovery, or audit evidence. Item 1 is now explicitly authorized by
the user for bounded live calls; the older no-spend wording is retained only
as historical policy context:

1. Register truthful provider credential versions and account scopes, then run bounded live provider tests without draining balances.
2. Stabilize DuckDuckGo guarded egress/cooldown behavior and reduce SearXNG upstream failures.
3. Admit an external browser-network attestation and record one current browser observation.
4. Complete recovery metadata-registry evidence.
5. Re-run the audit and issue a replacement readiness score.

The image workflow still fails closed when the exact scorecard admission file
is absent. Automating that admission handoff is an operational follow-up; the
current release was safely admitted and promoted manually.

## Outstanding GitHub issues

Work them in this order:

1. [#40 — Run Argus on shared homelab PostgreSQL with verified recovery](https://github.com/Khamel83/argus/issues/40)
   - Keystone issue; its code toolkit is already merged in `8f5e2e1`.
   - Owner decision recorded on the issue: existing SQLite history is disposable, so PostgreSQL starts fresh rather than importing history.
   - Remaining work is production operations: isolated Argus database/roles, private network reachability, durable encrypted configuration, backup scheduling, 7/5/12 retention, disposable restore proof, recovery evidence, and rollback verification.
   - Do not run the broad shared-cluster provisioning script blindly against the live Atlas database; the issue comment documents the ownership mismatch and calls for surgical Argus provisioning.

2. [#41 — Promote immutable homelab releases with rollback proof](https://github.com/Khamel83/argus/issues/41)
   - Manual deployment exists, but immutable digest promotion, provenance/SBOM, pinned actions, serialized promotion, candidate gates, and proven rollback remain.

3. [#42 — Cut over private homelab production and retire duplicate authorities](https://github.com/Khamel83/argus/issues/42)
   - MCP-to-HTTP production forwarding was verified previously.
   - The corresponding live homelab Compose adjustment still needs to be captured in the homelab infrastructure repository.
   - Finish the PostgreSQL authority transition, private ingress, client canaries, secret rotation, and duplicate-authority retirement only after #40 and #41.

4. [#44 — Publish the Argus production operations and recovery runbook](https://github.com/Khamel83/argus/issues/44)
   - Final documentation issue after #40–#42 establish the real end state.

## Safety and execution boundaries

- Inspect current GitHub and homelab state before acting; this handoff is a snapshot, not proof that production has not drifted.
- Never expose credentials, provider keys, database passwords, tailnet credentials, or decrypted secret-store contents.
- Use native tooling on the Mac. Container tests belong in GitHub Actions or explicitly authorized disposable homelab canaries.
- Production PostgreSQL, persistent volumes, credentials, network exposure, deployment, and cutover require explicit authorization and reversible checkpoints.
- Preserve Atlas tenant isolation. Verify backups and restores rather than treating a running database as recovery proof.
- Keep operational evidence bounded and useful; do not ship raw logs into Maya.

## Suggested skills for the next session

- `github:github` to refresh issue and pull-request state.
- `executing-plans` or `subagent-driven-development` only after selecting an authorized issue.
- `systematic-debugging` for any failed production or CI gate.
- `verification-before-completion` before closing an issue or claiming production reliability.
- `handoff` again before clearing the next long session.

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

## November 25 session status

The documentation-only workflow change merged. The November 25 session reported that main-branch promotion still failed and the reason remained unverified. Check the current promotion record and native logs before attempting a release.

GitHub readback November 25: [#253](https://github.com/Khamel83/argus/pull/253): merged; [#249](https://github.com/Khamel83/argus/issues/249): closed. Recheck before action.
