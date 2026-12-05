# Sanity Pass: Workflow Tests, CLI Split, MCP Registry, and Dead Import

**Date:** 2026-06-06  
**Status:** Approved  
**Goal:** Close 8 test gaps, reduce `main.py` from 1111 to ~700 lines, fix dead import in `mcp/resources.py`, and complete the MCP registry provider listing.

---

## 1. Workflows Tests

### Current State
5 tests (220 lines) exist for the 4 workflow kinds. All test happy paths. Zero coverage of error handling, empty results, extraction failures, or summarizer fallbacks.

### What We're Adding

| Test | What It Covers | File |
|------|---------------|------|
| `test_recover_article_no_candidates_raises` | Empty search results → ValueError | `tests/test_workflows.py` |
| `test_recover_article_extraction_failure` | All extractions return None → FAILED status | `tests/test_workflows.py` |
| `test_capture_site_empty_extraction` | All extracted docs filtered out (word_count < 60) | `tests/test_workflows.py` |
| `test_build_research_pack_handles_empty_official_docs_search` | No official docs URL found + no external results | `tests/test_workflows.py` |

### Approach
- Reuse the existing `StubBroker` and `_extract_result` helpers
- For error paths: stub `extract_url` to return None, or make `StubBroker.search` return empty results
- Assert on status transitions (PENDING → FAILED), error messages, and file artifacts
- No new test file — add to `tests/test_workflows.py`

### Risk
Low. All tests use monkeypatching + stubs. No network or external deps.

---

## 2. CLI Split

### Current State
`argus/cli/main.py` — 1111 lines, 5 distinct responsibilities, 28 oversized functions. 4 self-contained chunks.

### New File Layout

```
argus/cli/
  __init__.py       (existing, empty)
  main.py           (keep ~700 lines: cli group, search, extract, recover-url, health, doctor, serve, worker, mcp serve/check, corpus, paths, test-provider)
  display.py        (NEW: _run, _emit_json, _STATUS_DISPLAY, _workflow_to_dict, _print_workflow_result)
  mcp_init.py       (NEW: mcp_init click command logic — 5-client config writer)
  cookie_commands.py (NEW: cookies group + import + health)
  budget_commands.py (NEW: budgets, check-balances, set-balance)
```

### How Extraction Works
Each extracted file defines its Click command functions with `@click` decorators as they are today. The `main.py` imports the commands and adds them to the group:

```python
from argus.cli.budget_commands import budget_group
cli.add_command(budget_group)
```

Click groups (`mcp`, `cookies`, `corpus`) are defined in their respective files and re-exported. The `cli` group itself stays in `main.py`.

### What Stays in main.py
- `cli` group (the root)
- `paths`, `search`, `extract`, `recover-article`, `capture-site`, `build-research-pack`, `recover-url`, `health`, `doctor`, `serve`, `worker`, `test-provider`
- `mcp` group (stub) + `mcp_serve` + `mcp_check`
- `corpus` group + `import-docs-cache`

### Test Impact
- Existing CLI tests import `argus.cli.main` — they still work because the `cli` object is in `main.py`
- No test changes needed for existing tests

---

## 3. server.json — Missing Providers

### Current State
7 environment variables documented. The following providers are missing:
DuckDuckGo, Yahoo, GitHub, SearchAPI, Valyu, You.com, Parallel AI

### Changes
Add entries for all missing providers so MCP registry consumers know the full capability.

---

## 4. Dead Import Fix

### Current State
`argus/mcp/resources.py:48` imports `ROUTING_POLICIES` which doesn't exist in `argus/broker/policies.py`. The correct export is `MODE_PROVIDER_PREFERENCES`.

### Change
`s/ROUTING_POLICIES/MODE_PROVIDER_PREFERENCES/` — one-line fix.

---

## Implementation Order

1. Fix dead import (1 line, trivially safe)
2. Extract CLI modules (structural, no behavior change)
3. Add provider entries to server.json
4. Add workflow test coverage
5. Run full test suite to verify nothing broke
