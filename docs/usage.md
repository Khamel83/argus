# Using Argus

Install `argus-search` on Python 3.11 or later. See the [quickstart](../README.md#quickstart)
to connect to an execution authority or use the standalone development broker.
The server owns provider credentials, budgets, session data, and artifacts.

## CLI and workflows

These examples use an authenticated authority. Set `ARGUS_AUTHORITY_URL`
and `ARGUS_AUTHORITY_TOKEN` in the CLI environment.

```sh
argus search -q "Python web frameworks" --free
argus search -q "What about ASGI?" --session my-research --attribution
argus extract -u https://peps.python.org/pep-0257/ --free
argus recover-url -u https://example.com/old-article -t "Example article"
```

Reuse a session ID across searches that share context. In HTTP v2, each session
ID belongs to its authenticated principal. Retrieval commands such as `search`
and `extract` support `--json`. Check each command with `--help`.

These authority workflows save reports, source captures, and manifests:

| Command | Result |
| --- | --- |
| `argus recover-article -u https://example.com/old-article -t "Example article"` | Find replacements for a dead page and save the recovered material. |
| `argus capture-site -u https://docs.example.com` | Select and capture important pages on one site. |
| `argus build-research-pack -t "example SDK" --official-url https://docs.example.com` | Capture official docs and related sources in a research pack. |

## HTTP API

The server provides the current schemas at `/docs` and `/openapi.json`.
Use a scoped caller token, including for production requests from loopback.

```sh
curl --fail-with-body "$ARGUS_AUTHORITY_URL/api/search" \
  -H "Authorization: Bearer $ARGUS_AUTHORITY_TOKEN" \
  -H 'Content-Type: application/json' \
  --data '{"query":"Python web frameworks","max_results":5,"free_only":true}'
```

| Route | Request |
| --- | --- |
| `POST /api/search` | Search with a query. Choose `discovery`, `research`, `recovery`, or `grounding`. |
| `POST /api/extract` | Extract readable content from a URL. |
| `POST /api/recover-url` | Find candidates for a dead or moved URL. |
| `POST /api/expand` | Find related links. |
| `POST /api/workflows/{name}` | Start a supported workflow and get its run ID. |
| `GET /api/workflows/{run_id}/status` | Read a workflow's status. |

The four retrieval routes also have `/api/v2` forms when the evidence authority
is enabled. V2 returns an outcome envelope with result or error details.
The legacy routes retain their existing response formats. For calendar feeds,
HTTP v1 returns `events`. HTTP v2 and the structured MCP extraction tool
return `result.events`.

Use [the MCP client guide](mcp-clients.md) for tool names and connection
settings. See [operational status](operations-status.md) for the differences
between liveness, readiness, and authenticated operator status.

## Python

Use the same scoped token and authority URL from your client environment.
This snippet runs inside an async function. It accepts HTTP v1 for local
servers that use the legacy authority.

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
    {"query": "Python web frameworks", "max_results": 5, "free_only": True},
    request_id_prefix="sdk",
    allow_v1=True,
)
print(contract, response)
```

Local development also supports `create_broker()` and `extract_url()`.
See [providers and extraction](providers.md) for how results are selected.

## Run your own server

For development, start a server on loopback. Use a fresh caller key and
keep the terminal open while clients use the server.

```sh
export ARGUS_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
argus serve --host 127.0.0.1 --port 8000
```

Clients use `http://127.0.0.1:8000` and the same value as their
`ARGUS_AUTHORITY_TOKEN`. SQLite is the default when `ARGUS_DB_URL` is unset.
For a source checkout, see the [environment template](../.env.example) for
provider opt-ins, routing, browser policy, and database settings.

The repository's Compose file is for development. Create `.env` from
`.env.example` in a fresh checkout, configure a caller key, and choose
a database before running `docker compose up -d`. For Compose-managed
SQLite, remove the template's PostgreSQL `ARGUS_DB_URL` assignment. The
Compose default stores SQLite in its `argus-data` volume.

SearXNG is an optional separate service. Set `ARGUS_SEARXNG_ENABLED=true`
and `ARGUS_SEARXNG_BASE_URL` to an address reachable by Argus. Before exposing
Argus to other machines, read [deployment and operations](operations.md).

The local dashboard is at `/dashboard`. Set `ARGUS_ADMIN_API_KEY` to require
dashboard login and authenticate privileged API calls. See
[dashboard troubleshooting](troubleshooting.md#dashboard--http-api) for
reverse proxy setup.

## Data and artifacts

Run `argus paths` on the machine that owns the corpus to see its data
locations. `ARGUS_DATA_ROOT` overrides the default user data directory.
A local installation stores captured docs under `docs/cache/`, research
packs under `docs/research/`, workflow state under `workflows/runs/`, and
versioned snapshots under `snapshots/` relative to that root.

Use `argus corpus import-docs-cache -s /path/to/docs-cache` in standalone
development to copy a legacy cache into the configured corpus root.
