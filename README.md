# Argus

<!-- mcp-name: io.github.Khamel83/argus -->

[![PyPI](https://img.shields.io/pypi/v/argus-search)](https://pypi.org/project/argus-search/)
[![CI](https://github.com/Khamel83/argus/actions/workflows/ci.yml/badge.svg)](https://github.com/Khamel83/argus/actions/workflows/ci.yml)
[![MCP Registry](https://img.shields.io/badge/MCP-Registry-blue)](https://registry.modelcontextprotocol.io/servers/io.github.Khamel83/argus)
[![Container images](https://img.shields.io/badge/GHCR-argus-blue)](https://github.com/Khamel83/argus/pkgs/container/argus)

Argus is a self-hosted web retrieval tool for AI agents and scripts. It searches
across multiple providers, extracts readable text, recovers moved pages, and
saves sources in research packs. Search applies routing and spending limits.
Extraction can use HTTP, a policy-controlled browser, or an archived copy.

## Quickstart

Install with Python 3.11 or later. Try a free-only search with the local
development broker. This sends the query to enabled search providers.

```sh
pip install argus-search
ARGUS_MCP_STANDALONE=true argus search -q "python web frameworks" --free
```

If you have an Argus server, set its URL and a scoped caller token in the
client environment. Argus calls the server, which manages provider keys,
budgets, sessions, and saved artifacts.

```sh
export ARGUS_AUTHORITY_URL=https://argus.example
export ARGUS_AUTHORITY_TOKEN=your-scoped-caller-token
argus search -q "python web frameworks" --free
argus extract -u https://peps.python.org/pep-0257/ --free
```

## CLI

Use `argus --help` to list commands. With an authenticated server, use
`recover-article`, `capture-site`, or `build-research-pack` to save sources and
reports on the server. Follow the [CLI and workflows guide][usage].

## MCP

Install `argus-search[mcp]` and configure your client to run `argus mcp serve`
with the two authority variables above. An operator can also provide an
authenticated streamable HTTP endpoint. See the [MCP client guide][mcp].

## HTTP API

Send the caller token as `Authorization: Bearer …`. The server provides
interactive OpenAPI docs at `/docs`. See [HTTP examples][http] for search,
extraction, recovery, and the versioned response formats.

## Python

Use the [authenticated Python client][python] to share the server's routing,
budgets, and saved results. The package also exposes a local broker for
development.

## Run your own server

Run `argus serve` for local development, or use the repository's Compose
file. See [server setup][setup] for credentials, SQLite, and optional SearXNG.
See [providers and extraction][providers] for routing and provider policy.

## Help and contributing

- [Documentation index][docs] and [troubleshooting][troubleshooting]
- [Releases][releases] and [verified release and deployment status][status]
- [Contribution guide][contributing] for forks, local checks, and pull requests
- [Issue tracker][issues] and [security policy][security]
- [MIT license][license]

[usage]: https://github.com/Khamel83/argus/blob/main/docs/usage.md
[mcp]: https://github.com/Khamel83/argus/blob/main/docs/mcp-clients.md
[http]: https://github.com/Khamel83/argus/blob/main/docs/usage.md#http-api
[python]: https://github.com/Khamel83/argus/blob/main/docs/usage.md#python
[setup]: https://github.com/Khamel83/argus/blob/main/docs/usage.md#run-your-own-server
[providers]: https://github.com/Khamel83/argus/blob/main/docs/providers.md
[docs]: https://github.com/Khamel83/argus/tree/main/docs
[troubleshooting]: https://github.com/Khamel83/argus/blob/main/docs/troubleshooting.md
[releases]: https://github.com/Khamel83/argus/releases
[status]: https://github.com/Khamel83/argus/blob/main/docs/STATUS.md
[contributing]: https://github.com/Khamel83/argus/blob/main/CONTRIBUTING.md
[issues]: https://github.com/Khamel83/argus/issues
[security]: https://github.com/Khamel83/argus/blob/main/SECURITY.md
[license]: https://github.com/Khamel83/argus/blob/main/LICENSE
