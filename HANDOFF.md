# Handoff

Older checkpoints are in [history](docs/history/README.md).

## Repository cleanup — December 6, 2026

- Done: removed old plans, specs, agent session reports, dated evidence,
  unused research notes, roadmaps, the retired Mac launchd files,
  `LLM-OVERVIEW.md`, `repomix.config.json`, and the stale `mcp-lock.json`.
  Moved `Caddyfile` to `deploy/` and the systemd units to `deploy/systemd/`.
  Compacted TODO, CONTEXT, and this file to current facts. Exact prior
  bytes are in `docs/history/` with SHA256 values.
- Way back: tag `archive/2026-12-06-before-cleanup` (`349ee52`) keeps every
  removed file. Restore steps are in [history](docs/history/README.md).
- Release effect: the cleanup changes non-doc files, so its merge starts a
  Homelab promotion. The Dockerfile reads none of the moved or removed
  files, so the image content does not change.

## Production

- Release 1.9.0 (source `6ea5a75`) is on GitHub, PyPI, the MCP Registry,
  and Homelab. The README quickstart ([#340](https://github.com/Khamel83/argus/pull/340))
  promotion started at 11:27 AM PT on December 6
  ([run](https://github.com/Khamel83/argus/actions/runs/47691525835)).
- Glama 1.9.0 is deferred by Omar. Steps are in [TODO](TODO.md).

## Next

- Read the promotion result for #340 and for the cleanup merge:
  `gh run list -R Khamel83/argus -w docker-publish.yml -L 3`.
  If a run times out at CPU admission, run it again later:
  `gh workflow run docker-publish.yml -R Khamel83/argus --ref main`.
- Then compare the live API with `current.json` and `known-good.json`.
