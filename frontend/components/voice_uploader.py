"""Reusable voice-upload widget."""

import streamlit as st

from frontend.config import LANGUAGES, SUPPORTED_UPLOAD_TYPES


def voice_upload_form() -> tuple:
    """Render uploader + metadata inputs. Returns (file, name, language, ref_text)."""
    file = st.file_uploader(
        "Voice sample (8–10 seconds optimum, 3s minimum)",
        type=SUPPORTED_UPLOAD_TYPES,
        help="Upload WAV, MP3, M4A, FLAC, OGG or OPUS. Minimum 3 seconds, best with 8–10s clean speech.",
    )
    if file is not None:
        st.audio(file, format=f"audio/{file.name.split('.')[-1]}")
    name = st.text_input("Voice name", placeholder="e.g. My Narrator Voice")
    language = st.selectbox("Reference language", LANGUAGES, index=0)
    ref_text = st.text_area(
        "Transcript of the reference audio (required)",
        placeholder="Type exactly what is said in the uploaded sample...",
        help="Qwen3-TTS voice cloning needs the transcript of the reference clip.",
    )
    return file, name, language, ref_text
