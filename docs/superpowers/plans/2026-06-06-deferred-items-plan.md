# Plan: Deferred Sanity Items

**Date:** 2026-06-06
**Source:** `docs/superpowers/specs/2026-06-06-argus-sanity-pass-design.md`
**Goal:** Close the 5 remaining test-coverage gaps deferred from the sanity pass.

---

## Item 1: cookies.py Tests (Priority: High)

**File:** `argus/extraction/cookies.py` (240 lines, 0 test coverage)
**Estimate:** ~200 lines in `tests/test_cookies.py`

### Test Plan

| Test | What it covers |
|------|---------------|
| `test_needs_auth_exact_domain` | `needs_auth("https://nytimes.com/article")` returns True |
| `test_needs_auth_parent_domain` | `needs_auth("https://nl.nytimes.com/article")` returns True (subdomain match) |
| `test_needs_auth_non_paywall` | Returns False for non-paywall domain |
| `test_can_authenticate_healthy` | Cookie file exists, health is healthy → True |
| `test_can_authenticate_stale` | Health is stale → False |
| `test_can_authenticate_rate_limited` | `_last_auth_request` within rate limit → False |
| `test_can_authenticate_missing_file` | Cookie file doesn't exist → False |
| `test_load_editthiscookie_json_array` | Normal array format parses correctly |
| `test_load_editthiscookie_json_wrapped` | `{"cookies": [...]}` format parses correctly |
| `test_load_editthiscookie_json_expired` | Expired cookies filtered out |
| `test_load_editthiscookie_json_samesite` | `no_restriction` and `unspecified` normalized to 0 |
| `test_load_editthiscookie_json_empty_file` | Returns empty list |
| `test_record_auth_request_success` | Records healthy status, increments count |
| `test_record_auth_request_marks_stale` | 401/403 marks domain as stale |
| `test_get_health_summary_healthy` | Returns correct days_since_used, no warning |
| `test_get_health_summary_stale_warning` | 30+ days since used → stale_warning=True |
| `test_get_health_summary_empty` | No domains → empty dict |
| `test_get_cookie_path_exact` | Exact domain file resolved |
| `test_get_cookie_path_subdomain` | Subdomain falls back to parent domain |
| `test_health_persistence_corrupt_json` | `_load_health` handles JSONDecodeError |

### Approach
- Pure function tests for `needs_auth`, `can_authenticate`, `load_editthiscookie_json`
- Monkeypatch `Path.exists()`, `Path.read_text()` for file-IO-dependent functions
- Monkeypatch `time.monotonic` for rate-limit tests
- Monkeypatch `os.getenv` for `ARGUS_COOKIE_DIR`, `ARGUS_AUTH_RATE_LIMIT`

---

## Item 2: schemas.py SSRF Tests (Priority: High)

**File:** `argus/api/schemas.py` (273 lines, SSRF validator untested)
**Estimate:** ~80 lines added to `tests/test_api.py` (or new `tests/test_schemas.py`)

### Test Plan
- `test_extract_request_valid_url` — valid public URL passes validation
- `test_extract_request_localhost_blocked` — `http://localhost:8080/test` raises
- `test_extract_request_127_blocked` — `http://127.0.0.1/test` raises
- `test_extract_request_10_blocked` — `http://10.0.0.1/test` raises
- `test_extract_request_172_16_blocked` — `http://172.16.0.1/test` raises
- `test_extract_request_192_168_blocked` — `http://192.168.1.1/test` raises
- `test_extract_request_invalid_mode` — mode not in `default`/`archive_ingest` raises
- `test_search_request_sanitize_query` — control chars stripped, whitespace trimmed
- Test construction of all response models (`WorkflowRunResponse`, `ExtractResponse`, `ErrorResponse`, `PathsResponse`, etc.)

---

## Item 3: auth_extractor.py Tests (Priority: Medium)

**File:** `argus/extraction/auth_extractor.py` (187 lines, 0 test coverage)
**Estimate:** ~120 lines in `tests/test_auth_extractor.py`

### Test Plan
- `test_extract_authenticated_success` — mock browser, context, page → returns ExtractedContent
- `test_extract_authenticated_no_cookies` — `can_authenticate` returns False → returns None
- `test_extract_authenticated_401_detected` — page contains "401" or "403" → marks stale, returns None
- `test_extract_authenticated_empty_page` — page.content() returns "" → returns None
- `test_extract_authenticated_short_content` — trafilatura returns <200 chars → returns None
- `test_extract_authenticated_ssrf_blocked` — redirect to localhost → returns None
- `test_get_browser_obscura_cdp` — Obscura URL set → connects via CDP
- `test_get_browser_fallback_headless` — Obscura fails → launches headless Chromium

### Approach
- `AsyncMock` for Playwright objects: `Browser`, `BrowserContext`, `Page`
- Patch `playwright.async_api.async_playwright` at the lazy-import point
- Patch `cookies.can_authenticate` and `cookies.record_auth_request`
- Patch `trafilatura.bare_extraction`

---

## Item 4: routes_workflows.py Tests (Priority: Low)

**File:** `argus/api/routes_workflows.py` (105 lines)
**Estimate:** ~80 lines added to `tests/test_api.py`

### Test Plan
- `test_capture_site_endpoint` — POST `/api/workflows/capture-site` → 200 with run_id
- `test_build_research_pack_endpoint` — POST `/api/workflows/build-research-pack` → 200
- `test_search_and_summarize_endpoint` — POST `/api/workflows/search-and-summarize` → 200
- `test_workflow_status_404` — GET `/api/workflows/nonexistent` → 404

### Approach
- Follow existing test pattern: `TestClient`, mock broker, mock `WorkflowService.start_*`

---

## Item 5: workflows/service.py Helper Tests (Priority: Medium)

**File:** `argus/workflows/service.py` (1,020 lines)
**Estimate:** ~150 lines added to `tests/test_workflows.py`

### Test Plan
- `test_slug_from_url` — URL → slug conversion
- `test_lead_text` — first N chars from text
- `test_capture_explicit_urls_soft_limit` — stops at soft page limit
- `test_capture_explicit_urls_dedup` — duplicate URLs filtered
- `test_load_sitemap_urls_xml_parse` — valid sitemap.xml
- `test_load_sitemap_urls_empty` — empty sitemap returns []
- `test_fetch_links_error` — network error returns []
- `test_serialize_roundtrip` — `_serialize_run` → `_deserialize_run` preserves all fields

---

## Execution Order

1. **cookies.py** — pure logic, highest ROI, easiest to test
2. **schemas.py SSRF** — security-critical, trivially testable
3. **auth_extractor.py** — requires AsyncMock skill
4. **routes_workflows.py** — follows known pattern
5. **service.py helpers** — lowest priority, existing integration tests cover the happy path

## Verification

```bash
uv run pytest tests/ -v --tb=short
```
