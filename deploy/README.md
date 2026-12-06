# Deployment files

Production runs on Homelab Docker; see the
[operations guide](../docs/operations.md). The files here are for
self-hosting and catalog builds.

| File | Use |
|---|---|
| `Caddyfile` | HTTPS reverse proxy for the root `docker-compose.yml` (`--profile proxy`) |
| `systemd/argus.service`, `systemd/argus-mcp.service` | Non-Docker host install with `scripts/install-systemd.sh` |
| `glama-build-spec.json`, `glama-environment.schema.json` | Glama catalog build settings (see [releasing](../docs/releasing.md)) |
