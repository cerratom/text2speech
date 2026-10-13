"""Page 2: generate speech from text with a cloned voice."""

import streamlit as st

from frontend.components.audio_player import audio_result
from frontend.components.text_input import script_input_form
from frontend.utils import api_client
from frontend.utils.helpers import show_error

st.set_page_config(page_title="Text to Speech", page_icon="📝")
st.title("📝 Text to Speech")

try:
    voices = api_client.list_voices()
except Exception as e:  # noqa: BLE001 - UI errors routed to show_error
    voices = []
    show_error(e)

if not voices:
    st.info("No cloned voices yet. Go to **🎤 Voice Cloning** first.")
else:
    options = {f"{v['name']} ({v['language']}, {v['duration_s']}s)": v for v in voices}
    label = st.selectbox("Cloned voice", list(options.keys()))
    voice = options[label]

    text, language = script_input_form(default_language=voice["language"])

    if st.button("Generate speech", type="primary", disabled=not text.strip()):
        with st.spinner("Generating speech (first run loads the model)..."):
            try:
                result = api_client.generate_speech(voice["id"], text.strip(), language)
                audio_bytes = api_client.download_audio(result["audio_id"])
                st.success("Done!")
                audio_result(audio_bytes, file_name=result["file_name"])
            except Exception as e:  # noqa: BLE001 - UI errors routed to show_error
                show_error(e)
