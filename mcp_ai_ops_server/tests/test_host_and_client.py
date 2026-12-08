"""Tests for MCP Client discovery/execution and MCP Host tool-calling loop."""

from __future__ import annotations

import asyncio
import json

from ai_ops_mcp.client import AIOpsMCPClient
from ai_ops_mcp.host import AIOpsMCPHost


def test_mcp_client_connects_and_converts_ollama_schemas() -> None:
    async def _run() -> None:
        async with AIOpsMCPClient.connect_stdio() as client:
            tools = await client.list_tools_for_ollama()
            names = {t["function"]["name"] for t in tools}
            assert {"search_products", "similar_products", "query_business_db", "search_documentation"} <= names

            resources = await client.list_resources()
            assert "db://schema" in resources

            schema = await client.read_resource("db://schema")
            assert "customers(" in schema

            raw = await client.call_tool("search_products", {"query": "VoltCore GaN USB-C Fast Charger", "mode": "keyword", "top_k": 2})
            payload = json.loads(raw)
            assert "Charger" in payload["results"][0]["product"]["title"]

    asyncio.run(_run())


def test_mcp_host_executes_tool_call_loop(monkeypatch) -> None:
    host = AIOpsMCPHost(ollama_url="http://mock-ollama:11434", model="qwen2.5-coder:7b")
    turn = {"count": 0}

    def fake_chat(messages, tools):
        turn["count"] += 1
        if turn["count"] == 1:
            return {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "query_business_db",
                                "arguments": {"sql": "SELECT COUNT(*) AS open_tickets FROM support_tickets WHERE status = 'open'"},
                            }
                        }
                    ],
                }
            }
        # Second turn after tool result is injected
        tool_msgs = [m for m in messages if m.get("role") == "tool"]
        assert len(tool_msgs) == 1
        data = json.loads(tool_msgs[0]["content"])
        return {
            "message": {
                "role": "assistant",
                "content": f"There are {data['rows'][0][0]} open support tickets.",
            }
        }

    monkeypatch.setattr(host, "_chat_ollama", fake_chat)
    result = asyncio.run(host.ask("How many open support tickets are there?"))
    assert "open support tickets" in result["answer"]
    assert len(result["tool_calls"]) == 1
    assert result["tool_calls"][0]["tool"] == "query_business_db"
