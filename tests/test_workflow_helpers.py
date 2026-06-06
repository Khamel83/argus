"""Tests for workflow service helper functions (argus/workflows/service.py)."""

from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest


class TestSlugFromUrl:
    def test_slug_from_url_basic(self):
        from argus.workflows.service import _slug_from_url
        result = _slug_from_url("https://example.com/some-page")
        assert "example" in result

    def test_slug_from_url_no_path(self):
        from argus.workflows.service import _slug_from_url
        result = _slug_from_url("https://example.com")
        assert result


class TestLeadText:
    def test_lead_text_short(self):
        from argus.workflows.service import _lead_text
        result = _lead_text("Hello world")
        assert result == "Hello world..."

    def test_lead_text_truncated(self):
        from argus.workflows.service import _lead_text
        text = "A " + "very " * 100 + "end"
        result = _lead_text(text, limit=30)
        assert len(result) <= 33

    def test_lead_text_ends_with_period(self):
        from argus.workflows.service import _lead_text
        result = _lead_text("Hello world. Next sentence.", limit=20)
        assert result.startswith("Hello world.")

    def test_lead_text_empty(self):
        from argus.workflows.service import _lead_text
        result = _lead_text("", limit=10)
        assert result == ""


class TestCaptureExplicitUrls:
    @pytest.mark.asyncio
    async def test_capture_explicit_urls_soft_limit(self, monkeypatch, tmp_path):
        from argus.workflows.models import WorkflowKind, WorkflowResult, WorkflowStatus
        from argus.workflows import service as ws

        run = WorkflowResult(
            run_id="test",
            kind=WorkflowKind.CAPTURE_SITE,
            status=WorkflowStatus.RUNNING,
            target="https://example.com",
            snapshot_dir=str(tmp_path / "snapshots"),
        )

        urls = [f"https://example.com/page/{i}" for i in range(5)]
        ws.extract_url = AsyncMock(side_effect=lambda u, domain=None: type("R", (), {
            "error": None, "text": "Some content here " * 30, "word_count": 90,
            "title": f"Page {u}", "extractor": type("E", (), {"value": "trafilatura"})(),
            "egress": "datacenter", "machine": "test", "quality_passed": True,
            "completeness_result": type("C", (), {"is_complete": True, "confidence": 0.95})(),
        })())
        monkeypatch.setattr(ws, "extract_url", ws.extract_url)

        from argus.workflows.service import WorkflowService
        from argus.broker.router import SearchBroker

        service = WorkflowService(MagicMock(spec=SearchBroker))
        docs, citations = await service._capture_explicit_urls(
            run, urls, section="test", role="source", source_type="web",
            soft_page_limit=2, hard_page_limit=5,
        )
        assert len(docs) <= 2
        assert len(citations) <= 2

    @pytest.mark.asyncio
    async def test_capture_explicit_urls_dedup(self, monkeypatch, tmp_path):
        from argus.workflows.models import WorkflowKind, WorkflowResult, WorkflowStatus
        from argus.workflows import service as ws

        run = WorkflowResult(
            run_id="test2",
            kind=WorkflowKind.CAPTURE_SITE,
            status=WorkflowStatus.RUNNING,
            target="https://example.com",
            snapshot_dir=str(tmp_path / "snapshots"),
        )

        url = "https://example.com/page"
        ws.extract_url = AsyncMock(return_value=type("R", (), {
            "error": None, "text": "Some content here " * 30, "word_count": 90,
            "title": "Page", "extractor": type("E", (), {"value": "trafilatura"})(),
            "egress": "datacenter", "machine": "test", "quality_passed": True,
            "completeness_result": type("C", (), {"is_complete": True, "confidence": 0.95})(),
        })())
        monkeypatch.setattr(ws, "extract_url", ws.extract_url)

        from argus.workflows.service import WorkflowService
        from argus.broker.router import SearchBroker

        service = WorkflowService(MagicMock(spec=SearchBroker))
        docs, citations = await service._capture_explicit_urls(
            run, [url, url, url], section="test", role="source", source_type="web",
        )
        assert len(docs) == 3


