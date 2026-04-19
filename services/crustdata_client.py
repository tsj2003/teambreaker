"""CrustData-powered company context for FlagRot prioritization."""

from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Any, Dict, List

import requests
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / "backend" / ".env")

logger = logging.getLogger(__name__)

USE_MOCKS = os.environ.get("USE_MOCKS", "True").lower() == "true"
CRUSTDATA_USE_MOCKS = os.environ.get("CRUSTDATA_USE_MOCKS", str(USE_MOCKS)).lower() == "true"
CRUSTDATA_API_KEY = os.environ.get("CRUSTDATA_API_KEY", "").strip()
CRUSTDATA_BASE_URL = os.environ.get("CRUSTDATA_BASE_URL", "https://api.crustdata.com").rstrip("/")
CRUSTDATA_TARGET_DOMAINS = [
    domain.strip()
    for domain in os.environ.get(
        "CRUSTDATA_TARGET_DOMAINS",
        "linear.app,vercel.com,render.com,supabase.com",
    ).split(",")
    if domain.strip()
]

CRUSTDATA_FIELDS = [
    "company_name",
    "company_website_domain",
    "linkedin_company_description",
    "estimated_revenue_lower_bound_usd",
    "estimated_revenue_higher_bound_usd",
    "headcount.linkedin_headcount",
    "headcount.linkedin_headcount_by_role_absolute",
    "headcount.linkedin_headcount_by_role_percent",
    "headcount.linkedin_headcount_total_growth_percent.qoq",
    "job_openings.job_openings_count",
    "job_openings.job_openings_by_function_qoq_pct.engineering",
    "web_traffic.monthly_visitors",
    "seo.monthly_organic_value",
]


class CrustDataError(RuntimeError):
    """Raised when CrustData enrichment fails in a user-visible way."""


def _normalize_domain(domain: str) -> str:
    clean = domain.strip().lower()
    clean = clean.replace("https://", "").replace("http://", "").replace("www.", "")
    return clean.split("/")[0]


def _mock_company_context(domain: str) -> Dict[str, Any]:
    normalized = _normalize_domain(domain)
    if "linear" in normalized or "growth" in normalized or "rocket" in normalized:
        return {
            "company_name": "Linear",
            "company_website_domain": normalized or "linear.app",
            "company_description": "Product development tooling company with a fast-growing engineering organization.",
            "headcount": 420,
            "headcount_engineering": 210,
            "headcount_engineering_pct": 50.0,
            "headcount_qoq_pct": 18.5,
            "job_openings_count": 34,
            "job_openings_engineering_qoq_pct": 22.0,
            "estimated_revenue_lower_bound_usd": 45000000,
            "estimated_revenue_higher_bound_usd": 70000000,
            "monthly_visitors": 3200000,
            "monthly_organic_value": 520000,
            "data_source": "mock",
        }

    return {
        "company_name": normalized.title() if normalized else "Demo Cloud",
        "company_website_domain": normalized or "demo-cloud.io",
        "company_description": "Cloud infrastructure company operating a growing product and engineering team.",
        "headcount": 180,
        "headcount_engineering": 72,
        "headcount_engineering_pct": 40.0,
        "headcount_qoq_pct": 9.5,
        "job_openings_count": 16,
        "job_openings_engineering_qoq_pct": 14.0,
        "estimated_revenue_lower_bound_usd": 12000000,
        "estimated_revenue_higher_bound_usd": 18000000,
        "monthly_visitors": 410000,
        "monthly_organic_value": 85000,
        "data_source": "mock",
    }


def _mock_ranked_targets(limit: int) -> List[Dict[str, Any]]:
    targets = [
        {
            **_mock_company_context("linear.app"),
            "predicted_stale_flag_count": 5,
            "rank_basis": "hypergrowth product team with high engineering surface area",
        },
        {
            **_mock_company_context("vercel.com"),
            "company_name": "Vercel",
            "company_website_domain": "vercel.com",
            "company_description": "Frontend cloud platform scaling developer tooling and infrastructure.",
            "headcount": 610,
            "headcount_engineering": 295,
            "headcount_engineering_pct": 48.4,
            "headcount_qoq_pct": 14.0,
            "job_openings_count": 29,
            "job_openings_engineering_qoq_pct": 18.0,
            "estimated_revenue_lower_bound_usd": 85000000,
            "estimated_revenue_higher_bound_usd": 120000000,
            "monthly_visitors": 5400000,
            "monthly_organic_value": 710000,
            "predicted_stale_flag_count": 4,
            "rank_basis": "large platform surface with rapid feature delivery cadence",
        },
        {
            **_mock_company_context("render.com"),
            "company_name": "Render",
            "company_website_domain": "render.com",
            "company_description": "Cloud application platform with a growing infrastructure engineering team.",
            "headcount": 260,
            "headcount_engineering": 118,
            "headcount_engineering_pct": 45.4,
            "headcount_qoq_pct": 12.5,
            "job_openings_count": 22,
            "job_openings_engineering_qoq_pct": 16.0,
            "estimated_revenue_lower_bound_usd": 30000000,
            "estimated_revenue_higher_bound_usd": 45000000,
            "monthly_visitors": 1700000,
            "monthly_organic_value": 210000,
            "predicted_stale_flag_count": 3,
            "rank_basis": "fast shipping velocity with a growing infrastructure codebase",
        },
        {
            **_mock_company_context("supabase.com"),
            "company_name": "Supabase",
            "company_website_domain": "supabase.com",
            "company_description": "Open source backend platform serving a rapidly expanding developer audience.",
            "headcount": 390,
            "headcount_engineering": 185,
            "headcount_engineering_pct": 47.4,
            "headcount_qoq_pct": 11.0,
            "job_openings_count": 18,
            "job_openings_engineering_qoq_pct": 12.0,
            "estimated_revenue_lower_bound_usd": 40000000,
            "estimated_revenue_higher_bound_usd": 65000000,
            "monthly_visitors": 4600000,
            "monthly_organic_value": 430000,
            "predicted_stale_flag_count": 3,
            "rank_basis": "developer-facing product with broad experimentation footprint",
        },
    ]
    return targets[: max(1, limit)]


