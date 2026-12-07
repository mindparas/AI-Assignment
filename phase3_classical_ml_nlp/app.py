"""FastAPI live web UI & REST API for Phase 3 (Email Priority, Segmentation, Similarity)."""
from __future__ import annotations

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from learning_lab.ml.customer_segmentation import segment_customers
from learning_lab.ml.email_priority import predict_email, train_email_priority
from learning_lab.similarity.demo import DEFAULT_QUERY, run_similarity_demo

app = FastAPI(title="Phase 3: Classical ML & NLP Live Lab", version="1.0.0")


class EmailRequest(BaseModel):
    text: str


class SimilarityRequest(BaseModel):
    query: str = DEFAULT_QUERY


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "phase": "3"}


@app.post("/predict-email")
def api_predict_email(req: EmailRequest) -> dict[str, str]:
    model_path = ROOT / "outputs" / "email_priority" / "email_priority_model.joblib"
    if not model_path.exists():
        train_email_priority()
    priority = predict_email(req.text, model_path=model_path)
    return {"text": req.text, "priority": priority}


@app.post("/segment-customers")
def api_segment_customers() -> dict:
    return segment_customers()


@app.post("/similarity")
def api_similarity(req: SimilarityRequest) -> dict:
    return run_similarity_demo(query=req.query)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Phase 3 — Classical ML & NLP Live Lab</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; background: #0f172a; color: #e2e8f0; }
    h1 { color: #38bdf8; }
    .card { background: #1e293b; padding: 1.25rem; border-radius: 10px; margin-bottom: 1.5rem; border: 1px solid #334155; }
    textarea, input { width: 100%; padding: 0.6rem; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; margin: 0.5rem 0; box-sizing: border-box; }
    button { background: #0284c7; color: white; border: none; padding: 0.6rem 1.2rem; border-radius: 6px; cursor: pointer; font-weight: 600; }
    button:hover { background: #0369a1; }
    pre { background: #020617; padding: 0.8rem; border-radius: 6px; overflow-x: auto; font-size: 0.9rem; }
    a { color: #38bdf8; }
  </style>
</head>
<body>
  <h1>Phase 3 — Classical ML &amp; NLP Live Lab</h1>
  <p>Swagger API Docs: <a href="/docs" target="_blank">/docs</a></p>

  <div class="card">
    <h2>1. Email Priority Prediction (TF-IDF + Logistic Regression)</h2>
    <textarea id="emailText" rows="3">URGENT: production payments are failing and need immediate attention</textarea>
    <button onclick="runEmail()">Predict Priority</button>
    <pre id="emailOut">Click "Predict Priority" to test...</pre>
  </div>

  <div class="card">
    <h2>2. Customer Segmentation (K-Means + Silhouette Selection)</h2>
    <button onclick="runSegment()">Run Segmentation</button>
    <pre id="segOut">Click "Run Segmentation" to test...</pre>
  </div>

  <div class="card">
    <h2>3. Vector Similarity (TF-IDF vs. Ollama Embeddings)</h2>
    <input id="simQuery" value="I received a damaged product and want my money back." />
    <button onclick="runSim()">Compare Similarity</button>
    <pre id="simOut">Click "Compare Similarity" to test...</pre>
  </div>

  <script>
    async function runEmail() {
      const text = document.getElementById('emailText').value;
      const res = await fetch('/predict-email', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({text}) });
      document.getElementById('emailOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
    async function runSegment() {
      document.getElementById('segOut').textContent = 'Running K-Means...';
      const res = await fetch('/segment-customers', { method: 'POST' });
      document.getElementById('segOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
    async function runSim() {
      document.getElementById('simOut').textContent = 'Computing similarity...';
      const query = document.getElementById('simQuery').value;
      const res = await fetch('/similarity', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({query}) });
      document.getElementById('simOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
  </script>
</body>
</html>"""
