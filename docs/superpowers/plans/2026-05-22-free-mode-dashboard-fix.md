# Free Mode + Dashboard Call Count Fix Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a `free_only` flag to constrain searches to tier-0 providers, and fix the dashboard "Calls" column to exclude skipped providers.

**Architecture:** `free_only` is a field on `SearchQuery` that gates execution in `ProviderExecutor` before budget/health checks. The dashboard fix is a one-line SQL predicate change plus a template header rename. Both features are independent; tasks can be done in any order.

**Tech Stack:** Python 3.12, dataclasses, Click, FastAPI, Jinja2, SQLite, MCP/FastMCP. Run tests with `uv run pytest`.

---

## File Map

| File | Change |
|------|--------|
| `argus/models.py` | Add `free_only: bool = False` to `SearchQuery` dataclass |
| `argus/broker/execution.py` | Gate on `query.free_only and tier > 0` before budget checks |
| `argus/cli/main.py` | Add `--free` flag to `search` command |
| `argus/mcp/server.py` | Add `free_only: bool = False` to `search_web` tool; pass to `mcp_tools.search_web` |
| `argus/mcp/tools.py` | Add `free_only` param to `search_web`; set on `SearchQuery` |
| `argus/api/usage.py` | Add `AND status != 'skipped'` to `get_provider_activity` WHERE clause |
| `argus/api/templates/dashboard.html` | Rename column header "Calls" → "Attempted" |
| `tests/test_broker.py` | New tests: `free_only` field default, gate skips paid providers |
| `tests/test_cli.py` | New test: `--free` flag sets `free_only=True` on `SearchQuery` |
| `tests/test_dashboard.py` | New tests: skipped rows excluded; "Attempted" header rendered |

---

## Task 1: Add `free_only` to `SearchQuery`

**Files:**
- Modify: `argus/models.py:49-56`
- Test: `tests/test_broker.py`

- [ ] **Step 1: Write the failing test**

Add to `tests/test_broker.py` after the existing `TestBudgets` class:

```python
class TestFreeOnly:
    def test_search_query_free_only_defaults_false(self):
        from argus.models import SearchQuery
        q = SearchQuery(query="test")
        assert q.free_only is False

    def test_search_query_free_only_can_be_set(self):
        from argus.models import SearchQuery
        q = SearchQuery(query="test", free_only=True)
        assert q.free_only is True
```

- [ ] **Step 2: Run test to verify it fails**

```bash
uv run pytest tests/test_broker.py::TestFreeOnly -v
```

Expected: `FAILED` — `TypeError: SearchQuery.__init__() got an unexpected keyword argument 'free_only'`

- [ ] **Step 3: Add the field to `SearchQuery`**

In `argus/models.py`, the `SearchQuery` dataclass currently ends at the `metadata` field. Add `free_only` before `metadata` (dataclass fields with defaults must come after fields without defaults, so place it after `providers`):

```python
@dataclass
class SearchQuery:
    """A search request from a caller."""
    query: str
    mode: SearchMode = SearchMode.DISCOVERY
    max_results: int = 10
    providers: Optional[List[ProviderName]] = None  # override routing policy
    free_only: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
uv run pytest tests/test_broker.py::TestFreeOnly -v
```

Expected: `PASSED`

- [ ] **Step 5: Run full test suite to confirm no regressions**

```bash
uv run pytest tests/ -v --tb=short -q
```

Expected: all previously passing tests still pass.

- [ ] **Step 6: Commit**

```bash
git add argus/models.py tests/test_broker.py
git commit -m "feat: add free_only field to SearchQuery"
```

---

## Task 2: Gate paid providers in `ProviderExecutor`

**Files:**
- Modify: `argus/broker/execution.py:103-114`
- Test: `tests/test_broker.py`

- [ ] **Step 1: Write the failing test**

Add these two tests inside `TestFreeOnly` (the class added in Task 1):

