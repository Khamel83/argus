# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- **Repository layout** — `Caddyfile` moved to `deploy/Caddyfile` (the root
  Compose file mounts the new path). The systemd units moved to
  `deploy/systemd/`; `scripts/install-systemd.sh` installs them from there.
  Retired Mac launchd files and old plans, research notes, and session
  records were removed; the `archive/2026-12-06-before-cleanup` tag keeps them.

## [1.9.0] - 2026-12-06

### Added
- **Calendar feeds (#278)** — a `text/calendar` body, a URL that ends in
  `.ics`, or a URL with an `ical` path segment returns parsed events
  (`summary`, `start`, `end`, `location`, `uid`). Allow-listed public browser
  hosts read that body with a same-origin fetch inside the admitted browser,
  so a Cloudflare challenge cookie is available and the feed is not read as
  page text. A browser-context fallback does not follow a redirect until the
  next URL stays on the feed origin and passes the public-address check. A
  download that leaves the page at `about:blank` still returns the feed.
- **Public browser allow-list (`ARGUS_PUBLIC_BROWSER_DOMAINS`, #264)** — off by
  default. Public, credential-free HTTPS pages on the listed domains may use
  the browser path with no browser-network attestation. They run in a
  one-request headed Chromium on a virtual display, because some origins
  (LAUSD for Third Street) block headless clients. Hosts not on the list still
  fail closed with `browser_policy_unavailable`.
- `POST /api/workflows/search-and-summarize` can synthesize its answer through
  any OpenAI-compatible gateway such as g2k (`ARGUS_GATEWAY_URL`,
  `ARGUS_GATEWAY_KEY`, `ARGUS_GATEWAY_MODEL`, `ARGUS_GATEWAY_MODE`,
  `ARGUS_GATEWAY_TIMEOUT`). `ARGUS_GATEWAY_MODE=expand` lets web-lane models do
  their own research and returns anything beyond the captured sources as an
  unverified "Additional leads" section.
- Runaway-caller guard (`argus/broker/guard.py`), keyed on the authenticated
  principal and on by default for `POST /api/search`. A query repeated more than
  3 times in 10 minutes, or more than 60 calls in 10 minutes, runs free-only.
  More than 300 calls in 24 hours returns HTTP 429. Optional local-model review
  (`ARGUS_GUARD_MODEL_URL`, private-network addresses only) can widen only the
  burst limit, fails closed, and is consulted only when a limit trips. Counters
  are process-local. See `.env.example`.

### Changed
- Preserve events with a blank final UID when reconstructing a stored calendar.
- Share HTTP contract selection among CLI, MCP, and Python. Preserve HTTP v1
  and v2, scoped credentials, typed errors, and one execution request per call.
- Share extraction quality checks across HTTP, browser, and archive acquisition.
  Cache results after ledger acceptance. Keep the existing fallback modes and
  standalone adapters.
- Remove duplicate budget initialization and unused provider code. Use the
  planner's provider deadline in both broker paths. Keep all 14 adapters.
- Publish MCP Registry install metadata for the authenticated HTTP adapter.
  The package supplies the executable name and the metadata supplies its MCP
  dependency and required authority settings.
- The gateway summarizer now sends model `auto` by default (previously
  `cheap`), waits up to 120 s, and falls back to the extractive summary on any
  gateway failure or empty answer instead of failing the workflow. With
  `ARGUS_GATEWAY_URL` unset the workflow uses the extractive summary.
- Search now fans out across every free (tier 0) and monthly-recurring (tier 1)
  provider on each query instead of stopping once free results fill
  `max_results`. One-time-credit providers (tier 3) are skipped only when the
  results so far span at least `ARGUS_MIN_GOOD_RESULTS` distinct domains
  (default 3), rather than when the raw result count is reached.

### Fixed
- A shorter or still-incomplete archive copy no longer replaces a longer
  quality-passed live page. Wayback and archive.is win only when the copy is
  strictly longer and the completeness check says it is complete (#277).

## [1.6.5] - 2026-10-21

### Security
- Require a shared bearer secret for legacy egress worker execution, including
  loopback. Reject startup without a secret or explicit `ARGUS_ENV=development`;
  reject unauthenticated requests before provider construction. Default the worker
  CLI to `127.0.0.1:8273`. Previous versions could accept unauthenticated free-tier
  searches when the secret was unset. Thanks to Syed Anas Mohiuddin
  (Cognivators LLC, GitHub: SyedAnas01) for reporting this issue.

### Security
- **`argus mcp init` no longer persists a raw bearer token.** The command
  previously wrote `export ARGUS_API_KEY=<token>` into `~/.zshrc` or
  `~/.bashrc`, embedded the literal token in `.mcp.json` and the OpenCode
  config, and printed it inside a copy-paste `gemini mcp add` command (placing
  it in shell history). It now records only a *reference*: `.mcp.json` and
  OpenCode receive `Authorization: Bearer ${ARGUS_API_KEY}`, Codex receives
  `bearer_token_env_var`, and the Gemini command prints `$ARGUS_API_KEY` for
  the shell to expand. Nothing reads, stores, or prints the token value.
- **`--key` is removed** and now exits with an explanatory error. Use
  `--token-env-var NAME` (default `ARGUS_API_KEY`), which takes the *name* of
  an environment variable and rejects an argument that looks like a token
  value. Export the token yourself in the shell that launches the client.

### Added
- **Scoped paywall browser exception (`ARGUS_AUTH_BROWSER_DOMAINS`)** — off by
  default. When set to a comma-separated domain list, an `authenticated_content`
  HTTPS browser request is admitted without a browser-network attestation only
  if its host is on the list, is a known paywall domain, and has a cookie file.
  It applies only when no attestation is present, so an installed authority's
  rejection still wins. The admission records `basis="auth_browser_exception"`
  and the matched domain, and the same-origin resource guard still applies.
  This is temporary until the browser-network authority lands (#148).
- **Accepted-operation HTTP authority and additive v2 contract** — legacy HTTP
  routes now render one immutable accepted operation, while `/api/v2/*`
  provides canonical outcome envelopes, capability negotiation, principal-bound
  retrieval sessions, and fail-closed activation.
- **Pre-execution HTTP transport guard** — exact Host and Origin policy,
  ambiguous-credential rejection, bounded JSON bodies, narrow CORS, and remote
  production startup validation run before provider or persistence work.
- **`free_only` mode** — `SearchQuery.free_only=True` constrains a search to tier-0 (free) providers only: SearXNG, DuckDuckGo, Yahoo, GitHub, WolframAlpha. Paid providers are skipped before budget or health checks. Exposed as `--free` on the CLI and as `free_only: bool = False` on the MCP `search_web` tool.
- **Per-caller provider tier caps** — `ARGUS_CALLER_TIER_CAPS=hermes*:1,mac-agents:1,maya:1` enforces, server-side, that matching callers never route to providers above the given tier (e.g. tier-3 one-time-credit providers). Enforced in the broker regardless of client flags.
- **Machine-readable research packs (MCP)** — `build_research_pack` accepts `response_format="json"` returning a run manifest (files, sizes, paths); new `read_pack_file` MCP tool returns utf-8/base64 file content so agents can pipe pack artifacts to other services (e.g. Maya `POST /ingest/file`) without shell access. Closes #19.
- **Caller attribution on extract + workflows** — `POST /api/extract` and workflow endpoints accept `caller`; workflow-driven broker searches are tagged (`workflows` via HTTP service, `mcp` via MCP tools).

### Fixed
- **Bounded provider-readiness lease owners** — Long HTTP idempotency keys no
  longer overflow the PostgreSQL lease-owner column and become HTTP 500
  responses. The derived owner remains deterministic and is capped at 64
  characters.
- **Accepted extraction delivery bridge** — Accepted v2 extraction outcomes
  now atomically repair the legacy extraction mirror and create the durable
  Maya delivery intent in the same database transaction, including cache-hit
  repair.
- **Maya outbox receipt timeout** — HTTP reads now honor the configured delivery
  deadline, avoiding premature retries for slower Maya responses while retaining
  bounded wall-clock and receipt budgets.
- **Workflow reliability and safe artifact reads** — terminal status and
  report/manifest serialization now agree, with bounded UTF-8 pagination,
  path-free public artifacts, and authenticated status/read projections.
- **Dashboard "Attempted" column** — Provider activity now excludes `status='skipped'` rows from the count. Providers that were only ever skipped (e.g. Yahoo when free results satisfy the query) no longer appear in the table at all. The column is renamed "Calls" → "Attempted" to reflect what the number means.
- **`free_only` now applies to remote-egress searches** — the tier check previously ran after the remote-worker branch, so `free_only` (and now caller caps) never filtered searches delegated to egress workers.

## [1.6.2] - 2026-05-22

### Added
- `examples/` directory with runnable Python SDK examples (`basic_search.py`,
  `extract_and_recover.py`, `research_pack.py`) and per-client MCP quickstart.
- `docs/README.md` index, `docs/providers.md` reference (previously linked from
  the main README but missing), and `docs/troubleshooting.md`.
- `.github/CODEOWNERS`, plus YAML-form issue templates for bug reports, feature
  requests, provider requests, and extraction failures.

### Changed
- `SECURITY.md` now directs vulnerability reports to GitHub Security Advisories
  (private) instead of the public issue tracker.
- `CLAUDE.md` reduced to a short pointer; `AGENTS.md` becomes the canonical
  guide for AI coding agents. Purpose headers added to `AGENTS.md`,
  `CONTEXT.md`, and `LLM-OVERVIEW.md`.
- Pull request template expanded with type-of-change, testing, docs, and
  breaking-change sections (was previously truncated mid-checklist).
- `pyproject.toml` `[project.urls]` now exposes a `Changelog` URL.

## [1.6.1] - 2026-05-18

### Added
- **Valyu Credits Balance Checker** — New `check-balances` integration for Valyu AI (`GET /v1/credits/balance`).
- **Valyu Extraction Tracking** — Extraction calls to Valyu Contents API are now properly recorded against the budget tracker ($0.001/URL).
- **Native MCP client provisioning** — `argus mcp init --global --client all` now writes native local-stdio configs for Claude Code, Codex CLI, and OpenCode.
- **MCP client documentation** — Added explicit setup, verification, and troubleshooting docs for Claude Code, Codex, and OpenCode.

### Changed
- **USD-aware Budget Tracking** — Valyu provider now tracks usage in USD instead of query counts.
- **Actual Cost Tracking** — Valyu search now uses the `total_deduction_dollars` returned by the API for precise budget deduction.
- **CLI Budget Display** — `argus budgets` now displays USD for Valyu (e.g., `$8.32` spent, `$1.68` remaining).
- **Default Valyu Budget** — Updated default Valyu budget from 10,000 queries to $10.0 to reflect USD tracking.
- **Limited Provider Defaults** — API-key providers with finite credits are now opt-in; having a key in env/secrets no longer enables spend by itself.
- **CLI version reporting** — `argus --version` now reports Argus' package version directly instead of querying unrelated `argus` distribution metadata.

### Fixed
- Budget discrepancy where Valyu was showing 0 usage despite credit depletion due to untracked extraction calls.
- Untracked Valyu Answer API usage now records returned USD cost in the budget store.
- Paid providers are skipped when free providers have already satisfied the requested result count, unless the caller explicitly requests providers.
- MCP stdio startup no longer writes Argus log lines to stdout before JSON-RPC initialization.
- Codex TOML replacement now handles existing `args = ["mcp", "serve"]` arrays without leaving malformed orphan array lines.
- OpenCode setup now writes OpenCode's native `mcp.argus` config shape instead of relying on Claude-style config compatibility.

## [1.6.0] - 2026-05-03

### Added
- **Topology-aware acquisition** — Argus now recognizes its egress environment (residential vs. datacenter) and node role (primary, worker, caller). Optimized for "homelab-first" retrieval.
- **Adaptive Domain Memory** — SQLite-backed system that learns which domains require residential egress due to datacenter IP blocks. Automatically routes future requests for those domains to residential endpoints.
- **Universal Provenance** — Every search result and extraction is now tagged with `egress` (residential|datacenter), `machine`, and `source_type`. Exported via API, CLI JSON, and MCP tools.
- **`archive_ingest` extraction mode** — Optimized fallback chain for Atlas-style archival ingestion. Prioritizes local residential and archive recovery (Wayback, Archive.is) before spending credits on paid APIs.
- **Residential Search Support** — SearXNG provider now supports an optional `ARGUS_SEARXNG_RESIDENTIAL_BASE_URL` to route searches through trusted residential nodes over Tailscale.
- **Hardened Worker Safety** — Residential worker service now includes per-domain rate limiting and post-redirect SSRF validation for all fetched URLs.

### Changed
- **"Zero-Config" Persistence** — Default database switched from PostgreSQL to **SQLite** (located in `~/.local/share/argus/argus.db`). Enables search history and domain memory out-of-the-box.
- **Centralized Extractor Config** — Jina and Firecrawl extractors now use the centralized `ArgusConfig` for API keys and timeouts, consistent with the rest of the system.
- **Documentation Overhaul** — README, AGENTS.md, and CLAUDE.md rewritten to reflect the residential-first architecture and remove stale OCI-centric primary assumptions.

## [1.5.1] - 2026-04-29

### Changed
- Secrets resolver now batch-loads all vault files in a single pass instead of spawning a subprocess per key. MCP server startup ~19x faster (15s → 0.8s). Gracefully handles machines without the `secrets` CLI.
- **SearXNG disabled by default** — no confusing Docker errors on first run. Enable in `.env` when you have a container running.
- **Human-readable provider status** — `argus health` and `argus test-provider` show "MISSING KEY", "COOLDOWN", etc. instead of raw enum values.
- **Search mode descriptions** in `--help` and `argus mcp init` warns before overwriting existing config.
- **Budget warnings** displayed after CLI search and included in MCP `search_web` JSON response.
- **`argus doctor`** — new diagnostic command: config check, provider audit, SearXNG/DuckDuckGo connectivity, MCP package check.
- **`argus mcp check`** — validates MCP setup: package, Context support, config file, API key.
- **MCP progress notifications** — `capture_site`, `build_research_pack`, and `recover_dead_article` report progress back to Claude/Codex sessions via `ctx.report_progress()`.
- All providers enabled by default.
- WolframAlpha 501 handling — queries that can't compute return empty without health penalty.

## [1.5.0] - 2026-04-28

### Added
- **Content completeness assessment** (`argus/extraction/completeness.py`) — detects feed-level truncation (not just paywalls) via five signals: trailing ellipsis, feed truncation markers ("Read more", WordPress RSS footers, etc.), mid-sentence endings, abrupt final paragraphs, and suspicious round word counts. Returns `is_complete`, `completeness_confidence` (0–1), `truncation_type`, `completeness_signals`, and `recommended_action` on every extraction result.
- **`POST /api/assess-content`** — lightweight endpoint that assesses completeness of text you already have, no fetching. Accepts `{text, url}`, returns the full completeness breakdown. Ideal for callers scanning stored content (RSS feeds, archives).
- **Completeness-aware extractor chain** — free extractors (steps 1–6: auth, trafilatura, crawl4ai, obscura, playwright, residential) now continue to the next extractor when content passes the quality gate but completeness confidence is ≥ 0.85. This means a trafilatura result that ends with "..." or a "Read more" marker automatically falls through to Playwright, residential, etc. Paid/external extractors (steps 7–12) assess but do not continue the chain for completeness alone.
- **Retrieval workflows** — `recover-article`, `capture-site`, `build-research-pack` CLI commands with local artifact persistence.
- **Corpus storage** — runtime data in writable user data directory via `platformdirs` (or `ARGUS_DATA_ROOT`).
- Auth extraction step for paywall domains (NYT, Bloomberg, etc.) via cookie-based authentication.
- Residential IP extraction step (remote service over Tailscale).
- Obscura stealth browser integration (CLI step + CDP backend for Playwright).
- `cookie_health` MCP tool for monitoring authenticated domain status.
- Streamable HTTP MCP transport for Antigravity clients.
- `AGENTS.md` for AI contributor onboarding.
- Systemd service file for Argus HTTP API.

### Changed
- Extraction chain expanded from 10 to 12 steps (added auth + residential).
- HTTP server binds to 0.0.0.0 for Tailscale network access.
- Tier-aware budget tracking with 7-day pacing.
- Python badge URL fixed (cleaner shields.io format).
- PyPI and MCP Registry descriptions updated.
- Documentation accuracy pass — extraction step counts verified.

## [1.3.3] - 2026-04-14

### Added
- MCP Registry publishing — live at [modelcontextprotocol.io](https://registry.modelcontextprotocol.io/servers/io.github.Khamel83/argus) as `io.github.Khamel83/argus`
- `server.json` for MCP Registry metadata and verification
- GitHub Actions publish workflow (PyPI + MCP Registry on release)
- `mcp-name` verification tag in README for PyPI-based ownership

### Changed
- MCP badge links to registry listing
- README MCP quickstart includes registry-based install option
- CLAUDE.md documents version sync convention and MCP Registry interface

## [1.3.2] - 2026-04-13

### Added
- GitHub search provider (free, tier 0) — 10 req/min unauthenticated, 30/min with token
- Valyu provider — search, contents extraction, and AI-synthesized answers with citations
- Firecrawl extractor — content extraction (1 credit/page)
- Pace-aware routing — always queries free providers, paces paid ones based on remaining budget
- Proactive balance checking — header parsing + Tavily usage API for live balance tracking

### Changed
- Documentation quality pass — features, JSON examples, modes, FAQ
- README and CLAUDE.md updated for new providers and ease-of-setup positioning

## [1.3.1] - 2026-04-09

### Added
- DuckDuckGo search provider — zero-config free search, no API key, unlimited
- `ddgs` package as core dependency

### Fixed
- Duplicate SearXNG entry in RESEARCH mode preferences causing double-dispatch

### Changed
- Documentation rewritten with free-first positioning and two deployment tiers
- Hardware requirements table (Raspberry Pi, Mac Mini, laptop, cloud VM)
- All credit claims corrected to standard signup amounts (not promo deals)

## [1.3.0] - 2026-04-08

### Added
- 3 new search providers: Linkup, Parallel AI, You.com
- 2 new extractors: You.com Contents API, Crawl4AI (local JS rendering)
- Tier-based credit routing: Tier 0 (free) → Tier 1 (monthly) → Tier 3 (one-time)
- Budget enforcement with per-provider query-count tracking on 30-day rolling window
- `argus mcp init` command for MCP client configuration

### Changed
- Provider routing now sorts by credit tier first, mode preference second
- Override provider lists are also tier-sorted
- DuckDuckGo added to all 4 search mode preference lists

## [1.2.1] - 2026-03-28

### Changed
- Renamed PyPI package from `argus` to `argus-search`
- Updated install commands across all documentation

### Fixed
- MCP server sync with mcp 1.26.0 API changes

## [1.2.0] - 2026-03-25

### Added
- Content extraction with quality gates — trafilatura, Playwright, Jina, Wayback, archive.is
- `argus extract` CLI command for URL content extraction
- `argus cookies import/health` commands for authenticated extraction
- Cookie-based authenticated extraction for paywall domains
- Quality gate system between extraction steps (paywall detection, soft 404s, minimum quality)
- Docker multi-stage build with GHCR auto-publish on push/tag

### Changed
- Extract response now includes `quality_passed`, `quality_reason`, `extractors_tried`

### Fixed
- MCP server version kwarg removal and async fixes
- Docker builder stage source copy

## [1.1.0] - 2026-03-20

### Added
- Single retry for unhandled provider exceptions
- Documented and configurable cost estimates

### Changed
- Lazy extractor initialization (no SQLite trigger at import time)
- Deduplicated `_extract_domain` across providers
- UTC-aware timestamps throughout

### Removed
- Docker files (replaced with direct install approach)

## [1.0.0] - 2026-03-15

### Added
- 7 search providers: SearXNG, Brave, Serper, Tavily, Exa, You.com, SearchAPI
- Tier-based routing policies (RECOVERY, DISCOVERY, GROUNDING, RESEARCH modes)
- Reciprocal Rank Fusion (RRF) result ranking
- URL deduplication with normalization (www, trailing slash, tracking params, case)
- In-memory search cache with configurable TTL
- Health tracker with failure threshold and cooldown
- Budget tracker with 30-day rolling window
- Multi-turn sessions with TTL, max turns, and context limits
- Authenticated extraction for paywall domains via Playwright
- HTTP API (FastAPI) with OpenAPI docs
- CLI (Click) with search, health, budgets, extract commands
- MCP server for LLM integration
- PostgreSQL persistence layer
- PyPI publishing pipeline

## [1.0] - 2026-03-12

### Added
- Session TTL, max turns, max context chars, and delete endpoint
- Runtime provider disable/enable/reset-health admin endpoints
- Provenance fields on SearchResult model
- Degraded-state test suite (14 tests)
