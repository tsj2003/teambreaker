"""LLM-backed refactor agent for removing stale feature flag branches."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
import re
from typing import Any, Dict, Optional

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / "backend" / ".env")

logger = logging.getLogger(__name__)

USE_MOCKS = os.environ.get("USE_MOCKS", "True").lower() == "true"
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.environ.get("FLAGROT_OPENAI_MODEL", "gpt-4.1-mini")

SYSTEM_PROMPT = """You are a senior software engineer performing a surgical cleanup of stale feature flag logic.

You receive:
- raw_code: the full contents of one source file
- flag_key: the stale feature flag name

The feature flag is permanently TRUE.

Your job:
- remove the if/else conditional driven by the stale feature flag
- keep only the code path that executes when the flag is true
- delete the false path entirely
- fix indentation and keep the file syntactically coherent

Return strict JSON only with exactly these keys:
- refactored_code: string
- lines_removed: integer
- confidence_score: integer from 0 to 100
- pr_summary: string with exactly 2 professional sentences

Do not include markdown fences.
Do not include any keys beyond the four required keys.
"""


def _dedent_true_branch(true_block: str, parent_indent: str) -> str:
    branch_lines = true_block.rstrip("\n").splitlines()
    normalized_lines = []
    for line in branch_lines:
        if line.startswith(parent_indent + "    "):
            normalized_lines.append(parent_indent + line[len(parent_indent) + 4 :])
        elif line.startswith(parent_indent + "\t"):
            normalized_lines.append(parent_indent + line[len(parent_indent) + 1 :])
        else:
            normalized_lines.append(line)
    return "\n".join(normalized_lines) + "\n"


def _rewrite_python_if_else(source_code: str, flag_key: str) -> Optional[str]:
    pattern = re.compile(
        rf"(?ms)^(?P<indent>[ \t]*)if\s+{re.escape(flag_key)}\s*:\n"
        rf"(?P<true>(?:^(?P=indent)[ \t]+.*\n)+)"
        rf"^(?P=indent)else:\n"
        rf"(?P<false>(?:^(?P=indent)[ \t]+.*\n)+)"
    )

    def replace_match(match: re.Match[str]) -> str:
        parent_indent = match.group("indent")
        true_block = match.group("true")
        return _dedent_true_branch(true_block, parent_indent)

    rewritten, count = pattern.subn(replace_match, source_code, count=1)
    return rewritten if count else None


def _rewrite_javascript_if_else(source_code: str, flag_key: str) -> Optional[str]:
    pattern = re.compile(
        rf"(?ms)^(?P<indent>[ \t]*)if\s*\(\s*{re.escape(flag_key)}\s*\)\s*\{{\n"
        rf"(?P<true>(?:.*\n)+?)"
        rf"^(?P=indent)\}}\s*else\s*\{{\n"
        rf"(?P<false>(?:.*\n)+?)"
        rf"^(?P=indent)\}}\s*$"
    )
    match = pattern.search(source_code)
    if not match:
        return None

    parent_indent = match.group("indent")
    true_block = match.group("true")
    normalized = _dedent_true_branch(true_block, parent_indent)
    return source_code[: match.start()] + normalized + source_code[match.end() :]


def deterministic_refactor(source_code: str, flag_key: str) -> str:
    """Rewrite stale flag branches without relying on external services."""
    python_rewrite = _rewrite_python_if_else(source_code, flag_key)
    if python_rewrite:
        return python_rewrite

    javascript_rewrite = _rewrite_javascript_if_else(source_code, flag_key)
    if javascript_rewrite:
        return javascript_rewrite

    logger.warning("Deterministic refactor could not find a matching stale flag branch for %s", flag_key)
    return source_code


def _build_mock_refactor(source_code: str, flag_key: str) -> Dict[str, Any]:
    refactored_code = deterministic_refactor(source_code, flag_key)
    lines_removed = max(1, len(source_code.splitlines()) - len(refactored_code.splitlines()))
    return {
        "refactored_code": refactored_code,
        "lines_removed": lines_removed,
        "confidence_score": 95,
        "pr_summary": (
            f"Removed the stale `{flag_key}` conditional and preserved the permanently enabled execution path. "
            "Deleted the obsolete fallback branch to reduce dead code and simplify future maintenance."
        ),
    }


def _validate_refactor_result(payload: Dict[str, Any]) -> Dict[str, Any]:
    required_keys = {"refactored_code", "lines_removed", "confidence_score", "pr_summary"}
    missing = required_keys.difference(payload)
    extra = set(payload).difference(required_keys)
    if missing or extra:
        raise ValueError(f"Invalid refactor payload keys. Missing={sorted(missing)} Extra={sorted(extra)}")

    refactored_code = str(payload["refactored_code"])
    lines_removed = int(payload["lines_removed"])
    confidence_score = max(0, min(100, int(payload["confidence_score"])))
    pr_summary = str(payload["pr_summary"]).strip()

    return {
        "refactored_code": refactored_code,
        "lines_removed": max(0, lines_removed),
        "confidence_score": confidence_score,
        "pr_summary": pr_summary,
    }


async def _refactor_with_openai(source_code: str, flag_key: str) -> Dict[str, Any]:
    from openai import AsyncOpenAI  # type: ignore

    client = AsyncOpenAI(api_key=OPENAI_API_KEY)
    response = await client.chat.completions.create(
        model=OPENAI_MODEL,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "flag_key": flag_key,
                        "raw_code": source_code,
                    }
                ),
            },
        ],
    )
    content = response.choices[0].message.content or ""
    if not content.strip():
        raise ValueError("OpenAI returned an empty refactor result.")
    return _validate_refactor_result(json.loads(content))


async def refactor_code(raw_code: str, flag_key: str) -> Dict[str, Any]:
    """Return structured refactor output for one stale feature flag cleanup."""
    if USE_MOCKS:
        return _build_mock_refactor(raw_code, flag_key)

    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is required when USE_MOCKS is false.")

    return await _refactor_with_openai(raw_code, flag_key)
