"""Reusable script text-input widget."""

import streamlit as st

from frontend.config import LANGUAGES


def script_input_form(default_language: str = "English") -> tuple[str, str]:
    text = st.text_area(
        "Script",
        height=200,
        max_chars=5000,
        placeholder="Type or paste the text to speak...",
    )
    try:
        lang_index = LANGUAGES.index(default_language)
    except ValueError:
        lang_index = 0
    language = st.selectbox("Output language", LANGUAGES, index=lang_index)
    return text, language
