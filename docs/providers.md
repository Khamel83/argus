# Providers and Extractors

This page is a fuller reference for the search providers and content extractors
behind Argus. For the short version with budgets and signup links see the
**Providers** section of [../README.md](../README.md).

The tables below describe package defaults and provider contracts. They do not
claim that every provider is currently admitted in production. Production
readiness additionally requires truthful non-secret credential-version and
account-scope bindings, finite budgets where required, and approved evidence.
See the [current production matrix](STATUS.md) for live provider state.

## Search providers

Search providers live in `argus/providers/` and each implements `BaseProvider`.
The default planner in `argus/broker/policies.py` prefers tier 0, then
tier 1, then tier 3. Alternate configured routing policies can change that order.

| Tier | Provider | Module | Default | Notes |
|------|----------|--------|---------|-------|
| 0 (free, no key) | DuckDuckGo | `duckduckgo.py` | Enabled | Scraped via `ddgs`. Rate-limited under heavy use. |
| 0 (free, no key) | Yahoo | `yahoo.py` | Enabled | Scraped HTML. Fragile — auto-skipped when broken. |
| 0 (free, self-hosted) | SearXNG | `searxng.py` | **Disabled** | Run separately. Enable with `ARGUS_SEARXNG_ENABLED=true` and set `ARGUS_SEARXNG_BASE_URL`. |
| 0 (free API) | GitHub | `github.py` | Enabled | Higher rate limit with `ARGUS_GITHUB_API_KEY`. |
| 0 (free API, computed) | WolframAlpha | `wolfram.py` | Disabled | Returns computed answers (math, conversions). Only active in `grounding` and `research` modes. |
| 1 (monthly recurring) | Brave | `brave.py` | Disabled | 2,000 free queries/month. |
| 1 (monthly recurring) | Tavily | `tavily.py` | Disabled | 1,000 free queries/month. |
| 1 (monthly recurring) | Exa | `exa.py` | Disabled | 1,000 free queries/month. |
| 1 (monthly recurring) | Linkup | `linkup.py` | Disabled | 1,000 free queries/month. |
| 1 (monthly recurring) | Parallel AI | `parallel.py` | Disabled | $5 monthly credit with card on file, up to 5,000 searches/month. |
| 3 (one-time credit) | Serper | `serper.py` | Disabled | 2,500 lifetime credits. |
| 3 (one-time credit) | You.com | `you.py` | Disabled | $20 lifetime credit. |
| 3 (one-time credit) | Valyu | `valyu.py` | Disabled | $10 lifetime credit. USD budget tracking. |
| 3 (one-time credit) | SearchAPI | `searchapi.py` | Disabled | Paid only. |

Use the table to identify Argus budget tiers. Confirm terms and capacity
with each provider. Optional credentialed providers require their key and
enable setting. Production also checks registration fingerprints, account
scope, budgets, and approved evidence before dispatch.

### Adding a provider

See [../CONTRIBUTING.md](../CONTRIBUTING.md#adding-a-search-provider).

## Content extractors

The extraction pipeline uses three tiers. HTTP acquisition parses HTML with
Trafilatura. The browser tier renders JavaScript under the current network
policy. The archive tier looks up existing copies in Wayback and archive.is.
Each tier uses the same quality check. An archive result replaces a
quality-passed live result only if the archive is complete and longer.

A `text/calendar` response, or a URL whose path ends in `.ics` or has an
`ical` segment, is a calendar feed. Argus parses that feed and returns the
events (`summary`, `start`, `end`, `location`, `uid`) and rendered text. The
HTTP v1 field is `events`; HTTP and structured MCP v2 use `result.events`.
On an `ARGUS_PUBLIC_BROWSER_DOMAINS` host, Argus reads the feed with a
same-origin fetch inside the admitted browser after that browser has passed
the origin challenge.

Authenticated and residential acquisition follow their existing policies.
The default mode tries eligible external extractors before archive lookup.
The `archive_ingest` mode tries archives first. YouTube and supported share
links use their own acquisition paths.

| Stage | Policy and implementations |
|---|---|
| HTTP | Trafilatura is the primary HTML parser. Authorized cookies and residential egress follow their configured policies. |
| Browser | Guarded Playwright Chromium renders eligible origins. Headed public-browser acquisition requires an allow-listed host. |
| Archive | Wayback Machine and archive.is can recover text when the live page fails or is incomplete. URL recovery separately checks candidate links and may consult Archive.ph. |

The standalone path can use the optional Crawl4AI extractor or the
Obscura subprocess. The production browser follows the Chromium and
egress policy. Evidence mode skips Jina, Valyu Contents, and Firecrawl
before dispatch. You.com Contents requires the enable setting, a key,
and an admitted durable spend reservation. Existing optional adapters
remain available where the selected execution policy permits them.

### Completeness assessment

After every successful step, `completeness.py` scores five signals — trailing
ellipsis, feed truncation markers, mid-sentence endings, abrupt final
paragraphs, and suspicious round word counts — and returns `is_complete`,
`completeness_confidence`, and `truncation_type` alongside the text. When
confidence is ≥ 85%, Argus continues trying the next extractor rather than
returning a partial result.

Callers that already have text (e.g. RSS feed items) can call
`POST /api/assess-content` to check completeness without triggering an
extraction.

### Adaptive Domain Memory

`domain_memory.py` records, per domain, whether datacenter extraction has been
failing. Subsequent extractions for that domain skip ahead to a residential
worker, saving the failure cost. See [../CONTEXT.md](../CONTEXT.md) for details.

### SSRF and rate limiting

`ssrf.py` blocks private IP ranges (10.x, 172.16-31.x, 192.168.x, 127.x, ::1)
before any HTTP call. `rate_limit.py` enforces 10 requests/minute per domain.

## Bounded production validation

Use the authenticated authority endpoint `POST /api/admin/test-provider` with
the **admin credential** for an explicitly authorized live check. Set `live: true`,
`max_results: 1`, the exact provider, one unique `idempotency_key`, and a
`durable_receipt` reference. The authority reserves the applicable budget, uses
that provider only, bypasses legacy cache reads and writes, and disables fallback.
The durable probe key prevents repetition; do not retry an uncertain outcome.
Read its ledger record instead.

Retain authority HTTP status, upstream HTTP status when observed, normalized
result count, bounded provider trace and provenance, spend/reservation changes,
provider-derived balance evidence when available, and the durable probe-result
record. Internal request credits are not provider USD balances. Key presence,
`available`, HTTP 200, and process readiness alone do not establish usable retrieval.
Admin probes are not user-visible captures and do not enqueue Maya delivery.
Validate that downstream boundary with one separate authorized real operation.

This one-result contract applies to the production HTTP diagnostic. The legacy
standalone CLI diagnostic is development-only and retains its three-result path.

The production socket transport owns HTTP request framing. It writes one
`Content-Length` from the encoded body bytes, including an empty POST body,
and rejects caller-supplied `Content-Length` or `Transfer-Encoding`. Adapter
HTTPX mocks do not test this wire path; the socket framing regressions do.
A missing framing header previously caused POST providers to reject bodies
with HTTP 400/411. Preserve those failed receipts when fixing the transport;
never rewrite them as successful provider validations.

Authorized probe spend records use the validated baked source SHA when it is
available. A package version or operator label is not a source identity. Older
rows with `unknown-release` remain historical; an external image/manifest check
is separate evidence and does not change their native binding.
