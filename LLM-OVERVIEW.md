# LLM-OVERVIEW — argus
> Current compressed briefing. Updated 2026-10-04. Agent behavior is defined in `AGENTS.md`. This derived file is not an independent authority.

## What this repo is

Argus is a retrieval platform for AI agents. It routes search across 14 providers, recovers dead URLs, captures important site content, builds local docs-plus-research packs, and persists everything with traceable local artifacts. The system is topology-aware: it detects whether it runs on a residential IP or datacenter and routes search/extraction accordingly to avoid blocks and minimize network hops.

**Core capabilities:**
- **14 search providers** — SearXNG (self-hosted, aggregates 70+ engines, disabled by default), DuckDuckGo, Yahoo (scraped), GitHub, WolframAlpha (free API, computed answers), Brave, Tavily, Exa, Linkup, Parallel AI (monthly credit for eligible accounts with a card on file), Serper, You.com, Valyu, SearchAPI
- **Tier-based routing** — free providers first, monthly recurring next, one-time credits last; budget-exhausted providers skipped automatically
- **12-step extraction chain** — Trafilatura → Crawl4AI → Playwright → Jina → Valyu → Firecrawl → You → Archive, with quality gates and completeness assessment
- **Adaptive Domain Memory** — learns which domains fail from datacenter IPs but succeed from residential ones, routing future requests for those domains to residential egress
- **Universal Provenance** — every search result and extraction tagged with `egress` (residential|datacenter), `machine`, and `source_type`
- **Multi-turn sessions** — uses configured SQL repository for context persistence

**Two deployment tiers:**
- **Tier 1 (API keys only):** `pip install argus-search` — works immediately with DuckDuckGo + Yahoo; add `WOLFRAM_APP_ID` for computed answers (2,000 free/month); add API keys for 7,000+ more free monthly queries; eligible Parallel accounts with card on file can reach 12,000+; extraction via external APIs only; default SQLite persistence
- **Tier 2 (full install):** Raspberry Pi 4 (4GB) or home server — SearXNG, all providers, Crawl4AI local JS extraction, Obscura stealth browser; `docker compose up -d` for one-command setup

**Package:** `argus-search` v1.6.4, Python ≥3.11, MIT license. MCP registry: `io.github.Khamel83/argus`.

## Machine & Host Ownership

Production runs on the `homelab` host, managed by Docker (unit: `argus`), per `homelab.yaml`. The canonical production topology and promotion are owned by an external Homelab repo — `docker-compose.yml` in this repo is standalone/development only. No multi-host orchestration exists within this repository beyond the single production host and local development.

## What is actually built

### Core package (`argus/`)

| Module | Purpose |
|--------|---------|
| `argus/acquisition/` | Search acquisition layer — provider execution, budget enforcement, provenance injection |
| `argus/api/` | HTTP API (FastAPI) — search, extraction, health, budgets endpoints |
| `argus/attribution/` | Provenance/attribution — egress, machine, source_type tagging |
| `argus/auth.py` | Authentication/authorization |
| `argus/authority.py` | Authority server logic — the HTTP service that MCP adapter connects to via `ARGUS_AUTHORITY_URL` |
| `argus/broker/` | SearchBroker — topology-aware routing policy, tier-sorted provider selection, egress policy |
| `argus/capabilities.py` | Capability detection — residential vs datacenter IP classification |
| `argus/cli/` | CLI commands (click-based) |
| `argus/acceptance_v3/` | Acceptance testing framework — contract, bundle, followup, observations |
| `argus/persistence/` | Database layer — SQLAlchemy models, registry (`production_metadata` referenced in `migrations/env.py`) |

### Database schema (from Alembic migrations)

| Table | Key columns | Migration |
|-------|-------------|-----------|
| `retrieval_requests` | id, query_text, mode, max_results, caller, providers_json, free_only | 0001, 0003 |
| `retrieval_runs` | id, request_id (FK, unique), search_run_id, acceptance_fingerprint | 0001, 0002 |
| `retrieval_evidence_plans` | id, operation_id (unique), cache_fingerprint, execution_cohort, plan_json, source_fingerprint, created_at | 0009 |
| `retrieval_evidence_provider_batches` | id, (truncated — batch-level evidence) | 0009 |
| `provider_spend_attempts` | operation_id, account_fingerprint, release_identity, execution_deadline | 0011 |
| Domain policies | (adaptive domain memory storage) | 0010 |

