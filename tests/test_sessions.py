"""Tests for session management and query refinement."""

import os
import tempfile
import pytest

from argus.models import SearchMode, SearchQuery, SearchResponse
from argus.sessions.models import Session, QueryRecord
from argus.sessions.store import SessionStore
from argus.sessions.refinement import refine_query
from tests.planning_helpers import execute_with_plan


# --- Models ---

class TestSessionModels:
    def test_query_record_defaults(self):
        record = QueryRecord(query="test query")
        assert record.query == "test query"
        assert record.mode == "discovery"
        assert record.results_count == 0
        assert record.extracted_urls == []

    def test_session_defaults(self):
        session = Session(id="abc123")
        assert session.id == "abc123"
        assert session.queries == []
        assert session.extracted_urls == []

    def test_session_extracts_urls_from_all_queries(self):
        session = Session(id="abc")
        session.queries = [
            QueryRecord(query="q1", extracted_urls=["https://a.com"]),
            QueryRecord(query="q2", extracted_urls=["https://b.com", "https://c.com"]),
        ]
        assert session.extracted_urls == ["https://a.com", "https://b.com", "https://c.com"]


# --- Store ---

class TestSessionStore:
    def test_create_session(self):
        store = SessionStore(persist=False)
        session = store.create_session()
        assert session.id is not None
        assert len(session.id) == 8

    def test_create_session_with_id(self):
        store = SessionStore(persist=False)
        session = store.create_session(session_id="myid")
        assert session.id == "myid"

    def test_create_session_returns_existing(self):
        store = SessionStore(persist=False)
        s1 = store.create_session(session_id="same")
        s2 = store.create_session(session_id="same")
        assert s1 is s2

    def test_get_session(self):
        store = SessionStore(persist=False)
        store.create_session(session_id="findme")
        session = store.get_session("findme")
        assert session is not None
        assert session.id == "findme"

    def test_get_session_missing(self):
        store = SessionStore(persist=False)
        assert store.get_session("missing") is None

    def test_add_query(self):
        store = SessionStore(persist=False)
        session = store.create_session(session_id="s1")
        store.add_query("s1", query="python web frameworks", mode="discovery", results_count=10)
        assert len(session.queries) == 1
        assert session.queries[0].query == "python web frameworks"

    def test_add_query_missing_session(self):
        store = SessionStore(persist=False)
        result = store.add_query("missing", query="test")
        assert result is None

    def test_add_query_loads_uncached_persisted_session(self, tmp_path):
        from argus.persistence.search_ledger import create_search_ledger_repository

        database_url = f"sqlite:///{tmp_path / 'uncached-session.db'}"
        repository = create_search_ledger_repository(database_url)
        writer = SessionStore(repository=repository)
        writer.create_session("durable")

        reader = SessionStore(repository=create_search_ledger_repository(database_url))
        reader._sessions.clear()
        loaded = reader.add_query("durable", query="follow up", results_count=2)

        assert loaded is not None
        assert [record.query for record in loaded.queries] == ["follow up"]
        assert reader.add_query("missing", query="no row") is None

    def test_add_extracted_url(self):
        store = SessionStore(persist=False)
        session = store.create_session(session_id="s1")
        store.add_query("s1", query="test")
        store.add_extracted_url("s1", query_index=0, url="https://example.com")
        assert session.queries[0].extracted_urls == ["https://example.com"]

    def test_list_sessions(self):
        store = SessionStore(persist=False)
        store.create_session()
        store.create_session()
        assert len(store.list_sessions()) == 2


# --- Refinement ---

