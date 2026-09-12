# Argus product viability and pre-launch audit

**Snapshot:** 2026-08-09  
**Decision type:** keep, narrow, replace, or retire  
**Evidence boundary:** repository architecture, production runtime and PostgreSQL state, live no-spend canaries, current caller configuration, and an official-source market review

## Executive verdict

**Argus is still useful, but not in its current breadth and not yet as a launch-ready product. Freeze feature expansion, restore the product loop, run a 30-day activation and shadow benchmark, and then either narrow Argus to a small governance gateway or retire it.**

The important distinction is between two products that currently share one name:

1. **Acquisition machinery:** 14 search adapters, a long extraction fallback chain, local browsers, archives, and topology routing.
2. **A retrieval control plane:** one authority that enforces caller and spend policy, normalizes outcomes, records execution provenance, and durably stores evidence.

Managed vendors can plausibly replace most of the first product. No reviewed vendor documents the complete second product. Argus's defensible kernel is therefore the control plane, not the number of adapters.

The current non-use is not clean evidence that the idea lacks value. Codex, Claude, and OpenCode are configured to call a retired endpoint, while the canonical production MCP endpoint is healthy. Maya has 274 real Argus delivery intents pending, so retrieval work often does not produce a visible downstream result. Low traffic and weak habit formation are consequently confounded by distribution and delivery failures.

The least-regret decision is **narrow and freeze, not buy or retire today**. Confidence: **approximately 75%**. A measured benchmark, not this audit, should make the final keep/retire decision.

## Direct answers

| Question | Answer |
|---|---|
| Is Argus still useful? | **Yes, as a shared policy, provenance, and evidence authority.** Its multi-provider fallback and hard-page paths may also be valuable, but production evidence has not yet shown that all 14 providers or the full extraction chain earn their maintenance cost. |
| Why do I not use it? | The default experience does not reliably reach the canonical service; installed and repository versions disagree; retrieval artifacts are not reliably delivered; and the advertised “research” experience often returns links or a pending run rather than a finished, useful report. |
| Why does it feel as if calls fail half the time? | The failure is largely deterministic by caller and route, not random. Major local clients point to a retired HTTP MCP address. The canonical HTTPS MCP route works. CWD-dependent imports and stale local installs create a second “which Argus did I invoke?” failure class. |
| Can one vendor replace 99%? | **Not 99% of the full Argus contract.** A managed service can replace most ordinary answer/page outcomes. A two-vendor stack is estimated at 90–95% outcome fit, but that is an architectural hypothesis, not a benchmark. |
| Should Argus be improved? | Yes, but first by deleting ambiguity and repairing the end-to-end loop—not by adding providers. Make one authority, one identity, one spend ledger, one artifact path, and one research-report experience work. |
| Should it launch publicly now? | **No.** The public promise is materially ahead of the active production contract, release identity, spend enforcement, and research UX. |

## The actual product loop—and where it breaks

| Stage | Observed state | Consequence |
|---|---|---|
| Caller discovers Argus | Codex, Claude, OpenCode, and a Claude root config point to a retired direct MCP address. The canonical endpoint is HTTPS through Tailscale Serve. | A normal tool call fails before Argus can do useful work. |
| Caller invokes a known version | The global installation reports conflicting old package/source versions outside the repository; inside the repository, Python can import the checkout. Production and current `origin/main` identify themselves as `1.6.2` despite substantial post-release divergence. | Behavior changes with CWD and deployment while the displayed version stays the same. |
| Authority accepts work | Production containers are healthy and canonical API/MCP probes pass, but readiness is degraded. | The core service exists; this is not primarily a “server is down” problem. |
| Retrieval executes | Search fallback works, but free providers frequently return errors or empty results. Extraction often succeeds after several quality-failed attempts. | Accepted does not necessarily mean comprehensive or high-quality. |
| Spend policy applies | Production uses the legacy authority, has no configured caller tier caps, and collapses calls to `legacy-http`. | The strongest budget-governance claim is largely dormant. |
| Artifact reaches the user | 274 linked Maya delivery intents remain pending, with none observed delivered or dead-lettered in the inspected table. | Successful retrieval is invisible, so the user does not develop trust or habit. |
| “Research” produces an answer | Search `research` mode still returns ranked search results. Workflow tools return a pending run identifier; production MCP lacks an equivalent finished-artifact read path, and the default summarizer is extractive rather than a true analytical report writer. | The product does not directly deliver the detailed research report the owner expects. |

