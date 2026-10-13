"""Small UI helpers."""

import httpx
import streamlit as st


def show_error(e: Exception) -> None:
    if isinstance(e, httpx.HTTPStatusError):
        try:
            detail = e.response.json().get("detail", e.response.text)
        except Exception:  # noqa: BLE001 - fallback to raw response text
            detail = e.response.text
        st.error(f"Backend error ({e.response.status_code}): {detail}")
    elif isinstance(e, httpx.ConnectError):
        st.error("Cannot reach the backend. Is FastAPI running on the configured API_BASE_URL?")
    else:
        st.error(f"Error: {e}")
