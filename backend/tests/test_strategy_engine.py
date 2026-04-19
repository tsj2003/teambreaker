"""Unit tests for execution-drag scoring."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from services.strategy_engine import compute_execution_drag


def test_compute_execution_drag_returns_priority_metrics():
    company = {
        "headcount": 250,
        "headcount_engineering": 120,
        "headcount_qoq_pct": 16.0,
        "job_openings_count": 28,
        "job_openings_engineering_qoq_pct": 18.0,
        "monthly_organic_value": 240000,
    }

    result = compute_execution_drag(company, stale_flag_count=3)

    assert result["execution_drag_score"] > 0
    assert result["cleanup_priority"] in {"LOW", "MEDIUM", "HIGH", "CRITICAL"}
    assert result["annual_eng_waste_usd"] > 0
    assert result["stale_flag_count"] == 3
