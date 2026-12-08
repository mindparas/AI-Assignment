"""MCP Host: orchestrates an open-source Ollama LLM with the MCP Client & Server."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from typing import Any

import httpx

from ai_ops_mcp.client import AIOpsMCPClient

DEFAULT_OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://192.168.1.195:11434")
DEFAULT_OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")


def _extract_inline_tool_calls(content: str) -> list[dict[str, Any]]:
    """Fallback parser if a model emits JSON tool calls inside message.content."""
    decoder = json.JSONDecoder()
    calls: list[dict[str, Any]] = []
    idx = 0
    while idx < len(content):
        pos = content.find("{", idx)
        if pos == -1:
            break
        try:
            obj, end = decoder.raw_decode(content, pos)
            idx = end
            if isinstance(obj, dict) and "name" in obj and "arguments" in obj:
                calls.append({"function": {"name": obj["name"], "arguments": obj["arguments"]}})
        except json.JSONDecodeError:
            idx = pos + 1
    return calls


class AIOpsMCPHost:
    """MCP Host running an agentic tool-calling loop against Ollama + MCP Client."""

    def __init__(
        self,
        ollama_url: str = DEFAULT_OLLAMA_URL,
        model: str = DEFAULT_OLLAMA_MODEL,
        max_steps: int = 6,
    ) -> None:
        self.ollama_url = ollama_url.rstrip("/")
        self.model = model
        self.max_steps = max_steps

    def _chat_ollama(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        resp = httpx.post(
            f"{self.ollama_url}/api/chat",
            json={
                "model": self.model,
                "messages": messages,
                "tools": tools,
                "stream": False,
            },
            timeout=90.0,
        )
        resp.raise_for_status()
        return resp.json()

    async def ask(self, user_query: str) -> dict[str, Any]:
        """Connect to the MCP server via MCP Client, let Ollama call MCP tools, and return the answer."""
        async with AIOpsMCPClient.connect_stdio() as client:
            tools = await client.list_tools_for_ollama()
            schema_context = await client.read_resource("db://schema")

            system_prompt = (
                "You are an AI Operations Assistant connected to an MCP server. "
                "Use the available MCP tools to answer accurately. Never invent database rows, "
                "SKUs, or policy rules. For search_products, only set `category` if it is one of "
                "['Electronics', 'Office', 'Home & Kitchen', 'Sports & Outdoors', 'Apparel']; otherwise omit `category`. "
                "For SQL queries, obey this schema:\n"
                f"{schema_context}"
            )
            messages: list[dict[str, Any]] = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_query},
            ]
            tool_trace: list[dict[str, Any]] = []

            for _ in range(self.max_steps):
                data = self._chat_ollama(messages, tools)
                assistant_msg = data.get("message", {})
                messages.append(assistant_msg)

                tool_calls = assistant_msg.get("tool_calls") or []
                if not tool_calls and assistant_msg.get("content"):
                    tool_calls = _extract_inline_tool_calls(assistant_msg["content"])
                if not tool_calls:
                    return {
                        "answer": assistant_msg.get("content", "").strip(),
                        "model": self.model,
                        "ollama_url": self.ollama_url,
                        "tool_calls": tool_trace,
                    }

                for tc in tool_calls:
                    fn = tc.get("function", {})
                    name = fn.get("name", "")
                    raw_args = fn.get("arguments", {})
                    if isinstance(raw_args, str):
                        try:
                            args = json.loads(raw_args)
                        except json.JSONDecodeError:
                            args = {}
                    else:
                        args = dict(raw_args)

                    tool_output = await client.call_tool(name, args)
                    tool_trace.append({"tool": name, "arguments": args, "output_preview": tool_output[:300]})
                    messages.append(
                        {
                            "role": "tool",
                            "name": name,
                            "content": tool_output,
                        }
                    )

            return {
                "answer": "Reached maximum tool-calling steps without a final response.",
                "model": self.model,
                "ollama_url": self.ollama_url,
                "tool_calls": tool_trace,
            }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run MCP Host with Ollama + MCP Client/Server")
    parser.add_argument("query", help="Natural-language question for the MCP Host")
    parser.add_argument("--ollama-url", default=DEFAULT_OLLAMA_URL)
    parser.add_argument("--model", default=DEFAULT_OLLAMA_MODEL)
    args = parser.parse_args()

    host = AIOpsMCPHost(ollama_url=args.ollama_url, model=args.model)
    result = asyncio.run(host.ask(args.query))
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
