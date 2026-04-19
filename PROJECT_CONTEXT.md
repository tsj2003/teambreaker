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
- Replace hardcoded stale-flag discovery with provider-backed ingestion while preserving a mock fallback for local demos.

Demo goal:
- Prove the end-to-end loop from stale flag detection to mock PR creation in one backend-driven workflow.

## 4. Architecture Overview

Primary runtime files:
- `main.py`
  FastAPI app and API routes.
- `services/flag_provider.py`
  Provider abstraction for stale flag discovery. Supports `mock` by default and LaunchDarkly ingestion when configured.
- `services/github_client.py`
  Mock code fetch and mock pull request creation.
- `services/refactor_agent.py`
  LLM-backed code rewrite agent with deterministic fallback.
- `bypass_ui.py`
  Streamlit control panel used as a decoupled demo layer.

Legacy files still present:
- `backend/server.py`
- `backend/crustdata_client.py`
- `backend/risk_agent.py`
- `backend/billing_client.py`

Legacy rule:
- These older TermBreaker files are no longer the active product path for this sprint.

## 5. Backend Request Flow

Main API flow for FlagRot:
1. Client triggers `POST /api/scan`.
2. Backend calls `get_stale_flags()` to discover stale flags from the configured provider.
3. For each flag, backend fetches mocked source code via `fetch_file_content(flag_key)`.
4. Backend calls the refactor agent with the raw code and the flag key.
5. Refactor agent removes the dead `else` path and keeps the `true` branch.
6. Backend calls `create_pull_request(file_path, new_content)` and returns a mock PR URL.
7. Response includes the stale flags, original code, rewritten code, and PR links.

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
- `file_path`
- `original_code`
- `refactored_code`
- `pr_url`

## 7. LLM Refactor Rules

The refactor agent must follow this behavior:
- Input is the raw source code and a `flag_key`.
- Assume the feature flag is permanently `TRUE`.
- Remove the `if/else` conditional.
- Keep only the code from the true branch.
- Delete the false branch.
- Fix indentation.
- Output only rewritten code with no markdown and no explanation.

Reliability rule:
- If LLM credentials or the OpenAI package are unavailable, use the deterministic fallback rewrite logic.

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
- GitHub file fetch and PR creation are still mocked.
- LaunchDarkly ingestion currently detects fully-on flags by inspecting present targeting state and `lastModified`; it does not yet use rollout history events.
- LLM output can vary if live OpenAI calls are enabled.
- The repo still contains legacy TermBreaker files that can confuse future contributors unless this file is read first.

## 11. Recommended Next Work

Best next steps after this sprint:
1. Add PR summary generation that explains the removed dead paths.
2. Add review safeguards before opening real pull requests.
3. Add Statsig ingestion to complement the LaunchDarkly provider path.
4. Expand extraction to de-duplicate matches and support non-default branches.
5. Replace mock PR creation with a real GitHub write path.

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
- Backend-first FlagRot implementation with provider-backed stale-flag discovery, mocked GitHub integrations, and a Streamlit bypass UI.

Success criteria:
- FastAPI scan endpoint works.
- Tests default to localhost.
- Streamlit UI can trigger the scan flow.
- API returns original code, refactored code, and a mock PR URL.
- LaunchDarkly can be enabled through environment variables without breaking local mock mode.

## 16. Working Memory

Current active objective:
- `GitHub Repo Search & File Extraction.`

Current implementation focus:
- LaunchDarkly ingestion is COMPLETE.
- Current build step: real GitHub repo search and raw file extraction with safe mock fallback.

Current execution rules:
- Update this file before finishing any meaningful implementation task.
- Keep tests pinned to `http://localhost:8000` by default.
- Do not rely on the missing main frontend.
- Prefer deterministic fallbacks for mocked or unavailable integrations.

Current blocker state:
- Main frontend is still absent, so demo work must continue through the backend and Streamlit bypass UI.
