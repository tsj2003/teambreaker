"""Streamlit bypass UI for the FlagRot backend demo."""

from __future__ import annotations

import os
from typing import Optional

import requests
import streamlit as st

_secret_api_url = None
if "FLAGROT_API_URL" in st.secrets:
    _secret_api_url = st.secrets["FLAGROT_API_URL"]

API_BASE_URL = (_secret_api_url or os.environ.get("FLAGROT_API_URL") or "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="FlagRot", layout="wide")
st.markdown(
    """
    <style>
        :root {
            --bg: #080b10;
            --panel: #0d1218;
            --panel-soft: #111822;
            --panel-muted: #0f141c;
            --border: rgba(148, 163, 184, 0.12);
            --border-strong: rgba(148, 163, 184, 0.2);
            --text: #f8fafc;
            --muted: #94a3b8;
            --soft: #64748b;
            --accent: #22c55e;
            --accent-soft: rgba(34, 197, 94, 0.12);
            --warning: #f97316;
            --danger: #ef4444;
        }

        .stApp {
            background:
                radial-gradient(circle at 20% 0%, rgba(59, 130, 246, 0.08), transparent 24%),
                radial-gradient(circle at 80% 10%, rgba(34, 197, 94, 0.06), transparent 18%),
                linear-gradient(180deg, #06080d 0%, #0a0f16 100%);
            color: var(--text);
        }

        [data-testid="stHeader"],
        [data-testid="stToolbar"],
        [data-testid="stDecoration"],
        #MainMenu,
        footer {
            visibility: hidden;
        }

        [data-testid="stAppViewContainer"] > .main {
            padding-top: 0;
        }

        .block-container {
            max-width: min(1760px, 96vw);
            padding-top: 0.75rem;
            padding-bottom: 3.5rem;
        }

        h1, h2, h3, h4, p, span, label, li {
            color: var(--text);
        }

        h1 {
            font-size: 2.35rem;
            font-weight: 700;
            letter-spacing: -0.04em;
            line-height: 1.02;
            margin-bottom: 0.4rem;
        }

        h2 {
            font-size: 1.1rem;
            font-weight: 600;
            letter-spacing: -0.02em;
            margin-bottom: 0.15rem;
        }

        .flagrot-topbar {
            display: flex;
            justify-content: space-between;
            align-items: center;
            background: rgba(5, 8, 12, 0.94);
            border: 1px solid rgba(148, 163, 184, 0.08);
            border-radius: 18px;
            padding: 1rem 1.35rem;
            margin-bottom: 1.35rem;
        }

        .flagrot-brand {
            display: flex;
            align-items: center;
            gap: 1rem;
        }

        .flagrot-logo {
            font-size: 1.05rem;
            font-weight: 700;
            letter-spacing: -0.03em;
        }

        .flagrot-nav {
            display: flex;
            gap: 1rem;
            color: var(--muted);
            font-size: 0.86rem;
        }

        .flagrot-nav span:first-child {
            color: var(--text);
        }

        .flagrot-status {
            display: flex;
            align-items: center;
            gap: 0.55rem;
            font-size: 0.78rem;
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.12em;
        }

        .flagrot-dot {
            width: 8px;
            height: 8px;
            border-radius: 999px;
            background: var(--accent);
            box-shadow: 0 0 18px rgba(34, 197, 94, 0.7);
        }

        .flagrot-hero,
        .flagrot-panel {
            background: linear-gradient(180deg, rgba(17, 24, 39, 0.92) 0%, rgba(10, 15, 22, 0.98) 100%);
            border: 1px solid var(--border);
            border-radius: 22px;
            box-shadow: 0 22px 60px rgba(0, 0, 0, 0.24);
        }

        .flagrot-hero {
            padding: 1.75rem 1.85rem 1.6rem 1.85rem;
            margin-bottom: 1.15rem;
        }

        .flagrot-kicker {
            color: var(--muted);
            text-transform: uppercase;
            letter-spacing: 0.18em;
            font-size: 0.72rem;
            font-weight: 700;
            margin-bottom: 0.8rem;
        }

        .flagrot-subtitle {
            color: var(--muted);
            max-width: 980px;
            font-size: 1.05rem;
            line-height: 1.8;
        }

        .flagrot-panel {
            padding: 1.3rem 1.35rem;
            margin-bottom: 1.15rem;
        }

        .flagrot-panel-note {
            color: var(--soft);
            font-size: 0.88rem;
            margin-top: 0.1rem;
            margin-bottom: 0.85rem;
        }

        .flagrot-divider {
            height: 1px;
            border: none;
            background: rgba(148, 163, 184, 0.1);
            margin: 0.8rem 0 1rem 0;
        }

        .flagrot-inline-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.45rem;
            font-size: 0.76rem;
            color: #d1fae5;
            background: rgba(6, 78, 59, 0.28);
            border: 1px solid rgba(52, 211, 153, 0.18);
            border-radius: 999px;
            padding: 0.26rem 0.68rem;
        }

        .flagrot-inline-badge.demo {
            color: #fde68a;
            background: rgba(120, 53, 15, 0.24);
            border-color: rgba(251, 191, 36, 0.16);
        }

        .flagrot-queue-row {
            background: rgba(9, 13, 19, 0.94);
            border: 1px solid var(--border);
            border-radius: 18px;
            padding: 1.15rem 1.2rem;
            margin-bottom: 0.95rem;
        }

        .flagrot-queue-title {
            font-weight: 700;
            font-size: 1rem;
            margin-bottom: 0.22rem;
        }

        .flagrot-queue-domain {
            color: #93c5fd;
            font-size: 0.8rem;
            margin-bottom: 0.35rem;
        }

        .flagrot-queue-copy {
            color: var(--muted);
            font-size: 0.88rem;
            line-height: 1.55;
        }

        .flagrot-kpi-band {
            background: rgba(7, 10, 15, 0.95);
            border: 1px solid rgba(148, 163, 184, 0.08);
            border-radius: 18px;
            padding: 0.55rem;
            margin-bottom: 1.15rem;
        }

        div[data-testid="stMetric"] {
            background: transparent;
            border: none;
            border-right: 1px solid rgba(148, 163, 184, 0.08);
            border-radius: 0;
            padding: 0.95rem 1.15rem 0.75rem 1.15rem;
            min-height: 136px;
        }

        div[data-testid="column"]:last-child div[data-testid="stMetric"] {
            border-right: none;
        }

        div[data-testid="stMetricLabel"] {
            color: var(--soft);
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.16em;
        }

        div[data-testid="stMetricValue"] {
            color: var(--text);
            font-size: 2.55rem;
            font-weight: 600;
            letter-spacing: -0.04em;
        }

        .stButton > button {
            min-height: 3.15rem;
            border-radius: 12px;
            border: 1px solid var(--border-strong);
            background: rgba(14, 20, 29, 0.92);
            color: var(--text);
            font-weight: 600;
            transition: 120ms ease;
        }

        .stButton > button:hover {
            border-color: rgba(148, 163, 184, 0.35);
            background: rgba(18, 25, 35, 0.98);
            color: var(--text);
        }

        .stButton > button[kind="primary"] {
            background: linear-gradient(180deg, #132238 0%, #0c1727 100%);
            border-color: rgba(96, 165, 250, 0.18);
            color: #eff6ff;
        }

        .stTextInput > label {
            color: var(--muted) !important;
        }

        .stTextInput > div > div > input {
            border-radius: 12px;
            background: rgba(8, 12, 18, 0.98);
            color: var(--text);
            border: 1px solid var(--border-strong);
        }

        div[data-testid="stCodeBlock"] {
            border-radius: 16px;
            border: 1px solid var(--border);
        }

        div[data-testid="stAlert"] {
            border-radius: 14px;
        }

        .flagrot-footnote {
            color: var(--soft);
            font-size: 0.74rem;
            text-transform: uppercase;
            letter-spacing: 0.15em;
            margin-top: 1rem;
        }

        @media (min-width: 1500px) {
            h1 {
                font-size: 2.95rem;
            }

            h2 {
                font-size: 1.22rem;
            }

            .flagrot-logo {
                font-size: 1.16rem;
            }

            .flagrot-nav {
                font-size: 0.92rem;
                gap: 1.15rem;
            }

            .flagrot-panel-note,
            .flagrot-queue-copy,
            .flagrot-subtitle {
                font-size: 0.98rem;
            }
        }
    </style>
    """,
    unsafe_allow_html=True,
)


if "ranked_targets" not in st.session_state:
    st.session_state.ranked_targets = None

if "selected_domain" not in st.session_state:
    st.session_state.selected_domain = "linear.app"

if "scan_payload" not in st.session_state:
    st.session_state.scan_payload = None

if "company_context" not in st.session_state:
    st.session_state.company_context = None

if "extracted_files" not in st.session_state:
    st.session_state.extracted_files = {}

if "refactor_results" not in st.session_state:
    st.session_state.refactor_results = {}


def _format_currency(value: int | float) -> str:
    return f"${value:,.0f}"


def _source_badge(source: str | None) -> str:
    source_value = source or "unknown"
    if "live" in source_value:
        return f'<span class="flagrot-inline-badge"><span class="flagrot-dot"></span>{source_value}</span>'
    return f'<span class="flagrot-inline-badge demo">{source_value}</span>'


def _reload_ranked_targets(limit: int = 4) -> Optional[dict]:
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/ranked-targets",
            json={"limit": limit},
            timeout=60,
        )
        response.raise_for_status()
        payload = response.json()
        st.session_state.ranked_targets = payload
        return payload
    except requests.RequestException as exc:
        st.error(f"Ranked targets request failed: {exc}")
        return None


