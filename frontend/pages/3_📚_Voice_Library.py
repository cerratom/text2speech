"""Page 3: browse, preview and manage cloned voices."""

import streamlit as st

from frontend.utils import api_client
from frontend.utils.helpers import show_error

st.set_page_config(page_title="Voice Library", page_icon="📚")
st.title("📚 Voice Library")

try:
    voices = api_client.list_voices()
except Exception as e:  # noqa: BLE001 - UI errors routed to show_error
    voices = []
    show_error(e)

if not voices:
    st.info("No cloned voices yet.")
else:
    st.caption(f"{len(voices)} voice(s)")
    for v in voices:
        with st.expander(f"{v['name']} — {v['language']} ({v['duration_s']}s)"):
            st.audio(api_client.sample_url(v["id"]), format="audio/wav")
            st.caption(f"ID: `{v['id']}` · Created: {v.get('created_at', '')}")
            st.caption(f"Transcript: {v.get('ref_text', '')[:200]}")
            if st.button("Delete", key=f"del-{v['id']}"):
                try:
                    api_client.delete_voice(v["id"])
                    st.success(f"Deleted {v['name']}")
                    st.rerun()
                except Exception as e:  # noqa: BLE001 - UI errors routed to show_error
                    show_error(e)