```python
    @pytest.mark.asyncio
    async def test_free_only_skips_paid_providers_even_when_results_insufficient(self, monkeypatch):
        """free_only=True must skip tier > 0 providers regardless of result count."""
        from argus.broker.budgets import BudgetTracker
        from argus.broker.execution import ProviderExecutor
        from argus.broker.health import HealthTracker

        free_provider = StubProvider(
            name=ProviderName.DUCKDUCKGO,
            results=[
                SearchResult(url="https://free.com/1", title="Free 1", snippet="ok", provider=ProviderName.DUCKDUCKGO)
            ],
        )
        paid_provider = StubProvider(
            name=ProviderName.BRAVE,
            results=[
                SearchResult(url="https://paid.com/1", title="Paid 1", snippet="ok", provider=ProviderName.BRAVE)
            ],
        )

        executor = ProviderExecutor(
            providers={ProviderName.DUCKDUCKGO: free_provider, ProviderName.BRAVE: paid_provider},
            health_tracker=HealthTracker(),
            budget_tracker=BudgetTracker(),
        )

        q = SearchQuery(query="test", free_only=True, max_results=10)
        outcome = await executor.execute(q, [ProviderName.DUCKDUCKGO, ProviderName.BRAVE])

        assert free_provider.calls == 1
        assert paid_provider.calls == 0
        assert any(
            t.provider == ProviderName.BRAVE and t.error == "free_only mode"
            for t in outcome.traces
        )

    @pytest.mark.asyncio
    async def test_free_only_false_does_not_gate_paid_providers(self, monkeypatch):
        """free_only=False (default) must not affect paid provider execution."""
        from argus.broker.budgets import BudgetTracker
        from argus.broker.execution import ProviderExecutor
        from argus.broker.health import HealthTracker

        free_provider = StubProvider(
            name=ProviderName.DUCKDUCKGO,
            results=[
                SearchResult(url="https://free.com/1", title="Free 1", snippet="ok", provider=ProviderName.DUCKDUCKGO)
            ],
        )
        paid_provider = StubProvider(
            name=ProviderName.BRAVE,
            results=[
                SearchResult(url="https://paid.com/1", title="Paid 1", snippet="ok", provider=ProviderName.BRAVE)
            ],
        )

        executor = ProviderExecutor(
            providers={ProviderName.DUCKDUCKGO: free_provider, ProviderName.BRAVE: paid_provider},
            health_tracker=HealthTracker(),
            budget_tracker=BudgetTracker(),
        )

        q = SearchQuery(query="test", free_only=False, max_results=10)
        outcome = await executor.execute(q, [ProviderName.DUCKDUCKGO, ProviderName.BRAVE])

        assert free_provider.calls == 1
        assert paid_provider.calls == 1
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_broker.py::TestFreeOnly -v
```

Expected: `FAILED` — `assert paid_provider.calls == 0` fails (paid provider is being called).

- [ ] **Step 3: Add the gate to `ProviderExecutor.execute()`**

In `argus/broker/execution.py`, locate the block at line 103:

```python
            tier = self._budgets.get_provider_tier(pname)

            if query.providers is None and tier > 0 and total_results_so_far >= query.max_results:
```

Insert the `free_only` gate between those two lines:

```python
            tier = self._budgets.get_provider_tier(pname)

            if query.free_only and tier > 0:
                traces.append(ProviderTrace(provider=pname, status="skipped", error="free_only mode"))
                continue

            if query.providers is None and tier > 0 and total_results_so_far >= query.max_results:
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_broker.py::TestFreeOnly -v
```

Expected: all `TestFreeOnly` tests `PASSED`

- [ ] **Step 5: Run full suite**

```bash
uv run pytest tests/ -v --tb=short -q
```

Expected: all previously passing tests still pass.

- [ ] **Step 6: Commit**

```bash
git add argus/broker/execution.py tests/test_broker.py
git commit -m "feat: gate paid providers when free_only=True"
```

---

## Task 3: Add `--free` flag to `argus search` CLI