This is the core diagnosis: **the retrieval engine mostly works, but product discovery, identity, policy, delivery, and payoff are broken or ambiguous.**

## Live evidence

### Canonical production works

- Homelab Docker is the canonical authority. Both `argus` and `argus-mcp` were healthy with zero restarts at the snapshot.
- The API is exposed through `https://homelab.deer-panga.ts.net/`; MCP is exposed through `https://homelab.deer-panga.ts.net:8443/mcp`.
- A ten-round loop across API live/startup/ready and MCP reachability produced 40/40 expected statuses in approximately 1.9 seconds.
- An authenticated MCP initialize and tool-list exchange succeeded and exposed 13 tools.
- Three free-only live searches completed in roughly 1.9–4.9 seconds and returned results without invoking paid providers.
- Focused authority/config/status tests passed: 131 tests in 2.17 seconds. The current `origin/main`-equivalent worktree's full suite passed: 2,283 passed, 43 skipped, 4 warnings in 50.57 seconds.

### The common caller route does not

- Active Codex, Claude, and OpenCode configurations point to a retired `100.112.130.100:8271` HTTP MCP route; direct probes were connection-refused.
- Retired Mac defaults at ports 8300/8301 are also connection-refused; the Mac launchd services are disabled and no listener is present.
- The Homelab setup script still encodes an old direct/SSE route and writes bearer headers inline, so the broken configuration can be recreated after manual repair.
- Strict Host policy returns a deterministic 421 for an unapproved Host. This is a valid failure mode, but recent observed 421 log lines were created by deliberate audit probes and are not evidence of organic caller frequency.
- The caller config files contain a literal bearer credential. Its value was not copied into this report. Treat it as exposed and rotate it through the owner's credential gate.

### Production is healthy at the surface, degraded underneath

- `/api/ready` returns HTTP 200 and `ready=true`, but body status is `degraded`.
- Degradation reasons include free-provider state, stale/unknown Maya observation, and incomplete restore verification/scope.
- PostgreSQL and schema checks are healthy; recovery promotion is not allowed at the snapshot.
- The outbox health surface reports the database dependency as healthy even though 274 deliveries have been pending for up to approximately 15.6 days. That is infrastructure health, not user-visible delivery health.

### Real usage exists, but it is bursty and poorly attributed

Before three audit canaries, the last-90-day production snapshot contained:

- 83 retrieval requests, all concentrated in the preceding month and mostly on a few days;
- 188 extraction runs total: 180 succeeded and 8 failed;
- all retrieval callers attributed to `legacy-http`, including human-readable labels in request metadata;
- 48 settled paid search attempts: Brave 6, Exa 13, Linkup 3, Tavily 25, and You 1;
- no unresolved paid search charges; and
- no provider balance snapshots, so remaining external credits cannot be projected safely from Argus.

The latest three free-only search canaries each returned five results. SearXNG and Yahoo supplied useful fallback, while DuckDuckGo and GitHub sometimes errored or returned empty. A broad “research” query returned mostly shallow SEO material, demonstrating that provider fan-out is not equivalent to deep research.

### A material spend-accounting gap exists

The You Contents extractor recorded 136 attempts: 28 successful attempts, 93 quality-failed attempts, and 15 failed attempts. It was the selected extractor for 113 successful runs. These extraction calls are not represented in the provider spend ledger, which contains only one paid You **search** row.

Valyu Contents and Firecrawl currently fail closed pending durable spend integration, which is the safer behavior. You Contents does not. Until extraction reservations, caller policy, and reconciliation exist, billable You Contents should not be part of an unattended default chain.

## What Argus really does well

The deletion test identifies four modules worth preserving unless the benchmark proves nobody needs them.

### 1. Provider normalization

Provider-specific request and response shapes stay behind a narrow adapter boundary. Downstream code receives normalized results, traces, provenance, and outcome states. Without this seam, each caller must rebuild provider-specific error handling, key management, and evidence normalization.

### 2. Admission, budget, and readiness policy

The broker can decide whether a provider is configured, reachable, healthy, within budget, allowed for the caller, and safe to invoke. Durable charge reservation and uncertain-charge handling are difficult, high-leverage capabilities. They matter only if the production profile actually enables and attributes them.

### 3. Deterministic fusion and evidence

