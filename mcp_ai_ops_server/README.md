# Unified AI Operations MCP Server

A **Model Context Protocol (MCP)** server built with the official Python `mcp` SDK (`MCPServer`) that unifies **Phase 6** (Safe Read-Only Business DB & Cited Documentation RAG) and **Phase 7** (E-Commerce Hybrid Product Search & Recommendations) into standardized MCP Tools, Resources, and Prompts.

---

## Architecture

```mermaid
flowchart LR
    Client["MCP Client (Antigravity / Claude / Cursor / Inspector)"] <-->|stdio or Streamable HTTP| MCP["ai-ops-mcp (MCPServer)"]
    MCP -->|Tools & Resources| P6DB[("Phase 6 SQLite DB\n(Read-Only SELECT Guard)")]
    MCP -->|Tool & Resource| P6RAG["Phase 6 Docs RAG\n(Cited Policy Answers)"]
    MCP -->|Tools & Resource| P7Search["Phase 7 Product Search\n(Hybrid RRF + Similar SKUs)"]
```

## Exposed MCP Surface
- **Tools**:
  - `search_products(query, mode, max_price, category, top_k)`
  - `similar_products(product_id, top_k, same_category_only)`
  - `query_business_db(sql)` — strictly read-only `SELECT`, table whitelist, `LIMIT 100`, 3s timeout
  - `search_documentation(question)` — grounded RAG with `[Source]` citations and `"I don't know"` fallback
- **Resources**: `db://schema`, `docs://catalog`, `catalog://stats`
- **Prompts**: `support_triage_prompt(customer_issue)`

---

## Clean-Machine Setup & Tests
```bash
cd mcp_ai_ops_server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=src pytest -v
```

## Running the MCP Server
- **stdio** (for IDE / AI agent integration):
  ```bash
  PYTHONPATH=src .venv/bin/python -m ai_ops_mcp.server --transport stdio
  ```
- **Streamable HTTP** (for live network/MCP Inspector testing on `http://127.0.0.1:8008/mcp`):
  ```bash
  PYTHONPATH=src .venv/bin/python -m ai_ops_mcp.server --transport streamable-http --host 127.0.0.1 --port 8008
  ```

### Example MCP Client Configuration (`mcp_config.json`)
```json
{
  "mcpServers": {
    "ai-ops-mcp": {
      "command": "/path/to/AI Assignment/mcp_ai_ops_server/.venv/bin/python",
      "args": ["-m", "ai_ops_mcp.server", "--transport", "stdio"],
      "env": {
        "PYTHONPATH": "/path/to/AI Assignment/mcp_ai_ops_server/src"
      }
    }
  }
}
```

## Limitations
1. Uses Phase 7's local SQLite/NumPy fallback (`STORAGE_BACKEND=local`) unless `STORAGE_BACKEND=pgvector` is configured.
2. Uses Phase 6's offline TF-IDF retriever and extractive baseline for deterministic zero-key execution.
