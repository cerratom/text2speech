"""Reusable audio playback + download widget."""

import streamlit as st


def audio_result(audio_bytes: bytes, file_name: str = "output.wav") -> None:
    st.audio(audio_bytes, format="audio/wav")
    st.download_button(
        "⬇️ Download audio",
        data=audio_bytes,
        file_name=file_name,
        mime="audio/wav",
    )
