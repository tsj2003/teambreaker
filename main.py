"""FlagRot FastAPI application."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import List, Optional

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, Field

from services.crustdata_client import CrustDataError, fetch_company_context, fetch_ranked_targets
from services.flag_provider import get_provider_name, get_stale_days_threshold, get_stale_flags
from services.github_client import (
    GithubPullRequestError,
    GithubSearchError,
    fetch_file_content_by_path,
    search_and_extract_files,
    create_pull_request,
)
from services.refactor_agent import refactor_code
from services.strategy_engine import compute_execution_drag
from services.value_engine import estimate_cleanup_value

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")

ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / "backend" / ".env")

app = FastAPI(title="FlagRot API", version="1.0.0")
api_router = APIRouter(prefix="/api")


class HealthResponse(BaseModel):
    service: str
    status: str
    default_provider: str
    stale_days_threshold: int


class StaleFlag(BaseModel):
    key: str
    status: str
    days_active: int = Field(..., ge=30)
    provider: Optional[str] = None
    environment: Optional[str] = None


class ScanRequest(BaseModel):
    repository: str = Field(default="mock-org/flagrot-demo", min_length=3, max_length=200)


class ScanFlagResult(BaseModel):
    flag: StaleFlag


class ScanResponse(BaseModel):
    project: str
    repository: str
    provider: str
    processed_count: int
    results: List[ScanFlagResult]
    fallback_reason: Optional[str] = None


class CompanyContextRequest(BaseModel):
    domain: str = Field(..., min_length=3, max_length=255)
    stale_flag_count: int = Field(default=0, ge=0, le=500)


class CompanyContext(BaseModel):
    company_name: Optional[str] = None
    company_website_domain: Optional[str] = None
    company_description: Optional[str] = None
    headcount: Optional[int] = None
    headcount_engineering: Optional[int] = None
    headcount_engineering_pct: Optional[float] = None
    headcount_qoq_pct: Optional[float] = None
    job_openings_count: Optional[int] = None
    job_openings_engineering_qoq_pct: Optional[float] = None
    estimated_revenue_lower_bound_usd: Optional[int] = None
    estimated_revenue_higher_bound_usd: Optional[int] = None
    monthly_visitors: Optional[int] = None
    monthly_organic_value: Optional[int] = None
    data_source: Optional[str] = None


class StrategyMetrics(BaseModel):
    execution_drag_score: int
    cleanup_priority: str
    annual_eng_waste_usd: int
    cleanup_priority_reason: str
    stale_flag_count: int
    headcount_total: int
    headcount_engineering: int


class CompanyContextResponse(BaseModel):
    project: str
    domain: str
    company_context: Optional[CompanyContext] = None
    strategy_metrics: Optional[StrategyMetrics] = None
    error: Optional[str] = None


class RankedTargetsRequest(BaseModel):
    limit: int = Field(default=4, ge=1, le=10)


class RankedTarget(BaseModel):
    company_name: Optional[str] = None
    company_website_domain: Optional[str] = None
    company_description: Optional[str] = None
    headcount: Optional[int] = None
    headcount_engineering: Optional[int] = None
    headcount_qoq_pct: Optional[float] = None
    job_openings_count: Optional[int] = None
    predicted_stale_flag_count: int
    rank_basis: str
    data_source: Optional[str] = None
    strategy_metrics: StrategyMetrics


class RankedTargetsResponse(BaseModel):
    project: str
    targets: List[RankedTarget]
    error: Optional[str] = None


class ExtractCodeRequest(BaseModel):
    flag_key: str = Field(..., min_length=2, max_length=200)


class ExtractedSourceFile(BaseModel):
    file_path: str
    content: str


class ExtractCodeResponse(BaseModel):
    project: str
    flag_key: str
    files: List[ExtractedSourceFile]
    error: Optional[str] = None


class ExecuteRefactorRequest(BaseModel):
    flag_key: str = Field(..., min_length=2, max_length=200)
    file_path: str = Field(..., min_length=2, max_length=500)


class ExecuteRefactorResponse(BaseModel):
    project: str
    flag_key: str
    file_path: str
    pull_request_url: Optional[str] = None
    lines_removed: Optional[int] = None
    confidence_score: Optional[int] = None
    pr_summary: Optional[str] = None
    refactored_code: Optional[str] = None
    value_estimate: Optional[dict] = None
    error: Optional[str] = None


@api_router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(
        service="FlagRot",
        status="online",
        default_provider=get_provider_name(),
        stale_days_threshold=get_stale_days_threshold(),
    )


@api_router.post("/scan", response_model=ScanResponse)
async def scan_for_stale_flags(request: ScanRequest) -> ScanResponse:
    discovery = get_stale_flags(repository=request.repository)
    stale_flags = [StaleFlag(**flag) for flag in discovery.flags]
    return ScanResponse(
        project="FlagRot",
        repository=request.repository,
        provider=discovery.provider,
        processed_count=len(stale_flags),
        results=[ScanFlagResult(flag=flag) for flag in stale_flags],
        fallback_reason=discovery.fallback_reason,
    )


@api_router.post("/company-context", response_model=CompanyContextResponse)
async def company_context(request: CompanyContextRequest) -> CompanyContextResponse:
    try:
        company = fetch_company_context(request.domain)
        strategy = compute_execution_drag(company, stale_flag_count=request.stale_flag_count)
        return CompanyContextResponse(
            project="FlagRot",
            domain=request.domain,
            company_context=CompanyContext(**company),
            strategy_metrics=StrategyMetrics(**strategy),
        )
    except CrustDataError as exc:
        return CompanyContextResponse(project="FlagRot", domain=request.domain, error=str(exc))


@api_router.post("/ranked-targets", response_model=RankedTargetsResponse)
async def ranked_targets(request: RankedTargetsRequest) -> RankedTargetsResponse:
    try:
        raw_targets = fetch_ranked_targets(limit=request.limit)
        targets: List[RankedTarget] = []
        for raw_target in raw_targets:
            strategy = compute_execution_drag(raw_target, stale_flag_count=int(raw_target.get("predicted_stale_flag_count") or 0))
            targets.append(
                RankedTarget(
                    company_name=raw_target.get("company_name"),
                    company_website_domain=raw_target.get("company_website_domain"),
                    company_description=raw_target.get("company_description"),
                    headcount=raw_target.get("headcount"),
                    headcount_engineering=raw_target.get("headcount_engineering"),
                    headcount_qoq_pct=raw_target.get("headcount_qoq_pct"),
                    job_openings_count=raw_target.get("job_openings_count"),
                    predicted_stale_flag_count=int(raw_target.get("predicted_stale_flag_count") or 0),
                    rank_basis=str(raw_target.get("rank_basis") or ""),
                    data_source=raw_target.get("data_source"),
                    strategy_metrics=StrategyMetrics(**strategy),
                )
            )
        targets.sort(key=lambda target: target.strategy_metrics.execution_drag_score, reverse=True)
        return RankedTargetsResponse(project="FlagRot", targets=targets)
    except CrustDataError as exc:
        return RankedTargetsResponse(project="FlagRot", targets=[], error=str(exc))


@api_router.post("/extract-code", response_model=ExtractCodeResponse)
async def extract_code(request: ExtractCodeRequest) -> ExtractCodeResponse:
    try:
        files = [ExtractedSourceFile(**item) for item in search_and_extract_files(request.flag_key)]
        return ExtractCodeResponse(project="FlagRot", flag_key=request.flag_key, files=files)
    except GithubSearchError as exc:
        return ExtractCodeResponse(project="FlagRot", flag_key=request.flag_key, files=[], error=str(exc))


@api_router.post("/execute-refactor", response_model=ExecuteRefactorResponse)
async def execute_refactor(request: ExecuteRefactorRequest) -> ExecuteRefactorResponse:
    try:
        raw_code = fetch_file_content_by_path(request.file_path, flag_key=request.flag_key)
        refactor_result = await refactor_code(raw_code, request.flag_key)
        pull_request_url = create_pull_request(
            file_path=request.file_path,
            new_content=refactor_result["refactored_code"],
            flag_key=request.flag_key,
            pr_summary=refactor_result["pr_summary"],
            confidence_score=refactor_result["confidence_score"],
        )
        return ExecuteRefactorResponse(
            project="FlagRot",
            flag_key=request.flag_key,
            file_path=request.file_path,
            pull_request_url=pull_request_url,
            lines_removed=refactor_result["lines_removed"],
            confidence_score=refactor_result["confidence_score"],
            pr_summary=refactor_result["pr_summary"],
            refactored_code=refactor_result["refactored_code"],
            value_estimate=estimate_cleanup_value(refactor_result["lines_removed"]),
        )
    except (GithubSearchError, GithubPullRequestError, RuntimeError, ValueError) as exc:
        return ExecuteRefactorResponse(
            project="FlagRot",
            flag_key=request.flag_key,
            file_path=request.file_path,
            error=str(exc),
        )


app.include_router(api_router)
