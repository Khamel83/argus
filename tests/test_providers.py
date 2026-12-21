"""Tests for provider adapters."""

import asyncio
import inspect
import json
from pathlib import Path
import httpx
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from argus.config import ProviderConfig, SearXNGConfig
from argus.models import ProviderName, ProviderStatus, SearchQuery


def _make_mock_response(data):
    """Create a mock HTTP response with json() and raise_for_status."""
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = data
    mock_resp.raise_for_status = MagicMock()
    return mock_resp


def _mock_httpx(mock_get_or_post, response_data):
    """Patch httpx.AsyncClient to return mock response for get/post."""
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value.get = AsyncMock(
        return_value=_make_mock_response(response_data)
    )
    mock_client.__aenter__.return_value.post = AsyncMock(
        return_value=_make_mock_response(response_data)
    )
    mock_client.__aexit__.return_value = False
    return mock_client


# --- SearXNG ---


class TestSearXNGProvider:
    def test_is_available_when_enabled(self):
        from argus.providers.searxng import SearXNGProvider

        p = SearXNGProvider(
            SearXNGConfig(enabled=True, base_url="http://localhost:8080")
        )
        assert p.is_available() is True

    def test_not_available_when_disabled(self):
        from argus.providers.searxng import SearXNGProvider

        p = SearXNGProvider(SearXNGConfig(enabled=False))
        assert p.is_available() is False

    def test_name(self):
        from argus.providers.searxng import SearXNGProvider
        from argus.models import ProviderName

        p = SearXNGProvider(SearXNGConfig())
        assert p.name == ProviderName.SEARXNG

    @pytest.mark.asyncio
    async def test_search_normalizes_results(self):
        from argus.providers.searxng import SearXNGProvider

        p = SearXNGProvider(SearXNGConfig())

        mock_response = {
            "results": [
                {
                    "url": "https://example.com",
                    "title": "Example",
                    "content": "A page",
                    "engine": "google",
                    "score": 1.5,
                },
                {"url": "", "title": "Empty URL", "content": "skip me"},
                {
                    "url": "https://other.com",
                    "title": "Other",
                    "content": "B page",
                    "engines": ["bing", "google"],
                },
            ],
        }

        with patch("argus.providers.searxng.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.get = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="test")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert len(results) == 2
        assert results[0].url == "https://example.com"
        assert results[0].provider.value == "searxng"
        assert results[0].snippet == "A page"
        assert trace.status == "success"
        assert trace.results_count == 2

    @pytest.mark.asyncio
    async def test_search_returns_error_trace_on_failure(self):
        from argus.providers.searxng import SearXNGProvider

        p = SearXNGProvider(SearXNGConfig())

        with patch("argus.providers.searxng.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.get = AsyncMock(
                side_effect=Exception("connection refused")
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="test")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert results == []
        assert trace.status == "error"
        assert batch.failure is not None
        assert batch.failure.category.value == "provider_unavailable"
        assert "connection refused" not in trace.error


# --- DuckDuckGo ---


class TestDuckDuckGoProvider:
    @pytest.mark.asyncio
    async def test_worker_production_path_uses_guarded_html_transport(self):
        from types import SimpleNamespace

        from argus.acquisition.models import CredentialPolicy, OperationClass, OriginProfile
        from argus.providers import ddg_worker

        calls = []

        async def guarded_request(url, **kwargs):
            calls.append((url, kwargs))
            return SimpleNamespace(
                status_code=200,
                text="""
                <html><body>
                  <div class="result">
                    <h2><a class="result__a" href="https://example.test/article">Example title</a></h2>
                    <a class="result__snippet">Example snippet</a>
                  </div>
                </body></html>
                """,
            )

        payload, returncode = await ddg_worker.execute_guarded_request(
            {"query": "bounded query", "max_results": 1, "timelimit": None},
            request_fn=guarded_request,
        )

        assert returncode == 0
        assert payload["results"] == [
            {
                "href": "https://example.test/article",
                "title": "Example title",
                "body": "Example snippet",
            }
        ]
        assert len(calls) == 1
        url, kwargs = calls[0]
        assert url == ddg_worker.DDG_SEARCH_URL
        assert kwargs["method"] == "POST"
        assert kwargs["profile"] is OriginProfile.PUBLIC_CONTENT
        assert kwargs["credential_policy"] is CredentialPolicy.NONE
        assert "content-length" not in {name.lower() for name in kwargs["headers"]}
        assert kwargs["operation_class"] is OperationClass.DIRECT_HTTP
        assert kwargs["caller_principal"] == "provider:duckduckgo"
        assert "q=bounded+query" in kwargs["body"]

    @pytest.mark.asyncio
    async def test_worker_maps_guarded_policy_failure_to_typed_ipc_result(self):
        from argus.acquisition.errors import AcquisitionFailure
        from argus.acquisition.errors import AcquisitionFailureCode
        from argus.acquisition.guarded import GuardedAcquisitionError
        from argus.providers import ddg_worker

        async def guarded_request(_url, **_kwargs):
            raise GuardedAcquisitionError(
                AcquisitionFailure(
                    code=AcquisitionFailureCode.POLICY_REJECTED,
                    safe_reason="request was blocked by policy",
                    retryable=False,
                    request_id="ddg-test",
                )
            )

        payload, returncode = await ddg_worker.execute_guarded_request(
            {"query": "bounded query", "max_results": 1, "timelimit": None},
            request_fn=guarded_request,
        )

        assert returncode == 1
        assert payload == {"error": {"kind": "policy_rejected"}}

    @pytest.mark.parametrize(
        "exception_name", ["RatelimitException", "TimeoutException"]
    )
    def test_worker_does_not_trust_unrelated_same_named_exceptions(
        self, exception_name
    ):
        from argus.providers import ddg_worker

        unrelated_exception = type(exception_name, (Exception,), {})

        class FakeDDGS:
            def text(self, *_args, **_kwargs):
                raise unrelated_exception("unrelated library failure")

        payload, returncode = ddg_worker.execute_request(
            {"query": "fixture", "max_results": 5, "timelimit": None},
            ddgs_factory=FakeDDGS,
        )

        assert payload == {"error": {"kind": "library_failure"}}
        assert returncode == 1

    @pytest.mark.asyncio
    async def test_disabled_provider_skips_without_calling_the_network(self):
        from argus.providers.duckduckgo import DuckDuckGoProvider

        provider = DuckDuckGoProvider(ProviderConfig(enabled=False))

        batch = await provider.search(SearchQuery(query="must stay offline"))

        results, trace = batch.results, batch.trace

        assert provider.is_available() is False
        assert provider.status() == ProviderStatus.DISABLED_BY_CONFIG
        assert results == []
        assert trace.status == "skipped"

    @pytest.mark.asyncio
    async def test_enabled_provider_runs_in_killable_worker_and_returns_results(self):
        from argus.providers.duckduckgo import DuckDuckGoProvider

        process = MagicMock()
        process.returncode = 0
        process.communicate = AsyncMock(
            return_value=(
                b'{"results":[{"href":"https://example.test","title":"Result","body":"Snippet"}]}',
                b"",
            )
        )
        provider = DuckDuckGoProvider(ProviderConfig(enabled=True))
        provider._available = True
        with patch(
            "argus.providers.duckduckgo.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ) as create_process:
            batch = await provider.search(SearchQuery(query="must stay bounded"))

        create_process.assert_awaited_once()
        assert batch.trace.status == "success"
        assert batch.results[0].url == "https://example.test"

    @pytest.mark.asyncio
    async def test_enabled_provider_terminates_worker_at_hard_deadline(self):
        from argus.providers.duckduckgo import DuckDuckGoProvider

        process = MagicMock()
        process.returncode = None
        process.communicate = AsyncMock(side_effect=asyncio.TimeoutError)
        process.wait = AsyncMock(return_value=-15)
        process.terminate = MagicMock()
        process.kill = MagicMock()
        provider = DuckDuckGoProvider(ProviderConfig(enabled=True, timeout_seconds=1))
        provider._available = True
        with patch(
            "argus.providers.duckduckgo.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ):
            batch = await provider.search(SearchQuery(query="deadline"))

        process.terminate.assert_called_once()
        assert batch.failure is not None
        assert batch.failure.category.value == "timeout"

    @pytest.mark.asyncio
    async def test_enabled_provider_reaps_live_worker_after_communicate_error(self):
        from argus.providers.duckduckgo import DuckDuckGoProvider

        process = MagicMock()
        process.returncode = None
        process.communicate = AsyncMock(side_effect=OSError("broken IPC"))
        process.wait = AsyncMock(return_value=-15)
        process.terminate = MagicMock()
        process.kill = MagicMock()
        provider = DuckDuckGoProvider(ProviderConfig(enabled=True))
        provider._available = True
        with patch(
            "argus.providers.duckduckgo.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ):
            batch = await provider.search(SearchQuery(query="broken IPC"))

        process.terminate.assert_called_once()
        process.wait.assert_awaited_once()
        assert batch.failure is not None
        assert batch.failure.category.value == "provider_unavailable"

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("kind", "expected"),
        [("policy_rejected", "policy_rejected"), ("parse_error", "parse_error")],
    )
    async def test_worker_typed_failures_are_preserved_by_parent_adapter(
        self, kind, expected
    ):
        from argus.providers.duckduckgo import DuckDuckGoProvider

        process = MagicMock()
        process.returncode = 1
        process.communicate = AsyncMock(
            return_value=(
                json.dumps({"error": {"kind": kind}}).encode("utf-8"),
                b"",
            )
        )
        provider = DuckDuckGoProvider(ProviderConfig(enabled=True))
        provider._available = True
        with patch(
            "argus.providers.duckduckgo.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ):
            batch = await provider.search(SearchQuery(query="typed failure"))

        assert batch.failure is not None
        assert batch.failure.category.value == expected

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("fixture_name", "expected_status", "expected_failure"),
        [
            ("native-success.json", "success", None),
            ("native-empty.json", "empty", "empty"),
            ("native-rate-limit.json", "error", "rate_limited"),
            ("native-timeout.json", "error", "timeout"),
            ("native-unexpected.json", "error", "parse_error"),
            ("native-library-failure.json", "error", "provider_unavailable"),
        ],
    )
    async def test_ddgs_native_objects_cross_worker_then_parent_adapter(
        self, fixture_name, expected_status, expected_failure
    ):
        from argus.providers import ddg_worker
        from argus.providers.duckduckgo import DuckDuckGoProvider

        fixture = json.loads(
            (
                Path(__file__).parent
                / "fixtures/providers/duckduckgo"
                / fixture_name
            ).read_text(encoding="utf-8")
        )

        class FakeDDGS:
            def text(self, *_args, **_kwargs):
                if fixture.get("exception") == "RatelimitException":
                    from ddgs.exceptions import RatelimitException

                    raise RatelimitException("native rate limit")
                if fixture.get("exception") == "TimeoutException":
                    from ddgs.exceptions import TimeoutException

                    raise TimeoutException("native timeout")
                if fixture.get("exception") == "RuntimeError":
                    raise RuntimeError("fixture library failure")
                return fixture["rows"]

        payload, returncode = ddg_worker.execute_request(
            {"query": "fixture", "max_results": 5, "timelimit": None},
            ddgs_factory=FakeDDGS,
        )
        process = MagicMock()
        process.returncode = returncode
        process.communicate = AsyncMock(
            return_value=(json.dumps(payload).encode("utf-8"), b"")
        )
        provider = DuckDuckGoProvider(ProviderConfig(enabled=True))
        provider._available = True
        with patch(
            "argus.providers.duckduckgo.asyncio.create_subprocess_exec",
            new=AsyncMock(return_value=process),
        ):
            batch = await provider.search(SearchQuery(query="fixture"))

        assert batch.trace.status == expected_status
        assert (
            batch.failure.category.value if batch.failure is not None else None
        ) == expected_failure
        if fixture_name == "native-unexpected.json":
            encoded = json.dumps(payload)
            assert "must not stringify" not in encoded
        if fixture_name == "native-rate-limit.json":
            assert payload == {"error": {"kind": "rate_limit"}}
        if fixture_name == "native-timeout.json":
            assert payload == {"error": {"kind": "timeout"}}


# --- Brave ---


class TestBraveProvider:
    def test_is_available_with_key(self):
        from argus.providers.brave import BraveProvider

        p = BraveProvider(ProviderConfig(enabled=True, api_key="test-key"))
        assert p.is_available() is True

    def test_not_available_without_key(self):
        from argus.providers.brave import BraveProvider

        p = BraveProvider(ProviderConfig(enabled=True, api_key=""))
        assert p.is_available() is False

    def test_status_missing_key(self):
        from argus.providers.brave import BraveProvider
        from argus.models import ProviderStatus

        p = BraveProvider(ProviderConfig(enabled=True, api_key=""))
        assert p.status() == ProviderStatus.UNAVAILABLE_MISSING_KEY

    @pytest.mark.asyncio
    async def test_search_normalizes_web_results(self):
        from argus.providers.brave import BraveProvider

        p = BraveProvider(ProviderConfig(enabled=True, api_key="key"))

        mock_response = {
            "web": {
                "results": [
                    {
                        "url": "https://brave.com",
                        "title": "Brave",
                        "description": "Browser",
                        "age": "2 days",
                    },
                ]
            }
        }

        with patch("argus.providers.brave.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.get = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="brave")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert len(results) == 1
        assert results[0].url == "https://brave.com"
        assert results[0].snippet == "Browser"
        assert trace.status == "success"


# --- Serper ---


class TestSerperProvider:
    def test_is_available_with_key(self):
        from argus.providers.serper import SerperProvider

        p = SerperProvider(ProviderConfig(enabled=True, api_key="key"))
        assert p.is_available() is True

    @pytest.mark.asyncio
    async def test_search_normalizes_organic(self):
        from argus.providers.serper import SerperProvider

        p = SerperProvider(ProviderConfig(enabled=True, api_key="key"))

        mock_response = {
            "organic": [
                {
                    "link": "https://google.com",
                    "title": "Google",
                    "snippet": "Search engine",
                    "position": 1,
                },
            ]
        }

        with patch("argus.providers.serper.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.post = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="google")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert len(results) == 1
        assert results[0].url == "https://google.com"
        assert trace.status == "success"

    @pytest.mark.asyncio
    async def test_search_merges_freshness_params(self):
        from argus.providers.serper import SerperProvider

        p = SerperProvider(ProviderConfig(enabled=True, api_key="key"))
        with patch.object(p, "_freshness_params", return_value={"tbs": "qdr:w"}):
            with patch("argus.providers.serper.httpx.AsyncClient") as mock_client_cls:
                mock_client_cls.return_value.post = AsyncMock(
                    return_value=_make_mock_response({"organic": []})
                )
                mock_client_cls.return_value.__aenter__ = AsyncMock(
                    return_value=mock_client_cls.return_value
                )
                mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

                await p.search(SearchQuery(query="google"))
                sent = mock_client_cls.return_value.post.await_args.kwargs["json"]

        assert sent["tbs"] == "qdr:w"
        assert sent["q"] == "google"


# --- Tavily ---


class TestTavilyProvider:
    def test_is_available_with_key(self):
        from argus.providers.tavily import TavilyProvider

        p = TavilyProvider(ProviderConfig(enabled=True, api_key="key"))
        assert p.is_available() is True

    @pytest.mark.asyncio
    async def test_search_normalizes_results(self):
        from argus.providers.tavily import TavilyProvider

        p = TavilyProvider(ProviderConfig(enabled=True, api_key="key"))

        mock_response = {
            "results": [
                {
                    "url": "https://tavily.com",
                    "title": "Tavily",
                    "content": "AI search",
                    "score": 0.95,
                },
            ]
        }

        with patch("argus.providers.tavily.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.post = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="tavily")
            batch = await p.search(query)

            results = batch.results

        assert len(results) == 1
        assert results[0].score == 0.95


# --- Exa ---


class TestExaProvider:
    def test_is_available_with_key(self):
        from argus.providers.exa import ExaProvider

        p = ExaProvider(ProviderConfig(enabled=True, api_key="key"))
        assert p.is_available() is True

    @pytest.mark.asyncio
    async def test_search_normalizes_results(self):
        from argus.providers.exa import ExaProvider

        p = ExaProvider(ProviderConfig(enabled=True, api_key="key"))

        mock_response = {
            "results": [
                {
                    "url": "https://exa.ai",
                    "title": "Exa",
                    "text": "Neural search",
                    "score": 0.88,
                    "id": "abc",
                },
            ]
        }

        with patch("argus.providers.exa.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.post = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="exa")
            batch = await p.search(query)

            results = batch.results

        assert len(results) == 1
        assert results[0].url == "https://exa.ai"
        assert results[0].metadata["id"] == "abc"


# --- SearchAPI ---


class TestSearchApiProvider:
    def test_searchapi_available_with_key(self):
        from argus.providers.searchapi import SearchApiProvider

        p = SearchApiProvider(ProviderConfig(enabled=True, api_key="key"))
        assert p.is_available() is True

    def test_searchapi_missing_key_status(self):
        from argus.providers.searchapi import SearchApiProvider

        p = SearchApiProvider(ProviderConfig(enabled=True, api_key=""))
        assert p.status() == ProviderStatus.UNAVAILABLE_MISSING_KEY

    @pytest.mark.asyncio
    async def test_searchapi_normalizes_organic_results(self):
        from argus.providers.searchapi import SearchApiProvider

        p = SearchApiProvider(ProviderConfig(enabled=True, api_key="key"))

        mock_response = {
            "organic_results": [
                {
                    "link": "https://example.com",
                    "title": "Example",
                    "snippet": "Example result",
                    "position": 1,
                },
            ],
            "search_metadata": {"status": "Success"},
        }

        with patch("argus.providers.searchapi.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.get = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            batch = await p.search(SearchQuery(query="example"))

            results, trace = batch.results, batch.trace

        assert len(results) == 1
        assert results[0].url == "https://example.com"
        assert results[0].provider == ProviderName.SEARCHAPI
        assert trace.status == "success"


# --- Optional providers ---


class TestOptionalProviders:
    def test_you_not_available(self):
        from argus.providers.you import YouProvider

        p = YouProvider(ProviderConfig())
        assert p.is_available() is False

    def test_valyu_not_available(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig())
        assert p.is_available() is False

    @pytest.mark.asyncio
    async def test_you_returns_empty(self):
        from argus.providers.you import YouProvider

        p = YouProvider(ProviderConfig())
        batch = await p.search(SearchQuery(query="test"))

        results, trace = batch.results, batch.trace
        assert results == []
        assert trace.status == "skipped"

    @pytest.mark.asyncio
    async def test_valyu_returns_empty_when_disabled(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig())
        batch = await p.search(SearchQuery(query="test"))

        results, trace = batch.results, batch.trace
        assert results == []
        assert trace.status == "skipped"


# --- Valyu ---


class TestValyuProvider:
    def test_is_available_with_key(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig(enabled=True, api_key="val_test_key"))
        assert p.is_available() is True

    def test_not_available_without_key(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig(enabled=True, api_key=""))
        assert p.is_available() is False

    def test_status_missing_key(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig(enabled=True, api_key=""))
        assert p.status() == ProviderStatus.UNAVAILABLE_MISSING_KEY

    def test_status_disabled(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig(enabled=False))
        assert p.status() == ProviderStatus.DISABLED_BY_CONFIG

    @pytest.mark.asyncio
    async def test_search_normalizes_results(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig(enabled=True, api_key="val_test_key"))

        mock_response = {
            "success": True,
            "tx_id": "tx_test123",
            "query": "test query",
            "results": [
                {
                    "id": "https://example.com",
                    "title": "Example",
                    "url": "https://example.com",
                    "content": "A test page with content",
                    "description": "A page",
                    "source": "web",
                    "price": 0.0015,
                    "length": 5000,
                    "relevance_score": 0.95,
                    "data_type": "unstructured",
                    "source_type": "website",
                },
                {"id": "", "title": "Empty URL", "url": "", "content": "skip me"},
            ],
            "results_by_source": {"web": 1},
            "total_deduction_dollars": 0.0015,
            "total_characters": 5000,
        }

        with patch("argus.providers.valyu.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.post = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="test query")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert len(results) == 1
        assert results[0].url == "https://example.com"
        assert results[0].title == "Example"
        assert results[0].snippet == "A page"
        assert results[0].provider.value == "valyu"
        assert results[0].score == 0.95
        assert trace.status == "success"
        assert trace.results_count == 1
        assert trace.credit_info["cost_usd"] == 0.0015

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("reported_charge", "has_authoritative_charge"),
        [(None, False), (0.0, True)],
    )
    async def test_search_preserves_missing_charge_distinct_from_explicit_zero(
        self,
        reported_charge,
        has_authoritative_charge,
    ):
        from argus.providers.valyu import ValyuProvider

        provider = ValyuProvider(ProviderConfig(enabled=True, api_key="val_test_key"))
        payload = {"success": True, "tx_id": "tx-test", "results": []}
        if reported_charge is not None:
            payload["total_deduction_dollars"] = reported_charge

        with patch("argus.providers.valyu.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.post = AsyncMock(
                return_value=_make_mock_response(payload)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)
            batch = await provider.search(SearchQuery(query="test"))

            trace = batch.trace

        assert ("cost_usd" in trace.credit_info) is has_authoritative_charge
        if has_authoritative_charge:
            assert trace.credit_info["cost_usd"] == 0.0

    @pytest.mark.asyncio
    async def test_search_handles_api_error(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig(enabled=True, api_key="val_test_key"))

        mock_response = {
            "success": False,
            "error": "Insufficient credits",
        }

        with patch("argus.providers.valyu.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.post = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="test")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert results == []
        assert trace.status == "error"
        assert batch.failure is not None
        assert batch.failure.category.value == "balance_exhausted"
        assert "Insufficient credits" not in trace.error

    @pytest.mark.asyncio
    async def test_search_handles_connection_error(self):
        from argus.providers.valyu import ValyuProvider

        p = ValyuProvider(ProviderConfig(enabled=True, api_key="val_test_key"))

        with patch("argus.providers.valyu.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.post = AsyncMock(
                side_effect=Exception("connection refused")
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="test")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert results == []
        assert trace.status == "error"


# --- GitHub ---


class TestGitHubProvider:
    def test_is_available_when_enabled(self):
        from argus.providers.github import GitHubProvider

        p = GitHubProvider(ProviderConfig(enabled=True))
        assert p.is_available() is True

    def test_not_available_when_disabled(self):
        from argus.providers.github import GitHubProvider

        p = GitHubProvider(ProviderConfig(enabled=False))
        assert p.is_available() is False

    def test_status_disabled(self):
        from argus.providers.github import GitHubProvider

        p = GitHubProvider(ProviderConfig(enabled=False))
        assert p.status() == ProviderStatus.DISABLED_BY_CONFIG

    @pytest.mark.asyncio
    async def test_search_normalizes_results(self):
        from argus.providers.github import GitHubProvider

        p = GitHubProvider(ProviderConfig(enabled=True))

        mock_response = {
            "total_count": 1,
            "items": [
                {
                    "full_name": "Khamel83/argus",
                    "html_url": "https://github.com/Khamel83/argus",
                    "description": "Search broker for AI agents",
                    "stargazers_count": 42,
                    "language": "Python",
                    "forks_count": 5,
                    "topics": ["search", "mcp"],
                    "updated_at": "2026-04-13T00:00:00Z",
                },
            ],
        }

        with patch("argus.providers.github.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.get = AsyncMock(
                return_value=_make_mock_response(mock_response)
            )
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="argus search broker")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert len(results) == 1
        assert results[0].url == "https://github.com/Khamel83/argus"
        assert results[0].title == "Khamel83/argus"
        assert results[0].snippet == "Search broker for AI agents"
        assert results[0].domain == "github.com"
        assert results[0].metadata["stars"] == 42
        assert trace.status == "success"

    @pytest.mark.asyncio
    async def test_search_handles_rate_limit(self):
        from argus.providers.github import GitHubProvider

        p = GitHubProvider(ProviderConfig(enabled=True))

        mock_resp = MagicMock()
        mock_resp.status_code = 403
        mock_resp.headers = {"X-RateLimit-Remaining": "0"}
        mock_resp.json.return_value = {"message": "API rate limit exceeded"}
        mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
            "rate limit", request=MagicMock(), response=mock_resp
        )

        with patch("argus.providers.github.httpx.AsyncClient") as mock_client_cls:
            mock_client_cls.return_value.get = AsyncMock(return_value=mock_resp)
            mock_client_cls.return_value.__aenter__ = AsyncMock(
                return_value=mock_client_cls.return_value
            )
            mock_client_cls.return_value.__aexit__ = AsyncMock(return_value=False)

            query = SearchQuery(query="test")
            batch = await p.search(query)

            results, trace = batch.results, batch.trace

        assert results == []
        assert trace.status == "error"
        assert batch.failure is not None
        assert batch.failure.category.value == "rate_limited"


@pytest.mark.parametrize(
    ("provider_name", "factory"),
    [
        (
            ProviderName.SEARXNG,
            lambda: __import__(
                "argus.providers.searxng", fromlist=["SearXNGProvider"]
            ).SearXNGProvider(SearXNGConfig()),
        ),
        (
            ProviderName.BRAVE,
            lambda: __import__(
                "argus.providers.brave", fromlist=["BraveProvider"]
            ).BraveProvider(ProviderConfig(enabled=True, api_key="key")),
        ),
        (
            ProviderName.SERPER,
            lambda: __import__(
                "argus.providers.serper", fromlist=["SerperProvider"]
            ).SerperProvider(ProviderConfig(enabled=True, api_key="key")),
        ),
        (
            ProviderName.TAVILY,
            lambda: __import__(
                "argus.providers.tavily", fromlist=["TavilyProvider"]
            ).TavilyProvider(ProviderConfig(enabled=True, api_key="key")),
        ),
        (
            ProviderName.EXA,
            lambda: __import__(
                "argus.providers.exa", fromlist=["ExaProvider"]
            ).ExaProvider(ProviderConfig(enabled=True, api_key="key")),
        ),
        (
            ProviderName.SEARCHAPI,
            lambda: __import__(
                "argus.providers.searchapi", fromlist=["SearchApiProvider"]
            ).SearchApiProvider(ProviderConfig()),
        ),
        (
            ProviderName.YOU,
            lambda: __import__(
                "argus.providers.you", fromlist=["YouProvider"]
            ).YouProvider(ProviderConfig()),
        ),
        (
            ProviderName.VALYU,
            lambda: __import__(
                "argus.providers.valyu", fromlist=["ValyuProvider"]
            ).ValyuProvider(ProviderConfig()),
        ),
        (
            ProviderName.GITHUB,
            lambda: __import__(
                "argus.providers.github", fromlist=["GitHubProvider"]
            ).GitHubProvider(ProviderConfig(enabled=True)),
        ),
    ],
)
class TestProviderContracts:
    def test_implements_base_provider_contract(self, provider_name, factory):
        from argus.providers.base import BaseProvider

        provider = factory()

        assert isinstance(provider, BaseProvider)
        assert provider.name == provider_name
        assert isinstance(provider.status(), ProviderStatus)
        assert isinstance(provider.is_available(), bool)
        assert inspect.iscoroutinefunction(provider.search)
