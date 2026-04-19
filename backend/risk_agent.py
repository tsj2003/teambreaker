"""LLM agent that assesses bankruptcy / flight risk from HR signals."""
import os
import json
import re
import uuid
from typing import Dict, Any

from emergentintegrations.llm.chat import LlmChat, UserMessage

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY", "")
RISK_MODEL_PROVIDER = os.environ.get("RISK_MODEL_PROVIDER", "anthropic")
RISK_MODEL = os.environ.get("RISK_MODEL", "claude-sonnet-4-5-20250929")

SYSTEM_PROMPT = """You are TermBreaker Risk Agent — a B2B credit-risk analyst embedded in the accounts-receivable pipeline of a SaaS company.

Your job: assess whether a customer is a BANKRUPTCY / FLIGHT risk based on HR intelligence signals (headcount attrition, executive departures, open job postings, Glassdoor trend).

You will receive a raw JSON payload of HR signals. Weigh these factors:
- Overall headcount change % (negative is bad; < -15% is severe)
- Engineering and Finance department attrition (Finance dept collapsing = imminent distress)
- C-suite / VP departures in the last 90 days (CFO departure = critical)
- Open senior job postings (0 senior roles + hiring freeze = cash crunch)
- Glassdoor rating collapse
- LinkedIn attrition signal ("SEVERE" > "ELEVATED" > "STABLE")

OUTPUT STRICT JSON ONLY. No prose, no markdown fences, no commentary. Shape:
{
  "risk_score": <integer 0-100, higher = more risky>,
  "risk_classification": "SAFE" | "WARNING" | "CRITICAL",
  "reasoning": "<ONE short punchy sentence, max 220 chars, citing the HR signals>"
}

Scoring bands:
- 0-40   -> SAFE
- 41-80  -> WARNING
- 81-100 -> CRITICAL (triggers automatic Net-30 revocation downstream)

Be decisive. If HR signals show CFO + VP Engineering departures AND >25% headcount drop AND 0 senior job postings, score >= 88."""


def _extract_json(text: str) -> Dict[str, Any]:
    """Extract the first JSON object from an LLM response string."""
    # Strip markdown fences if any
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE)
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError(f"No JSON object found in LLM response: {text[:400]}")
    return json.loads(match.group(0))


async def assess_risk(hr_signals: Dict[str, Any]) -> Dict[str, Any]:
    """Call the LLM with HR signals and return a validated risk assessment dict."""
    if not EMERGENT_LLM_KEY:
        raise RuntimeError("EMERGENT_LLM_KEY is not set in backend/.env")

    chat = LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"termbreaker-{uuid.uuid4().hex[:12]}",
        system_message=SYSTEM_PROMPT,
    ).with_model(RISK_MODEL_PROVIDER, RISK_MODEL)

    user_msg = UserMessage(
        text=(
            "Assess bankruptcy / flight risk for this customer. Respond with STRICT JSON only.\n\n"
            f"HR_SIGNALS_PAYLOAD:\n{json.dumps(hr_signals, indent=2)}"
        )
    )

    response_text = await chat.send_message(user_msg)
    parsed = _extract_json(response_text if isinstance(response_text, str) else str(response_text))

    # Validate + normalise
    score = int(parsed.get("risk_score", 0))
    score = max(0, min(100, score))
    classification = str(parsed.get("risk_classification", "")).upper()
    if classification not in {"SAFE", "WARNING", "CRITICAL"}:
        classification = "CRITICAL" if score > 80 else ("WARNING" if score > 40 else "SAFE")
    reasoning = str(parsed.get("reasoning", "")).strip() or "No reasoning returned."

    return {
        "risk_score": score,
        "risk_classification": classification,
        "reasoning": reasoning,
    }
