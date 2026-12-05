"""
Argus CLI — command-line interface to the search broker.
"""

import json
import os
import sys
from pathlib import Path

import click

from argus import __version__
from argus.cli.display import _STATUS_DISPLAY, _run, emit_json, print_workflow_result
from argus.cli.mcp_init import mcp_init
from argus.cli.cookie_commands import cookies as cookie_group
from argus.cli.budget_commands import budgets, check_balances, set_balance
from argus.logging import get_logger

logger = get_logger("cli")


@click.group()
@click.version_option(version=__version__, prog_name="argus")
def cli():
    """Argus — standalone search broker."""
    pass


@cli.command()
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def paths(as_json):
    """Show the resolved Argus runtime storage paths."""
    from argus.corpus import describe_corpus_paths

    payload = describe_corpus_paths()
    if as_json:
        emit_json(payload)
        return

    click.echo("Argus data paths:")
    for key, value in payload.items():
        click.echo(f"  {key}: {value}")


@cli.command()
@click.option("--query", "-q", required=True, help="Search query")
@click.option("--mode", "-m", default="discovery", type=click.Choice(["recovery", "discovery", "grounding", "research"]),
              help="recovery (find dead URLs), discovery (general search), grounding (fact-checking), research (deep multi-provider)")
@click.option("--max-results", "-n", default=10, help="Max results")
@click.option("--providers", "-p", multiple=False, help="Override providers (comma-separated)")
@click.option("--session", "-s", default=None, help="Session ID for multi-turn context")
@click.option("--attribution", is_flag=True, help="Show per-provider Shapley attribution for each result's score")
@click.option("--free", "free_only", is_flag=True, help="Only use free (tier 0) providers: SearXNG, DuckDuckGo, Yahoo, GitHub, WolframAlpha")
@click.option("--caller", default="cli", help="Caller identifier for attribution (e.g. project name)")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def search(query, mode, max_results, providers, as_json, session, attribution, free_only, caller):
    """Execute a search query.

    Modes:
      recovery    Find a moved or dead URL by title/domain hints
      discovery   General web search across all available providers
      grounding   Fact-checking and finding authoritative sources
      research    Deep multi-provider search for research tasks
    """
    from argus.broker.router import create_broker
    from argus.models import ProviderName, SearchMode, SearchQuery

    broker = create_broker()
    override = [ProviderName(item.strip()) for item in providers.split(",")] if providers else None
    q = SearchQuery(query=query, mode=SearchMode(mode), max_results=max_results, providers=override, free_only=free_only, caller=caller)

    if session:
        resp, sid = _run(
            broker.search_with_session(
                q,
                session_id=session,
                compute_attribution=attribution,
            )
        )
        session_id = sid
    else:
        resp = _run(broker.search(q, compute_attribution=attribution))
        session_id = None

    if as_json:
        data = {
            "query": resp.query,
            "mode": resp.mode.value,
            "results": [
                {
                    "url": r.url,
                    "title": r.title,
                    "snippet": r.snippet,
                    "provider": r.provider.value if r.provider else None,
                    "score": r.score,
                    "score_attribution": r.score_attribution if attribution else None,
                    "egress": r.metadata.get("egress") if r.metadata else None,
                    "machine": r.metadata.get("machine") if r.metadata else None,
                }
                for r in resp.results
            ],
            "total_results": resp.total_results,
            "cached": resp.cached,
            "run_id": resp.search_run_id,
        }
        if session_id:
            data["session_id"] = session_id
        click.echo(json.dumps(data, indent=2))
    else:
        click.echo(f"Query: {resp.query}")
        click.echo(f"Mode: {resp.mode.value} | Results: {resp.total_results} | Cached: {resp.cached}")
        click.echo(f"Run ID: {resp.search_run_id}")
        if session_id:
            click.echo(f"Session: {session_id}")
        click.echo()
        for i, r in enumerate(resp.results, 1):
            provider = f" [{r.provider.value}]" if r.provider else ""
            click.echo(f"  {i}. {r.title}{provider}")
            click.echo(f"     {r.url}")
            if r.snippet:
                click.echo(f"     {r.snippet[:120]}")
            if attribution and r.score_attribution:
                parts = "  ".join(
                    f"{p}: {v:.4f}"
                    for p, v in sorted(r.score_attribution.items(), key=lambda x: -x[1])
                )
                click.echo(f"     score: {r.score:.4f}  [{parts}]")
            click.echo()

        if resp.traces:
            click.echo("Provider traces:")
            for t in resp.traces:
                click.echo(f"  {t.provider.value}: {t.status} ({t.results_count} results, {t.latency_ms}ms)")
                if t.error:
                    click.echo(f"    Error: {t.error}")

        if resp.budget_warnings:
            click.echo("Budget warnings:")
            for w in resp.budget_warnings:
                click.echo(f"  {w}")


