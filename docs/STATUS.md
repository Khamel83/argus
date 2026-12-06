# Argus status

## December 6, 2026 — Argus 1.9.0 distribution

[GitHub v1.9.0](https://github.com/Khamel83/argus/releases/tag/v1.9.0)
points to source `6ea5a75`. [PyPI](https://pypi.org/project/argus-search/1.9.0/)
serves the wheel and source archive. The
[MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers/io.github.Khamel83%2Fargus/versions/1.9.0)
lists 1.9.0 as latest. A clean PyPI installation started with the Registry
arguments and listed all 15 production MCP tools using inert authority settings.
[Release CI](https://github.com/Khamel83/argus/actions/runs/47636722188) passed
3,206 tests with 33 skips on each Python lane. The PostgreSQL lane passed 324.

GHCR serves the verified production candidate
`sha256:cb66ab18e26fc29c76ccbb9493ca535359f9838489ea673bb4af99ae518572a2`.
Homelab reports Argus 1.9.0 from source `6ea5a75` at 11:07 AM PT. The authenticated API, both healthy containers, current, and known-good agreed after the soak. A free-only MCP extraction of PEP 257 returned 1,509 words. Omar approved a temporary 98% scorecard CPU limit. The original 70% limit was restored and its checksum verified at 10:32 AM PT. [Promotion attempt 3](https://github.com/Khamel83/argus/actions/runs/47637032459/attempts/3).
Glama's hosted catalog build and release are separate from the MCP Registry.
The frozen Glama install and discovery passed locally. The native catalog
build and release are deferred.

## December 6, 2026 — verified production checkpoint

The refactored authority and calendar-feed support reached Homelab at
source `2fc2b82`. Live, current, and known-good agreed after the 30-minute
soak. One free-only MCP extraction of PEP 257 returned 1,509 words.
Readiness was ready and degraded. Live LAUSD calendar retrieval remains
unverified. See the [deployment evidence](https://reports.khamel.com/argus/bed-2026-12-06/)
and [calendar source](https://github.com/Khamel83/argus/pull/329).

## Earlier evidence

### November 8, 2026

Sourcebd7dded9/imagec9275a40 passed the guarded new-digest promotion and full
1,800-second soak; current/known-good and live identity/200 verified. Hosted
run42187925242 attempt3 SUCCESS. ARG-QS-02 is complete; provider uncertainty,
restore/ordinary-reader and broader monitoring acceptance remain independent.
[Evidence](https://github.com/Khamel83/argus/issues/151#issuecomment-6728505607).

### November 5, 2026

### Verified release and approved follow-up

Source `0e3821ed7edb0da26ca2815e71abf942279f8da5` is deployed as immutable
image `sha256:355468dacd6b9af4ae16c3c3d39d46e6b4a8ae8573c96b3589d6974633ed4188`.
API/MCP health, the mandatory1,800-second soak, fresh discovery and completed
gateway workflow/report publication were independently verified November5.
The green promotion rerun was idempotent after an operator promotion; it does
not prove automatic fresh-image admission. Readiness remains degraded.

Owner approved Quickstrike ARG-QS-01–05: records reconciliation, exact-source
release handoff, authoritative spend evidence, recovery registry evidence and
five-second monitoring qualification against the existing single admission
guard. Source repairs and fresh release proof remain pending. Browser148 and
parked cleanup232 are excluded; the October31 archive remains inactive.

The current ledger has one uncertain Brave parse-error attempt. Its actual
charge has no authoritative settlement; preserve that hold. Other configured
monthly providers have no uncertain ledger charge in the readback, but budget
estimates do not establish upstream account balances. Expired health and
reachability observations remain unknown. No new provider canary was run.

Recovery's source registry covers45 production tables plus Alembic's owned
version table in the frozen catalog. Prepared code derives completeness during
the disposable restore; it does not attest schema compatibility or rollback
approval. Installation and fresh restore evidence are still pending.

## September 29 release checkpoint (historical)

### Release checkpoint

Guarded production promotion completed its 1,800-second soak at 08:00 UTC.
Both current and known-good records identify source
`e8f36cfea3552a952479b335f964618f89f4fd42`, image
`ghcr.io/khamel83/argus@sha256:c8853fbe0d95d44f52bf68b0f5e579013c89bb07d722effa0abbe14e7f2df7df`,
and release receipt SHA-256
`1d785cf208e31f766793cddbbdc5fc6b671b73826851f506f3bd0958b812fa51`.
API and MCP containers are healthy on that digest. Live `/api/ready` returns
`ready=true`, `status=degraded`, and the exact source SHA. A supervised OCI
Janitor operation archived a healthy observation with valid source identity;
a later natural scheduled receipt remains to be checked. The fresh shared
PostgreSQL backup and disposable Argus/Atlas restore passed before promotion;
a second post-cutover backup and restore passed and published a generic job
receipt. The Homelab dated promotion receipt has the gate and receipt detail.

## September 7 provider and capability evidence (historical)

Core HTTP/MCP access, extraction and Maya capture are usable in the sampled
paths. Full provider readiness is not established. The corrected image is
loaded and healthy. The 1,800-second soak passed; current and known-good
records name the corrected image. Valyu is disabled after its account rejection.

- Source: `8c9dad1356517cd01c714da84401aaed9242cc54`; package 1.6.4.
- Image: `ghcr.io/khamel83/argus@sha256:0536b56458b6b64592c6625a326d14a1d895e5561cdb10334788be875ac78812`.
- Release receipt SHA256: `9184554e2206dde22763ca1e4014e6ca00f94f81a312ac3e9dd74e990302f589`.
- PR136 required CI passed: Python 3.11/3.12/3.13, PostgreSQL-ledger,
  production-config, scorecard, freshness and image-build. Final local suite:
  **2,916 passed, 47 skipped, 4 warnings**. Independent review passed.
- Production Python 3.12.3; local development 3.12.13; package floor 3.11.
- PostgreSQL head 0011_extraction_spend_scope; runtime role cannot CREATE
  schema objects. Real disposable migration/no-drift and canonical restore
  checks passed; current recovery observation is healthy.

## Provider evidence

Every configured credential received one bounded authenticated authority
canary, with max_results=1, one key, no pagination and no retry. All thirteen
attempted providers have durable authorization/spend records. SearchAPI has
no key and was not called. Amounts below are Argus request-accounting units,
except Valyu's USD ceiling; provider-issued balances remain unknown.

| Provider | Last observed upstream outcome | Results | Accounting / limitation |
|---|---|---:|---|
| SearXNG |200 |1 |Settled zero monetary charge; bridge image sample |
| DuckDuckGo |Guarded policy block |0 |Zero charge; public-policy repair tested, not re-probed |
| Yahoo |200 |1 |Settled zero monetary charge; bridge image sample |
| GitHub |200 |1 |Settled zero monetary charge; bridge image sample |
| Brave |200 |1 |One request unit settled; bridge image sample |
| Tavily |400 |0 |One unit uncertain; POST framing fixed afterward, not re-probed |
| Exa |400 |0 |One unit uncertain; POST framing fixed afterward, not re-probed |
| Linkup |400 |0 |One unit uncertain; POST framing fixed afterward, not re-probed |
| Parallel |411 |0 |Approved primary account; one unit uncertain; framing fixed afterward |
| Serper |403 |0 |Access rejected on corrected image; cause not established; one unit uncertain |
| You.com |200 |1 |One request unit settled; bridge image sample |
| WolframAlpha |200;2+2=4 |1 |Zero monetary charge; provider quota balance not returned |
| Valyu |402 |0 |Blocked by account; USD0.0015 reservation uncertain; no billing mutation |
| SearchAPI |Unconfigured |0 |No key, registration or request |

“Bridge image” means source d1e5594/image 45c56b8, immediately before the
corrected 8c9dad1/0536b564 image. Those receipts are retained as samples, not
silently relabeled as post-repair validations. All nine supplied credentials
are registered and their runtime values match the private vault. Registration
and enablement do not prove authentication or retrieval. The full private
matrix records enablement, keys, attempts, receipts and consumer effects.

## User operation and remaining limits

Authenticated MCP initialization, tool discovery and an HTTP-authority health
tool succeeded both inside MCP and from the Mac through Tailscale TLS.
Unauthenticated MCP returned 401. The MCP container has no provider credentials
or database URL. These read-only checks made no provider request.

One fresh free-only PEP 257 extraction returned 1,509 words, quality_passed=true,
is_complete=true and a durable PostgreSQL receipt. Maya acknowledged its
single-page capture in one attempt. This proves capture ingestion; it does
not prove later embedding or memory use. The fifteen-second Maya observation
has expired while its durable acknowledgment remains valid.

Two evidence defects remain explicit: this extraction's native release field
is unknown-release (the actual image was separately checked), and its returned
URL was shortened to the PEP site root. Neither field was rewritten. New
provider-probe release binding is fixed and verified for Serper/Valyu; the
extraction configuration/binding gap remains a follow-up.

External browser access remains unsupported without a real browser-network
attestation. Production rejects it before dispatch. The isolated browser
startup result is not external browsing proof. Readiness remains degraded,
not fully healthy. See [TODO.md](../TODO.md) for bounded remaining work.

The replacement audit judgment is **75/100**, up 21 from the historical 54/100:
security 15, live core 12, data/recovery 16, tooling 17, operational wiring 15
(each out of 20). This is an evidence-based editorial assessment, not an SLA
or a numerical guarantee. Full private evidence remains in argus-ops.