def _reload_company_context(domain: str, stale_flag_count: int = 0) -> Optional[dict]:
    try:
        response = requests.post(
            f"{API_BASE_URL}/api/company-context",
            json={"domain": domain, "stale_flag_count": stale_flag_count},
            timeout=60,
        )
        response.raise_for_status()
        payload = response.json()
        st.session_state.company_context = payload
        return payload
    except requests.RequestException as exc:
        st.error(f"Company context request failed: {exc}")
        return None


def _scan_flags():
    try:
        with st.spinner("Running flag audit..."):
            response = requests.post(
                f"{API_BASE_URL}/api/scan",
                json={"repository": "mock-org/flagrot-demo"},
                timeout=60,
            )
        response.raise_for_status()
        st.session_state.scan_payload = response.json()
        st.session_state.extracted_files = {}
        st.session_state.refactor_results = {}
        if st.session_state.selected_domain.strip():
            _reload_company_context(
                st.session_state.selected_domain,
                stale_flag_count=st.session_state.scan_payload["processed_count"],
            )
    except requests.RequestException as exc:
        st.error(f"Flag audit request failed: {exc}")


def _drill_into_target(target: dict):
    domain = target.get("company_website_domain") or target.get("company_name") or ""
    st.session_state.selected_domain = domain
    predicted_stale_flags = int(target.get("predicted_stale_flag_count") or 0)
    _reload_company_context(domain, stale_flag_count=predicted_stale_flags)
    _scan_flags()