Migrations use `ARGUS_DB_URL` env var override (with percent-encoding escaping for Alembic ConfigParser). Default SQLite; production uses PostgreSQL via `psycopg2-binary`.

### Dependencies (from `pyproject.toml`)

- **Web:** FastAPI ≥0.115, uvicorn[standard] ≥0.30, python-multipart
- **Data:** SQLAlchemy ≥2.0, Alembic ≥1.13, psycopg2-binary ≥2.9
- **HTTP client:** httpx ≥0.27
- **CLI:** click ≥8.1
- **Extraction:** trafilatura ≥1.6, ddgs ≥9.0 (DuckDuckGo), playwright ≥1.40
- **Templating:** jinja2 ≥3.1
- **Config:** platformdirs ≥4.3, pyyaml ≥6.0

### API surface

- **HTTP API** on `:8000` — search, extract, health, budgets, doctor endpoints
- **MCP server** — stateless MCP-to-HTTP adapter (`argus mcp serve`), connects to authority via `ARGUS_AUTHORITY_URL` + `ARGUS_AUTHORITY_TOKEN`
- **CLI** — `argus serve`, `argus mcp serve`, `argus search`, `argus extract`, `argus doctor`, `argus health`, `argus budgets`, `argus mcp check`

### Deployment configurations

| Config | Role |
|--------|------|
| `docker-compose.yml` | Standalone dev — builds from Dockerfile, binds `ARGUS_BIND_HOST:ARGUS_PORT`, env from `.env`, volumes `argus-data:/var/lib/argus`, read-only root, tmpfs `/tmp`, mem_limit 1g, pids_limit 256 |
| `homelab.yaml` | Production — host `homelab`, managed_by docker, unit `argus`, sync_mode homelab-native, health check `argus.http` (severity high) |
| `Dockerfile` | Container build — accepts `ARGUS_IMAGE_VCS_REF` and `ARGUS_IMAGE_ADMISSION_POLICY` build args |
| `Caddyfile` | Reverse proxy for external traffic (proxy profile) |
| `deploy/*.plist` | macOS launchd services (server + MCP) |
| `deploy/*.sh` | macOS startup scripts |
| `scripts/argus-mcp.service` | systemd service for MCP |
| `scripts/install-systemd.sh` | systemd installation |
| `ops/postgres/` | PostgreSQL operations |

### Environment variables (evidenced in configs)

`ARGUS_HOST`, `ARGUS_PORT`, `ARGUS_DATA_ROOT`, `ARGUS_DB_URL`, `ARGUS_BUDGET_DB_PATH`, `ARGUS_NODE_ROLE`, `ARGUS_EGRESS_TYPE`, `ARGUS_MACHINE_NAME`, `ARGUS_RESIDENTIAL_POLICY`, `ARGUS_BIND_HOST`, `ARGUS_PORT`, `ARGUS_AUTHORITY_URL`, `ARGUS_AUTHORITY_TOKEN`, `ARGUS_IMAGE_VCS_REF`, `ARGUS_IMAGE_ADMISSION_POLICY`, `ARGUS_ALLOW_MCP`, `ARGUS_ALLOW_WEB_UI`, `WOLFRAMAPP_ID`, plus per-provider keys: `ARGUS_BRAVE_API_KEY`, `ARGUS_BRAVE_ENABLED`, `ARGUS_BRAVE_MONTHLY_BUDGET_USD`, `ARGUS_BRAVE_TIMEOUT_SECONDS`, and equivalents for SearXNG, Tavily, Exa, Linkup, Parallel AI, Serper, You.com, Valyu, SearchAPI, GitHub.

### Testing infrastructure

- `tests/test_acceptance_v3_*.py` — contract, bundle, followup, observations tests
- `tests/test_accepted_operations.py`, `tests/test_accepted_retrieval.py` — accepted operation/retrieval tests
- `tests/conftest.py`, `tests/fixtures/`, `tests/planning_helpers.py` — shared test infrastructure
- `scripts/run-acceptance-v3.py` — acceptance test runner
- `scripts/generate_provider_fixture_attestations.py` — hermetic provider attestation generation
- `scripts/run-scorecard.py` — scorecard runner
- `scripts/browser_canary.py` — browser health check

