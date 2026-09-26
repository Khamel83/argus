<!-- janitor:begin:overview -->
<!-- janitor:fingerprint:overview sha256=80e9bee3396a4d87dadf9f8ad30ed2b2f6f0f4406e67744c3265356547ceba16 managed=5813e837d4d036572fd8dfb19987df1c1999b019571e36d2602271409303aa85 -->
# LLM-OVERVIEW — argus
> Current compressed briefing. Updated 2026-09-25. Agent behavior is defined in `AGENTS.md`. This derived file is not an independent authority.

## What this repo is

Argus is an internet search, content extraction, and retrieval infrastructure platform built for AI coding agents. It provides a unified gateway across 14 search providers, manages tier-based and topology-aware request routing, extracts full-text web pages via an automated fallback chain, and generates citation-backed local research artifacts.

Key functional capabilities include:
- **Provider Aggregation & Tier Routing:** Routes across 14 providers categorized into Tier 0 free/scraped (SearXNG, DuckDuckGo, Yahoo, GitHub, WolframAlpha computed answers), Tier 1 monthly recurring (Brave, Tavily, Exa, Linkup, Parallel AI), and Tier 3 one-time credits (Serper, You.com, Valyu, SearchAPI). Supports `--free` / `free_only` constraints and skips budget-exhausted providers automatically.
- **Topology-Aware Routing & Adaptive Domain Memory:** Identifies egress environment (residential vs. datacenter) to bypass IP blocks. Uses domain memory to dynamically route domains that fail on datacenter egress to residential nodes.
- **Universal Provenance:** Attaches `egress` (residential|datacenter), `machine`, and `source_type` metadata to every search result and extraction record.
- **Content Extraction Chain:** A 12-step chain (Trafilatura → Crawl4AI → Obscura → Playwright → Jina Reader → Valyu Contents → Firecrawl → You.com Contents → Wayback Machine → archive.is) with intermediate quality gates and article/feed completeness assessments.
- **Persistent Retrieval Workflows:** Generates local research packs (`build-research-pack`), recovers moved or dead URLs (`recover-article`), and discovers/captures domain docs (`capture-site`) to user data directories rather than the source repository.
- **Current Operational Status (September 2026 Checkpoint):** Beta status. HTTP API and MCP adapter are operational with sampled free providers (SearXNG, Yahoo, GitHub). DuckDuckGo is intermittent and fails closed on acquisition policy blocks. Paid providers remain unadmitted pending non-secret account-scope and credential-version bindings.

## Machine & Host Ownership

- **Production Authority:** Homelab Docker is the sole production runtime authority. It runs the HTTP API (loopback port 8270), stateless MCP adapter (loopback port 8271), internal PostgreSQL (`homelab-postgres`), and self-hosted SearXNG behind Tailscale Serve HTTPS ingress.
- **Production Persistence:** Dedicated PostgreSQL instance (`homelab-postgres`, with temporary `atlas-postgres` alias) managing accepted operations, provider spend, readiness leases, and outbox state (Alembic schema 0009 / 0011). Database recovery and retention toolkits (`ops/postgres/`) enforce read-only retention planning (7 daily, 5 weekly, 12 monthly restore sets) and validated restore verifications.
- **Retired Platforms:** Legacy Mac launchd services, OCI instances, and host-level residential workers are completely retired; they are not valid production or rollback targets. Mac environments are strictly for development.
- **Standalone Development:** Local development uses zero-config SQLite (`~/.local/share/argus/argus.db`). Direct broker execution and local MCP standalone mode require explicit opt-in (`ARGUS_MCP_STANDALONE=true`). Production MCP operates solely as a stateless client requiring `ARGUS_AUTHORITY_URL` and `ARGUS_AUTHORITY_TOKEN`.
- **Fleet Attribution & Downstream Ownership:** Callers must pass client identifiers (`caller`, e.g., `maya-lane-b`, `hermes`, `mcp`), which are subject to server-side tier caps (`ARGUS_CALLER_TIER_CAPS`). Downstream service Maya owns long-term user-visible retrieval capture and receives accepted extraction deliveries via a durable intent bridge.

## What is actually built