def _render_roi_band():
    refactor_results = [
        result
        for result in st.session_state.refactor_results.values()
        if result and not result.get("error") and result.get("value_estimate")
    ]

    total_lines_removed = sum(result["lines_removed"] for result in refactor_results)
    total_hours_saved = round(
        sum(result["value_estimate"]["maintenance_hours_saved_per_year"] for result in refactor_results),
        1,
    )
    total_value_usd = sum(result["value_estimate"]["annual_value_usd"] for result in refactor_results)
    total_prs = len(refactor_results)

    st.markdown('<div class="flagrot-kpi-band">', unsafe_allow_html=True)
    cols = st.columns(4)
    cols[0].metric("Recovered Capital", _format_currency(total_value_usd))
    cols[1].metric("Hours Saved", f"{total_hours_saved:.1f}")
    cols[2].metric("Lines Removed", f"{total_lines_removed}")
    cols[3].metric("Cleanup PRs", f"{total_prs}")
    st.markdown("</div>", unsafe_allow_html=True)


def _render_company_context_panel():
    payload = st.session_state.company_context
    if not payload:
        return
    if payload.get("error"):
        st.error(payload["error"])
        return

    company = payload["company_context"]
    strategy = payload["strategy_metrics"]

    st.markdown('<div class="flagrot-panel">', unsafe_allow_html=True)
    st.subheader("Target Intelligence")
    st.markdown(
        f"""
        <div class="flagrot-panel-note">
            Real company context from CrustData paired with FlagRot execution-drag scoring.
            {_source_badge(company.get("data_source"))}
        </div>
        """,
        unsafe_allow_html=True,
    )

    kpis = st.columns(4)
    kpis[0].metric("Engineering", company.get("headcount_engineering") or 0)
    kpis[1].metric("Growth QoQ", f"{float(company.get('headcount_qoq_pct') or 0):.1f}%")
    kpis[2].metric("Open Roles", company.get("job_openings_count") or 0)
    kpis[3].metric("Drag Score", strategy["execution_drag_score"])

    left, right = st.columns([1.4, 1])
    with left:
        st.markdown(f"### {company.get('company_name') or payload['domain']}")
        st.caption(company.get("company_website_domain") or payload["domain"])
        if company.get("company_description"):
            st.write(company["company_description"])
    with right:
        st.markdown("### Cleanup Priority")
        st.write(f"**{strategy['cleanup_priority']}**")
        st.caption(strategy["cleanup_priority_reason"])
        st.caption(f"Estimated annual engineering waste: {_format_currency(strategy['annual_eng_waste_usd'])}")
    st.markdown("</div>", unsafe_allow_html=True)


