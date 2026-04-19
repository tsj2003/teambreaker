"""Unit tests for FlagRot feature flag discovery providers."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import pytest

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from services.flag_provider import get_stale_flags


class _MockResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_launchdarkly_provider_parses_stale_flags(monkeypatch):
    forty_five_days_ago_ms = int((datetime.now(timezone.utc) - timedelta(days=45)).timestamp() * 1000)
    payload = {
        "items": [
            {
                "key": "enable_new_checkout",
                "creationDate": forty_five_days_ago_ms,
                "variations": [{"value": True}, {"value": False}],
                "defaults": {"onVariation": 0, "offVariation": 1},
                "environments": {
                    "production": {
                        "on": True,
                        "archived": False,
                        "lastModified": forty_five_days_ago_ms,
                        "targets": [],
                        "contextTargets": [],
                        "rules": [],
                        "fallthrough": {"variation": 0},
                    }
                },
            }
        ]
    }

    monkeypatch.setenv("FLAG_PROVIDER", "launchdarkly")
    monkeypatch.setenv("FLAG_STALE_DAYS", "30")
    monkeypatch.setenv("LAUNCHDARKLY_API_KEY", "test-key")
    monkeypatch.setenv("LAUNCHDARKLY_PROJECT_KEY", "flagrot")
    monkeypatch.setenv("LAUNCHDARKLY_ENV_KEY", "production")
    monkeypatch.setattr("services.flag_provider.requests.get", lambda *args, **kwargs: _MockResponse(payload))

    discovery = get_stale_flags(repository="mock-org/flagrot-demo")

    assert discovery.provider == "launchdarkly"
    assert discovery.fallback_reason is None
    assert len(discovery.flags) == 1
    assert discovery.flags[0]["key"] == "enable_new_checkout"
    assert discovery.flags[0]["provider"] == "launchdarkly"
    assert discovery.flags[0]["environment"] == "production"
    assert discovery.flags[0]["days_active"] >= 45


def test_launchdarkly_provider_parses_100_percent_rollout(monkeypatch):
    forty_days_ago_ms = int((datetime.now(timezone.utc) - timedelta(days=40)).timestamp() * 1000)
    payload = {
        "items": [
            {
                "key": "enable_incremental_checkout",
                "creationDate": forty_days_ago_ms,
                "variations": [{"value": True}, {"value": False}],
                "defaults": {"onVariation": 0, "offVariation": 1},
                "environments": {
                    "production": {
                        "on": True,
                        "archived": False,
                        "lastModified": forty_days_ago_ms,
                        "targets": [],
                        "contextTargets": [],
                        "rules": [],
                        "fallthrough": {
                            "rollout": {
                                "variations": [
                                    {"variation": 0, "weight": 100000},
                                ]
                            }
                        },
                    }
                },
            }
        ]
    }

    monkeypatch.setenv("FLAG_PROVIDER", "launchdarkly")
    monkeypatch.setenv("FLAG_STALE_DAYS", "30")
    monkeypatch.setenv("LAUNCHDARKLY_API_KEY", "test-key")
    monkeypatch.setenv("LAUNCHDARKLY_PROJECT_KEY", "flagrot")
    monkeypatch.setenv("LAUNCHDARKLY_ENV_KEY", "production")
    monkeypatch.setattr("services.flag_provider.requests.get", lambda *args, **kwargs: _MockResponse(payload))

    discovery = get_stale_flags(repository="mock-org/flagrot-demo")

    assert discovery.provider == "launchdarkly"
    assert len(discovery.flags) == 1
    assert discovery.flags[0]["key"] == "enable_incremental_checkout"


def test_launchdarkly_provider_falls_back_to_mock_when_missing_config(monkeypatch):
    monkeypatch.setenv("FLAG_PROVIDER", "launchdarkly")
    monkeypatch.delenv("LAUNCHDARKLY_API_KEY", raising=False)
    monkeypatch.delenv("LAUNCHDARKLY_PROJECT_KEY", raising=False)
    monkeypatch.delenv("LAUNCHDARKLY_ENV_KEY", raising=False)

    discovery = get_stale_flags(repository="mock-org/flagrot-demo")

    assert discovery.provider == "mock"
    assert discovery.fallback_reason is not None
    assert discovery.flags[0]["key"] == "enable_new_checkout"


def test_invalid_provider_name_falls_back_to_mock(monkeypatch):
    monkeypatch.setenv("FLAG_PROVIDER", "unknown-provider")

    discovery = get_stale_flags(repository="mock-org/flagrot-demo")

    assert discovery.provider == "mock"
    assert discovery.fallback_reason is None
