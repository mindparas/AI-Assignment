"""FastAPI live web UI & REST API for Phase 4 (Multi-Provider LLM Integration)."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

ROOT = Path(__file__).resolve().parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from learning_lab.config import Settings
from learning_lab.llm.benchmark import run_llm_benchmark
from learning_lab.llm.service import LLMService

app = FastAPI(title="Phase 4: Multi-Provider LLM Live Lab", version="1.0.0")


class GenerateRequest(BaseModel):
    prompt: str
    system_prompt: str = "You are a helpful assistant. Be clear and accurate."
    provider: Literal["ollama", "openai"] | None = None


class BenchmarkRequest(BaseModel):
    providers: list[Literal["ollama", "openai"]] = ["ollama"]
    limit: int = 3


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "phase": "4"}


@app.get("/config")
def get_config() -> dict:
    settings = Settings.load()
    return {
        "default_provider": settings.llm_provider,
        "ollama_base_url": settings.ollama_base_url,
        "ollama_model": settings.ollama_model,
        "openai_model": settings.openai_model,
        "openai_key_configured": bool(settings.openai_api_key),
    }


@app.post("/generate")
def api_generate(req: GenerateRequest) -> dict:
    try:
        service = LLMService(provider_name=req.provider)
        result = service.generate(req.prompt, system_prompt=req.system_prompt)
        return result.to_dict()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"{type(exc).__name__}: {exc}") from exc


@app.post("/benchmark")
def api_benchmark(req: BenchmarkRequest) -> dict:
    try:
        return run_llm_benchmark(providers=req.providers, limit=req.limit)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"{type(exc).__name__}: {exc}") from exc


@app.get("/logs")
def get_logs(limit: int = 10) -> list[dict]:
    log_path = ROOT / "logs" / "llm_calls.jsonl"
    if not log_path.exists():
        return []
    lines = [line for line in log_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [json.loads(line) for line in lines[-limit:]]


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Phase 4 — Multi-Provider LLM Live Lab</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 900px; margin: 2rem auto; padding: 0 1rem; background: #0f172a; color: #e2e8f0; }
    h1 { color: #38bdf8; }
    .card { background: #1e293b; padding: 1.25rem; border-radius: 10px; margin-bottom: 1.5rem; border: 1px solid #334155; }
    textarea, select, input { width: 100%; padding: 0.6rem; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; margin: 0.5rem 0; box-sizing: border-box; }
    button { background: #0284c7; color: white; border: none; padding: 0.6rem 1.2rem; border-radius: 6px; cursor: pointer; font-weight: 600; }
    button:hover { background: #0369a1; }
    pre { background: #020617; padding: 0.8rem; border-radius: 6px; overflow-x: auto; font-size: 0.9rem; }
    a { color: #38bdf8; }
  </style>
</head>
<body>
  <h1>Phase 4 — Multi-Provider LLM Live Lab</h1>
  <p>Swagger API Docs: <a href="/docs" target="_blank">/docs</a></p>

  <div class="card">
    <h2>1. Active Provider Configuration (.env)</h2>
    <button onclick="loadConfig()">Check Config</button>
    <pre id="cfgOut">Click "Check Config"...</pre>
  </div>

  <div class="card">
    <h2>2. Generate &amp; Log Telemetry (Tokens, Latency, Cost)</h2>
    <select id="provider">
      <option value="">Use .env default</option>
      <option value="ollama">ollama (local)</option>
      <option value="openai">openai (hosted)</option>
    </select>
    <textarea id="prompt" rows="3">Explain cosine similarity in two simple sentences.</textarea>
    <button onclick="runGen()">Generate</button>
    <pre id="genOut">Click "Generate" to test...</pre>
  </div>

  <div class="card">
    <h2>3. Recent Telemetry Logs (logs/llm_calls.jsonl)</h2>
    <button onclick="loadLogs()">Refresh Logs</button>
    <pre id="logOut">Click "Refresh Logs"...</pre>
  </div>

  <script>
    async function loadConfig() {
      const res = await fetch('/config');
      document.getElementById('cfgOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
    async function runGen() {
      document.getElementById('genOut').textContent = 'Generating...';
      const prov = document.getElementById('provider').value || null;
      const prompt = document.getElementById('prompt').value;
      const res = await fetch('/generate', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({prompt, provider: prov}) });
      document.getElementById('genOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
    async function loadLogs() {
      const res = await fetch('/logs');
      document.getElementById('logOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
  </script>
</body>
</html>"""