Reciprocal-rank fusion, URL normalization, deduplication, provider attribution, freshness/diversity evidence, and explicit skip reasons turn heterogeneous providers into an inspectable retrieval result. This is materially different from calling a single hosted search tool.

### 4. Quality-gated extraction outcomes

SSRF controls, content completeness checks, fallback, archives, and typed accepted/degraded/rejected results are more valuable than “some text came back.” Residential/domain memory is a real niche advantage for repeated blocked targets, but should be an exception profile, not default product complexity.

## What is overgrown or misleading

### The interface surface is wider than the value proposition

Argus simultaneously carries local and remote execution, CLI/Python/HTTP/MCP, HTTP v1/v2, accepted and legacy evidence paths, modern MCP and legacy SSE, standalone development, production authority, and multiple workflow surfaces. The user has to understand deployment architecture before `search` or `extract` becomes predictable.

### Release identity is not trustworthy

At the snapshot:

- the checked-out branch is 34 commits behind `origin/main`;
- `origin/main` is 109 commits beyond the published `v1.6.2` tag;
- production source identifies `origin/main` revision `6c5bd0d` while still reporting version `1.6.2`; and
- a global installation outside the repository exposes still older distribution/source behavior.

A version that can name materially different code is not an operational identity. A public launch cannot rely on it for support or reproduction.

### The advertised evidence contract is dormant

The accepted-operation authority defaults to legacy in production, and the accepted retrieval table is empty. Caller tier caps are not configured. This means the repository contains a sophisticated evidence and policy contract that the normal production path does not currently exercise.

### Research is a mode name, not a finished product

The owner's desired outcome is a detailed, source-validated report. Today:

- `research` mode changes retrieval routing but returns links;
- workflow creation is asynchronous and returns pending state;
- production MCP does not expose a complete wait/poll/read-artifact loop comparable to development-only tooling;
- artifact paths are authority-local; and
- the default summarizer is extractive lead-sentence selection, not analytical synthesis.

Argus should not market “deep research” until one call yields a completed report or a durable run that every caller can poll and read.

### The maintenance surface is disproportionate

On current `origin/main`, production Python is approximately 53,600 lines and tests approximately 48,400 lines. Several core modules exceed 1,000–3,000 lines. This test investment is a strength, but much of it protects migration and compatibility semantics. Hermetic success also does not prove live source quality, protected-target success, or user-visible delivery.

## Market answer: can somebody else supply 99%?

The full market comparison is in [the companion landscape](2026-08-09-argus-market-landscape.md).

### One vendor: no for the full contract, often yes for ordinary outcomes

No reviewed vendor documents all of broad search, deep research, extraction, an interactive stealth browser, explicit residential routing, per-caller cross-vendor spend policy, execution provenance, durable normalized outcomes, and both HTTP/MCP integration.

If the requirement is narrowed to “find good sources, answer a question, or extract a page,” direct managed products are likely enough:

