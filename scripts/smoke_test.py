#!/usr/bin/env python3
"""End-to-end smoke test against a running stack: the API answers, and a search made as the agent
makes it, through the MCP server, finds a known passage (Q002, eval/questions.yaml).

Usage: uv run --group mcp python -m scripts.smoke_test
Requires `make quickstart` or an equivalent stack: the API at BERGSON_API_BASE (default
http://localhost:8000) and Qdrant with the corpus indexed. The MCP server is started for the test.
"""

from __future__ import annotations

import asyncio
import os
import sys
import urllib.error
import urllib.request

from mcp import Client, StdioServerParameters

API_BASE = os.environ.get("BERGSON_API_BASE", "http://localhost:8000")
QUERY = (
    "Quelle thèse Bergson explique-t-il à travers l'image de la fonte d'un "
    "morceau de sucre dans un verre d'eau ?"
)
# Any one of them is enough
GOLD = {"bergson_1907_EC_s3_p15", "bergson_1907_EC_s6_p82", "bergson_1934_PM_s2_p13"}


def check_api() -> None:
    try:
        with urllib.request.urlopen(f"{API_BASE}/conversations", timeout=30):
            print("  the API answers")
    except urllib.error.URLError as error:  # an HTTP error too
        sys.exit(f"FAIL: {API_BASE}/conversations: {error} -- is the stack up?")


async def search() -> set[str]:
    server = StdioServerParameters(
        command=sys.executable, args=["-m", "src.mcp_server.main"], env=dict(os.environ)
    )
    async with Client(server) as client:
        result = await client.call_tool("search", {"queries": [{"query": QUERY}]})
    if result.is_error:
        sys.exit(f"FAIL: search: {result.content}")
    return {p["passage_id"] for p in result.structured_content["passages"]}


def main() -> None:
    check_api()
    found = asyncio.run(search())
    if not found & GOLD:
        sys.exit(f"FAIL: none of {sorted(GOLD)} among {sorted(found)} -- is the corpus indexed?")
    print(f"  the search finds {sorted(found & GOLD)}\nOK")


if __name__ == "__main__":
    main()
