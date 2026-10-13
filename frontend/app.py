"""text2speech — voice cloning TTS powered by Qwen3-TTS."""

import streamlit as st

from frontend.config import API_BASE_URL
from frontend.utils import api_client
from frontend.utils.helpers import show_error

st.set_page_config(page_title="text2speech", page_icon="🎙️", layout="wide")

st.title("🎙️ text2speech")
st.caption("Clone a voice from an 8–10s sample, then turn any script into speech.")

with st.sidebar:
    st.header("Backend")
    st.code(API_BASE_URL)
    try:
        h = api_client.health()
        st.success(f"Backend OK · {h.get('model_name', '')}")
        st.caption(
            f"Device: {h.get('device')} · CUDA: {h.get('cuda_available')} · "
            f"Model loaded: {h.get('model_loaded')}"
        )
    except Exception as e:  # noqa: BLE001 - UI errors routed to show_error
        st.error("Backend unreachable")
        show_error(e)

st.markdown(
    """
1. **🎤 Voice Cloning** — upload an 8–10s voice sample (3s minimum) + its exact transcript to clone a voice.
2. **📝 Text to Speech** — pick a cloned voice, enter a script, generate and download the audio.
3. **📚 Voice Library** — browse, preview and manage cloned voices.

Use the page selector in the sidebar to get started.
"""
)
