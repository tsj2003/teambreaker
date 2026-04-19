"""Unit tests for FlagRot business value estimation."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from services.value_engine import estimate_cleanup_value


def test_estimate_cleanup_value_returns_positive_business_metrics():
    estimate = estimate_cleanup_value(42)

    assert estimate["lines_removed"] == 42
    assert estimate["maintenance_minutes_saved_per_quarter"] > 0
    assert estimate["maintenance_hours_saved_per_year"] > 0
    assert estimate["annual_value_usd"] > 0