### Operational scripts

- `scripts/build_runtime_manifest.py` — runtime manifest builder
- `scripts/generate_argus_schema_contract.py` — schema contract generation
- `scripts/provision-mcp-client.sh` — MCP client provisioning
- `scripts/start-mcp.sh` — MCP startup

### Recent active work (from commit log)

- Opt-in sanitized Tavily credential metadata observation
- Hermetic provider attestations refresh
- Authority time freezing for terminal spend snapshots
- Backup inventory fixes
- Argus promotion receipt and OCI receipt recording
- Shared agent rules sync
- Repository context and TODO reconciliation

## Canonical entry points

- **`AGENTS.md`** — canonical AI-agent guide (constitution & vocabulary)
- **`README.md`** — user-facing documentation
- **`llms.txt` / `llms-full.txt`** — structured tool/CLI surface
- **`argus/`** — main Python package
- **`docker-compose.yml`** — development deployment
- **`homelab.yaml`** — production deployment descriptor
- **`migrations/`** — database schema (Alembic)
- **`scripts/`** — operational and test scripts
- **`tests/`** — test suite
- **`docs/`** — deployment, infra, ADRs, evidence, extraction rejections, MCP client guides
- **`examples/`** — basic search, extract and recover, MCP quickstart, research pack
- **`deploy/`** — macOS launchd and startup scripts
- **`ops/`** — PostgreSQL operations
- **`pyproject.toml`** — package definition, dependencies, entry points

<!-- janitor:brief-provenance
{"body_sha256": "7125cece3e1e21f2e2782db4e0f052b1eaa42a14da860db851ee26c4375f1f6d", "default_branch": "main", "generated_at": "2026-10-04T11:56:25+00:00", "input_dirty": false, "input_hashes": {"AGENTS.md": "77e5bfeb09f450c1d3f8775dfa047c2aa20a45d62468935af2d54baf67031f3e", "LLM-OVERVIEW.md": "8875a72f2f7c12af292def0af7619a03c0634ae65aced5794f56ff37c439c211", "README.md": "e0921c7445627aca43e37c5d15d809fadccfe27906fac549e859b5722f18d0a0", "docker-compose.yml": "fe68844d395d880571627b3bea85f8b7d04d528292905fbd11ad61878b2df4f4", "homelab.yaml": "a3d17abe4eff3f4011d124669e7d859b0b7bb98d438c1053795725190aad1a91", "migrations/env.py": "011a8696ec266b143e5f885678e825c0a00d30895b0be3f325fd4d636a1dc55a", "migrations/versions/0001_search_ledger.py": "cb1838400eac574e34c11ad427bb8aa9d99729ef9dcb8e7c4b9ad53a6e86e3e1", "migrations/versions/0002_acceptance_fingerprint.py": "03cc51baffe36e607a406db5cfca5a40c178af265a1e0da8825096ed2ac38a8c", "migrations/versions/0003_request_routing_fields.py": "cb0d89ab5b71d354979eea894233e25d6a4fdbff2967798bb20be8bc04ae04af", "migrations/versions/0009_retrieval_evidence.py": "49bf28542fe08558a5dbf394fb68a51781625d09a37aaef130cbab2b0bd5f785", "migrations/versions/0011_extraction_spend_scope.py": "61bf4957da69d5c6c4fddb3a98b2d1579a87e941cb262e9696e8157b13b816c5", "pyproject.toml": "549dcd2f0deb9b4202e853d31e0c026513bf02f8c31d90b987780c29b11bb65c"}, "lifecycle": "live_nonfork", "observed_default_branch_sha": "7e21f04cdd2214cb379c3d21ae78a9371fd1cd3a", "origin_repository": "Khamel83/argus", "prompt_sha256": "21dccbcea70d95d4a40eba7cecc5d9f78d3b891f417ad6be9573871e7003ec09", "repository": "Khamel83/argus", "repository_id": "R_kgDOR2SOlw", "schema": "janitor.brief/v1", "source_observed_at": "2026-10-04T11:54:44+00:00", "source_sha": "7e21f04cdd2214cb379c3d21ae78a9371fd1cd3a", "source_status": "current_default", "visibility": "public"}
-->
