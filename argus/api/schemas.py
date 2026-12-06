"""
Pydantic request/response schemas for the HTTP API.
"""

import re
from datetime import datetime
from typing import Any, List, Literal, Optional, Set

from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, field_validator, model_validator

from argus.extraction.rejection import RejectionAction, RejectionCode
from argus.models import ProviderName, is_adapter_provider
from argus.workflows.research_targets import (
    ResearchRequirement,  # noqa: F401 - public schema re-export
    ResearchTarget,
    validate_prefixes,
    validate_public_https_url,
    validate_raw_public_https_url,
    validate_public_text,
)

_VALID_MODES: Set[str] = {"recovery", "discovery", "grounding", "research"}
_VALID_PROVIDERS: Set[str] = {
    provider.value for provider in ProviderName if is_adapter_provider(provider)
}


def _validate_caller_label(value: str) -> str:
    """Keep caller labels bounded and safe across every retrieval request."""
    return validate_public_text(value, label="caller label", allow_empty=True)


class SearchRequest(BaseModel):
    query: str = Field(
        ..., min_length=1, max_length=500, description="Search query string"
    )
    mode: str = Field(
        "discovery", description="Search mode: recovery, discovery, grounding, research"
    )
    max_results: int = Field(10, ge=1, le=50, description="Maximum results to return")
    providers: Optional[List[str]] = Field(
        None, description="Override provider routing order"
    )
    session_id: Optional[str] = Field(
        None, description="Session ID for multi-turn context"
    )
    include_attribution: bool = Field(
        False, description="Include per-provider score attribution"
    )
    free_only: bool = Field(
        False,
        description="Only use free (tier-0) providers: SearXNG, DuckDuckGo, Yahoo, GitHub, WolframAlpha",
    )
    caller: str = Field(
        "",
        max_length=128,
        description="Caller identifier for attribution (e.g. 'atlas', 'media_rename')",
    )

    @field_validator("query")
    @classmethod
    def sanitize_query(cls, v: str) -> str:
        """Strip control characters and collapse excessive whitespace."""
        cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", v)
        cleaned = re.sub(r"\s{3,}", " ", cleaned)
        return cleaned.strip()

    @field_validator("mode")
    @classmethod
    def validate_mode(cls, v: str) -> str:
        if v not in _VALID_MODES:
            raise ValueError(
                f"Invalid mode: {v}. Must be one of: {', '.join(sorted(_VALID_MODES))}"
            )
        return v

    @field_validator("providers")
    @classmethod
    def validate_providers(cls, v: Optional[List[str]]) -> Optional[List[str]]:
        if v is None:
            return v
        invalid = [p for p in v if p.lower() not in _VALID_PROVIDERS]
        if invalid:
            raise ValueError(f"Unknown providers: {', '.join(invalid)}")
        return [p.lower() for p in v]

    @field_validator("caller")
    @classmethod
    def validate_caller(cls, value: str) -> str:
        return _validate_caller_label(value)


class SearchResultSchema(BaseModel):
    url: str
    title: str
    snippet: str
    domain: str = ""
    provider: Optional[str] = None
    score: float = 0.0
    egress: Optional[str] = None
    machine: Optional[str] = None
    score_attribution: dict[str, float] = Field(default_factory=dict)


class ProviderTraceSchema(BaseModel):
    provider: str
    status: str
    results_count: int = 0
    latency_ms: int = 0
    error: Optional[str] = None
    budget_remaining: Optional[float] = None


class SearchResponse(BaseModel):
    query: str
    mode: str
    results: List[SearchResultSchema] = Field(default_factory=list)
    traces: List[ProviderTraceSchema] = Field(default_factory=list)
    total_results: int = 0
    cached: bool = False
    budget_warnings: List[str] = Field(default_factory=list)
    search_run_id: Optional[str] = None
    session_id: Optional[str] = None


class RecoverUrlRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048, description="URL to recover")
    title: Optional[str] = Field(
        None, description="Optional title hint for better results"
    )
    domain: Optional[str] = Field(None, description="Optional domain hint")
    caller: str = Field(
        "", max_length=128, description="Caller identifier for attribution"
    )

    @field_validator("caller")
    @classmethod
    def validate_caller(cls, value: str) -> str:
        return _validate_caller_label(value)


class ExpandRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Query to expand with related links",
    )
    context: Optional[str] = Field(None, description="Optional context for expansion")
    caller: str = Field(
        "", max_length=128, description="Caller identifier for attribution"
    )

    @field_validator("caller")
    @classmethod
    def validate_caller(cls, value: str) -> str:
        return _validate_caller_label(value)


class ProviderTestRequest(BaseModel):
    provider: str = Field(..., description="Provider name to test")
    query: str = Field("argus", description="Test query")
    max_results: int = Field(
        1,
        ge=1,
        le=1,
        description="Maximum normalized results for one bounded live probe",
    )
    live: bool = Field(False, description="Run an explicitly authorized live probe")
    idempotency_key: Optional[str] = Field(None, min_length=1, max_length=255)
    durable_receipt: Optional[str] = Field(None, min_length=1, max_length=128)
    spend_reserved: bool = False


class SpendResolutionRequest(BaseModel):
    actual_charge: float = Field(..., ge=0, allow_inf_nan=False)
    outcome: str = Field(..., min_length=1, max_length=100)
    source: str = Field(..., pattern="^(operator|provider)$")
    idempotency_key: str = Field(..., min_length=1, max_length=255)
    provider_snapshot_id: Optional[str] = Field(None, max_length=32)


class ProviderSnapshotRequest(BaseModel):
    balance: float = Field(..., ge=0, allow_inf_nan=False)
    observed_at: datetime
    provider_reference: str = Field(..., min_length=1, max_length=255)
    related_attempt_id: str = Field(..., min_length=1, max_length=32)
    authoritative_charge: float = Field(..., ge=0, allow_inf_nan=False)
    idempotency_key: str = Field(..., min_length=1, max_length=255)