def _extract_first_company(payload: Any) -> Dict[str, Any]:
    if isinstance(payload, list):
        if not payload:
            raise CrustDataError("CrustData returned no company records for this domain.")
        return payload[0]
    if isinstance(payload, dict):
        if "items" in payload and isinstance(payload["items"], list):
            if not payload["items"]:
                raise CrustDataError("CrustData returned no company records for this domain.")
            return payload["items"][0]
        return payload
    raise CrustDataError("CrustData returned an unexpected response shape.")


def _normalize_live_company(company: Dict[str, Any]) -> Dict[str, Any]:
    headcount = company.get("headcount") or {}
    role_absolute = headcount.get("linkedin_headcount_by_role_absolute") or {}
    role_percent = headcount.get("linkedin_headcount_by_role_percent") or {}
    growth_percent = headcount.get("linkedin_headcount_total_growth_percent") or {}
    job_openings = company.get("job_openings") or {}
    web_traffic = company.get("web_traffic") or {}
    seo = company.get("seo") or {}

    engineering_headcount = (
        role_absolute.get("Engineering")
        or role_absolute.get("engineering")
        or 0
    )
    engineering_pct = (
        role_percent.get("Engineering")
        or role_percent.get("engineering")
        or 0
    )
    engineering_jobs_qoq_pct = (
        (job_openings.get("job_openings_by_function_qoq_pct") or {}).get("engineering")
        or 0
    )

    return {
        "company_name": company.get("company_name"),
        "company_website_domain": company.get("company_website_domain"),
        "company_description": company.get("linkedin_company_description"),
        "headcount": headcount.get("linkedin_headcount") or 0,
        "headcount_engineering": int(engineering_headcount or 0),
        "headcount_engineering_pct": float(engineering_pct or 0),
        "headcount_qoq_pct": float(growth_percent.get("qoq") or 0),
        "job_openings_count": int(job_openings.get("job_openings_count") or 0),
        "job_openings_engineering_qoq_pct": float(engineering_jobs_qoq_pct or 0),
        "estimated_revenue_lower_bound_usd": company.get("estimated_revenue_lower_bound_usd"),
        "estimated_revenue_higher_bound_usd": company.get("estimated_revenue_higher_bound_usd"),
        "monthly_visitors": int(web_traffic.get("monthly_visitors") or 0),
        "monthly_organic_value": int(seo.get("monthly_organic_value") or 0),
        "data_source": "crustdata_live",
    }


def _predict_stale_flag_count(company: Dict[str, Any], rank_index: int) -> int:
    headcount = int(company.get("headcount_engineering") or company.get("headcount") or 0)
    growth = float(company.get("headcount_qoq_pct") or 0)
    job_openings = int(company.get("job_openings_count") or 0)

    score = 1
    score += min(3, headcount // 120)
    if growth >= 15:
        score += 1
    if job_openings >= 20:
        score += 1

    score = max(1, min(score, 6))
    return max(1, score - min(rank_index, 1))


def fetch_company_context(domain: str) -> Dict[str, Any]:
    """Fetch company enrichment data from CrustData or return a stable mock."""
    normalized = _normalize_domain(domain)
    if not normalized:
        raise CrustDataError("A company domain is required.")

    if CRUSTDATA_USE_MOCKS or not CRUSTDATA_API_KEY:
        logger.info("Using mock CrustData context for domain=%s", normalized)
        return _mock_company_context(normalized)

    url = f"{CRUSTDATA_BASE_URL}/screener/company"
    headers = {
        "Authorization": f"Token {CRUSTDATA_API_KEY}",
        "Accept": "application/json",
    }
    params = {
        "company_domain": normalized,
        "fields": ",".join(CRUSTDATA_FIELDS),
    }

    try:
        response = requests.get(url, headers=headers, params=params, timeout=20)
        response.raise_for_status()
        company = _extract_first_company(response.json())
        return _normalize_live_company(company)
    except requests.RequestException as exc:
        raise CrustDataError(f"CrustData enrichment failed: {exc}") from exc


def fetch_ranked_targets(limit: int = 4) -> List[Dict[str, Any]]:
    """Return prioritized company candidates for FlagRot drill-in."""
    normalized_limit = max(1, min(limit, 10))

    if CRUSTDATA_USE_MOCKS or not CRUSTDATA_API_KEY:
        logger.info("Using mock CrustData ranking for limit=%s", normalized_limit)
        return _mock_ranked_targets(normalized_limit)

    try:
        ranked_targets: List[Dict[str, Any]] = []
        for index, domain in enumerate(CRUSTDATA_TARGET_DOMAINS[:normalized_limit], start=1):
            target = fetch_company_context(domain)
            target["predicted_stale_flag_count"] = _predict_stale_flag_count(target, index)
            target["rank_basis"] = "live CrustData enrichment over a curated high-velocity target set"
            ranked_targets.append(target)

        if not ranked_targets:
            raise CrustDataError("CrustData ranking returned no target companies.")
        return ranked_targets
    except CrustDataError:
        raise
    except requests.RequestException as exc:
        raise CrustDataError(f"CrustData ranking failed: {exc}") from exc
