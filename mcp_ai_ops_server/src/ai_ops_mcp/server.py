"""Unified AI Operations MCP Server (Tools, Resources, and Prompts)."""

from __future__ import annotations

import argparse
import json
from typing import Literal

from mcp.server.mcpserver import MCPServer

from ai_ops_mcp.adapters import (
    get_phase7_engine,
    get_schema_text_op,
    list_docs_op,
    query_business_db_op,
    search_documentation_op,
    search_products_op,
    similar_products_op,
)

mcp = MCPServer(
    "ai-ops-mcp",
    instructions=(
        "Unified AI Operations MCP Server exposing Phase 6 (safe read-only business DB + cited "
        "documentation RAG) and Phase 7 (e-commerce semantic/keyword/hybrid product search)."
    ),
)


@mcp.tool()
def search_products(
    query: str,
    mode: Literal["hybrid", "semantic", "keyword"] = "hybrid",
    max_price: float | None = None,
    category: Literal["Electronics", "Office", "Home & Kitchen", "Sports & Outdoors", "Apparel"] | None = None,
    top_k: int = 5,
) -> dict:
    """Search the e-commerce product catalog using semantic, keyword, or RRF hybrid search.

    Only pass `category` if it is one of: Electronics, Office, Home & Kitchen, Sports & Outdoors, Apparel.
    Otherwise leave `category` unset so all categories are searched.
    """
    items = search_products_op(
        query=query,
        mode=mode,
        max_price=max_price,
        category=category,
        top_k=max(1, min(top_k, 20)),
    )
    return {"ok": True, "query": query, "mode": mode, "count": len(items), "results": items}


@mcp.tool()
def similar_products(
    product_id: str,
    top_k: int = 5,
    same_category_only: bool = False,
) -> dict:
    """Recommend products similar to a given SKU (e.g., SKU-1001)."""
    try:
        items = similar_products_op(
            product_id=product_id,
            top_k=max(1, min(top_k, 20)),
            same_category_only=same_category_only,
        )
        return {"ok": True, "product_id": product_id, "recommendations": items}
    except KeyError as exc:
        return {"ok": False, "error": str(exc), "product_id": product_id}


@mcp.tool()
def query_business_db(sql: str) -> dict:
    """Run a guarded read-only SELECT query on the business database (customers, products, orders, support_tickets)."""
    return query_business_db_op(sql)


@mcp.tool()
def search_documentation(question: str) -> dict:
    """Answer company policy/support questions using grounded RAG with file citations or 'I don't know'."""
    return search_documentation_op(question)


@mcp.resource("db://schema")
def db_schema_resource() -> str:
    """Relational schema and safety rules for the Phase 6 SQLite business database."""
    return get_schema_text_op()


@mcp.resource("docs://catalog")
def docs_catalog_resource() -> str:
    """JSON list of Markdown policy documents indexed by the documentation RAG tool."""
    return json.dumps({"documents": list_docs_op()}, indent=2)


@mcp.resource("catalog://stats")
def catalog_stats_resource() -> str:
    """Current e-commerce catalog count and storage/embedding configuration."""
    _, settings, count = get_phase7_engine()
    return json.dumps(
        {
            "product_count": count,
            "storage_backend": settings.storage_backend,
            "embedding_provider": settings.embedding_provider,
        },
        indent=2,
    )


@mcp.prompt()
def support_triage_prompt(customer_issue: str) -> str:
    """Reusable prompt guiding an agent to triage a customer issue across DB, docs, and products."""
    return (
        f"A customer reported: {customer_issue!r}.\n\n"
        "Please resolve this step by step using the MCP tools:\n"
        "1. Call `search_documentation` to check relevant refund, security, or support policies.\n"
        "2. Read `db://schema` and call `query_business_db` (SELECT only) to inspect matching orders or tickets.\n"
        "3. If a replacement is needed, call `search_products` or `similar_products` to suggest alternatives.\n"
        "Cite exact policy files and database facts in your final response."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Unified AI Operations MCP Server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "streamable-http"],
        default="stdio",
        help="MCP transport protocol (default: stdio)",
    )
    parser.add_argument("--host", default="127.0.0.1", help="HTTP host (for streamable-http)")
    parser.add_argument("--port", type=int, default=8008, help="HTTP port (for streamable-http)")
    args = parser.parse_args()

    if args.transport == "streamable-http":
        mcp.run(transport="streamable-http", host=args.host, port=args.port)
    else:
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