@cli.command()
@click.option("--url", "-u", required=True, help="URL to extract content from")
@click.option("--domain", "-d", help="Domain hint for authenticated extraction (e.g. nytimes.com)")
@click.option(
    "--mode",
    "-m",
    default="default",
    type=click.Choice(["default", "archive_ingest"]),
    help="Extraction mode: default or archive_ingest",
)
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def extract(url, domain, mode, as_json):
    """Extract clean text content from a URL."""
    from argus.extraction import extract_url

    result = _run(extract_url(url, domain=domain, mode=mode))

    if result.error:
        click.echo(f"Error: {result.error}", err=True)
        sys.exit(1)

    if as_json:
        data = {
            "url": result.url,
            "title": result.title,
            "text": result.text,
            "author": result.author,
            "date": result.date,
            "word_count": result.word_count,
            "extractor": result.extractor.value if result.extractor else None,
            "mode": mode,
            "egress": result.egress,
            "machine": result.machine,
            "source_type": result.source_type,
        }
        click.echo(json.dumps(data, indent=2))
    else:
        if result.title:
            click.echo(f"Title: {result.title}")
        if result.author:
            click.echo(f"Author: {result.author}")
        if result.date:
            click.echo(f"Date: {result.date}")
        click.echo(f"Words: {result.word_count} | Extractor: {result.extractor.value if result.extractor else 'unknown'}")
        click.echo()
        click.echo(result.text)


@cli.command(name="recover-article")
@click.option("--url", "-u", required=True, help="Dead or moved article URL")
@click.option("--title", "-t", default=None, help="Optional title hint")
@click.option("--domain", "-d", default=None, help="Optional domain hint")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def recover_article(url, title, domain, as_json):
    """Recover a dead article into a citation-backed local report."""
    from argus.broker.router import create_broker
    from argus.workflows import WorkflowService

    service = WorkflowService(create_broker())
    result = _run(service.recover_article(url=url, title=title, domain=domain))
    print_workflow_result(result, as_json)


@cli.command(name="recover-url")
@click.option("--url", "-u", required=True, help="URL to recover")
@click.option("--title", "-t", help="Optional title hint")
@click.option("--domain", "-d", help="Optional domain hint")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def recover_url(url, title, domain, as_json):
    """Recover a dead or moved URL."""
    from argus.broker.router import create_broker
    from argus.models import SearchMode, SearchQuery

    broker = create_broker()
    query_parts = [url]
    if title:
        query_parts.append(title)
    if domain:
        query_parts.append(domain)

    q = SearchQuery(query=" ".join(query_parts), mode=SearchMode.RECOVERY, max_results=10)
    resp = _run(broker.search(q))

    if as_json:
        data = {
            "url": url,
            "results": [
                {"url": r.url, "title": r.title, "snippet": r.snippet}
                for r in resp.results
            ],
        }
        click.echo(json.dumps(data, indent=2))
    else:
        click.echo(f"Recovery for: {url}")
        click.echo(f"Results: {resp.total_results}")
        for i, r in enumerate(resp.results, 1):
            click.echo(f"  {i}. {r.title}")
            click.echo(f"     {r.url}")


