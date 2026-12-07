"""Live Web UI for testing the MCP Host + MCP Client + MCP Server with Ollama."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ai_ops_mcp.adapters import ensure_seed_data
from ai_ops_mcp.client import AIOpsMCPClient
from ai_ops_mcp.host import AIOpsMCPHost, DEFAULT_OLLAMA_MODEL, DEFAULT_OLLAMA_URL


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_seed_data()
    yield


app = FastAPI(title="Unified AI Operations MCP Live Tester", version="1.0.0", lifespan=lifespan)


@app.get("/data/preview")
def data_preview() -> dict:
    """Return counts of pre-seeded e-commerce products, DB tables, and policy docs."""
    return ensure_seed_data()


class AskRequest(BaseModel):
    query: str
    model: str = DEFAULT_OLLAMA_MODEL
    ollama_url: str = DEFAULT_OLLAMA_URL


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "default_model": DEFAULT_OLLAMA_MODEL, "ollama_url": DEFAULT_OLLAMA_URL}


@app.get("/mcp/inspect")
async def inspect_mcp() -> dict:
    """Connect via MCP Client over stdio and list all discovered tools & resources."""
    async with AIOpsMCPClient.connect_stdio() as client:
        tools = await client.list_tools_for_ollama()
        resources = await client.list_resources()
        return {
            "tools": [{"name": t["function"]["name"], "description": t["function"]["description"]} for t in tools],
            "resources": resources,
        }


@app.post("/ask")
async def ask_host(req: AskRequest) -> dict:
    """Run the MCP Host tool-calling loop with Ollama and return answer + tool trace."""
    try:
        host = AIOpsMCPHost(ollama_url=req.ollama_url, model=req.model)
        return await host.ask(req.query)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Unified AI Operations MCP — Live Tester</title>
  <style>
    body {{ font-family: system-ui, sans-serif; max-width: 960px; margin: 2rem auto; padding: 0 1rem; background: #0f172a; color: #e2e8f0; }}
    h1 {{ color: #38bdf8; }}
    .card {{ background: #1e293b; padding: 1.25rem; border-radius: 10px; margin-bottom: 1.5rem; border: 1px solid #334155; }}
    textarea, input {{ width: 100%; padding: 0.6rem; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; margin: 0.4rem 0; box-sizing: border-box; }}
    button {{ background: #0284c7; color: white; border: none; padding: 0.55rem 1.1rem; border-radius: 6px; cursor: pointer; font-weight: 600; margin: 0.25rem 0.3rem 0.25rem 0; }}
    button:hover {{ background: #0369a1; }}
    .ex {{ background: #334155; font-size: 0.82rem; padding: 0.3rem 0.65rem; }}
    pre {{ background: #020617; padding: 0.85rem; border-radius: 6px; overflow-x: auto; font-size: 0.88rem; white-space: pre-wrap; }}
    a {{ color: #38bdf8; }}
  </style>
</head>
<body>
  <h1>Unified AI Operations MCP — Live Tester</h1>
  <p>Architecture: <strong>MCP Host (Ollama)</strong> &harr; <strong>MCP Client (stdio)</strong> &harr; <strong>MCP Server (Phase 6 + Phase 7)</strong> | <a href="/docs" target="_blank">/docs</a></p>

  <div class="card">
    <h2>1. Inspect MCP Server &amp; Predefined Data</h2>
    <button onclick="inspectMCP()">Discover MCP Tools &amp; Resources</button>
    <button onclick="previewData()">Check Predefined Seed Data</button>
    <pre id="inspectOut">Click to inspect MCP tools or pre-loaded data...</pre>
  </div>

  <div class="card">
    <h2>2. Ask the MCP Host (Ollama + MCP Tool Calling)</h2>
    <label>Ollama URL</label>
    <input id="ollamaUrl" value="{DEFAULT_OLLAMA_URL}" />
    <label>Model</label>
    <input id="model" value="{DEFAULT_OLLAMA_MODEL}" />
    <label>Question</label>
    <textarea id="query" rows="3">Find wireless headphones under 260 dollars, check our meal expense limit in docs, and count open support tickets.</textarea>
    <div>
      <button class="ex" onclick="setQ('Find wireless headphones under 260 dollars, check our meal expense limit in docs, and count open support tickets.')">All 3 Tools (Products + Docs + DB)</button>
      <button class="ex" onclick="setQ('Show all customers in Ahmedabad and tell me what products are similar to SKU-1001.')">DB + Similar Products</button>
      <button class="ex" onclick="setQ('What is the recipe for chocolate lava cake according to our docs?')">Missing Context Guardrail</button>
    </div>
    <br/>
    <button onclick="askHost()">Run via MCP Host</button>
    <h3>Final Answer</h3>
    <pre id="answerOut">Click "Run via MCP Host"...</pre>
    <h3>MCP Tool Calls Trace</h3>
    <pre id="traceOut">Tool calls executed through MCP Client &rarr; MCP Server will appear here...</pre>
  </div>

  <script>
    function setQ(text) {{
      document.getElementById('query').value = text;
    }}
    async function inspectMCP() {{
      document.getElementById('inspectOut').textContent = 'Connecting over MCP stdio...';
      const res = await fetch('/mcp/inspect');
      document.getElementById('inspectOut').textContent = JSON.stringify(await res.json(), null, 2);
    }}
    async function previewData() {{
      const res = await fetch('/data/preview');
      document.getElementById('inspectOut').textContent = JSON.stringify(await res.json(), null, 2);
    }}
    async function askHost() {{
      document.getElementById('answerOut').textContent = 'Running Ollama + MCP tool-calling loop...';
      document.getElementById('traceOut').textContent = 'Waiting for tool trace...';
      const body = {{
        query: document.getElementById('query').value,
        model: document.getElementById('model').value,
        ollama_url: document.getElementById('ollamaUrl').value,
      }};
      const res = await fetch('/ask', {{
        method: 'POST',
        headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify(body),
      }});
      const data = await res.json();
      if (!res.ok) {{
        document.getElementById('answerOut').textContent = 'Error: ' + JSON.stringify(data, null, 2);
        return;
      }}
      document.getElementById('answerOut').textContent = data.answer;
      document.getElementById('traceOut').textContent = JSON.stringify(data.tool_calls, null, 2);
    }}
  </script>
</body>
</html>"""