class TestRefinement:
    def test_no_session_returns_query(self):
        assert refine_query("fastapi", None) == "fastapi"

    def test_empty_session_returns_query(self):
        session = Session(id="s1")
        assert refine_query("fastapi", session) == "fastapi"

    def test_single_prior_query_follow_up(self):
        session = Session(id="s1")
        session.queries = [
            QueryRecord(query="python web frameworks"),  # prior
            QueryRecord(query="fastapi"),  # current (last)
        ]
        result = refine_query("fastapi", session)
        # "fastapi" is short (1 word) and a follow-up → prepend context
        assert "python web frameworks" in result
        assert result.endswith("fastapi")

    def test_long_query_not_modified(self):
        session = Session(id="s1")
        session.queries = [
            QueryRecord(query="python web frameworks"),
        ]
        result = refine_query("what is the best python web framework for building apis", session)
        # Long query, clearly not a follow-up → unchanged
        assert result == "what is the best python web framework for building apis"

    def test_no_prior_queries_unchanged(self):
        session = Session(id="s1")
        session.queries = [
            QueryRecord(query="only query so far"),
        ]
        result = refine_query("only query so far", session)
        assert result == "only query so far"

    def test_skip_short_prior_queries(self):
        session = Session(id="s1")
        session.queries = [
            QueryRecord(query="x"),  # too short, skipped
            QueryRecord(query="python async"),  # prior, has 2 words
            QueryRecord(query="await"),  # current query (last)
        ]
        # prior = ["x", "python async"], "x" skipped, "python async" kept
        # current = "await" — 1 word, follow-up → prepend context
        result = refine_query("await", session)
        assert "python async" in result
        assert result.endswith("await")

    @pytest.mark.asyncio
    async def test_session_search_refines_second_follow_up(self):
        from argus.broker.session_flow import SessionSearchService

        store = SessionStore(persist=False)
        service = SessionSearchService(session_store=store)
        seen_queries = []

        async def search_fn(query):
            seen_queries.append(query.query)
            return SearchResponse(query=query.query, mode=query.mode, results=[])

        first = SearchQuery(query="python web frameworks", mode=SearchMode.DISCOVERY)
        second = SearchQuery(query="fastapi", mode=SearchMode.DISCOVERY)

        _, sid = await service.search_with_session(first, search_fn, session_id="flow")
        _, sid2 = await service.search_with_session(second, search_fn, session_id=sid)

        assert sid2 == "flow"
        assert seen_queries[0] == "python web frameworks"
        assert seen_queries[1] == "python web frameworks fastapi"

    @pytest.mark.asyncio
    async def test_refined_follow_up_preserves_authorization_and_accounting_context(
        self,
    ):
        from unittest.mock import AsyncMock

        from argus.broker.budgets import BudgetTracker
        from argus.broker.execution import ProviderExecutor
        from argus.broker.health import HealthTracker
        from argus.broker.session_flow import SessionSearchService
        from argus.models import ProviderName

        store = SessionStore(persist=False)
        service = SessionSearchService(session_store=store)
        from unittest.mock import MagicMock

        paid_provider = MagicMock()
        paid_provider.is_available.return_value = True
        paid_provider.search = AsyncMock()
        executor = ProviderExecutor(
            providers={ProviderName.BRAVE: paid_provider},
            health_tracker=HealthTracker(),
            budget_tracker=BudgetTracker(),
            caller_tier_caps={"maya": 0},
        )
        seen = []

        async def search_fn(query):
            seen.append(query)
            outcome = await execute_with_plan(executor, query, [ProviderName.BRAVE])
            return SearchResponse(
                query=query.query,
                mode=query.mode,
                results=[],
                traces=outcome.traces,
            )

        first = SearchQuery(
            query="python web frameworks",
            caller="maya",
            free_only=True,
            metadata={"caller_label": "maya-search", "attempt_scope": "first"},
        )
        follow_up = SearchQuery(
            query="fastapi",
            providers=[ProviderName.BRAVE],
            caller="maya",
            free_only=True,
            metadata={"caller_label": "maya-search", "attempt_scope": "follow-up"},
        )

        _, session_id = await service.search_with_session(
            first,
            search_fn,
            session_id="authorization-flow",
        )
        response, _ = await service.search_with_session(
            follow_up,
            search_fn,
            session_id=session_id,
        )

        refined = seen[1]
        assert refined.query == "python web frameworks fastapi"
        assert refined.caller == "maya"
        assert refined.free_only is True
        assert refined.providers == [ProviderName.BRAVE]
        assert refined.metadata == follow_up.metadata
        assert response.traces[0].status == "skipped"
        assert "tier cap" in response.traces[0].error
        paid_provider.search.assert_not_awaited()


