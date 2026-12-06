"""
Local Playwright Extraction - Headless browser for JS-rendered content.

Uses async Playwright with a reusable browser instance (singleton).

If ARGUS_OBSCURA_CDP_URL is set (e.g. ws://127.0.0.1:9222), Playwright connects
to an Obscura CDP server instead of launching headless Chrome. Obscura provides
built-in stealth (navigator.webdriver=undefined, fingerprint randomization) and
uses 30MB vs 200MB memory. Falls back to launching Chrome if connection fails.

When connected via Obscura CDP, extraction uses LP.getMarkdown for cleaner output.

Gracefully degrades if playwright is not installed.
"""

import asyncio
import importlib.util
import os
import subprocess
from urllib.parse import urljoin, urlsplit

from argus.acquisition.browser_policy import (
    ADMISSION_BASIS_PUBLIC_BROWSER_EXCEPTION,
    BrowserAdmission,
    admit_browser_url,
    failure_text,
    install_browser_policy,
)
from argus.acquisition.guarded import GuardedAcquisitionError, guarded_browser_session
from argus.extraction.calendar import (
    content_type_is_calendar,
    interpret_calendar_response,
    url_is_calendar,
)
from argus.extraction.models import ExtractedContent, ExtractorName
from argus.extraction.share_links import (
    SHARE_RENDER_SETTLE_SECONDS,
    ShareLink,
    normalize_share_link,
    share_access_failure,
    normalize_share_text,
)
from argus.acquisition.guarded import guarded_url_policy
from argus.logging import get_logger
from argus.runtime_manifest import inspect_playwright_browser_capability

logger = get_logger("extraction.playwright")
# Compatibility alias; URL decisions are centralized in Guarded Acquisition.
is_safe_url = guarded_url_policy

OBSCURA_CDP_URL = os.getenv("ARGUS_OBSCURA_CDP_URL", "")

_browser = None
_playwright_instance = None
_using_obscura_cdp = False
_PLAYWRIGHT_AVAILABLE = None
_browser_unavailable = False
_browser_lock: asyncio.Lock | None = None
_browser_start_count = 0
_remote_connection_count = 0
_browser_runtime_state = "unknown"
_browser_runtime_reason = "not_observed_since_restart"


def _browser_is_connected(browser) -> bool:
    """Return browser liveness without allowing a health probe to raise."""

    try:
        return bool(browser and browser.is_connected())
    except Exception:
        return False


def _check_playwright():
    global _PLAYWRIGHT_AVAILABLE
    if _PLAYWRIGHT_AVAILABLE is None:
        _PLAYWRIGHT_AVAILABLE = (
            importlib.util.find_spec("playwright.async_api") is not None
        )
        if not _PLAYWRIGHT_AVAILABLE:
            logger.debug(
                "playwright not installed — headless browser extraction disabled"
            )
    return _PLAYWRIGHT_AVAILABLE


def _get_browser_lock() -> asyncio.Lock:
    """Create the singleton initialization lock lazily for the active loop."""
    global _browser_lock
    if _browser_lock is None:
        _browser_lock = asyncio.Lock()
    return _browser_lock


async def _close_browser_resources() -> None:
    """Release singleton resources and clear their references before awaiting."""
    global _browser, _playwright_instance, _using_obscura_cdp

    browser, playwright_instance = _browser, _playwright_instance
    _browser = None
    _playwright_instance = None
    _using_obscura_cdp = False

    if browser:
        try:
            await browser.close()
        except Exception:
            logger.debug("Failed to close Playwright browser reason=close_failed")
    if playwright_instance:
        try:
            await playwright_instance.stop()
        except Exception:
            logger.debug("Failed to stop Playwright runtime reason=stop_failed")