def _render_ranked_targets():
    payload = st.session_state.ranked_targets
    if not payload:
        return
    if payload.get("error"):
        st.error(payload["error"])
        return

    st.markdown('<div class="flagrot-panel">', unsafe_allow_html=True)
    st.subheader("Priority Queue")
    st.markdown(
        """
        <div class="flagrot-panel-note">
            CrustData-ranked companies with the highest expected execution drag.
        </div>
        """,
        unsafe_allow_html=True,
    )

    for index, target in enumerate(payload.get("targets", []), start=1):
        st.markdown('<div class="flagrot-queue-row">', unsafe_allow_html=True)
        top, action = st.columns([3.2, 1])
        with top:
            st.markdown(
                f"""
                <div class="flagrot-kicker">Queue Slot {index:02d}</div>
                <div class="flagrot-queue-title">{target['company_name']}</div>
                <div class="flagrot-queue-domain">{target['company_website_domain']}</div>
                <div class="flagrot-queue-copy">{target['rank_basis']}</div>
                <div style="margin-top:0.5rem;">{_source_badge(target.get('data_source'))}</div>
                """,
                unsafe_allow_html=True,
            )
        with action:
            st.button(
                "Drill In",
                key=f"drill-{target['company_website_domain']}",
                use_container_width=True,
                on_click=_drill_into_target,
                args=(target,),
            )

        metrics = st.columns(3)
        metrics[0].metric("Drag", target["strategy_metrics"]["execution_drag_score"])
        metrics[1].metric("Predicted Flags", target["predicted_stale_flag_count"])
        metrics[2].metric("Annual Waste", _format_currency(target["strategy_metrics"]["annual_eng_waste_usd"]))
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("</div>", unsafe_allow_html=True)


