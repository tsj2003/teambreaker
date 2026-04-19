"""Hard failure-mode tests for the FlagRot API contract."""

from pathlib import Path
import sys

from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from main import app
from services.crustdata_client import CrustDataError
from services.github_client import GithubSearchError


client = TestClient(app)


def test_company_context_returns_error_payload_when_crustdata_fails(monkeypatch):
    def _boom(domain: str):
        raise CrustDataError("CrustData enrichment failed: timeout")

    monkeypatch.setattr("main.fetch_company_context", _boom)

    response = client.post("/api/company-context", json={"domain": "linear.app", "stale_flag_count": 2})

    assert response.status_code == 200
    payload = response.json()
    assert payload["company_context"] is None
    assert payload["strategy_metrics"] is None
    assert "CrustData enrichment failed" in payload["error"]


def test_ranked_targets_returns_error_payload_when_crustdata_fails(monkeypatch):
    def _boom(limit: int = 4):
        raise CrustDataError("CrustData ranking failed: upstream unavailable")

    monkeypatch.setattr("main.fetch_ranked_targets", _boom)

    response = client.post("/api/ranked-targets", json={"limit": 4})

    assert response.status_code == 200
    payload = response.json()
    assert payload["targets"] == []
    assert "CrustData ranking failed" in payload["error"]


def test_extract_code_returns_error_payload_when_github_search_fails(monkeypatch):
    def _boom(flag_key: str):
        raise GithubSearchError("GitHub search failed: rate limit exceeded")

    monkeypatch.setattr("main.search_and_extract_files", _boom)

    response = client.post("/api/extract-code", json={"flag_key": "enable_new_checkout"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["files"] == []
    assert "GitHub search failed" in payload["error"]


def test_execute_refactor_returns_error_payload_when_source_fetch_fails(monkeypatch):
    def _boom(file_path: str, flag_key: str):
        raise GithubSearchError("GitHub fetch failed: missing file")

    monkeypatch.setattr("main.fetch_file_content_by_path", _boom)

    response = client.post(
        "/api/execute-refactor",
        json={"flag_key": "enable_new_checkout", "file_path": "src/checkout.py"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["pull_request_url"] is None
    assert payload["refactored_code"] is None
    assert "GitHub fetch failed" in payload["error"]