**Files:**
- Modify: `argus/cli/main.py:122-131`
- Test: `tests/test_cli.py`

- [ ] **Step 1: Write the failing test**

Add to `tests/test_cli.py`:

```python
def test_search_free_flag_sets_free_only_on_query(monkeypatch):
    from click.testing import CliRunner
    from argus.cli import main as cli_main

    seen = {}

    def fake_create_broker():
        class FakeBroker:
            async def search(self, q, compute_attribution=False):
                seen["free_only"] = q.free_only
                from argus.models import SearchResponse, SearchMode
                return SearchResponse(query=q.query, mode=q.mode, results=[])
        return FakeBroker()

    monkeypatch.setattr("argus.cli.main.create_broker", fake_create_broker)

    result = CliRunner().invoke(
        cli_main.cli,
        ["search", "-q", "hello world", "--free"],
    )

    assert result.exit_code == 0, result.output
    assert seen.get("free_only") is True


def test_search_without_free_flag_leaves_free_only_false(monkeypatch):
    from click.testing import CliRunner
    from argus.cli import main as cli_main

    seen = {}

    def fake_create_broker():
        class FakeBroker:
            async def search(self, q, compute_attribution=False):
                seen["free_only"] = q.free_only
                from argus.models import SearchResponse, SearchMode
                return SearchResponse(query=q.query, mode=q.mode, results=[])
        return FakeBroker()

    monkeypatch.setattr("argus.cli.main.create_broker", fake_create_broker)

    result = CliRunner().invoke(
        cli_main.cli,
        ["search", "-q", "hello world"],
    )

    assert result.exit_code == 0, result.output
    assert seen.get("free_only") is False
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_cli.py::test_search_free_flag_sets_free_only_on_query tests/test_cli.py::test_search_without_free_flag_leaves_free_only_false -v
```

Expected: `FAILED` — `Error: No such option: --free`

- [ ] **Step 3: Add `--free` option and wire it**

In `argus/cli/main.py`, the `search` command currently starts at line 122. Make two changes:

**Add the option decorator** (after the `--json` option, before `def search`):

```python
@cli.command()
@click.option("--query", "-q", required=True, help="Search query")
@click.option("--mode", "-m", default="discovery", type=click.Choice(["recovery", "discovery", "grounding", "research"]),
              help="recovery (find dead URLs), discovery (general search), grounding (fact-checking), research (deep multi-provider)")
@click.option("--max-results", "-n", default=10, help="Max results")
@click.option("--providers", "-p", multiple=False, help="Override providers (comma-separated)")
@click.option("--session", "-s", default=None, help="Session ID for multi-turn context")
@click.option("--attribution", is_flag=True, help="Show per-provider Shapley attribution for each result's score")
@click.option("--free", "free_only", is_flag=True, help="Only use free (tier 0) providers: SearXNG, DuckDuckGo, Yahoo, GitHub, WolframAlpha")
@click.option("--json", "as_json", is_flag=True, help="Output as JSON")
def search(query, mode, max_results, providers, as_json, session, attribution, free_only):
```

**Update `SearchQuery` construction** (find the line `q = SearchQuery(...)` inside `search`):

```python
    q = SearchQuery(query=query, mode=SearchMode(mode), max_results=max_results, providers=override, free_only=free_only)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
uv run pytest tests/test_cli.py::test_search_free_flag_sets_free_only_on_query tests/test_cli.py::test_search_without_free_flag_leaves_free_only_false -v
```

Expected: `PASSED`

- [ ] **Step 5: Run full suite**

```bash
uv run pytest tests/ -v --tb=short -q
```

Expected: all previously passing tests still pass.

- [ ] **Step 6: Commit**

```bash
git add argus/cli/main.py tests/test_cli.py
git commit -m "feat: add --free flag to argus search CLI"
```

---

## Task 4: Wire `free_only` through MCP `search_web`

**Files:**
- Modify: `argus/mcp/tools.py:61-90`
- Modify: `argus/mcp/server.py:80-96`