@cli.command(name="capture-site")
@click.option("--url", "-u", required=True, help="Site root or docs root URL")
@click.option("--soft-page-limit", default=75, type=int, help="Preferred page budget")
@click.option("--hard-page-limit", default=200, type=int, help="Maximum page budget")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def capture_site(url, soft_page_limit, hard_page_limit, as_json):
    """Capture the important parts of a site and summarize them with references."""
    from argus.broker.router import create_broker
    from argus.workflows import WorkflowService

    service = WorkflowService(create_broker())
    result = _run(
        service.capture_site(
            url=url,
            soft_page_limit=soft_page_limit,
            hard_page_limit=hard_page_limit,
        )
    )
    print_workflow_result(result, as_json)


@cli.command(name="build-research-pack")
@click.option("--topic", "-t", required=True, help="Topic or product to research")
@click.option("--official-url", default=None, help="Optional official docs URL")
@click.option("--max-research-pages", default=40, type=int, help="Max non-official research pages")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def build_research_pack(topic, official_url, max_research_pages, as_json):
    """Build a local pack with official docs plus external research."""
    from argus.broker.router import create_broker
    from argus.workflows import WorkflowService

    service = WorkflowService(create_broker())
    result = _run(
        service.build_research_pack(
            topic=topic,
            official_url=official_url,
            max_research_pages=max_research_pages,
        )
    )
    print_workflow_result(result, as_json)


@cli.command()
def health():
    """Show provider health status."""
    from argus.broker.router import create_broker
    from argus.models import ProviderName

    broker = create_broker()
    for pname in ProviderName:
        status = broker.get_provider_status(pname)
        effective = status["effective_status"]
        raw = effective if isinstance(effective, str) else effective.value
        click.echo(f"  {pname.value:12s} {_STATUS_DISPLAY.get(raw, raw)}")
    click.echo()
    all_health = broker.health_tracker.get_all_status()
    if all_health:
        click.echo("Health tracking:")
        for pname, info in all_health.items():
            click.echo(f"  {pname.value}: failures={info['consecutive_failures']} cooldown={info['in_cooldown']}")


cli.add_command(budgets)
cli.add_command(check_balances)
cli.add_command(set_balance)


@cli.command()
@click.option("--provider", "-p", required=True, help="Provider name")
@click.option("--query", "-q", default="argus", help="Test query")
def test_provider(provider, query):
    """Smoke-test a single provider."""
    from argus.broker.router import create_broker
    from argus.models import ProviderName, SearchMode, SearchQuery

    broker = create_broker()

    try:
        pname = ProviderName(provider)
    except ValueError:
        click.echo(f"Unknown provider: {provider}", err=True)
        sys.exit(1)

    prov = broker._providers.get(pname)
    if prov is None:
        click.echo(f"Provider not registered: {provider}", err=True)
        sys.exit(1)

    click.echo(f"Testing {pname.value}...")
    click.echo(f"  Available: {prov.is_available()}")
    click.echo(f"  Status: {_STATUS_DISPLAY.get(prov.status().value, prov.status().value)}")
    if not prov.is_available():
        click.echo("  Skipped: provider is not available")
        return

    q = SearchQuery(query=query, mode=SearchMode.DISCOVERY, max_results=3)
    results, trace = _run(prov.search(q))

    click.echo(f"  Trace: {trace.status} ({trace.results_count} results, {trace.latency_ms}ms)")
    if trace.error:
        click.echo(f"  Error: {trace.error}")
    for r in results[:3]:
        click.echo(f"    - {r.title}: {r.url}")


