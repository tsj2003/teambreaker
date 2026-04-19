"""Unit tests for ranked-target generation."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from services.crustdata_client import fetch_ranked_targets


def test_fetch_ranked_targets_uses_mock_when_enabled(monkeypatch):
    monkeypatch.setattr("services.crustdata_client.USE_MOCKS", True)

    targets = fetch_ranked_targets(limit=3)

    assert len(targets) == 3
    assert targets[0]["predicted_stale_flag_count"] >= 1
    assert targets[0]["company_website_domain"]
