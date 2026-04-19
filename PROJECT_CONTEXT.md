# Project Context

Last updated: 2026-04-19
Canonical purpose: this is the single read-first file for understanding the active project, choosing the right code path, and preserving context between sessions.

## 1. Project Name

Project name:
- `FlagRot`

## 2. Current Repo Reality

What is present:
- Legacy backend files from the earlier `TermBreaker` prototype in `backend/`.
- A new active backend-first implementation path for `FlagRot` at the repo root.
- A missing primary frontend codebase.
- A lightweight Streamlit bypass UI for demos instead of rebuilding the absent frontend.

What is not present:
- No usable main frontend application source.
- No reason to touch `frontend/` for this sprint beyond test environment hygiene.

Practical rule:
- Treat this as a backend-first repo.
- Do not hallucinate or rebuild the missing frontend unless explicitly asked.

## 3. Product Goal

Active objective:
- `FlagRot - Automated Feature Flag Tech Debt Removal.`

Core product goal:
- Find stale feature flags that have been at 100% rollout for 30+ days.
- Locate flagged code paths in a GitHub repository.
- Use an LLM to remove dead conditional branches where the flag is permanently true.
- Open a pull request automatically with the cleaned code.

Current sub-step:
- CrustData is now the hero layer: ranked targets and one-click drill-in now lead the demo before any code automation appears.

Demo goal:
- Prove the end-to-end loop from stale flag detection to mock PR creation in one backend-driven workflow.

## 4. Architecture Overview

Primary runtime files:
- `main.py`
  FastAPI app and API routes.
- `services/flag_provider.py`
  Provider abstraction for stale flag discovery. Supports `mock` by default and LaunchDarkly ingestion when configured.
- `services/crustdata_client.py`
  CrustData company enrichment plus ranked target generation used to lead prioritization before cleanup.
- `services/github_client.py`
  GitHub code extraction and automated branch/PR creation, with a mock-safe fallback for local demos.
- `services/refactor_agent.py`
  LLM-backed structured refactor agent returning code, deletion metrics, confidence, and PR summary.
- `services/strategy_engine.py`
  Converts CrustData company signals plus stale-flag count into an execution-drag score and cleanup priority.
- `bypass_ui.py`
  Streamlit control panel used as a decoupled demo layer.
- `requirements.txt`
  Root Streamlit dependency file for Streamlit Community Cloud deployment.
- `backend/requirements-deploy.txt`
  Backend deployment dependency set that excludes unavailable local-only packages.
- `render.yaml`
  Render blueprint for one-click FastAPI backend deployment.

Legacy files still present:
- `backend/server.py`
- `backend/crustdata_client.py`
- `backend/risk_agent.py`
- `backend/billing_client.py`

Legacy rule:
- These older TermBreaker files are no longer the active product path for this sprint.

## 5. Backend Request Flow

Main API flow for FlagRot:
1. Client loads `POST /api/ranked-targets` to get a CrustData-powered cleanup urgency leaderboard.
2. Client drills into one target, which loads `POST /api/company-context` for the selected company domain.
3. Backend enriches the company from CrustData and computes an execution-drag score.
4. Client triggers `POST /api/scan`.
5. Backend calls `get_stale_flags()` to discover stale flags from the configured provider.
6. Client triggers `POST /api/extract-code` for a selected flag to fetch real or mock source files.
7. Client triggers `POST /api/execute-refactor` for a selected file.
8. Backend calls the refactor agent, then creates a cleanup branch, commits the rewritten file, and opens a pull request.
9. Response includes the PR URL plus refactor and ROI stats.

## 6. API Contracts

### `GET /api/health`
Response:
- `service`
- `status`
- `default_provider`
- `stale_days_threshold`

### `POST /api/scan`
Request:
- `repository`

Response:
- `project`
- `repository`
- `provider`
- `processed_count`
- `results`
- `fallback_reason`

Each `results` item contains:
- `flag`

### `POST /api/company-context`
Request:
- `domain`
- `stale_flag_count`

Response:
- `project`
- `domain`
- `company_context`
- `strategy_metrics`
- `error`

### `POST /api/ranked-targets`
Request:
- `limit`

Response:
- `project`
- `targets`
- `error`

### `POST /api/extract-code`
Request:
- `flag_key`

Response:
- `project`
- `flag_key`
- `files`
- `error`

### `POST /api/execute-refactor`
Request:
- `flag_key`
- `file_path`

Response:
- `project`
- `flag_key`
- `file_path`
- `pull_request_url`
- `lines_removed`
- `confidence_score`
- `pr_summary`
- `refactored_code`
- `error`

## 7. LLM Refactor Rules

The refactor agent must follow this behavior:
- Input is the raw source code and a `flag_key`.
- Assume the feature flag is permanently `TRUE`.
- Remove the `if/else` conditional.
- Keep only the code from the true branch.
- Delete the false branch.
- Fix indentation.
- Return strict JSON with `refactored_code`, `lines_removed`, `confidence_score`, and `pr_summary`.

Reliability rule:
- If `USE_MOCKS=True`, return a mocked structured refactor result.
- If mocks are disabled, `OPENAI_API_KEY` is required.