@cli.command()
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def doctor(as_json):
    """Diagnose your Argus setup: config, providers, connectivity, and MCP readiness."""
    from argus.broker.router import create_broker
    from argus.models import ProviderName

    broker = create_broker()
    checks = []

    # 1. Config loads
    try:
        from argus.config import get_config
        cfg = get_config()
        checks.append(("Config", True, f"env={cfg.env}, log={cfg.log_level}"))
    except Exception as e:
        checks.append(("Config", False, str(e)))

    # 2. Provider audit
    ready = 0
    needs_key = 0
    for pname in ProviderName:
        status = broker.get_provider_status(pname)
        raw = status["effective_status"]
        display = _STATUS_DISPLAY.get(raw if isinstance(raw, str) else raw.value, str(raw))
        if display == "OK" or display == "HEALTHY":
            ready += 1
        elif display == "MISSING KEY":
            needs_key += 1
    checks.append(("Providers", ready > 0, f"{ready} ready, {needs_key} need API keys"))

    # 3. SearXNG connectivity (HEAD request)
    try:
        import urllib.request
        import urllib.error
        cfg = get_config()
        if cfg.searxng.enabled:
            req = urllib.request.Request(cfg.searxng.base_url, method="HEAD")
            urllib.request.urlopen(req, timeout=5)
            checks.append(("SearXNG", True, f"reachable at {cfg.searxng.base_url}"))
        else:
            checks.append(("SearXNG", None, "disabled (enable in .env if you have Docker)"))
    except Exception:
        checks.append(("SearXNG", False, "not reachable — check Docker container"))

    # 4. DuckDuckGo probe
    try:
        from argus.providers.duckduckgo import DuckDuckGoProvider
        ddg = DuckDuckGoProvider()
        checks.append(("DuckDuckGo", ddg.is_available(), "available" if ddg.is_available() else "not available"))
    except Exception as e:
        checks.append(("DuckDuckGo", False, str(e)))

    # 5. MCP package
    try:
        import mcp.server.fastmcp  # noqa: F401
        checks.append(("MCP package", True, "installed"))
    except ImportError:
        checks.append(("MCP package", False, "pip install 'argus-search[mcp]'"))

    if as_json:
        emit_json({
            "checks": [{"name": n, "ok": ok, "detail": d} for n, ok, d in checks],
            "providers_ready": ready,
            "providers_need_keys": needs_key,
        })
        return

    # Human output
    all_pass = True
    for name, ok, detail in checks:
        if ok is None:
            icon = "-"
            status = "SKIP"
        elif ok:
            icon = "+"
            status = "OK"
        else:
            icon = "!"
            status = "FAIL"
            all_pass = False
        click.echo(f"  [{icon}] {name:15s} {status:5s} {detail}")
    click.echo()
    if all_pass:
        click.echo("Setup looks good. Run 'argus health' for detailed provider status.")
    else:
        click.echo("Some checks failed. See above for details.")
        if needs_key:
            click.echo(f"  {needs_key} providers need API keys — add them to .env or secrets vault.")


@cli.command()
@click.option("--host", "-h", default=None, help="Bind host (env: ARGUS_BIND_HOST, default: 127.0.0.1)")
@click.option("--port", "-p", default=None, type=int, help="Bind port (env: ARGUS_PORT, default: 8000)")
@click.option("--reload", is_flag=True, help="Auto-reload on code changes")
def serve(host, port, reload):
    """Start the Argus API server.

    Bind address resolves in this order: CLI flag → ARGUS_BIND_HOST env → 127.0.0.1.
    Set ARGUS_BIND_HOST=0.0.0.0 in .env (or the environment) to expose externally.
    """
    import os
    bind_host = host or os.environ.get("ARGUS_BIND_HOST", "127.0.0.1")
    bind_port = port or int(os.environ.get("ARGUS_PORT", "8000"))
    os.environ.setdefault("ARGUS_HOST", bind_host)
    os.environ.setdefault("ARGUS_PORT", str(bind_port))

    import uvicorn
    uvicorn.run("argus.api.main:app", host=bind_host, port=bind_port, reload=reload)