No separate test file needed — the logic is fully tested via `TestFreeOnly`. This task is wiring only.

- [ ] **Step 1: Update `argus/mcp/tools.py` `search_web` function signature and body**

Locate the function at line 61:

```python
async def search_web(
    broker: SearchBroker,
    query: str,
    mode: str = "discovery",
    max_results: int = 10,
    session_id: str = None,
    include_attribution: bool = False,
) -> str:
```

Replace with:

```python
async def search_web(
    broker: SearchBroker,
    query: str,
    mode: str = "discovery",
    max_results: int = 10,
    session_id: str = None,
    include_attribution: bool = False,
    free_only: bool = False,
) -> str:
```

Then find line 79:
```python
    q = SearchQuery(query=query, mode=search_mode, max_results=max_results)
```

Replace with:
```python
    q = SearchQuery(query=query, mode=search_mode, max_results=max_results, free_only=free_only)
```

- [ ] **Step 2: Update `argus/mcp/server.py` `search_web` tool signature and call**

Locate the `search_web` tool definition at line 80:

```python
    @mcp.tool()
    async def search_web(
        query: str,
        mode: str = "discovery",
        max_results: int = 10,
        session_id: str = None,
        include_attribution: bool = False,
    ) -> str:
        """Search the web using the Argus broker."""
        return await mcp_tools.search_web(
            broker,
            query,
            mode,
            max_results,
            session_id,
            include_attribution,
        )
```

Replace with:

```python
    @mcp.tool()
    async def search_web(
        query: str,
        mode: str = "discovery",
        max_results: int = 10,
        session_id: str = None,
        include_attribution: bool = False,
        free_only: bool = False,
    ) -> str:
        """Search the web using the Argus broker."""
        return await mcp_tools.search_web(
            broker,
            query,
            mode,
            max_results,
            session_id,
            include_attribution,
            free_only,
        )
```

- [ ] **Step 3: Run full suite**

```bash
uv run pytest tests/ -v --tb=short -q
```

Expected: all previously passing tests still pass.

- [ ] **Step 4: Commit**

```bash
git add argus/mcp/tools.py argus/mcp/server.py
git commit -m "feat: add free_only param to MCP search_web tool"
```

---

## Task 5: Dashboard — filter skipped rows and rename column

**Files:**
- Modify: `argus/api/usage.py:100-131`
- Modify: `argus/api/templates/dashboard.html:60`
- Test: `tests/test_dashboard.py`

- [ ] **Step 1: Write failing tests**

Add to `tests/test_dashboard.py`:

```python
def test_provider_activity_excludes_skipped_rows():
    """get_provider_activity must not count rows where status='skipped'."""
    import os
    import sqlite3
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name

    conn = sqlite3.connect(db_path)
    conn.execute(
        """CREATE TABLE provider_usage (
            id INTEGER PRIMARY KEY,
            provider TEXT,
            status TEXT,
            latency_ms INTEGER,
            created_at TEXT
        )"""
    )
    conn.executemany(
        "INSERT INTO provider_usage (provider, status, latency_ms, created_at) VALUES (?, ?, ?, datetime('now'))",
        [
            ("yahoo", "skipped", 0),
            ("yahoo", "skipped", 0),
            ("brave", "success", 150),
            ("brave", "success", 200),
            ("brave", "skipped", 0),
        ],
    )
    conn.commit()
    conn.close()

    os.environ["ARGUS_DB_URL"] = f"sqlite:///{db_path}"
    from argus.config import reset_config
    reset_config()

    from argus.api import usage as u
    rows = u.get_provider_activity()

    # yahoo has only skipped rows — must not appear
    assert all(r["provider"] != "yahoo" for r in rows), f"yahoo should not appear: {rows}"
    # brave appears with 2 attempts (not 3)
    brave_rows = [r for r in rows if r["provider"] == "brave"]
    assert len(brave_rows) == 1
    assert brave_rows[0]["calls"] == 2

    os.unlink(db_path)


def test_dashboard_renders_attempted_column_header(monkeypatch):
    """Provider activity table must show 'Attempted' not 'Calls'."""
    import os
    os.environ["ARGUS_ADMIN_API_KEY"] = "test-key"

    from argus.api import usage as u
    monkeypatch.setattr(
        u,
        "get_provider_activity",
        lambda days=7: [{"provider": "brave", "calls": 5, "successes": 5, "avg_latency_ms": 120, "success_rate": 100.0}],
    )

    from fastapi.testclient import TestClient
    client = TestClient(_build_app("test-key"))
    resp = client.get("/dashboard", cookies={"argus_dash": "test-key"})
    assert resp.status_code == 200
    assert "Attempted" in resp.text
    assert "Calls" not in resp.text.split('<th')[1] if '<th' in resp.text else True
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
uv run pytest tests/test_dashboard.py::test_provider_activity_excludes_skipped_rows tests/test_dashboard.py::test_dashboard_renders_attempted_column_header -v
```

