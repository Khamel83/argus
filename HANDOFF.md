# Handoff

Older checkpoints are in [history](docs/history/README.md).

## Repository cleanup — December 6, 2026

- The cleanup is split into four PRs so each diff stays reviewable
  (the single PR #341 was too large; follow-up issue #342):
  1. `cleanup/1-deploy-layout`: move `Caddyfile` and the systemd units under
     `deploy/`; remove retired Mac launchd files, `LLM-OVERVIEW.md`,
     `repomix.config.json`, and the stale `mcp-lock.json`.
  2. `cleanup/2-remove-agent-plans`: remove `docs/superpowers/`,
     `.superpowers/`, and `thoughts/`.
  3. `cleanup/3-remove-old-docs`: remove old research, evidence, roadmaps,
     and plans; rewrite the docs index.
  4. `cleanup/4-compact-records` (this change): compact TODO, CONTEXT, and
     this file. Exact prior bytes are in `docs/history/` with SHA256 values.
- Way back: tag `archive/2026-12-06-before-cleanup` (`349ee52`) keeps every
  removed file. Restore steps are in [history](docs/history/README.md).
- Release effect: PR 1 changes non-doc files, so its merge starts a Homelab
  promotion. The Dockerfile reads none of those files, so the image content
  does not change.

## Production

- Release 1.9.0 (source `6ea5a75`) is on GitHub, PyPI, the MCP Registry,
  and Homelab. The README quickstart ([#340](https://github.com/Khamel83/argus/pull/340))
  promotion failed at scorecard admission at 11:45 AM PT on December 6
  ([run](https://github.com/Khamel83/argus/actions/runs/47691525835)).
  Production stays on 1.9.0; the README is the only change.
- Glama 1.9.0 is deferred by Omar. Steps are in [TODO](TODO.md).

## Next

- Read the promotion result for #340 and for the cleanup merge:
  `gh run list -R Khamel83/argus -w docker-publish.yml -L 3`.
  If a run times out at CPU admission, run it again later:
  `gh workflow run docker-publish.yml -R Khamel83/argus --ref main`.
- Then compare the live API with `current.json` and `known-good.json`.
