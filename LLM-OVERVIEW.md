# LLM-OVERVIEW — argus
> Current compressed briefing. Updated 2026-09-19. Agent behavior is defined in `AGENTS.md`. This derived file is not an independent authority.

## What this repo is
Argus (`argus-search` v1.6.4, Python >=3.11) is a specialized retrieval and content extraction platform built for AI coding agents (Claude Code, Codex, Cursor, OpenCode). It unifies search across 14 providers and delivers content extraction via a 12-step quality-gated cascade, dead URL recovery, and local corpus persistence backed by cryptographic evidence.

Key architectural capabilities:
- **Topology-Aware Routing & Acquisition:** Dynamically detects egress network classification (`ARGUS_EGRESS_TYPE`: `residential` vs. `datacenter`) to bypass anti-bot blocks and minimize network hops.
- **Adaptive Domain Memory:** Learns domain-level failures on datacenter IPs and automatically steers future requests for those domains to residential egress.
- **Universal Provenance:** Tags all search and extraction results with structured metadata: `egress` (`residential` | `datacenter`), `machine`, and `source_type`.
- **Intelligent Tier-Based Search Routing:** Prioritizes free providers (DuckDuckGo, Yahoo scraping, GitHub, WolframAlpha computed answers [2,000 free/mo]), followed by monthly recurring allocations (Parallel AI, Brave, Serper, Tavily, Exa, Linkup, You.com, Valyu, SearchAPI), and one-time credits last. Includes self-healing circuit breakers and automated budget enforcement that skips exhausted or failing providers. SearXNG is self-hosted (aggregating 70+ engines, disabled by default).
- **12-Step Content Extraction Cascade:** Quality-gated progression spanning Trafilatura → Crawl4AI (local JS) → Playwright stealth browser → external extraction APIs (Jina, Valyu Contents, Firecrawl, You.com Contents) → Wayback Archive, with scoped paywall browser exception handling.

## Machine & Host Ownership
- **Live Status Probe:** Status probe is disabled (`JANITOR_RUN_STATUS_PROBE=1` unset).
- **Production Host:** `homelab` (configured in `homelab.yaml`: service unit `argus`, managed by Docker under `homelab-native` sync mode, monitored by high-severity catalog check `argus.http`, event sink `homelab-api:/observations`, secrets consumer `argus`). Production promotion, scorecard admission, and operations runbooks live in `docs/DEPLOYMENT.md` and `docs/INFRA.md`.
- **Target Deployment Environments (from `AGENTS.md` and `docker-compose.yml`):**
  - *Tier 1 (Serverless / Direct CLI / Agent Workstations):* Any Linux/macOS host with Python 3.11+ (laptop, Mac Mini, cloud VM) using local SQLite (`/var/lib/argus/argus.db` or `./argus.db`) and external extraction APIs.
  - *Tier 2 (Dedicated Hardware / Local Node):*
    - Dedicated home server (`homelab`): Runs containerized Argus via Docker Compose with `ARGUS_EGRESS_TYPE=residential` to optimize routing and bypass external workers.
    - Raspberry Pi 4 (4GB): Full standalone install running SearXNG, local Crawl4AI JS extraction, and Obscura stealth browser.
- **Node Configuration & Clustering Roles:** Governed by `ARGUS_NODE_ROLE` (default: `primary`), `ARGUS_EGRESS_TYPE` (`unknown`, `residential`, `datacenter`), `ARGUS_RESIDENTIAL_POLICY` (`fallback`), and host labeling via `ARGUS_MACHINE_NAME`.

## What is actually built
- **Core Modules (`argus/`):**
  - `argus.broker`: `SearchBroker` orchestrating tier-sorted provider routing (free → monthly recurring → one-time credits), budget limits, self-healing circuit breakers, and result provenance enrichment.
  - `argus.acquisition`: 12-step extraction cascade, domain policy evaluation, anti-bot handling, adaptive domain memory management, and scoped paywall browser automation.
  - `argus.acceptance_v3`: Acceptance contract definitions, observation recording, bundle validation, durable retrieval evidence plans, and test harness execution.
  - `argus.api`: FastAPI application exposing REST endpoints for search, content extraction, system capabilities, and health checks (`fastapi>=0.115.0`, `uvicorn[standard]>=0.30.0`).
  - `argus.cli`: Click-powered CLI entry points (`click>=8.1.0`) for search queries, content extraction, server hosting, and diagnostics.
  - `argus.attribution`: Traceable metadata attribution injecting machine ID, egress type, and provider source tags into search and extraction artifacts.
  - `argus.auth` & `argus.authority`: Authentication token validation and stateless MCP-to-HTTP authority bridge (`ARGUS_AUTHORITY_URL`, `ARGUS_AUTHORITY_TOKEN`).
  - `argus.capabilities`: Dynamic discovery and reporting of provider readiness, model support, and system extraction capabilities.
