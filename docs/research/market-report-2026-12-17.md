# Market report, December 17, 2026: argus

## What it is

Argus is a self-hosted web retrieval tool for AI agents and scripts. It does three jobs. It searches across several providers with routing and spending limits. It extracts readable text with HTTP, a policy-controlled browser, or an archived copy. It recovers moved pages and saves sources in research packs. It ships as a Python package, a server, and an MCP server.

## Current state

Open issues on December 17, 2026: 11 at the start of the review.

- 6 were duplicates of newer Dependabot follow-up issues. They are now closed.
- 4 are Dependabot follow-ups for closed pull requests (an `mcp` bump, a GitHub Actions group, a Docker group, and `lxml`). The work did not land. They stay open.
- 1 is a weekly audit issue with two findings. One is a real bug: `extract_domain` uses `lstrip("www.")`, which strips any leading `w` or `.` character. The same pattern appears in two other places. The other finding is stale text in a generated block of CONTEXT.md. This issue now carries the `auto` label.

Open pull requests: none. Release 1.9.0 is live. Recent work was a repository cleanup (deploy layout, old plans and research removed, records compacted). The TODO list holds release, extraction, spend-reliability and host-owned items. Some need the owner.

## What similar tools and projects do

Vendor comparisons in 2026 are mostly written by the vendors, so treat their rankings as directional. They agree on the broad picture ([Brave comparison](https://brave.com/learn/best-search-api-2026), [Firecrawl guide](https://www.firecrawl.dev/blog/best-search-tools-for-agents.md), [Parallel comparison](https://parallel.ai/articles/the-honest-2026-comparison-web-search-apis-for-ai-agents.md)):

- Brave offers an independent index, and its free API plan has ended. Cost control matters more now.
- Tavily sells answers with citations, billed in credits.
- Exa focuses on semantic search.
- Firecrawl is strong at extraction more than link search.
- SearXNG is the free, self-hosted metasearch option.
- Neutral numbers are rare. The Artificial Analysis search index is the best-known independent source.

Argus is a broker over many of these providers. Its closest peers are metasearch tools and agent gateways. Its distinct parts are spend limits, recovery of dead pages, and saved research packs.

## What could be done better

Ranked by value for effort.

1. Fix the `lstrip("www.")` bug in three places (broker dedupe, site acquisition, workflow service). Effort: small. Value: high. Wrong domains corrupt dedupe and policy decisions.
2. Settle the Dependabot backlog. Merge one `mcp` bump and one Actions bump per week, and stop duplicate follow-up issues. Effort: small. Value: medium. The `mcp` pin is behind by a minor series.
3. Remove the stale generated block in CONTEXT.md. Effort: small. Value: low, but it misleads agents.
4. Publish a small public benchmark. Run a fixed query set across providers and record quality, cost and latency. Effort: medium. Value: high. Routing rules are only as good as the evidence behind them, and independent numbers are scarce.
5. Close the spend-reliability items (ARG-QS-03 to 05) with provider evidence. Effort: medium. Value: high for a tool that spends money.
6. Verify live retrieval of the calendar feed parser in production. Effort: small. Value: medium.
7. Cache extractions by an indexed URL identity column. Effort: medium. Value: low, and the owner set it as low priority.

## Reuse instead of build

- Extraction: trafilatura and Crawl4AI cover readable-text extraction and browser crawling. Argus already lists both. Keep the extractor behind one interface so a better upstream can replace it.
- Self-hosted fallback search: SearXNG is already a provider type. Prefer it as the free tier instead of adding more custom scrapers.
- Dependency updates: keep Dependabot grouped and let the existing auto-merge flow handle green PRs, instead of custom follow-up logic.
- Domain parsing: use the standard `str.removeprefix`, or a public-suffix library such as `tldextract`, instead of hand-written string handling.
- Page recovery: archive services (Wayback Machine) are the standard fallback. Keep it as a provider, not a bespoke crawler.
