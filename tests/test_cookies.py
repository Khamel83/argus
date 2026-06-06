"""Tests for cookie management (argus/extraction/cookies.py)."""

import json
import time
from pathlib import Path

import pytest


class TestNeedsAuth:
    def test_needs_auth_exact_domain(self):
        from argus.extraction.cookies import needs_auth
        assert needs_auth("https://nytimes.com/article")

    def test_needs_auth_parent_domain(self):
        from argus.extraction.cookies import needs_auth
        assert needs_auth("https://nl.nytimes.com/article")

    def test_needs_auth_non_paywall(self):
        from argus.extraction.cookies import needs_auth
        assert not needs_auth("https://example.com/article")


class TestCanAuthenticate:
    def test_can_authenticate_healthy(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import can_authenticate, _last_auth_request
        cookie_file = tmp_path / "nytimes.com.json"
        cookie_file.write_text("[]")
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        health_file = tmp_path / "health.json"
        health_file.write_text(json.dumps({"nytimes.com": {"status": "healthy"}}))
        _last_auth_request.clear()
        monkeypatch.setenv("ARGUS_AUTH_RATE_LIMIT", "0")
        assert can_authenticate("nytimes.com") is True

    def test_can_authenticate_stale(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import can_authenticate
        cookie_file = tmp_path / "nytimes.com.json"
        cookie_file.write_text("[]")
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        health_file = tmp_path / "health.json"
        health_file.write_text(json.dumps({"nytimes.com": {"status": "stale"}}))
        assert can_authenticate("nytimes.com") is False

    def test_can_authenticate_rate_limited(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import can_authenticate, _last_auth_request
        cookie_file = tmp_path / "nytimes.com.json"
        cookie_file.write_text("[]")
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        health_file = tmp_path / "health.json"
        health_file.write_text(json.dumps({"nytimes.com": {"status": "healthy"}}))
        _last_auth_request["nytimes.com"] = time.monotonic()
        monkeypatch.setenv("ARGUS_AUTH_RATE_LIMIT", "3600")
        assert can_authenticate("nytimes.com") is False

    def test_can_authenticate_missing_file(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import can_authenticate
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        assert can_authenticate("nytimes.com") is False


class TestLoadEditThisCookie:
    def test_load_editthiscookie_json_array(self, tmp_path):
        from argus.extraction.cookies import load_editthiscookie_json
        cookie_file = tmp_path / "test.json"
        cookie_file.write_text(json.dumps([
            {"domain": ".example.com", "name": "session", "value": "abc123", "path": "/"},
            {"domain": ".example.com", "name": "token", "value": "xyz", "path": "/"},
        ]))
        result = load_editthiscookie_json(cookie_file)
        assert len(result) == 2
        assert result[0]["name"] == "session"
        assert result[0]["value"] == "abc123"

    def test_load_editthiscookie_json_wrapped(self, tmp_path):
        from argus.extraction.cookies import load_editthiscookie_json
        cookie_file = tmp_path / "test.json"
        cookie_file.write_text(json.dumps({"cookies": [
            {"domain": ".example.com", "name": "session", "value": "abc123"},
        ]}))
        result = load_editthiscookie_json(cookie_file)
        assert len(result) == 1

    def test_load_editthiscookie_json_expired(self, tmp_path):
        from argus.extraction.cookies import load_editthiscookie_json
        cookie_file = tmp_path / "test.json"
        cookie_file.write_text(json.dumps([
            {"domain": ".example.com", "name": "live", "value": "yes", "expirationDate": time.time() + 86400},
            {"domain": ".example.com", "name": "dead", "value": "no", "expirationDate": time.time() - 86400},
        ]))
        result = load_editthiscookie_json(cookie_file)
        assert len(result) == 1
        assert result[0]["name"] == "live"

    def test_load_editthiscookie_json_samesite(self, tmp_path):
        from argus.extraction.cookies import load_editthiscookie_json
        cookie_file = tmp_path / "test.json"
        cookie_file.write_text(json.dumps([
            {"domain": ".example.com", "name": "a", "value": "1", "sameSite": "no_restriction"},
            {"domain": ".example.com", "name": "b", "value": "2", "sameSite": "unspecified"},
            {"domain": ".example.com", "name": "c", "value": "3", "sameSite": "Strict"},
            {"domain": ".example.com", "name": "d", "value": "4", "sameSite": "Lax"},
        ]))
        result = load_editthiscookie_json(cookie_file)
        assert len(result) == 4
        assert result[0]["sameSite"] == "None"
        assert result[1]["sameSite"] == "Lax"
        assert result[2]["sameSite"] == "Strict"
        assert result[3]["sameSite"] == "Lax"

    def test_load_editthiscookie_json_empty_file(self, tmp_path):
        from argus.extraction.cookies import load_editthiscookie_json
        cookie_file = tmp_path / "empty.json"
        cookie_file.write_text("[]")
        result = load_editthiscookie_json(cookie_file)
        assert result == []


class TestRecordAuthRequest:
    def test_record_auth_request_success(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import record_auth_request, _last_auth_request
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        _last_auth_request.clear()
        record_auth_request("nytimes.com", success=True, status_code=200)
        health_file = tmp_path / "health.json"
        assert health_file.exists()
        health = json.loads(health_file.read_text())
        assert health["nytimes.com"]["status"] == "healthy"
        assert health["nytimes.com"]["request_count"] == 1

    def test_record_auth_request_marks_stale(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import record_auth_request, _last_auth_request
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        _last_auth_request.clear()
        record_auth_request("nytimes.com", success=False, status_code=401)
        health_file = tmp_path / "health.json"
        health = json.loads(health_file.read_text())
        assert health["nytimes.com"]["status"] == "stale"

    def test_record_auth_request_403_marks_stale(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import record_auth_request, _last_auth_request
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        _last_auth_request.clear()
        record_auth_request("nytimes.com", success=True, status_code=403)
        health_file = tmp_path / "health.json"
        health = json.loads(health_file.read_text())
        assert health["nytimes.com"]["status"] == "stale"


class TestGetHealthSummary:
    def test_get_health_summary_healthy(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import get_health_summary
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        cookie_file = tmp_path / "nytimes.com.json"
        cookie_file.write_text("[]")
        health_file = tmp_path / "health.json"
        health_file.write_text(json.dumps({
            "nytimes.com": {
                "status": "healthy",
                "request_count": 5,
                "last_used": "2026-06-05T12:00:00+00:00",
            }
        }))
        summary = get_health_summary()
        assert "nytimes.com" in summary
        assert summary["nytimes.com"]["status"] == "healthy"
        assert summary["nytimes.com"]["has_cookies"] is True
        assert summary["nytimes.com"]["stale_warning"] is False

    def test_get_health_summary_stale_warning(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import get_health_summary
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        cookie_file = tmp_path / "nytimes.com.json"
        cookie_file.write_text("[]")
        health_file = tmp_path / "health.json"
        health_file.write_text(json.dumps({
            "nytimes.com": {
                "status": "healthy",
                "request_count": 1,
                "last_used": "2026-04-01T12:00:00+00:00",
            }
        }))
        summary = get_health_summary()
        assert summary["nytimes.com"]["stale_warning"] is True

    def test_get_health_summary_empty(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import get_health_summary
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        summary = get_health_summary()
        assert summary == {}


class TestGetCookiePath:
    def test_get_cookie_path_exact(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import get_cookie_path
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        cookie_file = tmp_path / "nytimes.com.json"
        cookie_file.write_text("[]")
        result = get_cookie_path("nytimes.com")
        assert result == cookie_file

    def test_get_cookie_path_subdomain(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import get_cookie_path
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        cookie_file = tmp_path / "nytimes.com.json"
        cookie_file.write_text("[]")
        result = get_cookie_path("nl.nytimes.com")
        assert result == cookie_file

    def test_get_cookie_path_none(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import get_cookie_path
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        result = get_cookie_path("nonexistent.com")
        assert result is None


class TestHealthPersistence:
    def test_health_persistence_corrupt_json(self, monkeypatch, tmp_path):
        from argus.extraction.cookies import _load_health
        monkeypatch.setenv("ARGUS_COOKIE_DIR", str(tmp_path))
        health_file = tmp_path / "health.json"
        health_file.write_text("not valid json")
        result = _load_health()
        assert result == {}