- **Persistence & Migration Pipeline (`migrations/versions/`, `argus.persistence.registry`):**
  - Database metadata registered under `production_metadata` via SQLAlchemy 2.0 (`sqlalchemy>=2.0.0`) and Alembic (`migrations/env.py`). Compatible with SQLite (`sqlite:////var/lib/argus/argus.db`) and PostgreSQL (`ARGUS_DB_URL`, `psycopg2-binary>=2.9.0`).
  - `retrieval_requests` (revisions `0001`, `0003`): Stores query records (`id`, `query_text`, `mode`, `max_results`, `caller`, `created_at`, `providers_json`, `free_only`).
  - `retrieval_runs` (revisions `0001`, `0002`): Tracks search runs and cryptographic verification (`id`, `request_id`, `search_run_id`, `acceptance_fingerprint`).
  - `retrieval_evidence_plans` & `retrieval_evidence_provider_batches` (revision `0009`): Durable evidence framework storing `operation_id`, `cache_fingerprint`, `execution_cohort`, `plan_json`, and `source_fingerprint`.
  - `domain_policies` (revision `0010`): Schema for adaptive domain routing, residential fallback rules, and domain-level anti-bot policies.
  - `provider_spend_attempts` (revision `0011`): Scoped spend tracking binding attempts to `operation_id`, `account_fingerprint`, `release_identity`, and `execution_deadline`.
  - Budget ledger: Standalone SQLite store at `ARGUS_BUDGET_DB_PATH` (`/var/lib/argus/argus_budgets.db`) for provider spend limits and token balances.
- **Containerization & Operational Infrastructure:**
  - `docker-compose.yml`: Production Docker service running read-only root with 1GB memory limit, 1GB swap limit, 256 PIDs limit, 256MB tmpfs on `/tmp`, and 256MB shared memory (`shm_size: 256m`).
  - `Caddyfile`: Reverse proxy binding external traffic and isolating Argus to loopback.
  - `deploy/` & `scripts/`: Systemd service units (`argus-mcp.service`), macOS launch daemons (`com.argus.mcp.plist`, `com.argus.server.plist`), canary test scripts (`browser_canary.py`), scorecard runners (`run-scorecard.py`), and MCP client provisioners (`provision-mcp-client.sh`).
  - `docs/`: Operational and architectural documentation including deployment runbooks (`DEPLOYMENT.md`), infrastructure layout (`INFRA.md`), status tracking (`STATUS.md`, `operations-status.md`), and rejection specifications (`extraction-rejections.md`).

## Canonical entry points
- **CLI (`argus` via `argus.cli`):**
  - `argus serve`: Starts the FastAPI HTTP server on `ARGUS_HOST:ARGUS_PORT` (default: `0.0.0.0:8000`).
  - `argus mcp serve`: Launches the Model Context Protocol (MCP) server adapter bridging stdio to the HTTP authority (`ARGUS_AUTHORITY_URL`, `ARGUS_AUTHORITY_TOKEN`).
  - `argus search -q "<query>" [--mode discovery] [--session <id>]`: Executes unified multi-provider search with optional multi-turn SQL session persistence.
  - `argus extract -u "<url>"`: Executes the 12-step extraction cascade on a target URL.
  - `argus doctor`: Comprehensive diagnostic check evaluating configuration, provider reachability, egress connectivity, and MCP status.
  - `argus health`: Displays real-time provider availability and circuit breaker health.
  - `argus budgets`: Reports provider budget consumption, token usage, and monthly reset allocations.
  - `argus mcp check`: Validates MCP server setup, schema compliance, and authority connection.
- **HTTP REST API (`argus.api`):**
  - Exposed endpoints for programmatic access: `/search` (unified query execution), `/extract` (URL extraction), `/health` (service health and provider statuses), and `/capabilities` (runtime provider and extractor discovery).
- **Model Context Protocol (MCP) Registry (`io.github.Khamel83/argus`):**
  - Stdio and HTTP MCP interface (`scripts/start-mcp.sh`, `scripts/argus-mcp.service`) exposing Argus search and extraction tools directly to agent environments.
- **Python SDK (`import argus`):**
  - Programmatic embedding using `argus.broker.SearchBroker` for topology-aware search and `argus.acquisition` for content extraction.
