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

    result = payload["results"][0]
    assert result["flag"]["key"] == "enable_new_checkout"
    assert result["flag"]["status"] == "100_percent"
    assert result["flag"]["days_active"] >= 30
    assert result["flag"]["provider"] == "mock"
    assert result["flag"]["environment"] == "demo"
    assert result["file_path"] == "src/checkout.py"
    assert "if enable_new_checkout:" in result["original_code"]
    assert "else:" in result["original_code"]
    assert "if enable_new_checkout:" not in result["refactored_code"]
    assert "else:" not in result["refactored_code"]
    assert "new-checkout" in result["refactored_code"]
    assert result["pr_url"].startswith("https://github.com/mock-org/flagrot-demo/pull/")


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
