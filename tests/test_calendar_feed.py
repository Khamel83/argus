"""Calendar feeds return parsed events instead of an extraction failure."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from argus.extraction.calendar import (
    events_from_rendered_text,
    interpret_calendar_response,
    parse_calendar,
    url_is_calendar,
)
from argus.extraction.models import ExtractedContent, ExtractorName

_FIXTURE = "\r\n".join(
    [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Argus//Calendar Test//EN",
        "BEGIN:VEVENT",
        "UID:board-2026-03-15",
        "DTSTART:20260315T170000Z",
        "DTEND:20260315T180000Z",
        "SUMMARY:Board meeting",
        "LOCATION:Auditorium",
        "BEGIN:VALARM",
        "UID:alarm-uid",
        "SUMMARY:Alarm noise",
        "END:VALARM",
        "END:VEVENT",
        "BEGIN:VEVENT",
        "UID:holiday-2026-03-16",
        "DTSTART;VALUE=DATE:20260316",
        "SUMMARY:Local holiday",
        "END:VEVENT",
        "BEGIN:VEVENT",
        "UID:folded-summary",
        "DTSTART;TZID=America/Los_Angeles:20260317T090000",
        "DURATION:PT45M",
        "SUMMARY:Folded\\, long ",
        " summary",
        "LOCATION:Room 4",
        "END:VEVENT",
        "END:VCALENDAR",
        "",
    ]
)

_EXPECTED = (
    ("Board meeting", "2026-03-15T17:00:00Z", "2026-03-15T18:00:00Z", "Auditorium", "board-2026-03-15"),
    ("Local holiday", "2026-03-16", "", "", "holiday-2026-03-16"),
    (
        "Folded, long summary",
        "2026-03-17T09:00:00-07:00",
        "2026-03-17T09:45:00-07:00",
        "Room 4",
        "folded-summary",
    ),
)

_ICS_URL = "https://3rdstes.lausd.org/apps/events/calendar.ics"
_ICAL_URL = "https://west.lausd.org/apps/events/ical/?id=0"


def _rows(events):
    return [
        (event.summary, event.start, event.end, event.location, event.uid)
        for event in events
    ]


def test_parse_calendar_fixture_returns_event_fields():
    assert _rows(parse_calendar(_FIXTURE)) == list(_EXPECTED)


def test_rendered_calendar_preserves_a_blank_final_uid():
    body = _FIXTURE.replace("UID:folded-summary", "UID:")
    result = interpret_calendar_response(
        _ICS_URL, body, content_type="text/calendar", extractor=ExtractorName.TRAFILATURA
    )

    assert result.events[-1].uid == ""
    assert events_from_rendered_text(result.text) == result.events


def test_calendar_url_shape_is_generic():
    assert url_is_calendar(_ICS_URL)
    assert url_is_calendar(_ICAL_URL)
    assert url_is_calendar("https://calendar.example/team.ics")
    assert not url_is_calendar("https://www.lausd.org/apps/pages/index.jsp?type=d")
    assert not url_is_calendar("https://example.com/radical")


def test_html_ical_page_stays_on_the_page_extractor():
    result = interpret_calendar_response(
        _ICAL_URL,
        "<!doctype html><html><body>School page</body></html>",
        content_type="text/html",
        extractor=ExtractorName.PLAYWRIGHT,
    )

    assert result is None


@pytest.mark.asyncio
async def test_http_calendar_feed_returns_events():
    from argus.extraction.extractor import _extract_trafilatura

    response = MagicMock()
    response.text = _FIXTURE
    response.url = "https://calendar.example/events.ics"
    response.headers = {"content-type": "text/calendar; charset=utf-8"}
    response.raise_for_status = MagicMock()

    with patch(
        "argus.extraction.extractor.guarded_http_request",
        new=AsyncMock(return_value=response),
    ):
        result = await _extract_trafilatura("https://calendar.example/events.ics")

    assert result.error is None
    assert result.extractor is ExtractorName.TRAFILATURA
    assert _rows(result.events) == list(_EXPECTED)


def _feed_browser(
    url: str,
    payload: dict,
    *,
    navigation_error: BaseException | None = None,
    request_get=None,
):
    response = MagicMock()
    response.headers = {"content-type": "text/html"}
    page = MagicMock()
    # A download abort never commits a document, so the page URL stays blank.
    page.url = "about:blank" if navigation_error is not None else url
    page.goto = AsyncMock(
        side_effect=navigation_error if navigation_error is not None else None,
        return_value=None if navigation_error is not None else response,
    )
    page.evaluate = AsyncMock(return_value=payload)
    page.title = AsyncMock(return_value="Calendar")
    page.close = AsyncMock()
    context = MagicMock()
    context.new_page = AsyncMock(return_value=page)
    context.close = AsyncMock()
    if request_get is not None:
        context.request.get = request_get
    browser = MagicMock()
    browser.new_context = AsyncMock(return_value=context)
    browser.close = AsyncMock()
    browser.is_connected = MagicMock(return_value=True)
    playwright = MagicMock()
    playwright.stop = AsyncMock()
    return playwright, browser, page


@pytest.mark.asyncio
async def test_listed_host_ical_fetch_reads_the_feed_inside_the_browser(monkeypatch):
    from argus.extraction import playwright_extractor as extractor

    monkeypatch.setenv("ARGUS_PUBLIC_BROWSER_DOMAINS", "lausd.org")
    monkeypatch.setattr(extractor, "guarded_browser_session", AsyncMock(return_value=None))
    monkeypatch.setattr(extractor.asyncio, "sleep", AsyncMock())
    payload = {
        "status": 200,
        "contentType": "text/calendar; charset=utf-8",
        "body": _FIXTURE,
        "url": _ICAL_URL,
        "tooLarge": False,
    }
    playwright, browser, page = _feed_browser(
        _ICAL_URL,
        payload,
        navigation_error=RuntimeError("Download is starting"),
    )
    monkeypatch.setattr(
        extractor,
        "_launch_headed_browser",
        AsyncMock(return_value=(playwright, browser)),
    )

    result = await extractor.extract_playwright(_ICAL_URL)

    assert page.url == "about:blank"
    assert result.error is None
    assert _rows(result.events) == list(_EXPECTED)
    page.evaluate.assert_awaited_once()
    script, target = page.evaluate.await_args.args
    assert "fetch" in script
    assert "innerText" not in script
    assert target == _ICAL_URL
    browser.close.assert_awaited_once()
    playwright.stop.assert_awaited_once()


@pytest.mark.asyncio
async def test_listed_host_ics_fixture_returns_events_not_extraction_failed(
    monkeypatch,
    tmp_path,
):
    from argus.contracts import CanonicalOutcome
    from argus.extraction import playwright_extractor as extractor
    from argus.extraction.extractor import _cache, _domain_limiter, extract_url
    from argus.persistence.search_ledger import create_search_ledger_repository

    monkeypatch.setenv("ARGUS_PUBLIC_BROWSER_DOMAINS", "lausd.org")
    monkeypatch.setattr(extractor, "guarded_browser_session", AsyncMock(return_value=None))
    monkeypatch.setattr(extractor.asyncio, "sleep", AsyncMock())
    payload = {
        "status": 200,
        "contentType": "text/calendar",
        "body": _FIXTURE,
        "url": _ICS_URL,
        "tooLarge": False,
    }
    playwright, browser, page = _feed_browser(_ICS_URL, payload)
    monkeypatch.setattr(
        extractor,
        "_launch_headed_browser",
        AsyncMock(return_value=(playwright, browser)),
    )
    monkeypatch.setattr(
        "argus.extraction.extractor._extract_trafilatura",
        AsyncMock(return_value=ExtractedContent(url=_ICS_URL, error="trafilatura: HTTP 403")),
    )
    monkeypatch.setattr(
        "argus.extraction.obscura_extractor.extract_obscura",
        AsyncMock(return_value=ExtractedContent(url=_ICS_URL, error="obscura: failed")),
    )
    wayback = AsyncMock(return_value=ExtractedContent(url=_ICS_URL, error="wayback: failed"))
    archive = AsyncMock(
        return_value=ExtractedContent(url=_ICS_URL, error="archive_is: failed")
    )
    monkeypatch.setattr("argus.extraction.wayback_extractor.extract_wayback", wayback)
    monkeypatch.setattr("argus.extraction.archive_extractor.extract_archive_is", archive)
    _cache.clear()
    _domain_limiter.clear()
    repository = create_search_ledger_repository(f"sqlite:///{tmp_path / 'calendar.db'}")

    result = await extract_url(
        _ICS_URL,
        caller="calendar-test",
        repository=repository,
        use_evidence_authority=True,
        request_id="calendar-feed-listed-host",
    )

    assert result.accepted_outcome is CanonicalOutcome.SUCCESS
    assert result.error != "extraction_failed"
    assert result.error is None
    assert result.quality_passed is True
    assert result.extractor is ExtractorName.PLAYWRIGHT
    assert _rows(result.events) == list(_EXPECTED)
    assert "innerText" not in page.evaluate.await_args.args[0]
    wayback.assert_not_awaited()
    archive.assert_not_awaited()


def _context_response(status: int, url: str, *, location: str = "", body: str = ""):
    response = MagicMock()
    response.status = status
    response.url = url
    response.headers = {"location": location} if location else {
        "content-type": "text/calendar; charset=utf-8"
    }
    response.text = AsyncMock(return_value=body)
    return response


@pytest.mark.asyncio
async def test_context_calendar_request_checks_a_redirect_before_following_it(
    monkeypatch,
):
    from argus.extraction import playwright_extractor as extractor

    monkeypatch.setenv("ARGUS_PUBLIC_BROWSER_DOMAINS", "lausd.org")
    monkeypatch.setattr(extractor, "guarded_browser_session", AsyncMock(return_value=None))
    monkeypatch.setattr(extractor.asyncio, "sleep", AsyncMock())
    same_origin = "https://west.lausd.org/apps/events/ical/?next=1"
    cross_origin = "https://evil.example/secret.ics"
    cases = (
        (
            same_origin,
            same_origin,
            "playwright: unsafe redirect blocked: literal address is not public",
            None,
        ),
        (
            cross_origin,
            None,
            "playwright: calendar fetch left the feed origin",
            None,
        ),
        (
            same_origin,
            None,
            None,
            _FIXTURE,
        ),
    )
    for location, blocked, error, body in cases:
        trace: list[tuple[str, str]] = []

        def policy(
            target: str,
            blocked_url: str | None = blocked,
            seen: list[tuple[str, str]] = trace,
        ) -> tuple[bool, str]:
            seen.append(("check", target))
            if blocked_url is not None and target == blocked_url:
                return False, "literal address is not public"
            return True, ""

        async def request_get(
            target: str,
            redirect_to: str = location,
            payload: str = body or "",
            seen: list[tuple[str, str]] = trace,
            **kwargs,
        ):
            if kwargs.get("max_redirects") != 0:
                raise AssertionError(kwargs)
            seen.append(("get", target))
            if sum(kind == "get" for kind, _url in seen) == 1:
                return _context_response(302, target, location=redirect_to)
            return _context_response(200, target, body=payload)

        monkeypatch.setattr(extractor, "is_safe_url", policy)
        playwright, browser, page = _feed_browser(
            _ICAL_URL,
            {},
            request_get=request_get,
        )
        page.evaluate = AsyncMock(side_effect=RuntimeError("in-page fetch failed"))
        monkeypatch.setattr(
            extractor,
            "_launch_headed_browser",
            AsyncMock(return_value=(playwright, browser)),
        )

        result = await extractor.extract_playwright(_ICAL_URL)

        if error is not None:
            assert result.error == error
            assert ("get", location) not in trace
            if blocked is not None:
                assert trace == [("get", _ICAL_URL), ("check", blocked)]
            else:
                assert trace == [("get", _ICAL_URL)]
        else:
            assert result.error is None
            assert _rows(result.events) == list(_EXPECTED)
            assert trace[:3] == [
                ("get", _ICAL_URL),
                ("check", same_origin),
                ("get", same_origin),
            ]
