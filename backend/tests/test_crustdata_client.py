"""Unit tests for CrustData-backed company context."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from services.crustdata_client import fetch_company_context


def test_fetch_company_context_uses_mock_when_enabled(monkeypatch):
    monkeypatch.setattr("services.crustdata_client.USE_MOCKS", True)

    company = fetch_company_context("linear.app")

    assert company["company_name"] == "Linear"
    assert company["data_source"] == "mock"
    assert company["headcount_engineering"] > 0