class ExtractRequest(BaseModel):
    url: str = Field(
        ..., min_length=1, max_length=2048, description="URL to extract content from"
    )
    domain: Optional[str] = Field(
        None, description="Domain hint for authenticated extraction (e.g. nytimes.com)"
    )
    mode: str = Field("default", description="Extraction mode: default, archive_ingest")
    content_type: Literal["article", "webpage"] = Field(
        "article", description="Quality profile: article or webpage"
    )
    free_only: bool = Field(
        False,
        description="Only use free extraction stages and free-origin evidence",
    )
    caller: str = Field(
        "",
        max_length=128,
        description="Caller identifier for attribution (e.g. 'maya-intake-extract')",
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        # Block private/internal URLs to prevent SSRF
        from urllib.parse import urlparse

        parsed = urlparse(v)
        hostname = parsed.hostname or ""
        if hostname in ("localhost", "127.0.0.1", "::1") or hostname.startswith(
            ("10.", "172.16.", "192.168.", "169.254.")
        ):
            raise ValueError("Private/internal URLs are not allowed")
        return v

    @field_validator("mode")
    @classmethod
    def validate_mode(cls, v: str) -> str:
        if v not in ("default", "archive_ingest"):
            raise ValueError("Invalid extraction mode")
        return v

    @field_validator("caller")
    @classmethod
    def validate_caller(cls, value: str) -> str:
        return _validate_caller_label(value)


_RAW_FETCH_ALLOWED_HEADERS = {"accept", "accept-language"}


class FetchRawRequest(BaseModel):
    """Bounded browser request accepted by the Tix compatibility endpoint."""

    url: str = Field(..., min_length=1, max_length=2048)
    render: Literal["browser"] = "browser"
    cache: bool = False
    extractors: list[Literal["raw_html"]] = Field(default_factory=lambda: ["raw_html"])
    impersonate: Literal["chrome"] = "chrome"
    egress: Literal["residential", "datacenter", "unknown"] = "unknown"
    timeout_seconds: int = Field(25, ge=1, le=30)
    headers: dict[str, str] = Field(default_factory=dict, max_length=20)

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        from urllib.parse import urlparse

        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("URL must be a public HTTP(S) URL")
        return value

    @field_validator("headers")
    @classmethod
    def reject_sensitive_headers(cls, value: dict[str, str]) -> dict[str, str]:
        rejected = sorted(
            name
            for name in value
            if name.strip().lower() not in _RAW_FETCH_ALLOWED_HEADERS
        )
        if rejected:
            raise ValueError(
                "Only Accept and Accept-Language request headers are allowed: "
                + ", ".join(rejected)
            )
        if any(
            not name.strip() or not isinstance(header_value, str)
            for name, header_value in value.items()
        ):
            raise ValueError("headers must contain non-empty names and string values")
        return value


class FetchRawResponse(BaseModel):
    status: Literal["ok", "error"]
    http_status: int | None = Field(None, ge=100, le=599)
    body: str = ""
    final_url: str = ""
    body_sha256: str = ""
    render_mode_used: str = "browser"
    extractor_used: str = ""
    egress_used: str = "unknown"
    elapsed_ms: int = Field(0, ge=0)
    from_cache: bool = False
    error: str | None = None

    @model_validator(mode="after")
    def successful_fetch_requires_body(self):
        if self.status == "ok" and not self.body.strip():
            raise ValueError("successful raw fetch requires a non-empty body")
        return self


class ExtractionRejectionSchema(BaseModel):
    code: RejectionCode
    provider: Optional[str] = None
    quality_passed: Optional[bool] = None
    is_complete: Optional[bool] = None
    recommended_action: RejectionAction
    attempt_count: int = Field(ge=0)
    last_status: Optional[str] = None
    total_latency_ms: int = Field(ge=0)


class CalendarEventResponse(BaseModel):
    """One event from a public iCalendar feed."""

    summary: str = ""
    start: str = ""
    end: str = ""
    location: str = ""
    uid: str = ""


class ExtractResponse(BaseModel):
    extraction_run_id: Optional[str] = None
    url: str
    title: str = ""
    text: str = ""
    events: list[CalendarEventResponse] = Field(default_factory=list)
    author: str = ""
    date: Optional[str] = None
    word_count: int = 0
    extractor: Optional[str] = None
    error: Optional[str] = None
    quality_passed: Optional[bool] = None
    quality_reason: Optional[str] = None
    extractors_tried: Optional[list[str]] = None
    # Completeness assessment — present when extraction succeeded
    is_complete: Optional[bool] = None
    completeness_confidence: Optional[float] = None
    truncation_type: Optional[str] = None
    completeness_signals: Optional[list[str]] = None
    recommended_action: Optional[str] = None
    rejection: Optional[ExtractionRejectionSchema] = None

    # Provenance metadata
    source_type: Optional[str] = None
    egress: Optional[str] = None
    machine: Optional[str] = None
    auth_used: bool = False
    cookies_used: bool = False
    archive_used: bool = False
    cost: float = 0.0


class AssessContentRequest(BaseModel):
    text: str
    url: str = ""


class AssessContentResponse(BaseModel):
    is_complete: bool
    confidence: float
    truncation_type: str
    signals: list[str]
    word_count: int
    recommended_action: str


class ErrorResponse(BaseModel):
    error: str
    details: Optional[dict] = None


class PathsResponse(BaseModel):
    data_root: str
    docs_root: str
    docs_cache_dir: str
    docs_cache_index: str
    research_dir: str
    workflow_runs_dir: str
    snapshots_dir: str
    imports_dir: str
    env_override: Optional[str] = None
    uses_platformdirs: bool = False


class WorkflowArtifactSchema(BaseModel):
    kind: str
    path: str
    description: str = ""


class CitationSchema(BaseModel):
    id: str
    title: str
    url: str
    artifact_path: str
    note: str = ""


class SummarySectionSchema(BaseModel):
    heading: str
    body: str
    citation_ids: List[str] = Field(default_factory=list)


class StoredDocumentSchema(BaseModel):
    id: str
    url: str
    title: str
    artifact_path: str
    word_count: int = 0
    domain: str = ""
    role: str = "source"
    source_type: str = "web"
    extractor: Optional[str] = None
    egress: Optional[str] = None
    machine: Optional[str] = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class WorkflowRunResponse(BaseModel):
    run_id: str
    kind: str
    status: str
    target: str
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    status_url: Optional[str] = None
    snapshot_dir: str = ""
    report_path: Optional[str] = None
    manifest_path: Optional[str] = None
    artifacts: List[WorkflowArtifactSchema] = Field(default_factory=list)
    documents: List[StoredDocumentSchema] = Field(default_factory=list)
    citations: List[CitationSchema] = Field(default_factory=list)
    summary_sections: List[SummarySectionSchema] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


class WorkflowStartResponse(BaseModel):
    """Exact path-free response returned by the durable safe-start route."""

    model_config = ConfigDict(extra="forbid")

    run_id: str
    kind: Literal["build-research-pack"]
    status: str
    target: str
    created_at: datetime
    status_url: str
    request_sha256: str


# Descriptive aliases used by adapters/tests without introducing a second
# response shape or changing the OpenAPI route contract.
WorkflowSafeStartResponse = WorkflowStartResponse
SafeWorkflowStartResponse = WorkflowStartResponse
BuildResearchPackStartResponse = WorkflowStartResponse


class WorkflowArtifactStatusResponse(BaseModel):
    """Path-free metadata for one allowlisted workflow artifact."""

    kind: Literal["report", "manifest"]
    available: bool = False
    description: str = ""
    media_type: str = ""
    size_bytes: Optional[int] = Field(None, ge=0)
    sha256: Optional[str] = None


class WorkflowCitationResponse(BaseModel):
    """Safe citation metadata without authority-local artifact paths."""

    id: str
    title: str
    url: str
    disposition: Literal["usable", "partial", "rejected"] = "usable"
    evidence_ids: List[str] = Field(default_factory=list)


class WorkflowRuntimeIdentityResponse(BaseModel):
    version: str = "unknown"
    source_revision: str = "unknown"
    image_identity: str = "unknown"
    deployment_identity: str = "unknown"


class WorkflowRuntimeObservationResponse(BaseModel):
    """Live runtime observation kept separate from immutable run identity."""

    persisted: WorkflowRuntimeIdentityResponse = Field(
        default_factory=WorkflowRuntimeIdentityResponse
    )
    live: WorkflowRuntimeIdentityResponse = Field(
        default_factory=WorkflowRuntimeIdentityResponse
    )
    persisted_runtime: WorkflowRuntimeIdentityResponse | None = None
    live_runtime: WorkflowRuntimeIdentityResponse | None = None
    mismatch: bool = False


class WorkflowStatusResponse(BaseModel):
    """Safe public workflow projection for authenticated callers."""

    run_id: str
    kind: str
    status: str
    target: str
    created_at: Optional[str] = None
    started_at: Optional[str] = None
    finished_at: Optional[str] = None
    status_url: Optional[str] = None
    artifacts: List[WorkflowArtifactStatusResponse] = Field(default_factory=list)
    citations: List[WorkflowCitationResponse] = Field(default_factory=list)
    source_count: int = Field(0, ge=0)
    domain_count: int = Field(0, ge=0)
    primary_source_count: int = Field(0, ge=0)
    partial_reasons: List[str] = Field(default_factory=list)
    degraded_reasons: List[str] = Field(default_factory=list)
    cost_state: Literal["confirmed", "estimated", "uncertain", "unavailable"] = (
        "unavailable"
    )
    runtime: WorkflowRuntimeIdentityResponse = Field(
        default_factory=WorkflowRuntimeIdentityResponse
    )
    runtime_observation: WorkflowRuntimeObservationResponse = Field(
        default_factory=WorkflowRuntimeObservationResponse
    )
    runtime_mismatch: bool = False
    request_sha256: Optional[str] = None
    deadline_at: Optional[str] = None
    research_plan: dict[str, Any] = Field(default_factory=dict)
    closure_audit: dict[str, int] = Field(default_factory=dict)
    claim_evidence_matrix: List[dict[str, Any]] = Field(default_factory=list)
    error_code: Optional[str] = None


class WorkflowArtifactReadResponse(BaseModel):
    """Bounded UTF-8 artifact slice with stable identity metadata."""

    run_id: str
    artifact: Literal["report", "manifest"]
    kind: Literal["report", "manifest"]
    media_type: str
    total_bytes: int = Field(..., ge=0)
    offset: int = Field(..., ge=0)
    bytes_returned: int = Field(..., ge=0)
    truncated: bool
    next_offset: Optional[int] = Field(None, ge=0)
    sha256: str
    content: str


class RecoverArticleWorkflowRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    title: Optional[str] = None
    domain: Optional[str] = None
    caller: str = Field(
        "", description="Caller identifier for attribution (e.g. 'maya-workflows')"
    )


class CaptureSiteWorkflowRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    soft_page_limit: int = Field(75, ge=1, le=500)
    hard_page_limit: int = Field(200, ge=1, le=500)
    caller: str = Field(
        "", description="Caller identifier for attribution (e.g. 'maya-workflows')"
    )


class BuildResearchPackWorkflowRequest(BaseModel):
    """Request schema for building a research pack.

    Attributes:
        topic: The research topic.
        official_url: Optional URL of official documentation.
        max_research_pages: Maximum number of external research pages to capture.
    """

    model_config = ConfigDict(extra="forbid", strict=True)

    topic: str = Field(
        ..., min_length=1, max_length=200, description="Research topic name"
    )
    official_url: AnyHttpUrl | None = Field(
        None,
        max_length=2048,
        description="Canonical public HTTPS URL for legacy official discovery",
    )
    max_research_pages: int = Field(
        40, ge=1, le=200, description="Maximum external research pages to retrieve"
    )
    research_targets: list[ResearchTarget] = Field(
        default_factory=list,
        max_length=8,
        description="Mandatory target-specific research requirements",
    )
    free_only: bool = False
    caller: str = Field(
        "",
        max_length=100,
        description="Caller identifier for attribution (e.g. 'hermes')",
    )

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, value: str) -> str:
        return validate_public_text(value, label="topic")

    @field_validator("caller")
    @classmethod
    def validate_caller(cls, value: str) -> str:
        return validate_public_text(value, label="caller label", allow_empty=True)

    @field_validator("official_url")
    @classmethod
    def validate_official_url(cls, value: AnyHttpUrl | None) -> AnyHttpUrl | None:
        if value is None:
            return value
        return validate_public_https_url(value, label="official URL")

    @field_validator("official_url", mode="before")
    @classmethod
    def validate_raw_official_url(cls, value: Any) -> Any:
        return validate_raw_public_https_url(value, label="official URL")

    @model_validator(mode="after")
    def validate_research_plan(self) -> "BuildResearchPackWorkflowRequest":
        names = [target.name.casefold() for target in self.research_targets]
        if len(names) != len(set(names)):
            raise ValueError("research target names must be unique (case-folded)")

        requirement_count = sum(
            len(target.requirements) for target in self.research_targets
        )
        if requirement_count > 16:
            raise ValueError("research plan must contain at most 16 requirements")
        if self.research_targets and requirement_count + 1 > self.max_research_pages:
            raise ValueError(
                "max_research_pages must reserve one external page after all target requirements"
            )
        if self.official_url is not None and self.research_targets:
            raise ValueError(
                "official_url and research_targets are mutually exclusive when official_url is non-null"
            )

        all_prefixes = [
            prefix
            for target in self.research_targets
            for prefix in target.source_prefixes
        ]
        # Target-level validation catches local overlap; this second pass makes
        # ownership disjoint across the complete plan as well.
        validate_prefixes(all_prefixes, label="research target source prefixes")
        return self


class SearchAndSummarizeWorkflowRequest(BaseModel):
    query: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="Search query to research and summarize",
    )
    max_search_results: int = Field(
        5, ge=1, le=20, description="Number of search results to extract"
    )
    caller: str = Field(
        "", description="Caller identifier for attribution (e.g. 'maya-workflows')"
    )
