# TermBreaker — PRD

## Problem Statement (Verbatim)
3-hour hackathon MVP. AI-driven financial defense system. Takes a B2B SaaS domain, pulls HR data (headcount attrition, job postings), feeds to LLM agent that assesses bankruptcy risk, and automatically revokes Stripe Net-30 terms if flight-risk (risk_score > 80).

## Stack
- Backend: FastAPI + MongoDB (motor)
- Frontend: React + Shadcn + Tailwind
- LLM: Claude Sonnet 4.5 (20250929) via Emergent Universal LLM Key + emergentintegrations
- USE_MOCKS=True (CrustData + Stripe mocked)

## User Personas
- Finance Ops / CFO at a B2B SaaS (primary)
- AR analyst defending against flight-risk customers
- Hackathon judges (secondary — demo audience)

## Core Requirements
- Input: customer domain
- Pipeline: fetch HR signals -> LLM risk scoring -> conditional Stripe revoke
- Output: risk_score (0-100), classification (SAFE/WARNING/CRITICAL), punchy reasoning
- UI: CRITICAL banner "NET-30 TERMS REVOKED", raw CrustData JSON drop-down
- Persist audits in MongoDB, live feed + KPI tiles

## Implemented (2026-04-19)
- backend: crustdata_client.py, risk_agent.py, billing_client.py, server.py with /api/audit, /api/audits, /api/stats
- frontend: TermBreaker.jsx dashboard (dark SOC aesthetic), JsonViewer.jsx, Sonner toasts
- MongoDB persistence for audits, KPI aggregation
- Tested end-to-end via testing_agent_v3: 100% backend, 100% frontend

## Backlog / Next
- P1: Replace USE_MOCKS with live CrustData + live Stripe when keys are provided
- P2: Auto-audit scheduler (cron re-check top accounts weekly)
- P2: Slack/email notification on CRITICAL revocation
- P2: Policy editor — let CFO configure score threshold, which departments weigh more
- P3: Export audit log as CSV for finance review
- P3: Minor: return mocks_enabled as boolean, memoize json.loads-first parse fallback
