"""Business-value translation for FlagRot cleanup results."""

from __future__ import annotations

from dataclasses import dataclass, asdict
import os
from pathlib import Path
from typing import Dict

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / "backend" / ".env")

DEFAULT_HOURLY_RATE_USD = 150
DEFAULT_MINUTES_SAVED_PER_LINE = 4.5
DEFAULT_QUARTERS_PER_YEAR = 4


@dataclass
class ValueEstimate:
    lines_removed: int
    maintenance_minutes_saved_per_quarter: float
    maintenance_hours_saved_per_year: float
    annual_value_usd: int


def _get_hourly_rate() -> float:
    raw_value = os.environ.get("FLAGROT_ENGINEERING_HOURLY_RATE_USD", str(DEFAULT_HOURLY_RATE_USD)).strip()
    try:
        return max(1.0, float(raw_value))
    except ValueError:
        return float(DEFAULT_HOURLY_RATE_USD)


def _get_minutes_per_line() -> float:
    raw_value = os.environ.get(
        "FLAGROT_MINUTES_SAVED_PER_LINE_PER_QUARTER",
        str(DEFAULT_MINUTES_SAVED_PER_LINE),
    ).strip()
    try:
        return max(0.1, float(raw_value))
    except ValueError:
        return float(DEFAULT_MINUTES_SAVED_PER_LINE)


def estimate_cleanup_value(lines_removed: int) -> Dict[str, float | int]:
    """Translate a refactor result into engineering time and dollar savings."""
    normalized_lines = max(0, int(lines_removed))
    minutes_per_line = _get_minutes_per_line()
    hourly_rate = _get_hourly_rate()

    maintenance_minutes_saved_per_quarter = round(normalized_lines * minutes_per_line, 1)
    maintenance_hours_saved_per_year = round(
        (maintenance_minutes_saved_per_quarter * DEFAULT_QUARTERS_PER_YEAR) / 60,
        1,
    )
    annual_value_usd = int(round(maintenance_hours_saved_per_year * hourly_rate))

    return asdict(
        ValueEstimate(
            lines_removed=normalized_lines,
            maintenance_minutes_saved_per_quarter=maintenance_minutes_saved_per_quarter,
            maintenance_hours_saved_per_year=maintenance_hours_saved_per_year,
            annual_value_usd=annual_value_usd,
        )
    )
