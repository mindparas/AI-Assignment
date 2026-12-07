"""Automated tests for Unified AI Operations MCP Server (tools, resources, prompts, protocol)."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from ai_ops_mcp.server import (
    catalog_stats_resource,
    db_schema_resource,
    docs_catalog_resource,
    mcp,
    query_business_db,
    search_documentation,
    search_products,
    similar_products,
    support_triage_prompt,
)


def test_product_search_and_similar_tools() -> None:
    resp = search_products("noise blocking headphones for flights", mode="hybrid", top_k=3)
    assert resp["ok"] is True
    results = resp["results"]
    assert len(results) == 3
    assert results[0]["product"]["product_id"] in {"SKU-1001", "SKU-1002"}

    sim = similar_products("SKU-1001", top_k=3, same_category_only=True)
    assert sim["ok"] is True
    assert len(sim["recommendations"]) == 3
    assert all(r["product"]["product_id"] != "SKU-1001" for r in sim["recommendations"])

    missing = similar_products("SKU-DOES-NOT-EXIST")
    assert missing["ok"] is False


def test_business_db_tool_enforces_readonly_safety() -> None:
    ok_res = query_business_db("SELECT name, city FROM customers WHERE city = 'Ahmedabad'")
    assert ok_res["ok"] is True
    assert ok_res["row_count"] >= 1
    assert "LIMIT 100" in ok_res["sql"]

    blocked = query_business_db("DELETE FROM customers")
    assert blocked["ok"] is False
    assert "SELECT" in blocked["error"]


def test_documentation_rag_tool_citations_and_fallback() -> None:
    ans = search_documentation("What is the meal expense limit?")
    assert "Sources:" in ans["answer"]
    assert len(ans["sources"]) >= 1

    unknown = search_documentation("What is the recipe for chocolate lava cake?")
    assert unknown["answer"] == "I don't know based on the available documentation."
    assert unknown["sources"] == []


def test_resources_and_prompt() -> None:
    schema = db_schema_resource()
    assert "customers(" in schema and "orders(" in schema

    docs = json.loads(docs_catalog_resource())
    assert "expense_policy.md" in docs["documents"]

    stats = json.loads(catalog_stats_resource())
    assert stats["product_count"] >= 20

    prompt_text = support_triage_prompt("My wireless mouse stopped working")
    assert "search_documentation" in prompt_text
    assert "query_business_db" in prompt_text


def test_mcp_protocol_end_to_end_session() -> None:
    async def _run() -> None:
        server_root = Path(__file__).resolve().parents[1]
        env = dict(os.environ)
        env["PYTHONPATH"] = str(server_root / "src")
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "ai_ops_mcp.server", "--transport", "stdio"],
            env=env,
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                tools_resp = await session.list_tools()
                tool_names = {t.name for t in tools_resp.tools}
                assert {"search_products", "similar_products", "query_business_db", "search_documentation"} <= tool_names

                res_resp = await session.list_resources()
                uris = {str(r.uri) for r in res_resp.resources}
                assert {"db://schema", "docs://catalog", "catalog://stats"} <= uris

                prompts_resp = await session.list_prompts()
                prompt_names = {p.name for p in prompts_resp.prompts}
                assert "support_triage_prompt" in prompt_names

                call_res = await session.call_tool(
                    "query_business_db",
                    {"sql": "SELECT COUNT(*) AS total_orders FROM orders"},
                )
                assert not call_res.is_error
                payload = json.loads(call_res.content[0].text)
                assert payload["ok"] is True
                assert payload["rows"][0][0] >= 1

    asyncio.run(_run())
