# TODO

Open work only. Finished work and older checkpoints are in
[history](docs/history/README.md).

## Release and catalogs

- [ ] Glama 1.9.0 (deferred by Omar, December 6, 2026). Run the native
  [Glama build test](https://glama.ai/mcp/servers/Khamel83/argus/admin/dockerfile)
  from release source and publish 1.9.0. Local frozen setup and discovery
  pass. The test needs a maintainer browser connection.
- [ ] Make Homelab promotions pass CPU admission without a manual retry.
  The November 18 runs exited 78 and the December 5–6 runs timed out at
  admission under Homelab CPU pressure.

## Extraction

- [ ] Verify live LAUSD `.ics` feed retrieval. The parser
  ([#329](https://github.com/Khamel83/argus/pull/329)) is in production.
- [ ] Indexed URL identity column for the accepted-extraction cache read.
  Owner decision: PR only, no production schema change. Low priority.

## Reliability and spend (ARG-QS)

- [ ] ARG-QS-03: keep the Brave uncertain parse-error attempt until the
  provider settles it. Keep expired observations apart from failures, and
  budget estimates apart from balances. Reconcile uncertain charges only with
  provider evidence.
- [ ] ARG-QS-04: publish derived registry evidence. Qualify a fresh
  disposable restore and ordinary producer and reader observations.
- [ ] ARG-QS-05: qualify the scorecard admission guard during real scorecard
  activity, with exact resource cleanup.

## Homelab-owned

- [ ] Tavily credential observation (H26): protected source binding,
  credential-free reader acceptance, health-log admission, and notification
  evidence. [Contract](docs/operations/tavily-credential-observation.md).

<!-- janitor:begin:todo -->
The project-owned task list in this TODO.md is authoritative. Janitor does not duplicate its checkboxes.
<!-- janitor:end:todo -->
