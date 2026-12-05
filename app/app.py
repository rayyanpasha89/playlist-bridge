"""Starter Streamlit UI. No recommendation model is connected yet."""
import streamlit as st

st.set_page_config(page_title="Playlist Bridge", page_icon="🎵")
st.title("Playlist Bridge")
st.write("Find two intermediate tracks connecting an opening and destination song.")
opening = st.text_input("Opening track", placeholder="Song — artist")
destination = st.text_input("Destination track", placeholder="Song — artist")
diversity = st.slider("Diversity preference", 0.0, 1.0, 0.5)
if st.button("Generate bridge"):
    if not opening.strip() or not destination.strip():
        st.warning("Enter both tracks.")
    else:
        st.info("Recommendation pipeline is not connected yet.")
        st.write(f"{opening} → [Track 2] → [Track 3] → {destination}")
# TODO: replace text input with indexed track lookup, connect ranking pipeline,
# render alternatives and explanations, and log consented feedback.
