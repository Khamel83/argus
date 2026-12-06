# Argus documentation

Start with the [README](../README.md). Contributors read
[CONTRIBUTING.md](../CONTRIBUTING.md); AI agents read [AGENTS.md](../AGENTS.md).

## Use Argus

- [usage.md](usage.md) — CLI, workflows, HTTP, Python, and self-hosting
- [mcp-clients.md](mcp-clients.md) — MCP setup for each client
- [providers.md](providers.md) — search providers and the extraction chain
- [extraction-rejections.md](extraction-rejections.md) — rejection evidence from the extraction API
- [troubleshooting.md](troubleshooting.md) — common install, MCP, search, and extraction problems

## Run and release

- [operations.md](operations.md) — Homelab production runbook: promotion, rollback, recovery, secrets
- [DEPLOYMENT.md](DEPLOYMENT.md) — deployment architecture and scorecard admission
- [operations-status.md](operations-status.md) — liveness, readiness, and status semantics
- [operations/tavily-credential-observation.md](operations/tavily-credential-observation.md) — Tavily credential observer contract
- [releasing.md](releasing.md) — release steps: version, preflight, publish, verify
- [STATUS.md](STATUS.md) — verified release and deployment status
- [scorecards/stability-competitive.md](scorecards/stability-competitive.md) — stability and competitive gates
- [dashboard-design.md](dashboard-design.md) — dashboard design system

## Design decisions

- [adr/](adr/) — architecture decision records (0001 is superseded by operations.md)
- [prototypes/retrieval-evidence-envelope/](prototypes/retrieval-evidence-envelope/README.md) — retrieval evidence envelope decision (test fixtures read it)
- [research/](research/) — provider probe matrix, provider status contract, and MCP stateless authority notes (test fixtures read the first two)

Removed history files are kept at the tag
[`archive/2026-12-06-before-cleanup`](https://github.com/Khamel83/argus/tree/archive/2026-12-06-before-cleanup).
