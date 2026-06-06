"""Tests for authenticated content extraction."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest


@pytest.fixture(autouse=True)
def _clear_global_state():
    """Reset module-level state between tests."""
    import argus.extraction.auth_extractor as ae
    ae._browser = None
    ae._contexts.clear()
    ae.OBScura_CDP_URL = ""
    yield


class TestExtractAuthenticated:
    @pytest.mark.asyncio
    async def test_extract_authenticated_success(self, monkeypatch):
        monkeypatch.setattr("argus.extraction.auth_extractor.needs_auth", lambda url: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.can_authenticate", lambda d: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.get_cookie_path", lambda d: MagicMock())
        monkeypatch.setattr("argus.extraction.auth_extractor.load_editthiscookie_json", lambda p: [{"name": "x", "value": "y"}])
        monkeypatch.setattr("argus.extraction.auth_extractor.is_safe_url", lambda u: (True, ""))
        monkeypatch.setattr("argus.extraction.auth_extractor.record_auth_request", lambda d, success, status_code=0: None)

        mock_page = AsyncMock()
        mock_response = MagicMock()
        mock_response.status = 200
        mock_page.goto = AsyncMock(return_value=mock_response)
        mock_page.url = "https://nytimes.com/article"
        mock_page.content = AsyncMock(return_value="<html><body>Article content here</body></html>")
        mock_page.title = AsyncMock(return_value="Test Article")

        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_context.add_cookies = AsyncMock(return_value=None)

        mock_browser = AsyncMock()
        mock_browser.is_connected = MagicMock(return_value=True)
        mock_browser.new_context = AsyncMock(return_value=mock_context)

        with patch("argus.extraction.auth_extractor._get_browser", new=AsyncMock(return_value=mock_browser)):
            with patch("argus.extraction.auth_extractor._get_context", new=AsyncMock(return_value=mock_context)):
                with patch("argus.extraction.auth_extractor._extract_from_html", return_value="Article text here. " * 20):
                    from argus.extraction.auth_extractor import extract_authenticated
                    result = await extract_authenticated("https://nytimes.com/article", "nytimes.com")
                    assert result is not None
                    assert result.text == ("Article text here. " * 20)
                    assert result.title == "Test Article"

    @pytest.mark.asyncio
    async def test_extract_authenticated_no_auth_needed(self):
        from argus.extraction.auth_extractor import extract_authenticated
        result = await extract_authenticated("https://example.com/article", "example.com")
        assert result is None

    @pytest.mark.asyncio
    async def test_extract_authenticated_no_cookies(self, monkeypatch):
        monkeypatch.setattr("argus.extraction.auth_extractor.needs_auth", lambda url: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.can_authenticate", lambda d: False)
        from argus.extraction.auth_extractor import extract_authenticated
        result = await extract_authenticated("https://nytimes.com/article", "nytimes.com")
        assert result is not None
        assert "cannot authenticate" in (result.error or "")

    @pytest.mark.asyncio
    async def test_extract_authenticated_401_detected(self, monkeypatch):
        monkeypatch.setattr("argus.extraction.auth_extractor.needs_auth", lambda url: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.can_authenticate", lambda d: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.get_cookie_path", lambda d: MagicMock())
        monkeypatch.setattr("argus.extraction.auth_extractor.load_editthiscookie_json", lambda p: [{"name": "x", "value": "y"}])
        monkeypatch.setattr("argus.extraction.auth_extractor.is_safe_url", lambda u: (True, ""))

        record_calls = []
        monkeypatch.setattr("argus.extraction.auth_extractor.record_auth_request", lambda d, success, status_code=0: record_calls.append((d, success, status_code)))

        mock_response = MagicMock()
        mock_response.status = 401
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(return_value=mock_response)
        mock_page.url = "https://nytimes.com/article"

        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_browser = AsyncMock()
        mock_browser.is_connected = MagicMock(return_value=True)
        mock_browser.new_context = AsyncMock(return_value=mock_context)

        with patch("argus.extraction.auth_extractor._get_browser", new=AsyncMock(return_value=mock_browser)):
            with patch("argus.extraction.auth_extractor._get_context", new=AsyncMock(return_value=mock_context)):
                from argus.extraction.auth_extractor import extract_authenticated
                result = await extract_authenticated("https://nytimes.com/article", "nytimes.com")
                assert result is None
                assert len(record_calls) == 1
                assert record_calls[0][2] == 401

    @pytest.mark.asyncio
    async def test_extract_authenticated_empty_page(self, monkeypatch):
        monkeypatch.setattr("argus.extraction.auth_extractor.needs_auth", lambda url: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.can_authenticate", lambda d: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.get_cookie_path", lambda d: MagicMock())
        monkeypatch.setattr("argus.extraction.auth_extractor.load_editthiscookie_json", lambda p: [{"name": "x", "value": "y"}])
        monkeypatch.setattr("argus.extraction.auth_extractor.is_safe_url", lambda u: (True, ""))

        record_calls = []
        monkeypatch.setattr("argus.extraction.auth_extractor.record_auth_request", lambda d, success, status_code=0: record_calls.append((d, success, status_code)))

        mock_response = MagicMock()
        mock_response.status = 200
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(return_value=mock_response)
        mock_page.url = "https://nytimes.com/article"
        mock_page.content = AsyncMock(return_value="")

        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_browser = AsyncMock()
        mock_browser.is_connected = MagicMock(return_value=True)
        mock_browser.new_context = AsyncMock(return_value=mock_context)

        with patch("argus.extraction.auth_extractor._get_browser", new=AsyncMock(return_value=mock_browser)):
            with patch("argus.extraction.auth_extractor._get_context", new=AsyncMock(return_value=mock_context)):
                from argus.extraction.auth_extractor import extract_authenticated
                result = await extract_authenticated("https://nytimes.com/article", "nytimes.com")
                assert result is None

    @pytest.mark.asyncio
    async def test_extract_authenticated_short_content(self, monkeypatch):
        monkeypatch.setattr("argus.extraction.auth_extractor.needs_auth", lambda url: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.can_authenticate", lambda d: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.get_cookie_path", lambda d: MagicMock())
        monkeypatch.setattr("argus.extraction.auth_extractor.load_editthiscookie_json", lambda p: [{"name": "x", "value": "y"}])
        monkeypatch.setattr("argus.extraction.auth_extractor.is_safe_url", lambda u: (True, ""))
        monkeypatch.setattr("argus.extraction.auth_extractor._extract_from_html", lambda html: "short")

        record_calls = []
        monkeypatch.setattr("argus.extraction.auth_extractor.record_auth_request", lambda d, success, status_code=0: record_calls.append((d, success, status_code)))

        mock_response = MagicMock()
        mock_response.status = 200
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(return_value=mock_response)
        mock_page.url = "https://nytimes.com/article"
        mock_page.content = AsyncMock(return_value="<html>short</html>")

        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_browser = AsyncMock()
        mock_browser.is_connected = MagicMock(return_value=True)
        mock_browser.new_context = AsyncMock(return_value=mock_context)

        with patch("argus.extraction.auth_extractor._get_browser", new=AsyncMock(return_value=mock_browser)):
            with patch("argus.extraction.auth_extractor._get_context", new=AsyncMock(return_value=mock_context)):
                from argus.extraction.auth_extractor import extract_authenticated
                result = await extract_authenticated("https://nytimes.com/article", "nytimes.com")
                assert result is None

    @pytest.mark.asyncio
    async def test_extract_authenticated_ssrf_blocked(self, monkeypatch):
        monkeypatch.setattr("argus.extraction.auth_extractor.needs_auth", lambda url: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.can_authenticate", lambda d: True)
        monkeypatch.setattr("argus.extraction.auth_extractor.get_cookie_path", lambda d: MagicMock())
        monkeypatch.setattr("argus.extraction.auth_extractor.load_editthiscookie_json", lambda p: [{"name": "x", "value": "y"}])
        monkeypatch.setattr("argus.extraction.auth_extractor.is_safe_url", lambda u: (False, "unsafe redirect"))

        record_calls = []
        monkeypatch.setattr("argus.extraction.auth_extractor.record_auth_request", lambda d, success, status_code=0: record_calls.append((d, success, status_code)))

        mock_response = MagicMock()
        mock_response.status = 200
        mock_page = AsyncMock()
        mock_page.goto = AsyncMock(return_value=mock_response)
        mock_page.url = "http://localhost:8080/admin"

        mock_context = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_browser = AsyncMock()
        mock_browser.is_connected = MagicMock(return_value=True)
        mock_browser.new_context = AsyncMock(return_value=mock_context)

        with patch("argus.extraction.auth_extractor._get_browser", new=AsyncMock(return_value=mock_browser)):
            with patch("argus.extraction.auth_extractor._get_context", new=AsyncMock(return_value=mock_context)):
                from argus.extraction.auth_extractor import extract_authenticated
                result = await extract_authenticated("https://nytimes.com/article", "nytimes.com")
                assert result is None


class TestGetBrowser:
    @pytest.mark.asyncio
    async def test_get_browser_obscura_cdp(self, monkeypatch):
        import argus.extraction.auth_extractor as ae
        ae._browser = None
        monkeypatch.setattr("argus.extraction.auth_extractor.OBScura_CDP_URL", "http://obscura:9222")

        mock_browser = MagicMock()
        mock_browser.is_connected = MagicMock(return_value=True)

        mock_pw = AsyncMock()
        mock_chromium = AsyncMock()
        mock_chromium.connect_over_cdp = AsyncMock(return_value=mock_browser)
        mock_pw.chromium = mock_chromium

        async def fake_start():
            return mock_pw

        with patch("playwright.async_api.async_playwright", return_value=MagicMock(start=fake_start)):
            browser = await ae._get_browser()
            assert browser is mock_browser
            mock_chromium.connect_over_cdp.assert_awaited_once_with("http://obscura:9222")

    @pytest.mark.asyncio
    async def test_get_browser_fallback_headless(self, monkeypatch):
        import argus.extraction.auth_extractor as ae
        ae._browser = None
        monkeypatch.setattr("argus.extraction.auth_extractor.OBScura_CDP_URL", "http://obscura:9222")

        mock_browser = MagicMock()
        mock_browser.is_connected = MagicMock(return_value=True)

        mock_pw = AsyncMock()
        mock_chromium = AsyncMock()
        mock_chromium.connect_over_cdp = AsyncMock(side_effect=Exception("Connection refused"))
        mock_chromium.launch = AsyncMock(return_value=mock_browser)
        mock_pw.chromium = mock_chromium

        async def fake_start():
            return mock_pw

        with patch("playwright.async_api.async_playwright", return_value=MagicMock(start=fake_start)):
            browser = await ae._get_browser()
            assert browser is mock_browser
            mock_chromium.launch.assert_awaited_once_with(headless=True)
