"""Flask POC: minimal WSGI app with an HTML form and JSON route."""

from flask import Flask, jsonify, render_template_string, request

from universal_file_engine.text_analysis import analyze_text

app = Flask(__name__)
PAGE = """<!doctype html><html><head><title>Flask Text Analyzer</title></head>
<body><h1>Flask Text Analyzer POC</h1><form method="post" action="/analyze">
<textarea name="text" rows="8" cols="60" placeholder="Enter text"></textarea><br>
<button type="submit">Analyze</button></form>{% if result %}<h2>Result</h2><pre>{{ result }}</pre>{% endif %}</body></html>"""


@app.get("/")
def home():
    return render_template_string(PAGE, result=None)


@app.post("/analyze")
def analyze_form():
    text = request.form.get("text", "")
    return render_template_string(PAGE, result=analyze_text(text))


@app.post("/api/analyze")
def analyze_api():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Request body must be a JSON object"}), 400
    text = payload.get("text", "")
    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "A non-empty 'text' string is required"}), 400
    return jsonify(analyze_text(text))


@app.get("/health")
def health():
    return jsonify({"status": "ok"})
