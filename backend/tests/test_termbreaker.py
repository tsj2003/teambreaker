"""Backend tests for the FlagRot API (pytest)."""
import os
import requests
import pytest

BASE_URL = os.environ.get("FLAGROT_API_URL", os.environ.get("REACT_APP_BACKEND_URL", "http://localhost:8000")).rstrip("/")
API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


# -- Health
def test_health(client):
    r = client.get(f"{API}/health")
    assert r.status_code == 200
    data = r.json()
    assert data["service"] == "FlagRot"
    assert data["status"] == "online"
    assert data["default_provider"] in {"mock", "launchdarkly"}
    assert data["stale_days_threshold"] >= 1


def test_scan_for_stale_flags(client):
    r = client.post(f"{API}/scan", json={"repository": "mock-org/flagrot-demo"}, timeout=60)
    assert r.status_code == 200, r.text
    payload = r.json()

    assert payload["project"] == "FlagRot"
    assert payload["repository"] == "mock-org/flagrot-demo"
    assert payload["provider"] == "mock"
    assert payload["processed_count"] >= 1
    assert isinstance(payload["results"], list)
    assert payload["fallback_reason"] is None

    result = payload["results"][0]["flag"]
    assert result["key"] == "enable_new_checkout"
    assert result["status"] == "100_percent"
    assert result["days_active"] >= 30
    assert result["provider"] == "mock"
    assert result["environment"] == "demo"


def test_company_context_mock_fallback(client):
    r = client.post(f"{API}/company-context", json={"domain": "linear.app", "stale_flag_count": 1}, timeout=60)
    assert r.status_code == 200, r.text
    payload = r.json()

    assert payload["project"] == "FlagRot"
    assert payload["domain"] == "linear.app"
    assert payload["error"] is None
    assert payload["company_context"]["company_name"] == "Linear"
    assert payload["strategy_metrics"]["execution_drag_score"] > 0
    assert payload["strategy_metrics"]["annual_eng_waste_usd"] > 0


def test_ranked_targets_mock_fallback(client):
    r = client.post(f"{API}/ranked-targets", json={"limit": 3}, timeout=60)
    assert r.status_code == 200, r.text
    payload = r.json()

    assert payload["project"] == "FlagRot"
    assert payload["error"] is None
    assert len(payload["targets"]) == 3
    assert payload["targets"][0]["strategy_metrics"]["execution_drag_score"] >= payload["targets"][-1]["strategy_metrics"]["execution_drag_score"]


def test_extract_code_mock_fallback(client):
    r = client.post(f"{API}/extract-code", json={"flag_key": "enable_new_checkout"}, timeout=60)
    assert r.status_code == 200, r.text
    payload = r.json()

    assert payload["project"] == "FlagRot"
    assert payload["flag_key"] == "enable_new_checkout"
    assert payload["error"] is None
    assert len(payload["files"]) == 1
    assert payload["files"][0]["file_path"] == "src/checkout.py"
    assert "if enable_new_checkout:" in payload["files"][0]["content"]


def test_execute_refactor_mock_fallback(client):
    r = client.post(
        f"{API}/execute-refactor",
        json={"flag_key": "enable_new_checkout", "file_path": "src/checkout.py"},
        timeout=60,
    )
    assert r.status_code == 200, r.text
    payload = r.json()

    assert payload["project"] == "FlagRot"
    assert payload["flag_key"] == "enable_new_checkout"
    assert payload["file_path"] == "src/checkout.py"
    assert payload["error"] is None
    assert payload["pull_request_url"] == "https://github.com/mock/repo/pull/1"
    assert payload["lines_removed"] >= 1
    assert payload["confidence_score"] == 95
    assert "Removed the stale" in payload["pr_summary"]
    assert "if enable_new_checkout:" not in payload["refactored_code"]
    assert payload["value_estimate"]["annual_value_usd"] > 0
    assert payload["value_estimate"]["maintenance_hours_saved_per_year"] > 0
