"""
Valyu Search provider adapter.

API: https://api.valyu.ai/v1/search (POST)
Auth: X-API-Key header
Pricing: CPM-based (~$0.0015 per 1-result fast_mode search)
"""

import time

import httpx

from argus.config import ProviderConfig
from argus.logging import get_logger
from argus.models import (
    ProviderName,
    ProviderStatus,
    SearchQuery,
)
from argus.providers.base import BaseProvider
from argus.broker.provider_evidence import FailureCategory, ProviderSearchBatch

logger = get_logger("providers.valyu")

VALYU_API_BASE = "https://api.valyu.ai/v1/search"
VALYU_RESULT_CAP = 20
VALYU_UNIT_PRICE_USD = 0.0015


class ValyuProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._config = config

    @property
    def name(self) -> ProviderName:
        return ProviderName.VALYU

    def is_available(self) -> bool:
        return self._config.enabled and bool(self._config.api_key)

    def status(self) -> ProviderStatus:
        if not self._config.enabled:
            return ProviderStatus.DISABLED_BY_CONFIG
        if not self._config.api_key:
            return ProviderStatus.UNAVAILABLE_MISSING_KEY
        return ProviderStatus.ENABLED

    async def search(self, query: SearchQuery) -> ProviderSearchBatch:
        if not self.is_available():
            return self._skipped_batch("Valyu provider not configured")

        start = time.monotonic()

        headers = {
            "Content-Type": "application/json",
            "X-API-Key": self._config.api_key,
        }
        payload = {
            "query": query.query,
            "max_num_results": min(query.max_results, VALYU_RESULT_CAP),
            "search_type": "web",
            "fast_mode": True,
        }
        payload.update(self._freshness_params(query))
        request_evidence = self._request_evidence(
            query,
            timeout_seconds=self._attempt_timeout(query),
            provider_request_material=self._canonical_request_material(payload),
        )

        resp = None
        try:
            resp = await self._provider_request(
                query,
                VALYU_API_BASE,
                method="POST",
                json_body=payload,
                headers=headers,
            )
            native_failure = self._response_failure_batch(
                resp, started_at=start, request_evidence=request_evidence
            )
            if native_failure is not None:
                return native_failure
            data = resp.json()

            if data.get("success") is False:
                error_msg = data.get("error", "unknown error")
                category = (
                    FailureCategory.BALANCE_EXHAUSTED
                    if isinstance(error_msg, str)
                    and "credit" in error_msg.lower()
                    else FailureCategory.PROVIDER_UNAVAILABLE
                )
                return self._typed_failure_batch(
                    category,
                    "valyu rejected the search request",
                    started_at=start,
                    request_evidence=request_evidence,
                    observed_status=self._response_status(resp),
                )

            return self._normalized_batch(
                data,
                query,
                started_at=start,
                request_evidence=request_evidence,
                http_status=resp.status_code,
                response_headers=self._response_headers(resp),
            )

        except httpx.HTTPStatusError as e:
            logger.warning(
                "Valyu search failed (HTTP %s)",
                e.response.status_code,
            )
            return self._failure_batch(
                e,
                started_at=start,
                request_evidence=request_evidence,
                observed_status=self._response_status(resp),
            )

        except Exception as e:
            logger.warning("Valyu search failed: %s", type(e).__name__)
            return self._failure_batch(
                e,
                started_at=start,
                request_evidence=request_evidence,
                observed_status=self._response_status(resp),
            )
