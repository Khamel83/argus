# Argus

<!-- mcp-name: io.github.Khamel83/argus -->

[![Python 3.11+](https://img.shields.io/badge/Python-3.11+-blue)](https://www.python.org/downloads/)
[![PyPI Version](https://img.shields.io/pypi/v/argus-search)](https://pypi.org/project/argus-search/)
[![PyPI Downloads](https://img.shields.io/pepy/dt/argus-search)](https://pepy.tech/projects/argus-search)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![CI](https://github.com/Khamel83/argus/actions/workflows/ci.yml/badge.svg)](https://github.com/Khamel83/argus/actions/workflows/ci.yml)
[![MCP Registry](https://img.shields.io/badge/MCP-Registry-blue)](https://registry.modelcontextprotocol.io/servers/io.github.Khamel83/argus)
[![Docker](https://img.shields.io/badge/ghcr.io-khamel83%2Fargus-blue)](https://github.com/Khamel83/argus/pkgs/container/argus)

Retrieval platform for AI agents. Argus routes search across 14 providers, recovers dead URLs, captures important site content, builds local docs-plus-research packs, and persists everything with traceable local artifacts.

**Features at a glance:**

- **Topology-aware acquisition** — Argus knows if it's on a residential IP or datacenter, routing search and extraction automatically to avoid blocks and minimize network hops.
- **14 providers, one API** — shared routing with free-first defaults, egress policy, and budget checks
- **Standalone development** — explicitly opt in to local search and extraction without a server
- **SearXNG self-host = 70+ engines** — Google, Bing, Yahoo, Startpage, Ecosia, Qwant and more via one Docker container
- **Content extraction** — HTTP, guarded browser rendering, and archive recovery share quality checks
- **Opinionated retrieval workflows** — recover dead articles, capture important pages from a site, and build local docs-plus-research packs
- **Argus-owned corpus storage** — runtime data goes to a writable user data directory, not your repo checkout
- **Multi-turn sessions** — pass `session_id` for conversational context across searches
- **Score attribution** — optionally show which providers contributed to each fused RRF score
- **Usage dashboard** — inspect provider budgets, recent query volume, and machine-level usage at `/dashboard`
- **4 search modes** — discovery, research, recovery, grounding
- **Dead URL recovery** — `/api/recover-url` finds replacement candidates, and extraction can recover archived text
- **4 integration paths** — HTTP API, CLI, MCP server, Python SDK

_Built for AI agent builders, RAG pipelines, and ops teams who need reliable search, capture, and local evidence without stitching APIs together._

> Maturity: beta. The retrieval workflows and corpus model are production-oriented, but still maturing.

> Status: see the public [status page](docs/STATUS.md). Authorized maintainers
> can use the private [argus-ops README](https://github.com/Khamel83/argus-ops/blob/main/README.md) for the latest dated reports.

See the [verified release and production status](https://github.com/Khamel83/argus/blob/main/docs/STATUS.md) for the current deployment and the scope of its checks.

## Contents

- [Quickstart](#quickstart)
- [Development](#development)
- [Where Argus Writes Data](#where-argus-writes-data)
- [Opinionated Workflows](#opinionated-workflows)
- [Providers](#providers)
- [HTTP API](#http-api)
- [Dashboard](#dashboard)
- [Integration](#integration)
  - [CLI](#cli)
  - [MCP](#mcp)
  - [Python](#python)
- [Content Extraction](#content-extraction)
- [Architecture](#architecture)
- [Configuration](#configuration)
- [When Not To Use Argus](#when-not-to-use-argus)
- [FAQ](#faq)

## Quickstart

### Connect to an Argus authority

Install on Python 3.11 or later. Use the URL and scoped caller token assigned by the operator.

```bash
pip install argus-search
export ARGUS_AUTHORITY_URL=https://argus.example
export ARGUS_AUTHORITY_TOKEN=your-scoped-caller-token
argus search -q "python web frameworks" --free
argus extract -u "https://www.python.org/dev/peps/pep-0257/" --free
```

For an MCP client on the same machine, install `argus-search[mcp]` and run
`argus mcp serve` with those two variables in the client process. You can
also set the client command to `uvx` and the arguments to
`--from`, `argus-search[mcp]==1.9.0`, `argus`, `mcp`, `serve`.
See [MCP client setup](https://github.com/Khamel83/argus/blob/main/docs/mcp-clients.md).

### Try standalone development

```bash
ARGUS_MCP_STANDALONE=true argus search -q "python web frameworks" --free
```

The local broker uses enabled providers such as DuckDuckGo, Yahoo, and
GitHub. Upstream rate limits and network policy apply. Use the authority
for the CLI article recovery, site capture, and research pack workflows.

### Run an authority

The repository's Compose file starts the Argus HTTP API and offers an
optional Caddy profile. Configure the authority and credentials in `.env`
before running `docker compose up -d`. To use SearXNG, run it separately
and set `ARGUS_SEARXNG_ENABLED=true` and `ARGUS_SEARXNG_BASE_URL` to an
address reachable from the Argus container. See
[deployment and operations](https://github.com/Khamel83/argus/blob/main/docs/operations.md).

## Where Argus Writes Data

Argus code and Argus runtime data are different things.

- **Code** lives wherever you install or clone Argus.
- **Runtime corpus data** lives in a writable user data directory resolved by `platformdirs`, or in `ARGUS_DATA_ROOT` if you override it.

Inspect the exact paths on your machine:

```bash
argus paths
```

By default Argus writes:

- official docs cache under the resolved `docs/cache/`
- research packs under `docs/research/`
- workflow run state under `workflows/runs/`
- versioned workflow snapshots under `snapshots/`

This means Argus does **not** require a sibling `../docs-cache` checkout. If you have an older `docs-cache` tree, import it once with:

```bash
argus corpus import-docs-cache -s /path/to/docs-cache
```

## Opinionated Workflows

These workflows build local artifacts, not just transient JSON responses.

### Recover A Dead Article

```bash
argus recover-article -u "https://example.com/old-post" -t "Example Post"
```

Argus searches for recovery candidates, extracts the best result, saves the recovered sources locally, and writes a citation-backed report plus manifest.

### Capture The Important Parts Of A Site

```bash
argus capture-site -u "https://docs.example.com"
```

Argus stays on-domain, uses sitemap-assisted discovery plus heuristic link scoring, saves the important pages it finds, and writes a detailed summary with references.

### Build A Docs + Research Pack

```bash
argus build-research-pack -t "example sdk"
argus build-research-pack -t "example sdk" --official-url "https://docs.example.com"
```

Argus captures official docs into its local docs cache, adds non-official supporting sources from search, and writes a combined research pack with traceable artifacts.

## Development

Repo development is pinned to Python 3.12. The package runtime floor is Python
3.11, the production image runs Python 3.12.3, and Python 3.13 is the
compatibility CI lane. Required CI passes all three; contributors should use
the `uv` workflow below so local verification matches the canonical lane and
does not accidentally use an older system interpreter.

```bash
uv sync --python 3.12 --extra dev --extra mcp
uv run pytest tests/ -v --tb=short
```

The repo includes `.python-version` with `3.12` so `uv`, `pyenv`, and similar tools pick the right interpreter by default. More contributor guidance lives in [CONTRIBUTING.md](CONTRIBUTING.md).

## Providers

| Argus tier | Providers |
|---|---|
| 0, free or self-hosted | DuckDuckGo, Yahoo, GitHub, SearXNG, WolframAlpha |
| 1, recurring accounts | Brave, Tavily, Exa, Linkup, Parallel |
| 3, one-time credit or paid | Serper, You.com, Valyu, SearchAPI |

Tier 0 goes first under the default routing policy. The authority also
checks provider configuration, health, egress, budget, and evidence.
SearXNG is off by default. WolframAlpha returns computed answers in
grounding and research modes with an API key. See the
[provider and extractor reference](https://github.com/Khamel83/argus/blob/main/docs/providers.md).

## HTTP API

Retrieval and operator endpoints use the `/api` prefix. OpenAPI docs are at `http://localhost:8000/docs`.

Production retrieval requires a caller credential on every connection, including loopback. Send it as `Authorization: Bearer ...` or `X-API-Key: ...`. Use the configured admin credential for privileged routes.

```bash
# Search
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "python web frameworks", "mode": "discovery", "max_results": 5}'

# Search with score attribution
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "python web frameworks", "include_attribution": true}'

# Multi-turn search (conversational refinement)
curl -X POST http://localhost:8000/api/search \
  -H "Content-Type: application/json" \
  -d '{"query": "what about async?", "session_id": "my-session"}'

# Extract content from a working URL
curl -X POST http://localhost:8000/api/extract \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/article"}'

# Recover a dead or moved URL
curl -X POST http://localhost:8000/api/recover-url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com/old-page", "title": "Example Article"}'

# Network-free process liveness (container health target)
curl http://localhost:8000/api/live

# Public minimal startup and cached readiness
curl http://localhost:8000/api/startup
curl http://localhost:8000/api/ready

# Authenticated operator status, health compatibility, and budgets
curl -H "Authorization: Bearer $ARGUS_ADMIN_API_KEY" \
  http://localhost:8000/api/admin/status
curl -H "Authorization: Bearer $ARGUS_ADMIN_API_KEY" \
  http://localhost:8000/api/admin/budgets
curl -H "Authorization: Bearer $ARGUS_ADMIN_API_KEY" \
  http://localhost:8000/api/admin/maya-outbox/status
curl -H "Authorization: Bearer $ARGUS_ADMIN_API_KEY" \
  http://localhost:8000/api/admin/maya-outbox/dead-letters
# After correcting the cause of a permanent rejection:
curl -X POST -H "Authorization: Bearer $ARGUS_ADMIN_API_KEY" \
  http://localhost:8000/api/admin/maya-outbox/DELIVERY_ID/recover
```

`/api/health` remains a 200 liveness compatibility route. It intentionally
does not check PostgreSQL, providers, Maya, or the browser, so a dependency
outage cannot cause container restart storms. See
[production operations](docs/operations.md) for the canonical topology and
operator procedures, and [operational status](docs/operations-status.md) for endpoint semantics,
readiness classification, observation expiry, and safe telemetry.

#### Search modes

| Mode | Use for | Example |
|------|---------|---------|
| `discovery` | Related pages, canonical sources | "Find the official docs for X" |
| `research` | Broad exploratory retrieval | "Latest approaches to Y?" |
| `recovery` | Finding moved/dead content | "This URL is 404" |
| `grounding` | Fact-checking with live sources | "Verify this claim about Z" |

Tier-based routing always applies first. Within each tier, the mode selects provider order.

#### Response format

```json
{
  "query": "python web frameworks",
  "mode": "discovery",
  "results": [
    {
      "url": "https://fastapi.tiangolo.com",
      "title": "FastAPI",
      "snippet": "Modern Python web framework",
      "provider": "duckduckgo",
      "score": 0.0164,
      "score_attribution": {"duckduckgo": 0.0164},
      "egress": "unknown",
      "machine": null
    }
  ],
  "total_results": 1,
  "cached": false,
  "traces": [
    {"provider": "duckduckgo", "status": "success", "results_count": 5, "latency_ms": 312}
  ]
}
```

Each result includes `url`, `title`, `snippet`, `domain`, `provider`, and `score`. The `traces` array shows which providers were called and their outcomes.

When `include_attribution` is true, each result also includes
`score_attribution`: a provider-to-score map that decomposes the result's
Reciprocal Rank Fusion score. RRF is additive, so each provider's attribution is
exactly its own rank contribution, and the values sum to `score`. Attribution is
off by default and cached separately from non-attributed searches.

#### Budgets

```json
{
  "budgets": {
    "brave": {"remaining": 1847, "monthly_usage": 153, "usage_count": 153, "exhausted": false},
    "duckduckgo": {"remaining": 0, "monthly_usage": 0, "usage_count": 42, "exhausted": false}
  },
  "token_balances": {"jina": 9833638}
}
```

Each provider tracks usage. Tier 1 (monthly) uses a 30-day rolling window; tier 3 (one-time) uses a lifetime counter that never resets. When a provider hits its budget, Argus skips it and moves to the next. Free providers (DuckDuckGo, GitHub) have no limit. SearXNG is free but disabled by default. Set `ARGUS_*_MONTHLY_BUDGET_USD` to enforce custom limits per provider.

## Dashboard

Run the HTTP server and open `/dashboard`:

```bash
argus serve
# http://127.0.0.1:8000/dashboard
```

The dashboard shows provider budget burn, over-pace and exhausted providers,
query volume for the last 30 days, usage by machine, and recent provider
activity. Budget cards refresh automatically.

Set `ARGUS_ADMIN_API_KEY` to require dashboard login. If no admin key is set,
the dashboard is open to anyone who can reach the server, which is suitable only
for trusted local use.

For subpath deployment behind a reverse proxy, set `ARGUS_ROOT_PATH` to the
external path prefix:

```bash
ARGUS_ROOT_PATH=/argus argus serve
```

That makes dashboard redirects, links, and HTMX fragment URLs work when the
proxy serves Argus at a path such as `https://khamel.com/argus/`.

For direct public HTTPS, the repo includes a Caddy profile:

```bash
ARGUS_DOMAIN=argus.example.com ACME_EMAIL=you@example.com \
  docker compose --profile proxy up -d
```

For an existing Authentik/nginx deployment, keep authentication at the proxy
layer and set `ARGUS_ROOT_PATH` to the public prefix.

## Integration

### CLI

```bash
argus search -q "python web framework"              # uses the configured authority
argus search -q "python web framework" --mode research -n 20
argus search -q "python web framework" --free        # free providers only (no paid API calls)
argus search -q "python web framework" --attribution # show per-provider score attribution
argus search -q "fastapi" --session my-session       # multi-turn context
argus extract -u "https://example.com/article"       # extract clean text
argus extract -u "https://example.com/article" -d nytimes.com  # auth extraction
argus recover-url -u "https://dead.link" -t "Title"
argus doctor                                         # full setup diagnostics
argus health                                         # provider status
argus budgets                                        # budget + token balances
argus mcp check                                      # validate MCP setup
argus set-balance -s jina -b 9833638                 # track token balance
argus test-provider -p brave                         # smoke-test a provider
argus serve                                          # start API server
argus mcp serve                                      # start MCP server
argus mcp init                                       # add MCP config to project
```

Retrieval commands such as `search`, `extract`, and `recover-url` accept `--json`. Use each command’s `--help` for its options.

<details>
<summary>How sessions work</summary>

Pass `session_id` to any search call. Argus stores each query and extracted URL through the same SQLAlchemy repository used by the retrieval ledger (`ARGUS_DB_URL`, PostgreSQL in production and SQLite for direct local use). Reusing the same `session_id` gives the broker context from prior queries — follow-up searches are automatically refined using earlier conversation context. Sessions persist across restarts. Omit `session_id` for one-shot searches. V2 sessions belong to the authenticated principal. V1 retains its compatibility session behavior.

Legacy sessions from the former budget SQLite database can be reconciled
without mutating the target first:

```bash
argus ledger reconcile-sessions \
  --source sqlite:///argus_budgets.db \
  --target "$ARGUS_DB_URL"
# Review source/imported/skipped/conflicting, then repeat with --apply.
```

The import is idempotent: an identical existing session is skipped and a
different session with the same ID is reported as conflicting.

</details>

### MCP

MCP is a stateless execution adapter over the authenticated HTTP API. It does
not construct providers or a broker and does not own browser, database,
budget, session, health, or outbox state. Configure the adapter process with:

```bash
export ARGUS_AUTHORITY_URL=http://argus-api:8000
export ARGUS_AUTHORITY_TOKEN=replace-with-a-scoped-caller-token
```

The deployed production endpoint supports both the verified MCP `2025-11-25`
compatibility contract and the MCP `2026-07-28` stateless transport revision.
The newer path is one-shot and does not require an initialize handshake or
`Mcp-Session-Id`; durable policy, budgets, sessions, and evidence remain owned
by the HTTP authority. See
[`docs/research/2026-08-11-mcp-stateless-production-authority.md`](docs/research/2026-08-11-mcp-stateless-production-authority.md)
for the source-backed boundary and required no-spend probes.

**Option A — Local adapter (stdio)**

Install the adapter on the same machine as your MCP client:

```json
{
  "mcpServers": {
    "argus": {
      "command": "argus",
      "args": ["mcp", "serve"]
    }
  }
}
```

Use the full path if `argus` isn't on PATH: `"/home/you/.local/bin/argus"`.
The adapter inherits `ARGUS_AUTHORITY_URL` and `ARGUS_AUTHORITY_TOKEN` from
the client process. To run a local broker instead, development environments
must explicitly set `ARGUS_MCP_STANDALONE=true`; production rejects it.

Works with **Claude Code**, **Codex CLI**, **OpenCode**, **Cursor**, and any stdio-based MCP client. Use `argus mcp init --global --client all` to write native client configs for the current machine.

Detailed client setup and verification commands live in [docs/mcp-clients.md](docs/mcp-clients.md).

**Option B — Remote MCP adapter (clients over Tailscale)**

Run Argus on one machine, connect every client over the network. No local install on clients.

On the adapter host:
```bash
export ARGUS_API_KEY=replace-with-a-long-random-secret
export ARGUS_AUTHORITY_URL=http://argus-api:8000
export ARGUS_AUTHORITY_TOKEN="$ARGUS_API_KEY"
argus mcp serve --transport streamable-http --host YOUR_TAILSCALE_IP --port 8001
```

Remote MCP credentials must also be valid scoped credentials at the HTTP
authority because the adapter forwards each authenticated bearer token
unchanged. For stdio, `ARGUS_AUTHORITY_TOKEN` is the caller credential.

To keep the HTTP API and remote MCP service running after reboot on a systemd host:
```bash
cat >mcp.env <<'EOF'
ARGUS_AUTHORITY_URL=http://argus-api:8000
ARGUS_AUTHORITY_TOKEN=replace-with-scoped-caller-token
ARGUS_API_KEY=replace-with-the-same-scoped-caller-token
EOF
chmod 600 mcp.env
ARGUS_MCP_ENV_FILE="$PWD/mcp.env" scripts/install-systemd.sh
systemctl status argus argus-mcp --no-pager
```

The installer validates the minimal adapter environment, installs it as
root-only `/etc/argus/mcp.env`, then installs and starts both units. The MCP
unit never loads the authority's `.env`, provider vaults, database settings,
browser paths, or writable data volumes.

On each client:

| Client | Config |
|--------|--------|
| **Claude Code** | `{"mcpServers":{"argus":{"type":"http","url":"http://<server>:<port>/mcp","headers":{"Authorization":"Bearer <ARGUS_API_KEY>"}}}}` in `~/.claude.json` (global) or `.mcp.json` (project) |
| **OpenCode** | `{"mcp":{"argus":{"type":"remote","url":"http://<server>:<port>/mcp","enabled":true,"headers":{"Authorization":"Bearer <ARGUS_API_KEY>"}}}}` in `~/.config/opencode/config.json` (global) or `.opencode/opencode.json` (project) |
| **Cursor** | Same as Claude Code — reads `.mcp.json` |
| **Codex CLI** | `[mcp_servers.argus]` section in `~/.codex/config.toml` with `url` and `bearer_token_env_var = "ARGUS_API_KEY"` — export that variable in the shell that launches Codex; `argus mcp init` never writes the token to disk |
| **Gemini CLI** | `gemini mcp add argus http://<server>:<port>/mcp -t http -H "Authorization: Bearer <ARGUS_API_KEY>"` |
| **Antigravity** | `{"mcpServers":{"argus":{"serverUrl":"http://<server>:<port>/mcp","headers":{"Authorization":"Bearer <ARGUS_API_KEY>"}}}}` |

With [Tailscale](https://tailscale.com), `<server>` is your machine's Tailscale IP (e.g. `100.x.x.x`). One server, every machine on your mesh gets search.

**One-command provisioning:**

```bash
# Load secrets, then push config to any machine:
eval $(secrets decrypt argus | grep -E 'ARGUS_REMOTE_URL|ARGUS_API_KEY' | sed 's/^/export /')

curl -s https://raw.githubusercontent.com/Khamel83/argus/main/scripts/provision-mcp-client.sh | bash -s local              # this machine; uses local stdio if argus is installed
curl -s https://raw.githubusercontent.com/Khamel83/argus/main/scripts/provision-mcp-client.sh | bash -s user@100.x.x.x    # remote machine
```

The script writes Claude/Cursor, Codex, and OpenCode configs on the target.
Local stdio does not require an MCP listener key, but the adapter still
requires its scoped `ARGUS_AUTHORITY_TOKEN`. Remote MCP mode requires
`ARGUS_REMOTE_URL` and `ARGUS_API_KEY`. Requires Python 3.

`argus mcp init` also generates configs automatically:
```bash
argus mcp init --global              # local stdio adapter for Claude Code + OpenCode + Cursor
argus mcp init --client codex        # local stdio for Codex (writes ~/.codex/config.toml)
argus mcp init --client opencode     # local stdio for OpenCode
ARGUS_REMOTE_URL=http://argus.local:8271 ARGUS_API_KEY=... argus mcp init --global --client all
argus mcp init --client gemini       # prints gemini mcp add command
argus mcp init --global --client all # everything above
```

### Release Status

Pushing `main` does not publish PyPI. Package and MCP Registry publication happens through the GitHub publish workflow on release creation or manual dispatch. See [docs/releasing.md](docs/releasing.md) for version sync, preflight checks, and publish verification.

**Transports**: `stdio` (default local adapter), `sse` (legacy remote), and
`streamable-http` (modern remote, `"type":"http"` in config). Remote MCP
transport requires configured listener authentication. Every production
transport delegates execution to `ARGUS_AUTHORITY_URL`. The remote
adapter forwards the authenticated caller credential to the authority.

Available tools:
- HTTP-backed stdio and remote MCP: `search_web`, `extract_content`,
  `recover_url`, `expand_links`, `search_health`, `search_budgets`,
  `recover_dead_article`, `capture_site`, `build_research_pack`,
  `get_workflow_status`, and `read_workflow_artifact`
- Structured retrieval tools: `search_web_v2`, `extract_content_v2`,
  `recover_url_v2`, and `expand_links_v2`. The tool version is separate
  from the MCP transport protocol revision.
- Explicit standalone development additionally exposes local-only
  `test_provider`, `cookie_health`, `valyu_answer`, path/file tools, and
  resources. These are intentionally absent from production adapters.

`search_web` accepts `free_only=true` to restrict retrieval to free funding, and `include_attribution=true` to include per-provider score attribution in the Markdown response.


### Using Argus from MCP vs HTTP

Two transports, one rule: **agents use MCP, everything else uses HTTP.**

- **MCP** (`argus mcp serve`) — a stateless authenticated adapter for AI
  harnesses that speak MCP natively. Core tools delegate to the HTTP authority:
  `search_web`, `extract_content`, `recover_url`, `expand_links`, and workflow
  starts. MCP restarts cannot fork accounting, sessions, health, or outbox state.
- **HTTP** (`POST /api/search`, `POST /api/extract`,
  `POST /api/workflows/...`) — for scripts, cron jobs, and service
  integrations (including Maya). Send a scoped caller credential in
  `Authorization`; body `"caller"` values are diagnostic labels and cannot
  override the authenticated identity.

The cross-service transport and role contract for the wider fleet
(Maya / Hermes / Argus) is canonical in
[Maya's architecture documentation](https://github.com/Khamel83/maya/blob/main/docs/ARCHITECTURE.md).
### Python

Use the shared authenticated HTTP client for production retrieval. The
following example runs inside an async function.

```python
import os

from argus.authority import AuthorityClientConfig, HttpAuthorityClient, request_retrieval

client = HttpAuthorityClient(
    AuthorityClientConfig(
        base_url=os.environ["ARGUS_AUTHORITY_URL"],
        token=os.environ["ARGUS_AUTHORITY_TOKEN"],
    )
)
contract, response = await request_retrieval(
    client,
    "/search",
    {"query": "python web frameworks", "max_results": 5, "free_only": True},
    request_id_prefix="sdk",
)
print(contract, response)
```

For standalone development, the direct `create_broker()` and
`extract_url()` entry points remain available.

## Content Extraction

1. Fetch over HTTP and extract readable HTML with Trafilatura.
2. Render eligible pages with the policy-controlled browser.
3. Check Wayback and archive.is for saved copies.

Authentication, residential egress, browser admission, and optional
extractors follow policy. Archive-first mode checks saved copies before
eligible external extractors. All generic stages share quality and
completeness checks. A complete archive can replace a quality-passed live
page if the archive is longer. YouTube and supported share links use
specialized acquisition paths.

Calendar feeds return rendered text and structured events. The events
appear in `events` on HTTP v1 and `result.events` on HTTP v2 and the
structured MCP `extract_content_v2` tool. The legacy MCP tool displays
rendered text. See the
[extractor reference](https://github.com/Khamel83/argus/blob/main/docs/providers.md).

## Architecture

```
Caller (CLI/HTTP/MCP/Python) → SearchBroker → tier-sorted providers → RRF ranking → response
                                     ↕ SessionStore (optional)
                            Extractor (on demand) → HTTP, browser, or archive
```

| Module | Responsibility |
|--------|---------------|
| `argus/broker/` | Tier-based routing, ranking, dedup, caching, health, budgets |
| `argus/providers/` | Provider adapters (one per search API) |
| `argus/extraction/` | URL extraction with quality gates |
| `argus/sessions/` | Multi-turn session store and query refinement |
| `argus/api/` | Authenticated production execution authority |
| `argus/cli/` | HTTP caller in production; direct execution in development |
| `argus/mcp/` | Stateless MCP-to-HTTP adapter |
| `argus/persistence/` | Shared PostgreSQL authority state; SQLite standalone development |
| `argus/operations/` | Cached readiness, typed dependency observations, process identity, bounded metrics |

Add new providers or extractors with a single adapter file. See [CONTRIBUTING.md](CONTRIBUTING.md) for the interface.

### How a Query Works

The broker uses the same routing planner for compatibility and evidence
retrieval. The planner orders providers by search mode, tier, egress, and
budget policy. Execution applies capability, health, and spend checks
before dispatch. The result pipeline deduplicates URLs, fuses provider
ranks with reciprocal rank fusion, and attaches provenance. Callers can
request the per-provider rank contribution.

The authority owns the configured SQL repository, durable sessions, and
artifact paths. CLI, remote MCP, and the production Python SDK use that
authority for retrieval. Standalone development uses a local broker
and defaults to SQLite.

## Configuration

All config via environment variables. See `.env.example` for the full list. Limited API-key providers are opt-in: set both the API key and `ARGUS_<PROVIDER>_ENABLED=true`. Missing keys degrade gracefully — providers are skipped, not errors.

When running from the repo, Argus now auto-loads `.env` and `.env.local` (without overriding already-exported environment variables). Disable this behavior with `ARGUS_AUTOLOAD_DOTENV=false`.

| Variable | Default | Description |
|----------|---------|-------------|
| `ARGUS_WORKER_BIND` | `127.0.0.1:8273` | Legacy development worker bind; requires explicit `ARGUS_ENV=development` |
| `ARGUS_EGRESS_SHARED_SECRET` | (empty) | Required bearer secret for every legacy worker execution request, including loopback |
| `ARGUS_NODE_ROLE` | `primary` | Production authority is `primary`; adapters are `caller`; direct/worker execution is development-only |
| `ARGUS_AUTHORITY_URL` | — | HTTP API base URL required by production CLI and MCP adapters |
| `ARGUS_AUTHORITY_TOKEN` | — | Scoped caller token for production CLI and MCP adapters |
| `ARGUS_MCP_STANDALONE` | `false` | Explicit development-only local MCP execution |
| `ARGUS_EGRESS_TYPE` | `unknown` | `residential`, `datacenter`, or `unknown` |
| `ARGUS_RESIDENTIAL_POLICY` | `fallback` | `off`, `fallback`, `prefer_on_datacenter`, `prefer_for_domains`, or `always` |
| `ARGUS_SEARXNG_ENABLED` | `false` | Set `true` when you have a SearXNG Docker container |
| `ARGUS_SEARXNG_BASE_URL` | `http://127.0.0.1:8080` | SearXNG endpoint |
| `ARGUS_SEARXNG_RESIDENTIAL_BASE_URL` | — | Remote residential SearXNG endpoint (e.g. over Tailscale) |
| `ARGUS_<PROVIDER>_ENABLED` | `false` for limited API-key providers | Opt in to providers that consume limited credits or quotas |
| `ARGUS_BRAVE_API_KEY` | — | Brave Search API key |
| `ARGUS_SERPER_API_KEY` | — | Serper API key |
| `ARGUS_TAVILY_API_KEY` | — | Tavily API key |
| `ARGUS_EXA_API_KEY` | — | Exa API key |
| `ARGUS_LINKUP_API_KEY` | — | Linkup API key |
| `ARGUS_PARALLEL_API_KEY` | — | Parallel AI API key |
| `ARGUS_YOU_API_KEY` | — | You.com API key |
| `ARGUS_VALYU_API_KEY` | — | Valyu API key (search, contents, answer) |
| `ARGUS_FIRECRAWL_API_KEY` | — | Firecrawl API key (content extraction) |
| `ARGUS_GITHUB_API_KEY` | — | GitHub token (higher rate limit) |
| `ARGUS_DATA_ROOT` | platformdirs user data dir | Override the Argus runtime corpus root |
| `ARGUS_*_MONTHLY_BUDGET_USD` | provider-specific | Query-count budget for most providers; USD budget for Valyu |
| `ARGUS_CRAWL4AI_ENABLED` | false | Enable Crawl4AI extraction step |
| `ARGUS_GATEWAY_URL` | — | OpenAI-compatible gateway (for example g2k, `http://<host>:4312/v1`) used by `POST /api/workflows/search-and-summarize` to write the answer. Unset: the deterministic extractive summary is used |
| `ARGUS_GATEWAY_KEY` | — | Bearer token for that gateway. Use a workload token provisioned for Argus, never a shared endpoint token |
| `ARGUS_GATEWAY_MODEL` | `auto` | Model sent to the gateway, for example `auto`, `gemini-web/gemini-flash` or `chatgpt-web/gpt-5-6-thinking-medium` |
| `ARGUS_GATEWAY_MODE` | `grounded` | `grounded` answers only from captured sources. `expand` also lets the model research on its own and returns anything beyond the sources as an unverified "Additional leads" section. If the model does not separate them, the whole answer is marked unverified and carries no citations |
| `ARGUS_GATEWAY_TIMEOUT` | `120` | Seconds to wait for the gateway before falling back to the extractive summary |
| `ARGUS_MIN_GOOD_RESULTS` | `3` | Distinct domains required before one-time-credit providers are skipped. Free and monthly providers always run |
| `ARGUS_GUARD_ENABLED` | `true` | Runaway-caller guard on `POST /api/search`: repeat/burst limits run free-only, the daily cap returns 429 |
| `ARGUS_GUARD_REPEAT_LIMIT` / `_BURST_LIMIT` / `_DAILY_LIMIT` | `3` / `60` / `300` | Same query per 10 min, calls per 10 min, calls per 24 h |
| `ARGUS_GUARD_MODEL_NAME` | — | Model identifier sent with guard review requests (required by most OpenAI-compatible servers) |
| `ARGUS_GUARD_MODEL_URL` | — | Optional loopback/private OpenAI-compatible endpoint that reviews tripped callers; can only double the burst limit for an hour |
| `ARGUS_YOU_CONTENTS_ENABLED` | false | Enable You.com Contents API extraction |
| `ARGUS_OBSCURA_CDP_URL` | — | Obscura CDP endpoint (e.g. `ws://127.0.0.1:9222`) — makes Playwright use Obscura as its browser engine |
| `ARGUS_OBSCURA_TIMEOUT_SECONDS` | 20 | Timeout for Obscura CLI subprocess calls |
| `ARGUS_AUTH_BROWSER_DOMAINS` | — | Temporary, off by default (#148). Comma-separated paywall domains whose cookie-backed `authenticated_content` HTTPS browser requests may run without a browser-network attestation. Applies only when no attestation is present; same-origin guards still apply |
| `ARGUS_PUBLIC_BROWSER_DOMAINS` | — | Off by default (#264). Comma-separated domains whose public, credential-free HTTPS pages may use the browser without a browser-network attestation. These requests run in a one-request headed Chromium on a virtual display (Xvfb), for origins that block headless clients. Same-origin guards still apply. `ARGUS_BROWSER_XVFB_DISPLAY` (default `:99`) names the display Argus starts when `DISPLAY` is unset |
| `ARGUS_CACHE_TTL_HOURS` | 168 | Result cache TTL |
| `ARGUS_BIND_HOST` | `127.0.0.1` | Host used by `argus serve` unless `--host` is passed |
| `ARGUS_PORT` | `8000` | Port used by `argus serve` unless `--port` is passed |
| `ARGUS_AUTOLOAD_DOTENV` | `true` | Auto-load `.env` / `.env.local` from cwd and repo root for CLI/API/MCP processes |
| `ARGUS_API_KEY` | — | Required for non-local HTTP API and remote MCP callers |
| `ARGUS_ADMIN_API_KEY` | — | Enables dashboard login and admin API authentication |
| `ARGUS_ACCEPTED_OPERATION_AUTHORITY` | `legacy` | Atomic authority selection. `evidence` activates the registered planner, readiness, evidence repository, extraction finalizer, and HTTP presenters as one unit |
| `ARGUS_ALLOWED_HOSTS` | — | Exact comma-separated HTTP Host allowlist; required for a remote production listener |
| `ARGUS_ALLOWED_ORIGINS` | — | Exact comma-separated browser Origin allowlist. Set explicitly, including an empty value, for remote production |
| `ARGUS_RETRIEVAL_SESSION_SECRET` | — | Stable random secret of at least 32 characters used to bind v2 retrieval sessions to authenticated principals |
| `ARGUS_ORGANIZATION_POLICY_VERSION` | `1` | Stable organization-policy identity included in accepted execution cohorts |
| `ARGUS_ROOT_PATH` | — | Public subpath prefix for dashboard links and redirects, e.g. `/argus` |
| `ARGUS_MAYA_CAPTURE_URL` | — | Maya's dedicated Argus retrieval-capture endpoint; delivery stays disabled when unset |
| `ARGUS_MAYA_CAPTURE_TOKEN` | — | Dedicated shared secret for Maya capture delivery; never reuse the generic Maya ingest token |
| `ARGUS_MAYA_OUTBOX_BATCH_SIZE` | `20` | Maximum durable captures claimed by one delivery pass (bounded to 100) |
| `ARGUS_MAYA_ACKNOWLEDGED_RETENTION_DAYS` | `7` | Days to retain acknowledged capture bodies before preserving audit metadata only |

`/api/v2/*` is additive and returns a canonical version-2 envelope. It remains
fail-closed with `unready` while the evidence authority is disabled. Unsafe
Host, Origin, credential, media-type, and body-size combinations are rejected
before provider, extractor, session, or persistence work. Version-1 routes
retain their established response shapes.

## When Not To Use Argus

Argus is best when you need search, capture, provenance, and local artifacts together.

Avoid it when:

- you only need one search API and do not need fallback or budget controls
- you only need a one-off page scrape with no persistent corpus or report output
- you need an end-user search UI rather than backend retrieval infrastructure
- you need fully deterministic summarization with no heuristic or LLM-assisted steps

## FAQ

**How is this different from calling Tavily/Serper directly?**
Argus calls them for you — plus 13 other providers. You get one ranked, deduplicated result set instead of managing multiple API keys and stitching results together. Free providers are tried first, so you only burn credits when needed.

**Can I run only one provider?**
Yes. For an explicit search selection, use `argus search --providers PROVIDER` or the HTTP `providers` field. The selected provider must pass the authority’s policy checks.

**Do I need Docker?**
No. Install the package on Python 3.11 or later and connect to an authority or opt in to standalone development. You can run any self-hosted SearXNG instance separately.

**Which Python version should contributors use?**
Use Python 3.12 and the repository’s pinned environment. Run focused checks locally and use CI for the full suite. The published package supports Python 3.11 and later.

**What is the safest way to deploy Argus on a network?**
Use Tailscale or another private network, bind explicitly to the trusted interface, set `ARGUS_API_KEY`, and reserve `/api/admin/*` for `ARGUS_ADMIN_API_KEY`. Treat direct internet exposure as an advanced mode behind a reverse proxy.

## License

MIT — see [CHANGELOG.md](CHANGELOG.md) for release history.
