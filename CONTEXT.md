# Context

Current facts, decisions, and terms for Argus. Older checkpoints are in
[history](docs/history/README.md).

## Production

- Homelab Docker is the only production authority. The HTTP API owns
  execution, provider keys, the browser, and PostgreSQL state. The MCP
  adapter is stateless and calls the API. See [operations](docs/operations.md).
- Release 1.9.0 (source `6ea5a75`) is on GitHub, PyPI, and the MCP Registry.
  Homelab served 1.9.0 after its 30-minute soak on December 6, 2026.
  See [production status](docs/STATUS.md) and the [release guide](docs/releasing.md).
- Each push to `main` that changes more than docs starts a Homelab promotion.
  The promotion waits for CPU admission (limit 70%). When Homelab is busy,
  the promotion can time out; run it again later.
- Python 3.12 is the development and production baseline. Python 3.11 is the
  package floor. Python 3.13 is a CI lane.
- Generated provider fixture attestations must be regenerated when their
  shared source files change
  (`uv run --no-sync python scripts/generate_provider_fixture_attestations.py`).
  A key or an attestation does not prove a live provider call.

## Owner decisions in force

- December 6, 2026: Glama catalog publication is deferred.
- December 6, 2026: the 98% CPU admission limit was for one promotion only.
  The limit is 70%.
- November 26, 2026: headed-browser fetches only for `*.lausd.org`
  (`ARGUS_PUBLIC_BROWSER_DOMAINS`, off by default).
- November 26, 2026: the accepted-extraction index is a migration PR only.
  No production schema change without a new decision.
- November 26, 2026: Third Street gets report numbers only, not collector
  changes for archive copies.
- No billing changes, quota resets, key rotation, or repeated paid provider
  tests without a new decision. Valyu stays account-blocked if it rejects the
  bounded request. Never treat an HTTP rejection as zero spend.

## Glossary

### Competitive enough

An Argus profile is **competitive enough** when it improves the evidence package
over a frozen Argus baseline on the agreed golden corpus. It does not mean
parity with a named external search engine or reward speed for its own sake.

### Evaluation profile

A scorecard verdict applies to one Argus release and operating profile, not to
Argus globally. The canonical profiles are **free** and **budgeted**.

### Free profile

An explicit `--free` or `free_only=true` operation that may use free recurring
quota and eligible cached evidence but initiates no billable provider call.

### Scorecard verdict

The separate **stable** and **competitive** conclusions for an evaluation
profile. The exact gates, thresholds, and evidence rules live in
[the stability and competitive evidence scorecard](docs/scorecards/stability-competitive.md).

### Golden corpus

A versioned set of query intents and extraction cases used to compare an Argus
candidate with its baseline. Live cases judge intent satisfaction; exact
outputs belong to hermetic contract fixtures.

### Evidence package

The **evidence package** is the normalized results, extracted content,
provenance, provider traces, freshness signals, and failure evidence that Argus
returns for downstream use. Argus is scored on this package, not on prose
synthesized by the calling model or agent.

### Benchmark generation

A set of scorecard runs that share one frozen corpus, evaluator, profile,
topology class, and other comparison identities. Changing a frozen identity
starts a new generation rather than extending an incomparable score series.

### RRF Score Attribution

Per-result attribution that decomposes a fused Reciprocal Rank Fusion score into
the providers that returned that result. Because RRF is additive, each provider's
attribution is its own rank contribution to the final score.

This is narrower than the broader attribution program, which may later include
provider value attribution, routing decision attribution, extraction chain
attribution, or session context attribution.

### Topology awareness

Argus distinguishes between **datacenter** and **residential** egress. Some
providers (notably scraped Yahoo and a handful of extraction targets) are
unreliable from datacenter IPs but work fine from residential ones. The
`ARGUS_EGRESS_TYPE` and `ARGUS_RESIDENTIAL_POLICY` settings tell Argus where
it is and how aggressively to prefer residential workers. See the
**Configuration** section of [README.md](README.md).