# --- Session Persistence ---

class TestSessionPersistence:
    def test_configured_persistence_initialization_fails_closed(self, monkeypatch):
        def fail_repository(*args, **kwargs):
            raise RuntimeError("configured database unavailable")

        monkeypatch.setattr(
            "argus.persistence.search_ledger.create_search_ledger_repository",
            fail_repository,
        )

        with pytest.raises(RuntimeError, match="configured database unavailable"):
            SessionStore(persist=True)

    def test_explicit_nonpersistent_store_does_not_initialize_database(
        self, monkeypatch
    ):
        def fail_repository(*args, **kwargs):
            raise AssertionError("database initialization was not expected")

        monkeypatch.setattr(
            "argus.persistence.search_ledger.create_search_ledger_repository",
            fail_repository,
        )

        store = SessionStore(persist=False)
        assert store.create_session("ephemeral").id == "ephemeral"

    def test_persist_and_load_session(self):
        """Session persists across SessionStore instances using the same DB."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            # Create and populate session
            store1 = SessionStore(persist=True, db_path=db_path)
            store1.create_session(session_id="persist-test")
            store1.add_query("persist-test", query="python frameworks", mode="discovery", results_count=5)
            store1.add_extracted_url("persist-test", query_index=0, url="https://example.com")

            # Load in a new store instance (simulates restart)
            store2 = SessionStore(persist=True, db_path=db_path)
            loaded = store2.get_session("persist-test")
            assert loaded is not None
            assert loaded.id == "persist-test"
            assert len(loaded.queries) == 1
            assert loaded.queries[0].query == "python frameworks"
            assert loaded.queries[0].results_count == 5
            assert loaded.queries[0].extracted_urls == ["https://example.com"]
        finally:
            os.unlink(db_path)

    def test_persist_survives_restart(self):
        """Multiple queries survive a full store tear-down."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            store1 = SessionStore(persist=True, db_path=db_path)
            store1.create_session(session_id="multi-q")
            store1.add_query("multi-q", query="first query", mode="discovery")
            store1.add_query("multi-q", query="second query", mode="research")

            store2 = SessionStore(persist=True, db_path=db_path)
            loaded = store2.get_session("multi-q")
            assert len(loaded.queries) == 2
            assert loaded.queries[0].query == "first query"
            assert loaded.queries[1].query == "second query"
        finally:
            os.unlink(db_path)

    def test_persist_false_no_persistence(self):
        """With persist=False, sessions don't survive to new instances."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            store1 = SessionStore(persist=False, db_path=db_path)
            store1.create_session(session_id="ephemeral")
            store1.add_query("ephemeral", query="test")

            store2 = SessionStore(persist=False, db_path=db_path)
            assert store2.get_session("ephemeral") is None
        finally:
            os.unlink(db_path)

    def test_persistence_list_sessions(self):
        """list_sessions returns all persisted sessions."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            store1 = SessionStore(persist=True, db_path=db_path)
            store1.create_session(session_id="s-a")
            store1.create_session(session_id="s-b")

            store2 = SessionStore(persist=True, db_path=db_path)
            sessions = store2.list_sessions()
            assert len(sessions) == 2
            ids = {s.id for s in sessions}
            assert "s-a" in ids
            assert "s-b" in ids
        finally:
            os.unlink(db_path)

    def test_create_session_uses_exists_check_not_full_scan(self):
        """Existing sessions should be loaded directly without enumerating all sessions first."""
        with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
            db_path = f.name

        try:
            store1 = SessionStore(persist=True, db_path=db_path)
            store1.create_session(session_id="existing")

            store2 = SessionStore(persist=True, db_path=db_path)
            store2._db.list_sessions = lambda: (_ for _ in ()).throw(AssertionError("full scan not expected"))
            loaded = store2.create_session(session_id="existing")

            assert loaded.id == "existing"
        finally:
            os.unlink(db_path)