@cli.command()
@click.option("--bind", default=None, envvar="ARGUS_WORKER_BIND",
              help="Host:port to bind (default 0.0.0.0:8273)")
def worker(bind: str):
    """Start an Argus egress worker — minimal provider executor over HTTP."""
    import uvicorn
    from argus.worker.server import create_worker_app

    host, port = "0.0.0.0", 8273
    if bind:
        parts = bind.rsplit(":", 1)
        if len(parts) == 2:
            host, port = parts[0], int(parts[1])

    app = create_worker_app()
    uvicorn.run(app, host=host, port=port)


@cli.group()
def mcp():
    """Configure and run the Argus MCP server."""
    pass


@mcp.command(name="serve")
@click.option("--transport", "-t", default="stdio", type=click.Choice(["stdio", "sse", "streamable-http"]))
@click.option("--host", "-h", default="127.0.0.1", help="Host for SSE/streamable-http transport")
@click.option("--port", "-p", default=8001, help="Port for SSE/streamable-http transport")
def mcp_serve(transport, host, port):
    """Start MCP server. Use stdio for Claude/Cursor, sse or streamable-http for remote access."""
    try:
        from argus.mcp.server import serve_mcp
    except ImportError:
        raise SystemExit(
            "MCP extras not installed. Run: pip install 'argus-search[mcp]'"
        )
    serve_mcp(transport=transport, host=host, port=port)


mcp.add_command(mcp_init)


@mcp.command(name="check")
def mcp_check():
    """Validate MCP server setup: package, transport, and authentication."""
    from pathlib import Path

    checks = []

    # 1. MCP package
    try:
        import mcp.server.fastmcp  # noqa: F401
        checks.append(("MCP package", True, "installed"))
    except ImportError:
        checks.append(("MCP package", False, "pip install 'argus-search[mcp]'"))

    # 2. FastMCP Context (for progress notifications)
    try:
        from mcp.server.fastmcp import Context  # noqa: F401
        checks.append(("Progress notifications", True, "Context available"))
    except Exception:
        checks.append(("Progress notifications", False, "MCP version may not support Context"))

    # 3. Config file exists
    config_paths = [Path(".mcp.json"), Path.home() / ".claude.json"]
    config_found = [p for p in config_paths if p.exists()]
    has_argus = False
    for p in config_found:
        try:
            data = json.loads(p.read_text())
            if "mcpServers" in data and "argus" in data["mcpServers"]:
                has_argus = True
                break
        except Exception:
            pass
    checks.append(("MCP config file", has_argus, f"found in {p}" if has_argus else "run 'argus mcp init'"))

    # 4. API key for remote access
    from argus.auth import AuthConfig
    auth = AuthConfig.from_env()
    checks.append(("ARGUS_API_KEY (remote)", auth.has_caller_key(), "set" if auth.has_caller_key() else "needed for SSE/streamable-http transport"))

    # Report
    all_ok = True
    for name, ok, detail in checks:
        status = "OK" if ok else "MISSING"
        if not ok:
            all_ok = False
        click.echo(f"  {name:30s} {status:8s} {detail}")
    click.echo()
    if all_ok:
        click.echo("MCP setup is ready.")
    else:
        click.echo("Fix the issues above, then restart Claude Code.")


@cli.group()
def corpus():
    """Manage Argus corpus storage and legacy imports."""
    pass


@corpus.command(name="import-docs-cache")
@click.option("--source", "-s", required=True, type=click.Path(exists=True), help="Path to legacy docs-cache root")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def import_docs_cache(source, as_json):
    """Import a legacy docs-cache tree into Argus-owned storage."""
    from argus.broker.router import create_broker
    from argus.workflows import WorkflowService

    service = WorkflowService(create_broker())
    payload = service.import_legacy_docs_cache(source)
    if as_json:
        emit_json(payload)
        return
    click.echo("Imported legacy docs-cache:")
    for key, value in payload.items():
        click.echo(f"  {key}: {value}")


cli.add_command(cookie_group)
