"""FlagRot FastAPI application."""

import logging
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, FastAPI
from dotenv import load_dotenv
from pydantic import BaseModel, Field

from services.flag_provider import get_provider_name, get_stale_days_threshold, get_stale_flags
from services.github_client import (
    GithubSearchError,
    create_pull_request,
    fetch_file_content,
    get_file_path,
    search_and_extract_files,
)
from services.refactor_agent import refactor_code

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


class ExtractCodeRequest(BaseModel):
    flag_key: str = Field(..., min_length=2, max_length=200)


class RefactorResult(BaseModel):
    flag: StaleFlag
    file_path: str
    original_code: str
    refactored_code: str
    pr_url: str


class ScanResponse(BaseModel):
    project: str
    repository: str
    provider: str
    processed_count: int
    results: List[RefactorResult]
    fallback_reason: Optional[str] = None


class ExtractedSourceFile(BaseModel):
    file_path: str
    content: str


class ExtractCodeResponse(BaseModel):
    project: str
    flag_key: str
    files: List[ExtractedSourceFile]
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

    results: List[RefactorResult] = []
    for flag in stale_flags:
        file_path = get_file_path(flag.key)
        original_code = fetch_file_content(flag.key)
        refactored_code = await refactor_code(original_code, flag.key)
        pr_url = create_pull_request(file_path=file_path, new_content=refactored_code)
        results.append(
            RefactorResult(
                flag=flag,
                file_path=file_path,
                original_code=original_code,
                refactored_code=refactored_code,
                pr_url=pr_url,
            )
        )

    return ScanResponse(
        project="FlagRot",
        repository=request.repository,
        provider=discovery.provider,
        processed_count=len(results),
        results=results,
        fallback_reason=discovery.fallback_reason,
    )


@api_router.post("/extract-code", response_model=ExtractCodeResponse)
async def extract_code(request: ExtractCodeRequest) -> ExtractCodeResponse:
    try:
        files = [ExtractedSourceFile(**item) for item in search_and_extract_files(request.flag_key)]
        return ExtractCodeResponse(project="FlagRot", flag_key=request.flag_key, files=files)
    except GithubSearchError as exc:
        return ExtractCodeResponse(project="FlagRot", flag_key=request.flag_key, files=[], error=str(exc))


app.include_router(api_router)
