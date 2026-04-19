"""TermBreaker FastAPI backend — automated credit-risk defense system."""
from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import uuid
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

from crustdata_client import fetch_hr_signals  # noqa: E402
from risk_agent import assess_risk  # noqa: E402
from billing_client import revoke_net30_terms  # noqa: E402

# MongoDB
mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="TermBreaker API")
api_router = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


# ---------- Models ----------
class AuditRequest(BaseModel):
    domain: str = Field(..., min_length=2, max_length=256)


class AuditRecord(BaseModel):
    id: str
    domain: str
    company_name: str
    risk_score: int
    risk_classification: str
    reasoning: str
    action_taken: bool
    action_receipt: Optional[Dict[str, Any]] = None
    hr_signals: Dict[str, Any]
    created_at: str


class StatsResponse(BaseModel):
    audits_today: int
    flagged_accounts: int
    terms_revoked: int
    at_risk_arr_usd: int


# ---------- Helpers ----------
def _normalise_domain(raw: str) -> str:
    d = raw.strip().lower()
    d = d.replace("https://", "").replace("http://", "").replace("www.", "")
    d = d.split("/")[0]
    return d


# ---------- Routes ----------
@api_router.get("/")
async def root():
    return {"service": "TermBreaker", "status": "online", "mocks_enabled": os.environ.get("USE_MOCKS", "True")}


@api_router.post("/audit", response_model=AuditRecord)
async def run_audit(req: AuditRequest):
    """Full risk-defense pipeline: fetch HR -> LLM risk -> maybe revoke Net-30."""
    domain = _normalise_domain(req.domain)
    if not domain:
        raise HTTPException(status_code=400, detail="Domain is required.")

    # 1. Fetch HR signals
    hr_signals = fetch_hr_signals(domain)

    # 2. Risk agent
    try:
        assessment = await assess_risk(hr_signals)
    except Exception as e:
        logger.exception("Risk agent failure")
        raise HTTPException(status_code=502, detail=f"Risk agent failure: {e}")

    # 3. Action: revoke terms if CRITICAL or score > 80
    action_receipt: Optional[Dict[str, Any]] = None
    action_taken = False
    if assessment["risk_classification"] == "CRITICAL" or assessment["risk_score"] > 80:
        action_receipt = revoke_net30_terms(domain=domain, reason=assessment["reasoning"])
        action_taken = True

    record_id = str(uuid.uuid4())
    created_at = datetime.now(timezone.utc).isoformat()
    company_name = str(hr_signals.get("company_name") or domain)

    record = {
        "id": record_id,
        "domain": domain,
        "company_name": company_name,
        "risk_score": assessment["risk_score"],
        "risk_classification": assessment["risk_classification"],
        "reasoning": assessment["reasoning"],
        "action_taken": action_taken,
        "action_receipt": action_receipt,
        "hr_signals": hr_signals,
        "created_at": created_at,
    }

    # Persist (ignore the _id mutation; we never read it back)
    await db.audits.insert_one({**record})

    return AuditRecord(**record)


@api_router.get("/audits", response_model=List[AuditRecord])
async def list_audits(limit: int = 20):
    """Most recent audits (for Live Event Feed)."""
    cursor = db.audits.find({}, {"_id": 0}).sort("created_at", -1).limit(max(1, min(limit, 100)))
    docs = await cursor.to_list(length=limit)
    return [AuditRecord(**d) for d in docs]


@api_router.get("/stats", response_model=StatsResponse)
async def stats():
    """Header KPI tiles."""
    today_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    audits_today = await db.audits.count_documents({"created_at": {"$regex": f"^{today_iso}"}})
    flagged = await db.audits.count_documents({"risk_classification": {"$in": ["WARNING", "CRITICAL"]}})
    revoked = await db.audits.count_documents({"action_taken": True})

    # At-risk ARR: mocked heuristic — $220k per flagged account
    at_risk_arr = flagged * 220_000

    return StatsResponse(
        audits_today=audits_today,
        flagged_accounts=flagged,
        terms_revoked=revoked,
        at_risk_arr_usd=at_risk_arr,
    )


# ---------- Mount ----------
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
