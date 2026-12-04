"""Gradio POC: interactive ML-style function demo."""

import gradio as gr

from universal_file_engine.text_analysis import analyze_text


def analyze(text: str):
    if not text or not text.strip():
        return {"error": "Enter some text first."}
    return analyze_text(text)


demo = gr.Interface(
    fn=analyze,
    inputs=gr.Textbox(lines=8, label="Input text", placeholder="Enter text to analyze..."),
    outputs=gr.JSON(label="Text statistics"),
    title="Gradio Text Analyzer POC",
    description="A simple UI around a Python function.",
)

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)
