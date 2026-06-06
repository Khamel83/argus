"""Tests for API schemas — SSRF validation and response model construction."""

import pytest


class TestExtractRequestSSRF:
    def test_extract_request_valid_url(self):
        from argus.api.schemas import ExtractRequest
        req = ExtractRequest(url="https://example.com/article", mode="default")
        assert req.url == "https://example.com/article"
        assert req.mode == "default"

    def test_extract_request_localhost_blocked(self):
        from argus.api.schemas import ExtractRequest
        with pytest.raises(ValueError, match="Private/internal URLs"):
            ExtractRequest(url="http://localhost:8080/test")

    def test_extract_request_127_blocked(self):
        from argus.api.schemas import ExtractRequest
        with pytest.raises(ValueError, match="Private/internal URLs"):
            ExtractRequest(url="http://127.0.0.1/test")

    def test_extract_request_10_blocked(self):
        from argus.api.schemas import ExtractRequest
        with pytest.raises(ValueError, match="Private/internal URLs"):
            ExtractRequest(url="http://10.0.0.1/test")

    def test_extract_request_172_16_blocked(self):
        from argus.api.schemas import ExtractRequest
        with pytest.raises(ValueError, match="Private/internal URLs"):
            ExtractRequest(url="http://172.16.0.1/test")

    def test_extract_request_192_168_blocked(self):
        from argus.api.schemas import ExtractRequest
        with pytest.raises(ValueError, match="Private/internal URLs"):
            ExtractRequest(url="http://192.168.1.1/test")

    def test_extract_request_no_scheme_blocked(self):
        from argus.api.schemas import ExtractRequest
        with pytest.raises(ValueError, match="URL must start with http"):
            ExtractRequest(url="ftp://example.com/file")

    def test_extract_request_invalid_mode(self):
        from argus.api.schemas import ExtractRequest
        with pytest.raises(ValueError, match="Invalid extraction mode"):
            ExtractRequest(url="https://example.com", mode="bad_mode")

    def test_extract_request_archive_ingest_mode(self):
        from argus.api.schemas import ExtractRequest
        req = ExtractRequest(url="https://example.com/article", mode="archive_ingest")
        assert req.mode == "archive_ingest"


class TestSearchRequestValidation:
    def test_search_request_sanitize_query(self):
        from argus.api.schemas import SearchRequest
        req = SearchRequest(query="  hello\x00world\x1ftest  ", mode="discovery")
        assert req.query == "helloworldtest"

    def test_search_request_sanitize_control_chars(self):
        from argus.api.schemas import SearchRequest
        req = SearchRequest(query="\x00\x01\x02hello\x03", mode="discovery")
        assert req.query == "hello"

    def test_search_request_valid_providers(self):
        from argus.api.schemas import SearchRequest
        req = SearchRequest(query="test", mode="discovery", providers=["duckduckgo", "github"])
        assert req.providers == ["duckduckgo", "github"]

    def test_search_request_invalid_providers(self):
        from argus.api.schemas import SearchRequest
        with pytest.raises(ValueError, match="Unknown providers"):
            SearchRequest(query="test", mode="discovery", providers=["nonexistent_provider"])


class TestResponseModels:
    def test_extract_response(self):
        from argus.api.schemas import ExtractResponse
        resp = ExtractResponse(url="https://example.com", text="Hello", word_count=1)
        assert resp.url == "https://example.com"
        assert resp.word_count == 1
        assert resp.error is None

    def test_error_response(self):
        from argus.api.schemas import ErrorResponse
        resp = ErrorResponse(error="Something went wrong")
        assert resp.error == "Something went wrong"

    def test_paths_response(self):
        from argus.api.schemas import PathsResponse
        resp = PathsResponse(
            data_root="/data",
            docs_root="/data/docs",
            docs_cache_dir="/data/docs/cache",
            docs_cache_index="/data/docs/cache/.index.md",
            research_dir="/data/docs/research",
            workflow_runs_dir="/data/workflows/runs",
            snapshots_dir="/data/snapshots",
            imports_dir="/data/imports",
        )
        assert resp.data_root == "/data"
        assert resp.docs_root == "/data/docs"

    def test_workflow_run_response(self):
        from argus.api.schemas import WorkflowRunResponse
        resp = WorkflowRunResponse(
            run_id="wf-1",
            kind="recover-article",
            status="completed",
            target="https://example.com",
        )
        assert resp.run_id == "wf-1"
        assert resp.artifacts == []

    def test_assess_content_response(self):
        from argus.api.schemas import AssessContentResponse
        resp = AssessContentResponse(
            is_complete=True,
            confidence=0.95,
            truncation_type="none",
            signals=[],
            word_count=500,
            recommended_action="use",
        )
        assert resp.is_complete is True
        assert resp.recommended_action == "use"

    def test_search_response_basic(self):
        from argus.api.schemas import SearchResponse, SearchResultSchema
        results = [SearchResultSchema(url="https://a.com", title="A", snippet="Snippet")]
        resp = SearchResponse(
            query="test",
            mode="discovery",
            results=results,
            total_results=len(results),
        )
        assert resp.total_results == 1
        assert resp.results[0].url == "https://a.com"

    def test_provider_trace_schema(self):
        from argus.api.schemas import ProviderTraceSchema
        trace = ProviderTraceSchema(provider="duckduckgo", status="ok", results_count=5, latency_ms=120)
        assert trace.provider == "duckduckgo"
        assert trace.status == "ok"