async def _get_browser(admission: BrowserAdmission | None = None):
    """Get or create a shared browser instance.

    Tries Obscura CDP first (if ARGUS_OBSCURA_CDP_URL is set), then falls
    back to launching headless Chrome.  Direct callers must still present an
    admission; the default path refreshes the external policy itself.
    """
    global _browser, _playwright_instance, _using_obscura_cdp
    global _browser_unavailable, _browser_start_count, _remote_connection_count
    global _browser_runtime_state, _browser_runtime_reason

    if admission is None:
        try:
            await guarded_browser_session(
                "https://browser-policy.invalid/",
                caller_principal="playwright-runtime",
                request_id="browser-runtime",
            )
        except GuardedAcquisitionError:
            return None
        admission = await admit_browser_url(
            "https://browser-policy.invalid/",
            caller_principal="playwright-runtime",
            request_id="browser-runtime",
        )
        if not isinstance(admission, BrowserAdmission):
            return None

    async with _get_browser_lock():
        if _browser and _browser.is_connected():
            return _browser

        if _browser:
            await _close_browser_resources()

        if _browser_unavailable or not _check_playwright():
            return None

        try:
            from playwright.async_api import async_playwright

            _playwright_instance = await async_playwright().start()

            if OBSCURA_CDP_URL:
                try:
                    _browser = await _playwright_instance.chromium.connect_over_cdp(
                        OBSCURA_CDP_URL
                    )
                    _using_obscura_cdp = True
                    _remote_connection_count += 1
                    _browser_runtime_state = "healthy"
                    _browser_runtime_reason = None
                    logger.info("Connected to remote browser transport=cdp")
                    return _browser
                except Exception as exc:
                    logger.warning(
                        "Remote browser connection failed reason=connect_failed class=%s; "
                        "falling back to local browser",
                        type(exc).__name__,
                    )
                    _using_obscura_cdp = False

            _browser = await _playwright_instance.chromium.launch(
                headless=True,
                chromium_sandbox=True,
            )
            _browser_start_count += 1
            _browser_runtime_state = "healthy"
            _browser_runtime_reason = None
            return _browser
        except Exception as exc:
            logger.warning(
                "Failed to launch Playwright browser reason=launch_failed class=%s",
                type(exc).__name__,
            )
            await _close_browser_resources()
            _browser_unavailable = True
            _browser_runtime_state = "degraded"
            _browser_runtime_reason = "launch_failed"
            return None


_xvfb_process: subprocess.Popen | None = None
_xvfb_lock: asyncio.Lock | None = None
_XVFB_DISPLAY = os.getenv("ARGUS_BROWSER_XVFB_DISPLAY", ":99")


def _get_xvfb_lock() -> asyncio.Lock:
    global _xvfb_lock
    if _xvfb_lock is None:
        _xvfb_lock = asyncio.Lock()
    return _xvfb_lock


