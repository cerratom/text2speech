"""Page 1: upload a voice sample and clone it."""

import streamlit as st

from frontend.components.voice_uploader import voice_upload_form
from frontend.utils import api_client
from frontend.utils.helpers import show_error

st.set_page_config(page_title="Voice Cloning", page_icon="🎤")
st.title("🎤 Voice Cloning")
st.markdown("Upload an **8–10 second** sample of clear speech (3s minimum) plus its exact transcript to clone the voice.")

file, name, language, ref_text = voice_upload_form()

if st.button("Clone voice", type="primary", disabled=file is None):
    if not name.strip():
        st.warning("Please give the voice a name.")
    elif not ref_text.strip():
        st.warning("The transcript of the reference audio is required.")
    else:
        with st.spinner("Uploading and cloning voice..."):
            try:
                result = api_client.upload_voice(file.getvalue(), file.name, name, language, ref_text)
                voice = result["voice"]
                st.success(f"Voice cloned: **{voice['name']}** (`{voice['id']}`)")
                st.json(voice)
            except Exception as e:  # noqa: BLE001 - UI errors routed to show_error
                show_error(e)
