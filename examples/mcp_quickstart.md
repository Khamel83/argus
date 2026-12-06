# MCP quickstart

Install the local adapter, then provide your Argus authority URL and scoped
caller token to the MCP client process.

```bash
pipx install 'argus-search[mcp]'
export ARGUS_AUTHORITY_URL=https://argus.example
export ARGUS_AUTHORITY_TOKEN=your-scoped-caller-token
argus mcp init --global --client all
```

Restart the client with those variables available. For manual stdio setup,
use command `argus` and arguments `mcp`, `serve`. Use the absolute executable
path if your client has a different `PATH`. Run `argus mcp check` to inspect setup.

Use an authenticated remote MCP URL when your operator provides one.
See the [client guide](../docs/mcp-clients.md) for client-specific examples
and explicit standalone development setup.