Expected:
- `test_provider_activity_excludes_skipped_rows` FAILS — yahoo appears in results; brave shows 3 instead of 2
- `test_dashboard_renders_attempted_column_header` FAILS — "Calls" found, not "Attempted"

- [ ] **Step 3: Fix `get_provider_activity` SQL in `argus/api/usage.py`**

Locate the query at line 106 in `get_provider_activity`:

```python
        cur = conn.execute(
            """
            SELECT provider,
                   COUNT(*) AS calls,
                   SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS successes,
                   ROUND(AVG(latency_ms)) AS avg_latency_ms
            FROM provider_usage
            WHERE created_at >= datetime('now', ?)
            GROUP BY provider
            ORDER BY calls DESC
            """,
            (f"-{int(days)} days",),
        )
```

Replace with:

```python
        cur = conn.execute(
            """
            SELECT provider,
                   COUNT(*) AS calls,
                   SUM(CASE WHEN status = 'success' THEN 1 ELSE 0 END) AS successes,
                   ROUND(AVG(latency_ms)) AS avg_latency_ms
            FROM provider_usage
            WHERE created_at >= datetime('now', ?)
              AND status != 'skipped'
            GROUP BY provider
            ORDER BY calls DESC
            """,
            (f"-{int(days)} days",),
        )
```

- [ ] **Step 4: Rename "Calls" to "Attempted" in `argus/api/templates/dashboard.html`**

Locate line 62 in `dashboard.html`:

```html
            <th class="text-right px-3 py-2">Calls</th>
```

Replace with:

```html
            <th class="text-right px-3 py-2">Attempted</th>
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
uv run pytest tests/test_dashboard.py::test_provider_activity_excludes_skipped_rows tests/test_dashboard.py::test_dashboard_renders_attempted_column_header -v
```

Expected: both `PASSED`

- [ ] **Step 6: Run full suite**

```bash
uv run pytest tests/ -v --tb=short -q
```

Expected: all tests pass.

- [ ] **Step 7: Commit**

```bash
git add argus/api/usage.py argus/api/templates/dashboard.html tests/test_dashboard.py
git commit -m "fix: exclude skipped providers from dashboard call count; rename Calls -> Attempted"
```

---

## Final Verification

- [ ] **Smoke test `--free` flag**

```bash
argus search -q "python dataclasses" --free
```

Expected output shows only tier-0 providers in traces (SearXNG, DuckDuckGo, Yahoo, GitHub, WolframAlpha). No Brave, Serper, Tavily, Exa, etc. in trace.

- [ ] **Confirm default behaviour unchanged**

```bash
argus search -q "python dataclasses"
```

Expected: same behaviour as before — paid providers still run when budget allows.

- [ ] **Run the full test suite one final time**

```bash
uv run pytest tests/ -v --tb=short
```

Expected: all tests pass, no skips beyond pre-existing ones.
