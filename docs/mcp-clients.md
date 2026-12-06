# MCP Client Setup

Argus supports local stdio MCP and remote streamable HTTP MCP. Both are
stateless execution adapters over the authenticated Argus HTTP API. They do not own a
broker, provider credentials, browser, database, budgets, sessions, health
state, or the Maya outbox.

The canonical production clients use the remote HTTPS listener. Local stdio is an alternative for clients that launch a process on their
own machine. By default it also calls the HTTP authority. The deployed listener supports both the
legacy `2025-11-25` compatibility contract and the MCP `2026-07-28`
stateless revision. The latter is a one-shot request path: it does not require
an initialize handshake or `Mcp-Session-Id`. Keep the version matrix and direct
no-spend/restart probes in
[`docs/research/2026-08-11-mcp-stateless-production-authority.md`](research/2026-08-11-mcp-stateless-production-authority.md)
pass.

For local stdio, the process must inherit a scoped HTTP authority credential:

```bash
export ARGUS_AUTHORITY_URL=http://argus-api:8000
export ARGUS_AUTHORITY_TOKEN=replace-with-a-scoped-caller-token
```

An in-process broker is available only for explicit standalone development
with `ARGUS_MCP_STANDALONE=true`; production rejects that mode.

Use remote streamable HTTP when one Argus server should serve other machines over
Tailscale, a private LAN, or another trusted network. Remote mode requires a configured listener credential and the canonical production listener should be configured as
`https://homelab.deer-panga.ts.net:8443/mcp`.

## Local stdio

Install Argus with MCP support:

```bash
pipx install 'argus-search[mcp]'
```

Configure the current user:

```bash
argus mcp init --global --client all
```

That command writes:

| Client | File | Shape |
|--------|------|-------|
| Claude Code | `~/.claude.json` | `mcpServers.argus.command + args` |
| Codex CLI | `~/.codex/config.toml` | `[mcp_servers.argus] command + args` |
| OpenCode | `~/.config/opencode/config.json` | `mcp.argus.type = "local"` |
| Cursor | `~/.cursor/mcp.json` when `~/.cursor/` exists | `mcpServers.argus.command + args` |

Restart the client after changing MCP config.

To pin the package for local stdio, use the command
`uvx --from 'argus-search[mcp]==1.9.0' argus mcp serve`.
Registry metadata supplies the two authority variables and the launch
arguments for clients that support installing PyPI servers. The wheel
provides the `argus-search` executable for that launch path.

The compatibility tools include `search_web`, `extract_content`,
`recover_url`, and `expand_links`. Use their `*_v2` counterparts for
structured results. The MCP protocol revision and tool version are
independent.

## Verify

```bash
argus --version
argus mcp check
codex mcp list
claude mcp list
opencode mcp list --print-logs
```

Expected results:

- `argus --version` reports the same version as `pyproject.toml`.
- Codex lists `argus` with `mcp serve`.
- Claude Code shows `argus ... Connected`.
- OpenCode shows `argus connected` and loads the Argus tools.
- Argus startup logs appear on stderr, never stdout, so stdio JSON-RPC handshakes remain clean.

## Remote HTTP

The examples below show a generic private listener. For the production
Homelab deployment, substitute the canonical HTTPS URL above.

Run Argus on the server:

```bash
export ARGUS_API_KEY=replace-with-a-long-random-secret
export ARGUS_AUTHORITY_URL=http://argus-api:8000
export ARGUS_AUTHORITY_TOKEN="$ARGUS_API_KEY"
argus mcp serve --transport streamable-http --host 100.x.x.x --port 8001
```

The remote MCP listener credential must also be a valid scoped credential at
the HTTP authority. The adapter forwards each authenticated bearer token
unchanged so identity and provider-tier policy remain end to end.

Configure clients:

```bash
ARGUS_REMOTE_URL=http://100.x.x.x:8001 ARGUS_API_KEY=replace-with-a-long-random-secret argus mcp init --global --client all
```

Codex stores only the environment variable name in `~/.codex/config.toml`; export `ARGUS_API_KEY` in the shell that launches Codex.

## Provision another machine

From a checked-out repo:

```bash
scripts/provision-mcp-client.sh local
```

In local mode the script uses stdio when it can find an executable Argus at `$ARGUS_LOCAL_COMMAND` or `$HOME/github/argus/.venv/bin/argus`.

For remote HTTP:

```bash
export ARGUS_REMOTE_URL=http://100.x.x.x:8001
export ARGUS_API_KEY=replace-with-a-long-random-secret
scripts/provision-mcp-client.sh user@host
```

## Troubleshooting

If a client reports an initialize or handshake failure:

1. Run the client-specific list command above.
2. Confirm the configured `command` exists and is executable.
3. Confirm `ARGUS_AUTHORITY_URL` and `ARGUS_AUTHORITY_TOKEN` are present in the environment that launches the adapter.
4. Run `argus --version`; if it reports an old version, reinstall with `pipx upgrade argus-search` or reinstall from the current checkout.
5. Confirm no log lines are printed to stdout before MCP JSON-RPC messages. Argus logs should appear on stderr.
6. For Codex, inspect `~/.codex/config.toml` and ensure the Argus section contains only valid TOML:

```toml
[mcp_servers.argus]
command = "argus"
args = ["mcp", "serve"]
```

For OpenCode local mode:

```json
{
  "mcp": {
    "argus": {
      "type": "local",
      "command": ["argus", "mcp", "serve"],
      "enabled": true,
      "timeout": 10000
    }
  }
}
```


## Glama catalog startup checks

Glama runs `argus mcp serve` as a stateless adapter. Configure its environment
schema from [the checked schema](../deploy/glama-environment.schema.json) and
build settings from [the checked build spec](../deploy/glama-build-spec.json)
in the listing's Admin → Dockerfile screen. These files are operator records;
Glama does not automatically import them from the repository.

The adapter requires `ARGUS_AUTHORITY_URL` and `ARGUS_AUTHORITY_TOKEN`. Real
users supply their reachable authority URL and scoped bearer token. Keep provider
keys, database paths and writable Argus volumes out of the adapter configuration.
The build spec uses the repository lock and Python 3.12.

The placeholder URL `http://127.0.0.1:9` and token
`glama-discovery-placeholder` are deliberately unusable test values. They let
Glama initialize MCP and discover the tool schemas without access to an authority
or provider. They are not deployment credentials. A green catalog startup test
proves protocol discovery, not successful search or extraction. Missing real
credentials still fail closed; this configuration adds no development bypass.
