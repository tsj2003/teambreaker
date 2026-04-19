"""Feature flag provider integrations for stale-flag discovery."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import logging
import os
from typing import Any, Dict, List, Optional

import requests

logger = logging.getLogger(__name__)

DEFAULT_PROVIDER = "mock"
DEFAULT_STALE_DAYS = 30
SUPPORTED_PROVIDERS = {"mock", "launchdarkly"}
LAUNCHDARKLY_BASE_URL = os.environ.get("LAUNCHDARKLY_BASE_URL", "https://app.launchdarkly.com").rstrip("/")


@dataclass
class FlagDiscoveryResult:
    provider: str
    flags: List[Dict[str, Any]]
    fallback_reason: Optional[str] = None


class ProviderConfigError(RuntimeError):
    """Raised when a real provider is selected without enough configuration."""


def get_provider_name() -> str:
    """Return the configured provider, defaulting to mock for safety."""
    configured = os.environ.get("FLAG_PROVIDER", DEFAULT_PROVIDER).strip().lower()
    if not configured:
        return DEFAULT_PROVIDER
    if configured not in SUPPORTED_PROVIDERS:
        logger.warning("Unsupported FLAG_PROVIDER=%r; using %s", configured, DEFAULT_PROVIDER)
        return DEFAULT_PROVIDER
    return configured


def get_stale_days_threshold() -> int:
    """Return the minimum number of days a 100% rollout must stay unchanged."""
    raw_value = os.environ.get("FLAG_STALE_DAYS", str(DEFAULT_STALE_DAYS)).strip()
    try:
        threshold = int(raw_value)
    except ValueError:
        logger.warning("Invalid FLAG_STALE_DAYS=%r; using %d", raw_value, DEFAULT_STALE_DAYS)
        return DEFAULT_STALE_DAYS
    return max(1, threshold)


def _mock_stale_flags() -> List[Dict[str, Any]]:
    return [
        {
            "key": "enable_new_checkout",
            "status": "100_percent",
            "days_active": 45,
            "provider": "mock",
            "environment": "demo",
        }
    ]


def _get_launchdarkly_config() -> tuple[str, str, str]:
    api_key = os.environ.get("LAUNCHDARKLY_API_KEY", "").strip()
    project_key = os.environ.get("LAUNCHDARKLY_PROJECT_KEY", "").strip()
    env_key = os.environ.get("LAUNCHDARKLY_ENV_KEY", "").strip()

    if not api_key or not project_key or not env_key:
        raise ProviderConfigError(
            "LaunchDarkly provider selected but LAUNCHDARKLY_API_KEY, "
            "LAUNCHDARKLY_PROJECT_KEY, and LAUNCHDARKLY_ENV_KEY are not fully configured."
        )

    return api_key, project_key, env_key


def _days_since(timestamp_ms: Optional[int]) -> int:
    if not timestamp_ms:
        return 0
    changed_at = datetime.fromtimestamp(timestamp_ms / 1000, tz=timezone.utc)
    delta = datetime.now(timezone.utc) - changed_at
    return max(0, delta.days)


def _is_boolean_true_variation(flag: Dict[str, Any], variation_index: Optional[int]) -> bool:
    if variation_index is None:
        return False

    variations = flag.get("variations") or []
    if variation_index < 0 or variation_index >= len(variations):
        return False

    return variations[variation_index].get("value") is True


def _is_full_true_rollout(flag: Dict[str, Any], fallthrough: Dict[str, Any], on_variation: Optional[int]) -> bool:
    direct_variation = fallthrough.get("variation")
    if direct_variation == on_variation and _is_boolean_true_variation(flag, on_variation):
        return True

    rollout = fallthrough.get("rollout") or {}
    weighted_variations = rollout.get("variations") or []
    if len(weighted_variations) != 1:
        return False

    rollout_variation = weighted_variations[0].get("variation")
    rollout_weight = weighted_variations[0].get("weight")
    if rollout_variation != on_variation:
        return False
    if rollout_weight not in (100000, 100000.0):
        return False

    return _is_boolean_true_variation(flag, on_variation)


def _extract_launchdarkly_stale_flags(payload: Dict[str, Any], env_key: str, stale_days: int) -> List[Dict[str, Any]]:
    stale_flags: List[Dict[str, Any]] = []

    for flag in payload.get("items", []):
        env_config = (flag.get("environments") or {}).get(env_key)
        if not env_config or env_config.get("archived"):
            continue
        if not env_config.get("on"):
            continue

        targets = env_config.get("targets") or []
        context_targets = env_config.get("contextTargets") or []
        rules = env_config.get("rules") or []
        if targets or context_targets or rules:
            continue

        fallthrough = env_config.get("fallthrough") or {}
        on_variation = (flag.get("defaults") or {}).get("onVariation")
        if not _is_full_true_rollout(flag, fallthrough, on_variation):
            continue

        last_modified = env_config.get("lastModified") or flag.get("creationDate")
        days_active = _days_since(last_modified)
        if days_active < stale_days:
            continue

        stale_flags.append(
            {
                "key": flag["key"],
                "status": "100_percent",
                "days_active": days_active,
                "provider": "launchdarkly",
                "environment": env_key,
            }
        )

    return stale_flags


def _get_launchdarkly_stale_flags(stale_days: int) -> List[Dict[str, Any]]:
    api_key, project_key, env_key = _get_launchdarkly_config()
    url = f"{LAUNCHDARKLY_BASE_URL}/api/v2/flags/{project_key}"
    headers = {"Authorization": api_key}
    params = {"env": env_key, "limit": 200, "summary": 0}

    response = requests.get(url, headers=headers, params=params, timeout=15)
    response.raise_for_status()
    payload = response.json()
    return _extract_launchdarkly_stale_flags(payload, env_key=env_key, stale_days=stale_days)


def get_stale_flags(repository: Optional[str] = None) -> FlagDiscoveryResult:
    """Return stale flags from the configured provider with safe fallback behavior."""
    provider = get_provider_name()
    stale_days = get_stale_days_threshold()
    logger.info("Discovering stale flags via provider=%s repository=%s threshold=%d", provider, repository, stale_days)

    if provider == "launchdarkly":
        try:
            flags = _get_launchdarkly_stale_flags(stale_days=stale_days)
            return FlagDiscoveryResult(provider="launchdarkly", flags=flags)
        except ProviderConfigError as exc:
            logger.warning("LaunchDarkly discovery falling back to mock provider: %s", exc)
            return FlagDiscoveryResult(provider="mock", flags=_mock_stale_flags(), fallback_reason=str(exc))
        except requests.RequestException as exc:
            logger.warning("LaunchDarkly discovery request failed; falling back to mock provider: %s", exc)
            return FlagDiscoveryResult(provider="mock", flags=_mock_stale_flags(), fallback_reason=str(exc))

    return FlagDiscoveryResult(provider="mock", flags=_mock_stale_flags())
