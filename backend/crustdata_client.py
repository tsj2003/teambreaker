"""CrustData HR signals client. Mockable via USE_MOCKS env flag."""
import os
import requests
from typing import Dict, Any

USE_MOCKS = os.environ.get("USE_MOCKS", "True").lower() == "true"
CRUSTDATA_API_KEY = os.environ.get("CRUSTDATA_API_KEY", "")


def _mock_payload(domain: str) -> Dict[str, Any]:
    """Return deterministic mocked HR signals keyed by domain keywords."""
    d = (domain or "").lower()

    # CRITICAL pattern — matches 'dying-startup.com' and similar
    if "dying" in d or "failing" in d or "sinking" in d:
        return {
            "company_domain": domain,
            "company_name": "Dying Startup Inc.",
            "headcount_total": 142,
            "headcount_90d_ago": 204,
            "headcount_change_pct": -30.4,
            "departments": {
                "engineering": {"current": 38, "prev": 62, "delta_pct": -38.7},
                "finance": {"current": 4, "prev": 11, "delta_pct": -63.6},
                "sales": {"current": 22, "prev": 28, "delta_pct": -21.4},
                "marketing": {"current": 9, "prev": 14, "delta_pct": -35.7},
            },
            "open_job_postings": {
                "total": 0,
                "senior_level": 0,
                "engineering": 0,
                "last_posted_days_ago": 147,
            },
            "executive_departures_90d": [
                {"name": "Jane Doe", "title": "CFO", "departed_days_ago": 18},
                {"name": "Raj Patel", "title": "VP Engineering", "departed_days_ago": 41},
                {"name": "M. Chen", "title": "Head of Finance", "departed_days_ago": 7},
            ],
            "glassdoor_rating_trend": {"current": 2.4, "six_months_ago": 3.9},
            "linkedin_attrition_signal": "SEVERE",
            "source": "crustdata.mock",
        }

    # HEALTHY pattern
    if "good" in d or "healthy" in d or "rocket" in d or "growth" in d:
        return {
            "company_domain": domain,
            "company_name": "Good Startup Co.",
            "headcount_total": 312,
            "headcount_90d_ago": 268,
            "headcount_change_pct": 16.4,
            "departments": {
                "engineering": {"current": 118, "prev": 96, "delta_pct": 22.9},
                "finance": {"current": 14, "prev": 12, "delta_pct": 16.7},
                "sales": {"current": 64, "prev": 52, "delta_pct": 23.1},
                "marketing": {"current": 22, "prev": 19, "delta_pct": 15.8},
            },
            "open_job_postings": {
                "total": 47,
                "senior_level": 18,
                "engineering": 22,
                "last_posted_days_ago": 1,
            },
            "executive_departures_90d": [],
            "glassdoor_rating_trend": {"current": 4.4, "six_months_ago": 4.3},
            "linkedin_attrition_signal": "STABLE",
            "source": "crustdata.mock",
        }

    # WARNING / default — mild drift
    return {
        "company_domain": domain,
        "company_name": domain.replace("https://", "").replace("www.", "").split("/")[0].title(),
        "headcount_total": 180,
        "headcount_90d_ago": 194,
        "headcount_change_pct": -7.2,
        "departments": {
            "engineering": {"current": 58, "prev": 64, "delta_pct": -9.4},
            "finance": {"current": 8, "prev": 9, "delta_pct": -11.1},
            "sales": {"current": 34, "prev": 36, "delta_pct": -5.6},
            "marketing": {"current": 12, "prev": 13, "delta_pct": -7.7},
        },
        "open_job_postings": {
            "total": 6,
            "senior_level": 1,
            "engineering": 3,
            "last_posted_days_ago": 22,
        },
        "executive_departures_90d": [
            {"name": "A. Kim", "title": "VP Sales", "departed_days_ago": 52},
        ],
        "glassdoor_rating_trend": {"current": 3.4, "six_months_ago": 3.6},
        "linkedin_attrition_signal": "ELEVATED",
        "source": "crustdata.mock",
    }


def fetch_hr_signals(domain: str) -> Dict[str, Any]:
    """Fetch HR signals for a company domain. Uses mocks unless USE_MOCKS=False."""
    if USE_MOCKS or not CRUSTDATA_API_KEY:
        return _mock_payload(domain)

    # Live CrustData request (best-effort; falls back to mock on failure)
    try:
        resp = requests.post(
            "https://api.crustdata.com/screener/company",
            headers={"Authorization": f"Token {CRUSTDATA_API_KEY}"},
            json={"filters": [{"column": "company_website_domain", "type": "in", "value": [domain]}]},
            timeout=10,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        fallback = _mock_payload(domain)
        fallback["_live_api_error"] = str(e)
        return fallback
