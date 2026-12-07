"""MCP Client that connects to ai-ops-mcp over stdio, discovers tools/resources, and executes calls."""

from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER_ROOT = Path(__file__).resolve().parents[2]


class AIOpsMCPClient:
    """Managed MCP Client wrapping ClientSession over stdio transport."""

    def __init__(self, session: ClientSession) -> None:
        self.session = session

    @classmethod
    @asynccontextmanager
    async def connect_stdio(cls) -> AsyncIterator["AIOpsMCPClient"]:
        """Spawn the local ai-ops-mcp server over stdio and yield a connected client."""
        env = dict(os.environ)
        src_path = str(SERVER_ROOT / "src")
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing_pp}" if existing_pp else src_path

        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "ai_ops_mcp.server", "--transport", "stdio"],
            env=env,
        )
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                yield cls(session)

    async def list_tools_for_ollama(self) -> list[dict[str, Any]]:
        """Discover MCP tools and convert them to Ollama / OpenAI tool-calling schema."""
        resp = await self.session.list_tools()
        tools: list[dict[str, Any]] = []
        for tool in resp.tools:
            schema = tool.input_schema or {"type": "object", "properties": {}}
            tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description or "",
                        "parameters": schema,
                    },
                }
            )
        return tools

    async def list_resources(self) -> list[str]:
        """List available MCP resource URIs."""
        resp = await self.session.list_resources()
        return [str(r.uri) for r in resp.resources]

    async def read_resource(self, uri: str) -> str:
        """Read a text resource from the MCP server."""
        resp = await self.session.read_resource(uri)
        parts = [getattr(c, "text", str(c)) for c in resp.contents]
        return "\n".join(parts)

    async def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> str:
        """Invoke an MCP tool and return its text payload."""
        result = await self.session.call_tool(name, arguments or {})
        parts = [getattr(c, "text", str(c)) for c in result.content]
        return "\n".join(parts)
