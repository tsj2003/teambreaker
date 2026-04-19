"""LLM-backed refactor agent for removing stale feature flag branches."""

import json
import logging
import os
import re
from typing import Optional

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the FlagRot refactor agent.

You receive:
- a raw source code string
- a flag_key

Task:
- The feature flag is permanently TRUE.
- Remove the if/else conditional that checks the flag.
- Keep only the code inside the TRUE branch.
- Delete the FALSE branch entirely.
- Fix indentation and preserve valid code formatting.

Output requirements:
- Output ONLY the rewritten code.
- Do not wrap the code in markdown fences.
- Do not add explanations, notes, comments, or any conversational text.
"""

OPENAI_MODEL = os.environ.get("FLAGROT_OPENAI_MODEL", "gpt-4.1-mini")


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


async def _refactor_with_openai(source_code: str, flag_key: str) -> str:
    from openai import AsyncOpenAI  # type: ignore

    client = AsyncOpenAI(api_key=os.environ["OPENAI_API_KEY"])
    response = await client.responses.create(
        model=OPENAI_MODEL,
        input=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": json.dumps({"flag_key": flag_key, "source_code": source_code}),
            },
        ],
    )
    rewritten_code = (response.output_text or "").strip()
    if not rewritten_code:
        raise ValueError("OpenAI returned an empty refactor result.")
    return rewritten_code


async def refactor_code(source_code: str, flag_key: str) -> str:
    """Use OpenAI when available, otherwise fall back to deterministic rewriting."""
    if os.environ.get("OPENAI_API_KEY"):
        try:
            return await _refactor_with_openai(source_code, flag_key)
        except Exception as exc:  # pragma: no cover - fallback path is the safety net
            logger.warning("OpenAI refactor failed for %s, using deterministic fallback: %s", flag_key, exc)

    return deterministic_refactor(source_code, flag_key)
