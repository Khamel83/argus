# Releasing Argus

The repository version and the published package version are separate until a release is published.

See the [verified status](STATUS.md) for published versions and the production checkpoint.

## Version files

Keep these in sync for every release:

- `pyproject.toml` — `[project].version`
- `argus/__init__.py` — `__version__`
- `argus/api/main.py` — FastAPI app version
- `glama.json` — catalog `version`
- `server.json` — top-level `version`
- `server.json` — `packages[0].version`
- `uv.lock` — editable `argus-search` package version
- `CHANGELOG.md` — release section

The release contract script checks version alignment and MCP metadata.
Regenerate the provider fixture attestations with each new package version.

## Preflight

```bash
uv lock
mise run env-sync
mise exec -- uv run --frozen python scripts/generate_provider_fixture_attestations.py --release-revision "argus-${VERSION}"
mise run fixture-check
mise exec -- uv run --frozen python scripts/verify_release_contract.py
uv build
```

Set `VERSION` to the intended package version. Install the wheel in an
isolated environment. Check the CLI version and run MCP initialize and
tools/list using inert authority settings. Let GitHub CI run the full suite.

## Publish

After the approved release PR merges and GitHub CI passes, refresh the
default branch and use the exact merged source to create the public release.

```bash
gh release create "v${VERSION}" --target "${MERGED_SHA}" --title "Argus ${VERSION}" --notes-file "${NOTES_FILE}"
```

[Publish](https://github.com/Khamel83/argus/actions/workflows/publish.yml)
builds the package, uploads to PyPI, and then publishes the MCP Registry entry
via GitHub OIDC. If PyPI succeeds and Registry publishing fails, retry the
failed job. A tag by itself builds the container and the published GitHub
release triggers the package workflow.

| Surface | Verification |
|---|---|
| GitHub | Release tag resolves to the reviewed source. |
| PyPI | The exact version has a wheel and source archive. Install the wheel in a clean environment. |
| MCP Registry | Read back the exact version, authority inputs, and validated launch command. |
| GHCR | Read back the immutable image digest for the release source. |
| Homelab | Compare the authenticated runtime and current and known-good receipts after the soak. |
| Glama | Run native discovery against the release source and read back the catalog release. |

Use the checked [Glama build spec](../deploy/glama-build-spec.json) and
[Glama startup procedure](https://github.com/Khamel83/argus/blob/archive/2026-12-06-before-cleanup/docs/evidence/2026-10-22-glama-startup-repair.md).
Publish the native catalog result after the build and discovery pass.

## Immutable homelab promotion

The complete operator procedure and recovery checkpoints live in the
[canonical production operations guide](operations.md).

The homelab runs the **container image**, not the PyPI package. A push to
`main`, a `v*` tag, or a manual dispatch builds one
`ghcr.io/khamel83/argus:sha-<commit>` image. Buildx publishes OCI provenance
and SBOM attestations. The workflow records the returned manifest digest and
passes that exact digest to the homelab promoter; the production candidate is
never rebuilt or resolved through a mutable tag.

Only a `main`-branch run may enter the protected production environment. Tag
runs build and retain immutable release evidence but do not deploy.

Configure a protected GitHub environment named `production` with required
reviewer protection and these secrets:

- `TS_OAUTH_CLIENT_ID`
- `TS_OAUTH_SECRET`
- `DEPLOY_SSH_PRIVATE_KEY`
- `DEPLOY_KNOWN_HOSTS`

The Tailscale OAuth client may create only `tag:argus-deployer` nodes. Tailnet
ACLs allow that tag to reach only TCP/22 on `homelab-ts`. The SSH public key is
installed with the forced command printed by the Homelab repository's
`sudo scripts/install-argus-promoter.sh --public-key-file <path>` command.
Actions verifies the pinned host key from `DEPLOY_KNOWN_HOSTS`; it does not use
an OCI jump host or disable host-key verification.

Trigger a build and promotion request manually:

```bash
gh workflow run docker-publish.yml --ref main
```

The request remains provisional until the isolated candidate gates, production
digest and runtime-identity checks, and a 1,800-second soak pass. A blocking
post-cutover failure restores the recorded previous compatible digest and
reruns the production proof. Requested, current, previous, known-good, and
timestamped receipts live outside Argus containers under
`/mnt/fast-storage/appdata/hestia-repo-state/status/argus-promotion`.

**Caution — `[skip ci]` skips deploys.** A commit whose message contains
`[skip ci]` skips *all* workflows, including build/publish/deploy. Reserve it for
non-deployable commits (e.g. docs-only). A stretch of deployable merges tagged
`[skip ci]` silently leaves the homelab on a stale image (this happened for ~12
commits before 2026-07-23).