## 8. Testing Rule

All test defaults must target:
- `http://localhost:8000`

Important enforcement:
- No test should default to a remote preview environment.
- The localhost fallback must remain the default unless the user explicitly changes it.

## 9. Frontend Rule

Current stance:
- The main frontend remains out of scope because it is missing from the repo.
- Use `bypass_ui.py` for demo and validation flows.

## 10. Known Risks

Current risks:
- Real GitHub PR creation depends on valid repository write permissions and branch protections.
- CrustData enrichment quality depends on company coverage and the exact fields available for the target domain.
- LaunchDarkly ingestion currently detects fully-on flags by inspecting present targeting state and `lastModified`; it does not yet use rollout history events.
- LLM output can vary if live OpenAI calls are enabled.
- The repo still contains legacy TermBreaker files that can confuse future contributors unless this file is read first.

## 11. Recommended Next Work

Best next steps after this sprint:
1. Add review safeguards before opening real pull requests.
2. Upgrade ranked targets from mocked scoring to live CrustData screening filters tuned for engineering-growth companies.
3. Add Statsig ingestion to complement the LaunchDarkly provider path.
4. Expand extraction to de-duplicate matches and support non-default branches.
5. Add multi-file refactor orchestration for flags that appear across several files.

## 12. Idea Intake Template

Idea:
- One-sentence description of the change.

Why it matters:
- Demo value, reliability value, or product value.

Likely files:
- The files most likely to change.

Risks:
- What might break or what remains unknown.

Definition of done:
- The code and behavior that must be true when the work is complete.

## 13. Legacy Notes

Background:
- This repo previously documented and implemented a different project called `TermBreaker`.
- That work is now legacy context, not the active product direction.

Instruction to future agents:
- Do not continue the old product by accident.
- Build on the FlagRot path unless the user explicitly redirects the project.

## 14. Maintenance Rule

If you change the project, update this file in the same task.

Minimum required updates:
- Update the Product Goal if the objective changes.
- Update the Architecture Overview if files or flow change.
- Update the Testing Rule if environment defaults change.
- Update the Working Memory section before ending the task.

## 15. Active Sprint

Current sprint:
- Backend-first FlagRot implementation with provider-backed stale-flag discovery, GitHub extraction, structured LLM refactoring, PR automation, and a Streamlit bypass UI.

Success criteria:
- FastAPI scan endpoint works.
- Tests default to localhost.
- Streamlit UI can trigger the scan flow.
- API can extract source files for a flag and execute a structured refactor on demand.
- LaunchDarkly can be enabled through environment variables without breaking local mock mode.
- Automated PR creation works in mock mode and can switch to real GitHub writes when credentials are configured.

## 16. Working Memory

Current active objective:
- `Phase 8: Demo Polish, Hardening, and Final Pitch.`

Current implementation focus:
- LaunchDarkly ingestion is COMPLETE.
- GitHub Repo Search & File Extraction is COMPLETE.
- LLM Refactoring & Automated PR Creation is COMPLETE.
- CrustData ranked targeting and company-context drill-in are COMPLETE.

Final win plan:
1. Make CrustData visibly lead the workflow before any code automation appears.
2. Keep the demo path deterministic: ranked targets -> company context -> flag audit -> source extraction -> cleanup PR.
3. Harden failure paths so API errors degrade cleanly instead of breaking the pitch.
4. Keep the UI minimal and strategy-focused, with business impact always visible.
5. Use a short spoken script that sells engineering velocity and ROI, not just autonomous code edits.
6. Upgrade the Streamlit surface so it feels like a premium infrastructure product rather than a default internal tool.
7. Use live CrustData enrichment wherever possible, and explicitly label any remaining demo-only data to preserve trust.
8. Match the visual language of enterprise operations dashboards rather than consumer landing pages.
- Structured LLM refactoring and automated pull request creation are COMPLETE.
- CrustData company context and execution-drag scoring are COMPLETE.
- Current build step: rank targets, surface cleanup urgency, and let users drill directly into the FlagRot workflow.

Next recommended step:
- Add a review safeguard layer before real GitHub writes: dry-run diff preview, approval gate, and a no-push simulation mode for safer enterprise adoption.

Current plan:
1. Load ranked targets from CrustData before any code action.
2. Let the user drill into one company with a single click.
3. Compute execution drag and annual engineering waste before showing stale flag cleanup.
4. Preserve the existing localhost-safe automation loop and ROI output.
5. Keep cloud deploy path deterministic: Streamlit Cloud (UI) + Render (API) via `FLAGROT_API_URL`.

Current execution rules:
- Update this file before finishing any meaningful implementation task.
- Keep tests pinned to `http://localhost:8000` by default.
- Do not rely on the missing main frontend.
- Prefer deterministic fallbacks for mocked or unavailable integrations.

Current blocker state:
- Main frontend is still absent, so demo work must continue through the backend and Streamlit bypass UI.

Latest deployment readiness update:
- Streamlit now reads `FLAGROT_API_URL` from `st.secrets` first, then environment, then localhost fallback.
- Root `requirements.txt` added for Streamlit Cloud app detection.
- Render deployment blueprint and backend deploy requirements added for live API hosting.
