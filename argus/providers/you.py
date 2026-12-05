"""
You.com search provider.

API: https://api.you.com/search
Independent index with vertical search (News, Healthcare, Legal).
"""

import time

import httpx  # noqa: F401 - explicit compatibility seam for adapter tests

from argus.config import ProviderConfig
from argus.logging import get_logger
from argus.models import (
    ProviderName,
    ProviderStatus,
    SearchQuery,
)
from argus.providers.base import BaseProvider
from argus.broker.provider_evidence import ProviderSearchBatch

logger = get_logger("providers.you")

YOU_API_BASE = "https://api.you.com/v1/search"


class YouProvider(BaseProvider):
    def __init__(self, config: ProviderConfig):
        self._config = config

    @property
    def name(self) -> ProviderName:
        return ProviderName.YOU

    def is_available(self) -> bool:
        return self._config.enabled and bool(self._config.api_key)

    def status(self) -> ProviderStatus:
        if not self._config.enabled:
            return ProviderStatus.DISABLED_BY_CONFIG
        if not self._config.api_key:
            return ProviderStatus.UNAVAILABLE_MISSING_KEY
        return ProviderStatus.ENABLED

    async def search(self, query: SearchQuery) -> ProviderSearchBatch:
        start = time.monotonic()

        if not self.is_available():
            return self._skipped_batch("You.com provider not configured")

        headers = {
            "X-API-Key": self._config.api_key,
        }
        params = {
            "query": query.query,
            "count": query.max_results,
            "safesearch": "moderate",
        }
        params.update(self._freshness_params(query))
        request_evidence = self._request_evidence(
            query,
            timeout_seconds=self._attempt_timeout(query),
            provider_request_material=self._canonical_request_material(params),
        )

        resp = None
        try:
            resp = await self._provider_request(
                query,
                YOU_API_BASE,
                method="GET",
                params=params,
                headers=headers,
            )
            native_failure = self._response_failure_batch(
                resp, started_at=start, request_evidence=request_evidence
            )
            if native_failure is not None:
                return native_failure
            data = resp.json()

            return self._normalized_batch(
                data,
                query,
                started_at=start,
                request_evidence=request_evidence,
                http_status=resp.status_code,
                response_headers=self._response_headers(resp),
            )

        except Exception as e:
            logger.warning("You.com search failed: %s", type(e).__name__)
            return self._failure_batch(
                e,
                started_at=start,
                request_evidence=request_evidence,
                observed_status=self._response_status(resp),
            )