class TestLoadSitemapUrls:
    @pytest.mark.asyncio
    async def test_load_sitemap_urls_xml_parse(self, monkeypatch):
        from argus.workflows.service import WorkflowService

        xml_content = """<?xml version="1.0"?>
        <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
            <url><loc>https://example.com/page1</loc></url>
            <url><loc>https://example.com/page2</loc></url>
        </urlset>"""

        mock_resp = MagicMock()
        mock_resp.text = xml_content
        mock_resp.raise_for_status = MagicMock()

        async def mock_get(url, timeout=10, follow_redirects=True):
            return mock_resp

        with patch("httpx.AsyncClient.get", mock_get):
            service = WorkflowService(MagicMock())
            urls = await service._load_sitemap_urls("https://example.com")
            assert len(urls) == 2
            assert "https://example.com/page1" in urls

    @pytest.mark.asyncio
    async def test_load_sitemap_urls_empty(self, monkeypatch):
        from argus.workflows.service import WorkflowService

        async def mock_get(url, timeout=10, follow_redirects=True):
            raise Exception("Network error")

        with patch("httpx.AsyncClient.get", mock_get):
            service = WorkflowService(MagicMock())
            urls = await service._load_sitemap_urls("https://example.com")
            assert urls == []


class TestFetchLinks:
    @pytest.mark.asyncio
    async def test_fetch_links_error(self):
        from argus.workflows.service import WorkflowService

        async def mock_get(url, timeout=10, follow_redirects=True, headers=None):
            raise Exception("Network error")

        with patch("httpx.AsyncClient.get", mock_get):
            service = WorkflowService(MagicMock())
            links = await service._fetch_links("https://example.com")
            assert links == []


class TestSerializeRoundtrip:
    def test_serialize_roundtrip(self):
        from argus.workflows.models import (
            WorkflowKind, WorkflowResult, WorkflowStatus,
            WorkflowArtifact, StoredDocument, CitationRef, SummarySection,
        )
        from argus.workflows.service import WorkflowService, _parse_dt

        now = datetime.now()
        run = WorkflowResult(
            run_id="rt-1",
            kind=WorkflowKind.RECOVER_ARTICLE,
            status=WorkflowStatus.COMPLETED,
            target="https://example.com/post",
            created_at=now,
            started_at=now,
            finished_at=now,
            status_url="/api/workflows/rt-1",
            snapshot_dir="/tmp/snap",
            report_path="/tmp/report.md",
            manifest_path="/tmp/manifest.json",
            artifacts=[WorkflowArtifact(kind="report", path="/tmp/report.md", description="Full report")],
            documents=[StoredDocument(
                id="S1", url="https://example.com/post", title="Post",
                artifact_path="/tmp/doc.md", word_count=100, domain="example.com",
            )],
            citations=[CitationRef(id="S1", title="Post", url="https://example.com/post", artifact_path="/tmp/doc.md")],
            summary_sections=[SummarySection(heading="Summary", body="Body text", citation_ids=["S1"])],
            metadata={"key": "value"},
            error=None,
        )

        service = WorkflowService(MagicMock())
        serialized = service._serialize_run(run)
        deserialized = service._deserialize_run(serialized)

        assert deserialized.run_id == "rt-1"
        assert deserialized.kind == WorkflowKind.RECOVER_ARTICLE
        assert deserialized.status == WorkflowStatus.COMPLETED
        assert deserialized.target == "https://example.com/post"
        assert len(deserialized.artifacts) == 1
        assert deserialized.artifacts[0].kind == "report"
        assert len(deserialized.documents) == 1
        assert deserialized.documents[0].id == "S1"
        assert len(deserialized.citations) == 1
        assert deserialized.citations[0].id == "S1"
        assert len(deserialized.summary_sections) == 1
        assert deserialized.summary_sections[0].heading == "Summary"
        assert deserialized.metadata == {"key": "value"}

    def test_serialize_roundtrip_minimal(self):
        from argus.workflows.models import WorkflowKind, WorkflowResult, WorkflowStatus
        from argus.workflows.service import WorkflowService

        run = WorkflowResult(
            run_id="rt-min",
            kind=WorkflowKind.CAPTURE_SITE,
            status=WorkflowStatus.RUNNING,
            target="https://example.com",
        )

        service = WorkflowService(MagicMock())
        serialized = service._serialize_run(run)
        deserialized = service._deserialize_run(serialized)

        assert deserialized.run_id == "rt-min"
        assert deserialized.status == WorkflowStatus.RUNNING
