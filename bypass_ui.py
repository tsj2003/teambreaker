"""Streamlit bypass UI for the FlagRot backend demo."""

import os

import requests
import streamlit as st

API_BASE_URL = os.environ.get("FLAGROT_API_URL", "http://localhost:8000").rstrip("/")

st.set_page_config(page_title="FlagRot Control Panel", layout="wide")
st.title("FlagRot Control Panel")
st.caption("Backend-first demo surface for stale flag cleanup and automated PR generation.")

if "scan_payload" not in st.session_state:
    st.session_state.scan_payload = None

if "extracted_files" not in st.session_state:
    st.session_state.extracted_files = {}

if st.button("Scan for Stale Flags", type="primary", use_container_width=True):
    try:
        with st.spinner("Scanning for stale flags and generating cleanup PRs..."):
            response = requests.post(
                f"{API_BASE_URL}/api/scan",
                json={"repository": "mock-org/flagrot-demo"},
                timeout=60,
            )
        response.raise_for_status()
        payload = response.json()
    except requests.RequestException as exc:
        st.error(f"FlagRot API request failed: {exc}")
    else:
        st.session_state.scan_payload = payload
        st.session_state.extracted_files = {}

if st.session_state.scan_payload:
    payload = st.session_state.scan_payload
    st.caption(f"Provider used: {payload['provider']}")
    if payload.get("fallback_reason"):
        st.warning(f"Provider fallback triggered: {payload['fallback_reason']}")

    stale_flags = [item["flag"] for item in payload["results"]]
    st.subheader("Stale Flags Found")
    st.json(stale_flags)

    for item in payload["results"]:
        flag_key = item["flag"]["key"]
        st.subheader(f"Flag: {flag_key}")

        if st.button("Fetch Source Files", key=f"fetch-source-{flag_key}", use_container_width=True):
            try:
                with st.spinner(f"Fetching source files for {flag_key}..."):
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
                    st.markdown(f"#### Extracted Source: `{extracted_file['file_path']}`")
                    st.code(extracted_file["content"], language="python")

        left_col, right_col = st.columns(2)
        with left_col:
            st.markdown("#### Original Code")
            st.code(item["original_code"], language="python")

        with right_col:
            st.markdown("#### LLM Refactored Code")
            st.code(item["refactored_code"], language="python")

        st.success(f"✅ Pull Request Automatically Opened: {item['pr_url']}")