def _render_flag_audit_panel():
    payload = st.session_state.scan_payload
    if not payload:
        return

    st.markdown('<div class="flagrot-panel">', unsafe_allow_html=True)
    st.subheader("Cleanup Workflow")
    fallback_reason = payload.get("fallback_reason")
    source_badge = _source_badge(payload.get("provider"))
    st.markdown(
        f"""
        <div class="flagrot-panel-note">
            Flag source {source_badge}
        </div>
        """,
        unsafe_allow_html=True,
    )
    if fallback_reason:
        st.warning(f"Provider fallback triggered: {fallback_reason}")

    for item in payload["results"]:
        flag = item["flag"]
        flag_key = flag["key"]
        st.markdown('<hr class="flagrot-divider">', unsafe_allow_html=True)
        st.markdown(f"### {flag_key}")
        st.caption(f"Days active: {flag['days_active']} | Status: {flag['status']}")

        if st.button("Fetch Matching Source", key=f"fetch-source-{flag_key}", use_container_width=True):
            try:
                with st.spinner(f"Fetching source for {flag_key}..."):
                    extract_response = requests.post(
                        f"{API_BASE_URL}/api/extract-code",
                        json={"flag_key": flag_key},
                        timeout=60,
                    )
                extract_response.raise_for_status()
                st.session_state.extracted_files[flag_key] = extract_response.json()
            except requests.RequestException as exc:
                st.session_state.extracted_files[flag_key] = {
                    "project": "FlagRot",
                    "flag_key": flag_key,
                    "files": [],
                    "error": f"Extract code request failed: {exc}",
                }

        extracted_payload = st.session_state.extracted_files.get(flag_key)
        if extracted_payload:
            if extracted_payload.get("error"):
                st.error(extracted_payload["error"])
            else:
                for extracted_file in extracted_payload.get("files", []):
                    file_path = extracted_file["file_path"]
                    cols = st.columns([1.2, 1])
                    with cols[0]:
                        st.caption(f"Source file: {file_path}")
                    with cols[1]:
                        execute_key = f"execute-refactor-{flag_key}-{file_path}"
                        if st.button("Execute Cleanup", key=execute_key, use_container_width=True):
                            try:
                                with st.spinner(f"Opening cleanup PR for {file_path}..."):
                                    execute_response = requests.post(
                                        f"{API_BASE_URL}/api/execute-refactor",
                                        json={"flag_key": flag_key, "file_path": file_path},
                                        timeout=120,
                                    )
                                execute_response.raise_for_status()
                                st.session_state.refactor_results[execute_key] = execute_response.json()
                            except requests.RequestException as exc:
                                st.session_state.refactor_results[execute_key] = {
                                    "project": "FlagRot",
                                    "flag_key": flag_key,
                                    "file_path": file_path,
                                    "error": f"Execute refactor request failed: {exc}",
                                }

                    source_col, result_col = st.columns([1.15, 0.85])
                    with source_col:
                        st.code(extracted_file["content"], language="python")
                    with result_col:
                        refactor_payload = st.session_state.refactor_results.get(execute_key)
                        if refactor_payload:
                            if refactor_payload.get("error"):
                                st.error(refactor_payload["error"])
                            else:
                                st.success(f"Pull request opened: {refactor_payload['pull_request_url']}")
                                st.metric("Lines Removed", refactor_payload["lines_removed"])
                                st.metric(
                                    "Value Recovered",
                                    _format_currency(refactor_payload["value_estimate"]["annual_value_usd"]),
                                )
                                st.metric("Confidence", f"{refactor_payload['confidence_score']}/100")
                                st.caption(refactor_payload["pr_summary"])
                        else:
                            st.markdown(
                                """
                                <div class="flagrot-panel-note">
                                    Execute cleanup to remove the stale branch and open the pull request.
                                </div>
                                """,
                                unsafe_allow_html=True,
                            )

    st.markdown("</div>", unsafe_allow_html=True)


st.markdown(
    """
    <div class="flagrot-topbar">
        <div class="flagrot-brand">
            <div class="flagrot-logo">FlagRot</div>
            <div class="flagrot-nav">
                <span>Overview</span>
                <span>Targets</span>
                <span>Cleanup Queue</span>
            </div>
        </div>
        <div class="flagrot-status">
            <span class="flagrot-dot"></span>
            <span>Live</span>
            <span>v1.0</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <section class="flagrot-hero">
        <div class="flagrot-kicker">CrustData-Powered Engineering Velocity</div>
        <h1>Execution Drag Dashboard</h1>
        <div class="flagrot-subtitle">
            FlagRot identifies where stale feature-flag debt is slowing high-velocity product teams,
            then turns that signal into an automated cleanup pull request with measurable engineering ROI.
        </div>
    </section>
    """,
    unsafe_allow_html=True,
)

control_panel = st.columns([1.1, 1.2, 0.9])
if control_panel[0].button("Load CrustData Targets", type="primary", use_container_width=True):
    _reload_ranked_targets(limit=4)

domain = control_panel[1].text_input(
    "Company Domain",
    value=st.session_state.selected_domain,
    help="Use a company domain to load CrustData intelligence.",
)
st.session_state.selected_domain = domain

if control_panel[2].button("Refresh Company Brief", use_container_width=True):
    _reload_company_context(st.session_state.selected_domain, stale_flag_count=0)

action_bar = st.columns(2)
if action_bar[0].button("Run Flag Audit", use_container_width=True):
    _scan_flags()
if action_bar[1].button("Refresh ROI View", use_container_width=True):
    st.rerun()

_render_roi_band()

main_left, main_right = st.columns([1.1, 0.9])
with main_left:
    _render_ranked_targets()
with main_right:
    _render_company_context_panel()

_render_flag_audit_panel()

st.markdown(
    """
    <div class="flagrot-footnote">
        FlagRot Enterprise Cleanup Console
    </div>
    """,
    unsafe_allow_html=True,
)