### Adaptive Domain Memory

A small SQLite table that records, per domain, whether datacenter extraction has
historically failed. Future extractions for that domain are routed to a
residential worker first instead of paying the failure cost again. Lives in
`argus/extraction/`.

### Provenance

Every `SearchResult` and `ExtractedContent` carries `egress` (residential or
datacenter), `machine` (the hostname that performed the fetch), and
`source_type` (search, extract, recover, etc.). The HTTP, CLI, and MCP surfaces
all expose these fields so downstream consumers can audit where a result came
from.

### Caller attribution

Every HTTP/MCP/CLI entry point accepts a `caller` string (e.g. `maya-lane-b`,
`hermes`, `mcp`) persisted with each search for the per-caller dashboard.
Fleet callers must always set it; unattributed traffic shows as `unknown`.

### Caller tier caps

Server-side spending guardrail: `ARGUS_CALLER_TIER_CAPS` maps fnmatch
caller patterns to a maximum provider tier. Motivated by the 2026-05
unexplained Valyu credit burn (see hermes `docs/ARGUS-VALVU-AUDIT.md`):
automated callers (Maya jobs, Hermes) are capped at tier 1 so one-time
credits (tier 3) can only be spent by interactive/uncapped callers.

### Canonical deployment

One Argus for the fleet: digest-addressed Homelab Docker, with HTTP and MCP
host backends on loopback ports 8270/8271 and tailnet-only Tailscale Serve
HTTPS ingress. PostgreSQL and SearXNG remain Docker-internal. The Mac is
development only; Mac launchd, OCI, Maya, and the host residential worker are
retired and are not fallbacks. See the
[production operations guide](docs/operations.md); ADR 0001 is superseded.

<!-- janitor:begin:recent -->
## Current — source aa9a877eb2d42a0816cab845b608c386d1883f3e

Published TODO/CONTEXT still record Homelab production after the November 26–27 work: #259 closed; known-good source `dbbea122` (7:43 AM PT Nov 27); #264 live since 1:21 PM PT Nov 27 as a config-only recreate of that same image with `ARGUS_PUBLIC_BROWSER_DOMAINS=lausd.org`. Owner decisions that night: headed-browser fetches for `*.lausd.org` only; accepted-extraction index is a migration PR only (no production schema change without a new decision); Third Street gets report numbers only, not collector changes for archive copies.

Unchecked project items remain, including LAUSD `.ics` behind Cloudflare (#278), a shorter archive copy beating a longer incomplete live page (#277), the indexed URL identity column (low priority; no cache-read timeouts on the cited rerun), `promote` failing on main (November 18 runs exited 78; November 9 exit unknown because the log expired), ARG-QS-03/04/05, Homelab H26 credential-reader/natural-consumer gates, and uncertain provider settlement. Docs-only release-workflow skip is merged (#253, `7672f32756473705c63645eed90757d1b27cb860`). No whole-host zero-timeout acceptance, natural backup recurrence, or authoritative provider-balance settlement is claimed. November 5 workflow-repair notes still required native gates and a later guarded deploy; later production notes do not state those repairs closed.

Later commit subjects are past activity only, not open tasks and not proof of a new promoted digest, scorecard, or soak: Dependabot weekly grouping (#281, `62114b9899b5de1148ffe51bbd241ba78432aec6`); bumps of opentelemetry-api, filelock, pillow, nltk, certifi, brotli, and pyjwt (#283–#289); docs commits recording #259/#264 (`275a1e7d594e96707ecdc1eadce60f9caf534676`, `ba9d3f1136d9e54d25533b9a2563071ceff7eb94`, `3c2158d097d0027028a7fdc2b6f1229eb28e3a43`, `3e196cc4f95ba31e885ab9eab2fb28ad9d37126b`). The supplied summaries do not say whether source `aa9a877eb2d42a0816cab845b608c386d1883f3e` contains those commits.
<!-- janitor:end:recent -->