- [Exa](https://exa.ai/pricing) is the strongest integrated retrieval/search/content candidate.
- [Firecrawl](https://www.firecrawl.dev/pricing) is the broadest single operational scrape/crawl/browser candidate.
- [Browserbase](https://www.browserbase.com/pricing) is the strongest developer-oriented browser automation candidate.
- [OpenAI Deep Research](https://developers.openai.com/api/docs/guides/deep-research) is a synthesis layer, not a replacement for Argus's acquisition and execution-evidence contract.

### Two vendors: plausible 90–95% outcome fit, not proven parity

| Stack | Best fit | Important gap |
|---|---|---|
| [Parallel](https://parallel.ai/pricing) + [Bright Data](https://brightdata.com/pricing/mcp-server) | Best outcome-oriented combination: low-cost search/research plus explicit residential, browser, unlocker, and CAPTCHA infrastructure. | No common caller policy, spend ledger, or execution-provenance envelope. |
| [Linkup](https://docs.linkup.so/pages/documentation/platform/pricing) + [Firecrawl](https://www.firecrawl.dev/pricing) | Best recurring-credit combination for cheap search/research plus crawl/scrape/browser. | Firecrawl's documented stealth path does not establish residential egress; neither supplies Argus's governance semantics. |
| [Exa](https://exa.ai/pricing) + [Browserbase](https://www.browserbase.com/pricing) | Best developer experience for search/content plus managed browser sessions. | Evidence and costs are split across products; no normalized policy or durable acceptance contract. |

The 90–95% figures are **architecture estimates from current public documentation**. They are not observed success rates. Vendor pricing, free allowances, retention terms, model names, and residential claims must be rechecked before procurement.

## Recommended product: Thin Argus

If the 30-day experiment supports retention, Argus should become a small retrieval gateway with three obvious user outcomes:

1. **`search(query)`** — find and rank sources with a concise reason when a provider was skipped.
2. **`extract(url)`** — return accepted, degraded, or failed content with quality and cost state.
3. **`research_report(question)`** — return a finished, cited report, or a stable run URL/tool that can be polled and whose artifacts can be read remotely.

Underneath those outcomes, keep:

- one primary managed search/research adapter;
- one exception-only hard-page/browser adapter;
- optional free/independent index diversity only when it demonstrates measurable value;
- caller identity, caps, reservation, reconciliation, and an account-balance snapshot;
- normalized source and execution provenance;
- durable SQL outcomes and cache isolation; and
- a small live golden-corpus scorecard.

Hide or remove after measured migration:

- most long-tail provider adapters;
- local production browser farms;
- duplicate accepted/legacy persistence and presentation paths;
- legacy SSE and redundant v1/v2 tool names;
- authority-local artifact paths at public boundaries;
- provider/extractor tables maintained separately from executable registries; and
- home-grown report synthesis when a managed research product or caller model returns adequate cited output.

For normal one-off questions, the agent's built-in web/deep-research tool should remain the default. Argus should be invoked when a caller explicitly needs one of these: exhaustive or multi-index retrieval, a difficult page/site, archive recovery, credit/policy control, or reproducible execution evidence.

## Phased plan

### Phase 0 — Freeze and restore access (approximately 2–5 engineering days)

Do not add providers, extractors, transports, or workflow types.

1. Rotate the exposed bearer credential through the owner gate.
2. Change Codex, Claude, and OpenCode to the canonical HTTPS MCP URL.
3. Fix the Homelab client-configuration generator so it cannot recreate the retired direct/SSE route or inline a bearer value.
4. Run MCP initialize/list-tools and free-only search/extract canaries from fresh sessions in every supported client.
5. Assign an immutable build identity: bump the release version or expose source revision everywhere, reconcile the PyPI/global install, and make `doctor` report client package, authority revision, authority URL, and capability profile.

**Exit gate:** every supported caller reaches the same authority and receives the same no-spend result from outside the repository working directory.

### Phase 1 — Make policy and delivery truthful (approximately 1 engineering week)

1. Issue scoped, named caller identities and configure explicit tier caps.
2. Add durable reservation/reconciliation for every billable extraction path; disable You Contents until it participates.
3. Persist authoritative provider balance snapshots or clearly state that Argus knows usage but not remaining vendor credit.
4. Repair Maya delivery and expose delivered/dead-letter/age as user-visible readiness, not merely database reachability.
5. Complete and verify restore scope before claiming recovery readiness.
6. Migrate to the accepted evidence authority only after an end-to-end search, extraction, workflow, restart, and recovery test passes.

**Exit gate:** a named caller's request can be traced from admission through provider/extractor attempts, accepted artifact, spend outcome, outbox delivery, and user-visible receipt.

### Phase 2 — Make the useful outcome the golden path (approximately 1–2 engineering weeks)

1. Choose one public production contract. Treat older HTTP/MCP/SSE surfaces as time-bounded compatibility adapters and add no new behavior to them.
2. Add a production-safe workflow status and artifact-read surface, or make bounded research calls return the finished report.
3. Ensure the report tool returns content, citations, manifest, quality/degraded state, and cost—not a server-local path.
4. Separate retrieval from synthesis: Argus can own acquisition/evidence while a managed research service or caller-owned model writes the report.
5. Generate the capability matrix from executable registries and add documentation-contract checks.

**Exit gate:** a new user can ask one research question and receive a cited, readable artifact without knowing the deployment topology or opening a database/filesystem.

### Phase 3 — Run the 30-day falsifier (3–5 setup days plus 30 calendar days)

Use the existing 24 search intents and 12 extraction cases, plus known hard targets. Run the activated Argus baseline beside one managed candidate. Start with public/sanitized cases and free or recurring credits under explicit ceilings; do not consume one-time credits merely to complete the experiment.

Record:

- named production operations and recurring callers;
- useful-answer/evidence score, not merely HTTP acceptance;
- primary-source and source-diversity rates;
- citation correctness and support;
- extraction completeness and degraded-output rate;
- hard-page, archive, and topology-only wins;
- p50/p95 latency;
- external credits/cost and any unaccounted attempts;
- manual maintenance interventions;
- delivered Maya receipts and time to visible artifact; and
- whether any consumer actually reads provider, egress, machine, skip-reason, or policy fields.

The candidate must pass the scorecard's hard gates; averages cannot hide a catastrophic privacy, spend, attribution, or evidence regression.

### Phase 4 — Decide from evidence

**Narrow Argus** if at least one real consumer needs execution provenance or cross-vendor policy, or if Argus-only fusion/topology/archive paths recover required cases. Retain only the adapters that contributed a measured win.

**Retire Argus** if, after access and delivery are repaired:

- fewer than 20 named production operations occur in a month;
- no consumer relies on execution provenance or cross-vendor policy;
- no Argus-only hard-target/archive win occurs;
- a candidate reaches at least 95% of the required evidence utility without a hard-gate or catastrophic regression; and
- direct vendor processing, retention, lock-in, and account-wide budgets are acceptable.

**Reject the managed candidate** if it misses a scorecard hard gate, loses more than five percentage points of evidence utility, or fails a required target that Argus reliably recovers.

Expected post-decision effort:

- thin two-adapter gateway: approximately 2–4 engineering weeks after the benchmark;
- direct-vendor retirement and caller migration: approximately 3–7 engineering days, followed by a read-only archive/decommission window; or
- retain broader Argus: only with a written, measured justification for each additional adapter/profile.

These are planning ranges, not estimates from an implementation design review.

## Launch gates

Do not call Argus launch-ready until all of the following are true:

- one documented endpoint works from Codex, Claude, OpenCode, CLI, and HTTP;
- credentials are referenced securely and rotatable, not duplicated inline;
- package, repository, image, and runtime have unambiguous identities;
- readiness reflects provider capability, recovery, and downstream delivery truth;
- caller attribution and tier caps are active in production;
- every billable search and extraction path uses the same durable reservation/reconciliation contract;
- `research_report` produces a remotely readable artifact;
- public provider/extractor claims match executable capability;
- the live golden corpus has current results, not only fixtures; and
- install, upgrade, rollback, backup, restore, and credential rotation have bounded operator procedures.

## Build-versus-buy decision

The recommended split is:

**Buy** volatile acquisition: indexing, anti-bot changes, CAPTCHA solving, browser fleets, residential networks, routine JavaScript rendering, and—when its citations are adequate—research synthesis.

**Keep** the small control plane only if real users need it: caller policy, cross-vendor budgets, normalized outcomes, execution provenance, explicit degraded/failure state, and durable evidence/delivery.

That is the “McKinsey answer” in plain terms: the original thesis was directionally right, but the implementation accumulated the wrong center of gravity. The scarce value is no longer “we have 14 APIs.” It is “an agent can ask once, the system can spend safely across volatile vendors, and the result is usable, attributable, and durable.” Argus should either become that product or be retired.

## Evidence boundary and limitations

- Architecture was reviewed against `origin/main` at revision `6c5bd0d`; the current checkout was clean before this audit but 34 commits behind. Source line references in supporting notes therefore refer to `origin/main`, not necessarily the checked-out file contents.
- The live audit was read-only except for deliberately bounded, free-only search canaries and authenticated MCP initialize/list-tools operations. No paid or one-time provider calls were made by the audit.
- No credentials are reproduced here. No configuration, deployment, database row, provider account, or production code was changed.
- Current production state and external pricing can change. The companion market review links each time-sensitive claim to official product documentation.
- The 90–95% managed-stack fit and the decision thresholds are explicit hypotheses. There has been no representative side-by-side production benchmark yet.
- Client-side traces were not available for every historical “Argus failed” event. The audit proves deterministic stale-route failures and healthy canonical synthetic behavior; it does not quantify the owner's historical failure percentage.

## Supporting repository material

- [Market landscape and official sources](2026-08-09-argus-market-landscape.md)
- [Stability/competitive scorecard](../scorecards/stability-competitive.md)
- [Operations at audited revision](https://github.com/Khamel83/argus/blob/6c5bd0d16bdc/docs/operations.md)
- [Operations status contract](../operations-status.md)
- [Provider/extraction contract drift](2026-07-26-provider-extraction-contract-drift.md)
- [Documentation/production drift](2026-07-26-documentation-contract-production-drift.md)
- [Project context](../../CONTEXT.md)