async def _ensure_virtual_display() -> str | None:
    """Return an X display for a headed browser, starting Xvfb once if needed.

    Serialized so concurrent requests cannot start competing Xvfb servers on
    the same display.
    """
    global _xvfb_process
    existing = os.environ.get("DISPLAY")
    if existing:
        return existing
    async with _get_xvfb_lock():
        process = _xvfb_process
        if process is not None and process.poll() is None:
            return _XVFB_DISPLAY
        try:
            process = subprocess.Popen(
                [
                    "Xvfb",
                    _XVFB_DISPLAY,
                    "-screen",
                    "0",
                    "1280x1024x24",
                    "-nolisten",
                    "tcp",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError as exc:
            logger.warning(
                "Virtual display unavailable reason=xvfb_missing class=%s",
                type(exc).__name__,
            )
            _xvfb_process = None
            return None
        try:
            await asyncio.sleep(0.5)
        except BaseException:
            # Do not orphan a server that would hold the display.
            process.terminate()
            raise
        if process.poll() is not None:
            logger.warning("Virtual display unavailable reason=xvfb_exited")
            _xvfb_process = None
            return None
        _xvfb_process = process
        return _XVFB_DISPLAY


def _stop_virtual_display() -> None:
    """Stop the Xvfb server this process started, if any."""
    global _xvfb_process
    process, _xvfb_process = _xvfb_process, None
    if process is not None and process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()


async def _launch_headed_browser():
    """Launch a one-request headed Chromium for public allow-list hosts (#264).

    Some public origins block headless clients but serve a normal browser.  The
    session is still bound by the same admission and resource guards.  Returns
    ``(playwright, browser)`` or ``(None, None)``.
    """
    if not _check_playwright():
        return None, None
    display = await _ensure_virtual_display()
    if display is None:
        return None, None
    playwright = None
    try:
        from playwright.async_api import async_playwright

        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(
            headless=False,
            chromium_sandbox=True,
            env={**os.environ, "DISPLAY": display},
        )
        return playwright, browser
    except BaseException as exc:
        if playwright is not None:
            try:
                await playwright.stop()
            except Exception:
                logger.debug("Failed to stop headed Playwright reason=stop_failed")
        if not isinstance(exc, Exception):
            raise
        logger.warning(
            "Failed to launch headed browser reason=launch_failed class=%s",
            type(exc).__name__,
        )
        return None, None


# Read live rendered text, preserving block boundaries and excluding CSS-hidden
# content. Shell ownership comes from DOM structure, never transcript words.
_SHARE_RENDER_SCRIPT = r"""() => {
    const visible = el => el.getClientRects().length > 0 &&
        getComputedStyle(el).visibility !== 'hidden' &&
        getComputedStyle(el).display !== 'none';
    const source = [...document.querySelectorAll('main, article, [role="main"]')].find(visible) ||
        (document.body && visible(document.body) ? document.body : null);
    if (!source) return {text: '', access_wall: false};
    const loginHeading = root => [...root.querySelectorAll('h1, h2, [role="heading"]')]
        .some(el => visible(el) && /^(sign[ -]?in|log[ -]?in)(?:\b|$)/i.test(el.innerText.trim()));
    const loginForm = root => [...root.querySelectorAll('form')].some(el => visible(el) && (
        [...el.querySelectorAll('input[type="password"]')].some(visible) ||
        /\/(?:login|signin|sign-in|auth)(?:\/|$|\?)/i.test(new URL(el.getAttribute('action') || '', location.href).pathname)
    ));
    const modalLogin = [...document.querySelectorAll('[role="dialog"], [aria-modal="true"]')]
        .some(el => visible(el) && loginHeading(el) && loginForm(el));
    // Direct page headings and explicit alert surfaces establish shell ownership;
    // headings nested inside transcript articles are not shell declarations.
    const denial = /^(access denied|(?:this )?(?:shared )?conversation (?:is )?(?:unavailable|not found)|(?:this )?(?:link|share) (?:is )?(?:expired|invalid))\.?$/i;
    const pageDenial = [...source.children].some(el =>
        visible(el) && el.matches('h1, [role="alert"]') && denial.test(el.innerText.trim()));
    const alertDenial = [...document.querySelectorAll('[role="alert"], [role="dialog"]')]
        .some(el => visible(el) && [...el.querySelectorAll('h1, h2, [role="heading"]')]
            .some(h => visible(h) && denial.test(h.innerText.trim())));
    return {text: source.innerText || '', access_wall:
        modalLogin || (loginHeading(source) && loginForm(source)) || pageDenial || alertDenial};

}"""


async def _settle_share_render(page, timeout_ms: int) -> None:
    """Best-effort wait for a client-rendered share transcript to paint.

    ``networkidle`` can time out on a polling SPA, so the wait is optional and
    followed by a bounded fixed settle window.
    """

    wait_for_state = getattr(page, "wait_for_load_state", None)
    if callable(wait_for_state):
        try:
            result = wait_for_state("networkidle", timeout=timeout_ms)
            if asyncio.iscoroutine(result) or isinstance(result, asyncio.Future):
                await result
        except Exception as exc:
            logger.debug(
                "Share render did not reach networkidle reason=idle_timeout class=%s",
                type(exc).__name__,
            )
    await asyncio.sleep(SHARE_RENDER_SETTLE_SECONDS)


# Read the feed from the admitted browser so a text/calendar response is the
# raw iCalendar body, not the empty document innerText of a download.
_CALENDAR_FETCH_SCRIPT = """async (targetUrl) => {
    const response = await fetch(targetUrl, {
        credentials: 'same-origin',
        redirect: 'follow',
        cache: 'no-store',
    });
    const contentType = response.headers.get('content-type') || '';
    const declared = Number(response.headers.get('content-length') || '0');
    if (declared > 2000000) {
        return {status: response.status, contentType, body: '', url: response.url, tooLarge: true};
    }
    const body = await response.text();
    if (body.length > 2000000) {
        return {status: response.status, contentType, body: '', url: response.url, tooLarge: true};
    }
    return {status: response.status, contentType, body, url: response.url, tooLarge: false};
}"""


def _same_http_origin(left: str, right: str) -> bool:
    """Return whether two URLs share an HTTP origin."""

    try:
        source = urlsplit(left)
        target = urlsplit(right)
    except ValueError:
        return False
    if source.scheme not in {"http", "https"} or target.scheme not in {"http", "https"}:
        return False
    source_port = source.port or (443 if source.scheme == "https" else 80)
    target_port = target.port or (443 if target.scheme == "https" else 80)
    return (
        source.scheme == target.scheme
        and (source.hostname or "").lower() == (target.hostname or "").lower()
        and source_port == target_port
    )


def _navigation_content_type(response) -> str:
    if response is None:
        return ""
    headers = getattr(response, "headers", None)
    if callable(headers):
        try:
            headers = headers()
        except Exception:
            return ""
    getter = getattr(headers, "get", None)
    if not callable(getter):
        return ""
    value = getter("content-type", "") or getter("Content-Type", "")
    return value if isinstance(value, str) else ""


_MAX_CALENDAR_REDIRECTS = 5
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
_BLANK_DOCUMENT_URLS = frozenset({"", "about:blank"})


class _CalendarRequestRefusal(Exception):
    """The context client stopped before it requested an unchecked URL."""

    def __init__(self, error: str) -> None:
        super().__init__(error)
        self.error = error


def _response_header(headers, name: str) -> str:
    getter = getattr(headers, "get", None)
    if not callable(getter):
        return ""
    for key in (name, name.lower(), name.title()):
        value = getter(key, "")
        if isinstance(value, str) and value:
            return value
    return ""


def _calendar_redirect_refusal(feed_url: str, target: str) -> str | None:
    """Return an error when ``target`` must not be requested."""

    if not _same_http_origin(feed_url, target):
        return "playwright: calendar fetch left the feed origin"
    safe, reason = is_safe_url(target)
    if not safe:
        return f"playwright: unsafe redirect blocked: {reason}"
    return None


async def _payload_from_context_response(response, url: str) -> dict:
    headers = getattr(response, "headers", {}) or {}
    content_type = _response_header(headers, "content-type")
    text = getattr(response, "text", None)
    body = text() if callable(text) else ""
    if asyncio.iscoroutine(body) or isinstance(body, asyncio.Future):
        body = await body
    if not isinstance(body, str):
        body = ""
    final_url = getattr(response, "url", url)
    status = getattr(response, "status", 0)
    return {
        "status": status,
        "contentType": content_type,
        "body": body,
        "url": final_url if isinstance(final_url, str) else url,
        "tooLarge": len(body) > 2_000_000,
    }


async def _payload_from_context_request(context, url: str) -> dict:
    """Read a feed with the browser context client when page fetch cannot run.

    ``APIRequestContext`` follows redirects on its own, and those hops never
    pass the page route guard. Each hop is a separate request with
    ``max_redirects=0``. The next URL is checked before it is requested.
    """

    request = getattr(context, "request", None)
    get = getattr(request, "get", None)
    if not callable(get):
        raise RuntimeError("calendar request is unavailable")
    current = url
    seen = {url}
    for _hop in range(_MAX_CALENDAR_REDIRECTS + 1):
        response = get(current, max_redirects=0)
        if asyncio.iscoroutine(response) or isinstance(response, asyncio.Future):
            response = await response
        status = getattr(response, "status", 0)
        if type(status) is not int or status not in _REDIRECT_STATUSES:
            return await _payload_from_context_response(response, current)
        location = _response_header(
            getattr(response, "headers", {}) or {}, "location"
        ).strip()
        if not location:
            raise _CalendarRequestRefusal("playwright: calendar fetch failed")
        try:
            target = urljoin(current, location)
        except ValueError:
            raise _CalendarRequestRefusal("playwright: calendar fetch failed") from None
        refusal = _calendar_redirect_refusal(url, target)
        if refusal is not None:
            raise _CalendarRequestRefusal(refusal)
        if target in seen or len(seen) > _MAX_CALENDAR_REDIRECTS:
            raise _CalendarRequestRefusal(
                "playwright: calendar redirect limit exceeded"
            )
        seen.add(target)
        current = target
    raise _CalendarRequestRefusal("playwright: calendar redirect limit exceeded")


async def _calendar_from_browser(
    page,
    context,
    url: str,
    *,
    navigation_aborted: bool = False,
) -> ExtractedContent | None:
    """Fetch one feed inside the admitted browser and parse its events."""

    page_url = getattr(page, "url", "") or ""
    if not isinstance(page_url, str):
        page_url = ""
    # A text/calendar download aborts navigation before a document commits, so
    # the page stays at about:blank. That blank page is not another origin.
    blank_after_abort = navigation_aborted and page_url in _BLANK_DOCUMENT_URLS
    if not blank_after_abort and not _same_http_origin(page_url, url):
        return ExtractedContent(
            url=url,
            error="playwright: calendar page is not on the feed origin",
        )
    try:
        payload = await page.evaluate(_CALENDAR_FETCH_SCRIPT, url)
    except Exception as exc:
        logger.debug(
            "In-page calendar fetch failed reason=fetch_failed class=%s",
            type(exc).__name__,
        )
        try:
            payload = await _payload_from_context_request(context, url)
        except _CalendarRequestRefusal as refusal:
            return ExtractedContent(url=url, error=refusal.error)
        except Exception as request_exc:
            logger.debug(
                "Context calendar fetch failed reason=request_failed class=%s",
                type(request_exc).__name__,
            )
            return ExtractedContent(url=url, error="playwright: calendar fetch failed")
    if not isinstance(payload, dict):
        return ExtractedContent(url=url, error="playwright: calendar fetch failed")
    if payload.get("tooLarge") is True:
        return ExtractedContent(url=url, error="playwright: calendar feed is too large")
    status = payload.get("status")
    if type(status) is not int or not 200 <= status <= 299:
        shown = status if type(status) is int else "error"
        return ExtractedContent(url=url, error=f"playwright: calendar HTTP {shown}")
    fetched_url = payload.get("url")
    if not isinstance(fetched_url, str) or not fetched_url:
        fetched_url = url
    if fetched_url != url:
        safe, reason = is_safe_url(fetched_url)
        if not safe:
            return ExtractedContent(
                url=url, error=f"playwright: unsafe redirect blocked: {reason}"
            )
        if not _same_http_origin(url, fetched_url):
            return ExtractedContent(
                url=url, error="playwright: calendar fetch left the feed origin"
            )
    body = payload.get("body")
    content_type = payload.get("contentType")
    return interpret_calendar_response(
        fetched_url,
        body if isinstance(body, str) else "",
        content_type=content_type if isinstance(content_type, str) else "",
        extractor=ExtractorName.PLAYWRIGHT,
    )


async def _extract_playwright(
    url: str,
    timeout_ms: int = 15000,
    *,
    share_link: ShareLink | None = None,
) -> ExtractedContent:
    """Extract content using headless browser (Obscura CDP or Chrome)."""
    try:
        await guarded_browser_session(
            url,
            caller_principal="playwright",
            request_id="extract-playwright",
        )
    except GuardedAcquisitionError as exc:
        return ExtractedContent(url=url, error=failure_text(exc.failure))
    admission = await admit_browser_url(url, caller_principal="playwright")
    if not isinstance(admission, BrowserAdmission):
        return ExtractedContent(url=url, error=failure_text(admission))

    headed_playwright = None
    if admission.basis == ADMISSION_BASIS_PUBLIC_BROWSER_EXCEPTION:
        headed_playwright, browser = await _launch_headed_browser()
    else:
        browser = await _get_browser(admission)
    if not browser:
        return ExtractedContent(url=url, error="playwright: not available")

    context = None
    page = None
    browser_cleanup_required = False
    try:
        context = await browser.new_context()
        policy_failure = await install_browser_policy(
            context,
            admission,
            url_checker=is_safe_url,
        )
        if policy_failure is not None:
            browser_cleanup_required = True
            return ExtractedContent(url=url, error=failure_text(policy_failure))
        page = await context.new_page()
        response = None
        navigation_aborted = False
        try:
            response = await page.goto(
                url, wait_until="domcontentloaded", timeout=timeout_ms
            )
        except Exception as exc:
            # A text/calendar response can abort document navigation because
            # the browser downloads it. The context still holds the challenge
            # cookies, so the feed fetch below can read the body.
            if share_link is not None or not url_is_calendar(url):
                raise
            navigation_aborted = True
            logger.debug(
                "Calendar navigation did not render reason=navigation_failed class=%s",
                type(exc).__name__,
            )
        final_url = page.url
        if response is not None and final_url and final_url != url:
            safe, reason = is_safe_url(final_url)
            if not safe:
                return ExtractedContent(
                    url=url, error=f"playwright: unsafe redirect blocked: {reason}"
                )
        if share_link is not None:
            # The share transcript is a client-rendered SPA; use a bounded
            # network-idle plus settle window instead of the default pause.
            await _settle_share_render(page, timeout_ms)
        else:
            await asyncio.sleep(1)
            if (
                url_is_calendar(url)
                or url_is_calendar(final_url or "")
                or content_type_is_calendar(_navigation_content_type(response))
            ):
                calendar = await _calendar_from_browser(
                    page,
                    context,
                    url,
                    navigation_aborted=navigation_aborted,
                )
                if calendar is not None:
                    return calendar

        title = await page.title()
        text = ""
        access_wall = False

        # Obscura CDP: use LP.getMarkdown for cleaner DOM-to-Markdown conversion
        if _using_obscura_cdp and share_link is None:
            try:
                cdp = await context.new_cdp_session(page)
                result = await cdp.send("LP.getMarkdown")
                text = result.get("markdown", "").strip()
                await cdp.detach()
            except Exception as exc:
                logger.debug(
                    "Browser markdown conversion failed reason=conversion_failed class=%s",
                    type(exc).__name__,
                )

        # Standard path (Chrome, or Obscura CDP fallback)
        if not text or len(text.split()) < 50:
            if share_link is not None:
                rendered = await page.evaluate(_SHARE_RENDER_SCRIPT)
                text = rendered["text"]
                access_wall = rendered["access_wall"] is True
            else:
                text = await page.evaluate("""() => {
                    const els = document.querySelectorAll('script, style, nav, footer, header, aside, iframe, noscript');
                    els.forEach(el => el.remove());
                    const main = document.querySelector('main, article, [role="main"], .post-content, .article-body, .entry-content');
                    const source = main || document.body;
                    return source.innerText || source.textContent || '';
                }""")
            text = text.strip() if text else ""

        if share_link is not None:
            # SPA navigation may happen during settling or text extraction.
            # Attribute and authorize the actual rendered destination.
            final_url = page.url
            safe, reason = is_safe_url(final_url or url)
            if not safe:
                return ExtractedContent(
                    url=url, error=f"playwright: unsafe redirect blocked: {reason}"
                )
            text = normalize_share_text(text)
            access_failure = share_access_failure(
                final_url or url, text, title or "", access_wall=access_wall
            )
            if access_failure is not None:
                return ExtractedContent(url=url, error=access_failure)

        if not text or len(text.strip()) < 100:
            return ExtractedContent(
                url=url, error="playwright: too little content after render"
            )

        return ExtractedContent(
            url=final_url or url,
            title=title or "",
            text=text,
            word_count=len(text.split()),
            extractor=ExtractorName.PLAYWRIGHT,
        )
    except asyncio.CancelledError:
        browser_cleanup_required = True
        raise
    except Exception as exc:
        error_name = type(exc).__name__.lower()
        error_text = str(exc).lower()
        browser_cleanup_required = (
            context is None
            or any(
                marker in error_name or marker in error_text
                for marker in (
                    "memory",
                    "oom",
                    "crash",
                    "targetclosed",
                    "browser has been closed",
                    "browser closed",
                )
            )
            or not _browser_is_connected(browser)
        )
        logger.debug(
            "Playwright extraction failed reason=request_failed class=%s",
            type(exc).__name__,
        )
        return ExtractedContent(url=url, error=f"playwright: {exc}")
    finally:
        if page:
            try:
                await page.close()
            except Exception:
                logger.debug("Failed to close Playwright page reason=close_failed")
        if context:
            try:
                await context.close()
            except Exception:
                logger.debug("Failed to close Playwright context reason=close_failed")
        if headed_playwright is not None:
            # The headed browser belongs to this request only.
            try:
                await browser.close()
            except Exception:
                logger.debug("Failed to close headed browser reason=close_failed")
            try:
                await headed_playwright.stop()
            except Exception:
                logger.debug("Failed to stop headed Playwright reason=stop_failed")
        elif browser_cleanup_required:
            await close_browser()


async def extract_playwright(url: str) -> ExtractedContent:
    """Public entry point for Playwright extraction."""
    return await _extract_playwright(url)


async def extract_share_link(url: str) -> ExtractedContent:
    """Public entry point for a public AI-chat share render.

    Routes the URL through the browser stage with share-aware settling and
    chrome cleanup.  A non-share URL or a login wall is rejected without
    falling back to static chrome.
    """
    link = normalize_share_link(url)
    if link is None:
        return ExtractedContent(url=url, error="share_link: unsupported share URL")
    return await _extract_playwright(url, share_link=link)


async def close_browser():
    """Close the shared browser instance (call on shutdown).

    When using Obscura CDP, this disconnects from the Obscura server
    without stopping it — Obscura keeps running for future connections.
    """
    async with _get_browser_lock():
        await _close_browser_resources()


def stop_virtual_display() -> None:
    """Stop the Xvfb server for headed browsers (call on shutdown only)."""
    _stop_virtual_display()


async def reset_browser():
    """Explicitly clear the unavailable capability and retry on a later request.

    This is deliberately not automatic: a failed local Chromium launch remains
    cached until an operator has changed the runtime environment.
    """
    global _browser_unavailable, _browser_runtime_state, _browser_runtime_reason
    async with _get_browser_lock():
        await _close_browser_resources()
        _browser_unavailable = False
        _browser_runtime_state = "unknown"
        _browser_runtime_reason = "reset_pending_runtime_verification"


def _local_browser_process_metrics() -> tuple[int | None, int | None]:
    """Measure Argus child Chromium processes without an external dependency."""
    try:
        result = subprocess.run(
            ["ps", "-axo", "pid=,ppid=,rss=,comm="],
            check=False,
            capture_output=True,
            text=True,
            timeout=1,
        )
    except (OSError, subprocess.SubprocessError):
        return None, None
    if result.returncode != 0:
        return None, None

    rows: dict[int, tuple[int, int, str]] = {}
    for line in result.stdout.splitlines():
        parts = line.split(maxsplit=3)
        if len(parts) != 4:
            continue
        try:
            pid, parent, rss_kib = map(int, parts[:3])
        except ValueError:
            continue
        rows[pid] = (parent, max(0, rss_kib), parts[3].lower())

    descendants = {os.getpid()}
    changed = True
    while changed:
        changed = False
        for pid, (parent, _, _) in rows.items():
            if parent in descendants and pid not in descendants:
                descendants.add(pid)
                changed = True

    browser_rows = [
        row
        for pid, row in rows.items()
        if pid in descendants
        and any(marker in row[2] for marker in ("chromium", "chrome", "headless_shell"))
    ]
    if not browser_rows:
        return None, None
    return len(browser_rows), sum(row[1] for row in browser_rows) * 1024


def browser_capability_status() -> dict[str, object]:
    """Return sanitized declared, installed, and loaded browser state."""
    status = inspect_playwright_browser_capability()
    loaded = bool(_browser and _browser.is_connected())
    loaded_source = (
        "obscura_cdp"
        if loaded and _using_obscura_cdp
        else "local_chromium"
        if loaded
        else None
    )
    status["loaded"] = loaded
    status["loaded_source"] = loaded_source
    status["sandboxed"] = loaded and loaded_source == "local_chromium"
    if not loaded:
        processes, memory_bytes = 0, 0
    elif loaded_source == "local_chromium":
        processes, memory_bytes = _local_browser_process_metrics()
    else:
        processes, memory_bytes = None, None
    status["processes"] = processes
    status["memory_bytes"] = memory_bytes
    status["process_restarts"] = max(0, _browser_start_count - 1)
    status["remote_connections"] = _remote_connection_count
    disconnected = not loaded and _browser_runtime_state == "healthy"
    status["runtime_state"] = "degraded" if disconnected else _browser_runtime_state
    status["runtime_reason"] = (
        "browser_disconnected" if disconnected else _browser_runtime_reason
    )
    status["metrics_source"] = "process_memory_since_start"
    status["matches_declared"] = (
        status.get("declared") is status.get("available")
        if not loaded
        else (
            status.get("declared") is True
            and status.get("available") is True
            and loaded_source == "local_chromium"
        )
    )
    return status
