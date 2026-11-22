"""Streamlit POC: interactive text-analysis data app."""

import streamlit as st

from universal_file_engine.text_analysis import analyze_text

st.set_page_config(page_title="Streamlit Text Analyzer", page_icon="📝")
st.title("Streamlit Text Analyzer POC")
st.caption("A quick interactive data app built with Python only.")

text = st.text_area("Enter text to analyze", height=220, placeholder="Paste or type text here...")
if st.button("Analyze", type="primary", disabled=not text.strip()):
    result = analyze_text(text)
    left, middle, right = st.columns(3)
    left.metric("Words", result["words"])
    middle.metric("Characters", result["characters"])
    right.metric("Sentences", result["sentences"])
    st.subheader("Full result")
    st.json(result)
