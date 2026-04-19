"""Unit tests for FlagRot refactor agent behavior."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import pytest

from services.refactor_agent import refactor_code


@pytest.mark.asyncio
async def test_refactor_code_returns_structured_mock_payload():
    source = """def render_checkout(enable_new_checkout: bool) -> str:
    if enable_new_checkout:
        checkout_version = "new-checkout"
        return f"Serving {checkout_version}"
    else:
        checkout_version = "legacy-checkout"
        return f"Serving {checkout_version}"
"""

    payload = await refactor_code(source, "enable_new_checkout")

    assert set(payload) == {"refactored_code", "lines_removed", "confidence_score", "pr_summary"}
    assert payload["confidence_score"] == 95
    assert payload["lines_removed"] >= 1
    assert "if enable_new_checkout:" not in payload["refactored_code"]
    assert "legacy-checkout" not in payload["refactored_code"]
