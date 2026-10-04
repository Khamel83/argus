# LLM-OVERVIEW — argus
> Current compressed briefing. Updated 2026-09-27. Agent behavior is defined in `AGENTS.md`. This derived file is not an independent authority.

## What this repo is
Argus (`argus-search` v1.6.4) is a retrieval and content extraction platform built for AI coding agents. It provides a single unified search and acquisition API across 14 search providers and a 12-step extraction pipeline. The system enforces tier-based provider routing (free providers first, monthly recurring second, one-time credits last), budget tracking, self-healing circuit breaking, topology-aware egress (residential vs. datacenter), adaptive domain memory, dead URL recovery, and durable multi-turn session persistence with cryptographically verifiable provenance.

## Machine & Host Ownership
- **Production Host:** `homelab` (defined in `homelab.yaml`, schema `homelab.project/v1`), managed as Docker service unit `argus` under `homelab-native` sync mode; event sink configured at `homelab-api:/observations`.
- **Egress & Node Roles:** Supports multi-tier topology via configuration (`ARGUS_NODE_ROLE`, `ARGUS_EGRESS_TYPE=residential|datacenter`, `ARGUS_MACHINE_NAME`, `ARGUS_RESIDENTIAL_POLICY`). Target architectures include residential hardware (e.g. Raspberry Pi 4 for local Crawl4AI and Obscura stealth browser) and home servers, as well as cloud VMs / laptops running standalone Tier 1 setups.
- **Multi-Host Live Status:** Status probe output is currently disabled (`JANITOR_RUN_STATUS_PROBE=1` required to run `scripts/status.py`); no live multi-host telemetry was returned in the current probe run.

## What is actually built
- **Core Architecture (`argus/`):**
  - `acquisition/`: Topology-aware network acquisition and domain routing; handles egress tier differentiation (residential vs. datacenter), adaptive domain memory for egress failover, and scoped paywall browser exceptions.
  - `broker/`: Search broker coordinating provider execution, tier-based routing policy (free → recurring monthly → one-time credits), self-healing circuit breaker, budget enforcement, and provenance injection.
  - `api/`: FastAPI web application serving search, extraction, health, and observation endpoints on port 8000.
  - `attribution/`: Universal provenance attribution tagging results with `egress` (residential|datacenter), `machine`, and `source_type`.
  - `authority.py` & `auth.py`: Token verification and authority checking (`ARGUS_AUTHORITY_URL`, `ARGUS_AUTHORITY_TOKEN`) for securing access and driving stateless adapters.
  - `capabilities.py`: Provider and extraction capability registries.
  - `cli/`: Click-based CLI suite exposed as `argus`.
  - `acceptance_v3/`: Acceptance testing harness, schema contracts, observation logging, and retrieval evidence validation.

- **Search Providers (14 adapters):**
  - Free / Scraped / Computed: DuckDuckGo, Yahoo (scraped), GitHub, WolframAlpha (computed answers, 2k/mo free tier), SearXNG (self-hosted aggregator, disabled by default).
  - API / Commercial: Brave Search, Tavily, Exa, Linkup, Parallel AI, Serper, You.com, Valyu, SearchAPI.

- **Content Extraction Pipeline (12-step chain):**
  - Chain: Trafilatura → Crawl4AI → Playwright → Jina → Valyu Contents → Firecrawl → You.com Contents → Wayback Archive, backed by quality gates and completeness assessment.

- **Persistence & Data Models (SQLAlchemy + Alembic):**
  - Primary DB: SQLite by default (`/var/lib/argus/argus.db`), with PostgreSQL support via `psycopg2-binary` (`ARGUS_DB_URL`).
  - Budget DB: Separate SQLite store (`/var/lib/argus/argus_budgets.db`).
  - Key Schema Tables (`migrations/`):
    - `retrieval_requests`: Tracks search inputs, `query_text`, `mode`, `caller`, `providers_json`, and `free_only`.
    - `retrieval_runs`: Maps requests to execution runs, capturing `acceptance_fingerprint`.
    - `retrieval_evidence_plans`: Durable accepted-retrieval evidence storing `operation_id`, `cache_fingerprint`, `execution_cohort`, `plan_json`, and `source_fingerprint`.
    - `retrieval_evidence_provider_batches`: Normalized provider response batches.
    - `provider_spend_attempts`: Granular spend attempts bound to `operation_id`, `account_fingerprint`, `release_identity`, and `execution_deadline`.
    - Domain policy and provider readiness tables (`0008_provider_readiness`, `0010_domain_policies`).

- **Packaging & Operations:**
  - Python Package: `pyproject.toml` (v1.6.4, requires Python >= 3.11).
  - Containers: Hardened `docker-compose.yml` (`argus:latest`) with read-only root filesystem, tmpfs `/tmp`, memory limit 1G, pids limit 256, and shm 256m.
  - Reverse Proxy & Service Units: `Caddyfile`, systemd service files (`argus.service`, `scripts/argus-mcp.service`), and macOS launchd plists (`deploy/`).

## Canonical entry points
- **CLI (`argus`):**
  - `argus search -q "<query>" [--mode discovery] [--session <id>]`: Execute search runs with multi-turn session tracking.
  - `argus extract -u "<url>"`: Execute the 12-step extraction pipeline on a target URL.
  - `argus serve`: Launch the FastAPI HTTP daemon on `${ARGUS_HOST:-0.0.0.0}:${ARGUS_PORT:-8000}`.
  - `argus mcp serve`: Launch the Model Context Protocol (MCP) server adapter (communicates with `ARGUS_AUTHORITY_URL`).
  - `argus doctor` / `argus health` / `argus budgets` / `argus mcp check`: Run diagnostics, provider health checks, token balance audits, and MCP verification.
- **HTTP API:** FastAPI app instantiated in `argus.api`, served via Uvicorn.
- **MCP Client Provisioning:** `scripts/start-mcp.sh`, `scripts/provision-mcp-client.sh`, and `server.json` (MCP ID: `io.github.Khamel83/argus`).
- **Test & Validation Suites:**
  - `pytest`: Unit and integration test suite in `tests/`.
  - `python scripts/run-acceptance-v3.py`: Validates retrieval contracts and evidence bundles.
  - `python scripts/run-scorecard.py`: Evaluates provider readiness and scorecard admission.
  - `python scripts/browser_canary.py`: Evaluates browser stealth and residential extraction health.