- **`argus/broker/`:** Topology-aware search broker, routing engine, tier capping, budget management, Reciprocal Rank Fusion (RRF) ranking with per-provider score attribution, and circuit breakers. Houses pure synchronous evidence fusion (`fusion.py`) enforcing pinned Public Suffix List rules (`tld==0.13.2`), strict freshness validation, typed temporal claims, and hard batch ceilings (14 batches, 50 observations/provider, 700 total). Propagates readiness attempt identities to provider batches (`ProviderExecutor`).
- **`argus/providers/`:** Normalized provider adapters for 14 search engines with egress/machine metadata injection and credential-version validation. Leaks no vendor-specific shapes outside the package.
- **`argus/extraction/`:** 12-step extraction fallback chain, completeness assessment heuristics (`completeness.py`), Adaptive Domain Memory, and S3 extraction outcome finalization (`outcomes.py`, `composition.py`) enforcing immutable plan/receipt validation, hard step/link bounds (16 steps, 200 links), and privacy-safe rejection mapping (#57).
- **`argus/api/`:** FastAPI web service providing legacy endpoints, pre-execution transport security guards (Host/Origin verification, bounded JSON bodies, narrow CORS), authenticated status endpoints, and `/api/v2/*` accepted operations.
- **`argus/mcp/`:** Model Context Protocol server exposing retrieval and extraction tools to AI clients (Claude Code, Codex, OpenCode, Cursor). Functions in production as a stateless authenticated HTTP proxy.
- **`argus/cli/`:** Click-based command-line interface for querying, extraction, workflow execution, diagnostics (`doctor`, `health`, `budgets`, `mcp check`), and corpus data management.
- **`argus/persistence/`:** Storage implementations supporting SQLite for development and PostgreSQL for production search ledgers, accepted retrieval facts, and migration execution.
- **`argus/recovery/`:** Normalized schema contracts (`argus_schema_0007.json`, `argus_schema_0009.json`) and validators ensuring database restores and migrations match exact column, constraint, index, and SHA-256 definitions.
- **Dashboard UI (`/dashboard`):** Terminal-dense, borders-only interface on a cool `gray-950` palette without box shadows, featuring provider budget burn, machine attribution, and an "Attempted" provider activity view that filters out skipped calls.

## Canonical entry points

- **HTTP API:**
  - `POST /api/search` — Search retrieval accepting query, mode (`discovery`, `research`, `recovery`, `grounding`), `free_only`, `session_id`, and `caller`.
  - `POST /api/extract` — URL extraction returning cleaned markdown/text, author, date, and provenance metadata.
  - `POST /api/assess-content` — Lightweight text completeness evaluation without fetching.
  - `/api/v2/*` — Canonical accepted operation outcome envelopes, capability negotiation, and principal-bound retrieval sessions.
  - `GET /dashboard` — Operational web UI for provider budgets, health, query volume, and machine usage.
- **Command-Line Interface (`argus`):**
  - `argus search -q "<query>" [--mode <mode>] [--free] [--session <id>]` — Run search queries from the shell.
  - `argus extract -u "<url>"` — Extract readable content from a URL.
  - `argus recover-article -u "<url>" -t "<title>"` — Recover dead or moved pages.
  - `argus capture-site -u "<url>"` — Capture and summarize key site pages.
  - `argus build-research-pack -t "<topic>" [--official-url "<url>"]` — Build combined docs-and-research packs.
  - `argus serve` — Start the HTTP API service.
  - `argus doctor` / `argus health` / `argus budgets` / `argus mcp check` — Run diagnostic and connectivity checks.
  - `argus paths` — Display resolved runtime data paths.
- **Model Context Protocol (`argus mcp serve`):**
  - Exposes `search_web`, `extract_content`, `recover_url`, `expand_links`, `build_research_pack`, and `read_pack_file`.
- **Python SDK:**
  - Direct import of `SearchBroker`, `ArgusConfig`, and extraction components (referenced in `examples/basic_search.py`, `examples/extract_and_recover.py`, and `examples/research_pack.py`).
- **Test & Contract Verification:**
  - `uv run pytest tests/ -v --tb=short` — Standard test suite run (Python 3.12 pinned development baseline).
  - `uv run pytest tests/test_accepted_operations.py -k production_evidence_validator -q` — Canonical invariant replay across accepted retrieval and extraction scenarios.
<!-- janitor:end:overview -->
