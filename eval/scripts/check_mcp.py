#!/usr/bin/env python3
"""Spike S5 check, no LLM: call the MCP server over stdio and streamable HTTP
and compare its rankings with direct engine calls.

Usage: uv run --group mcp python -m eval.scripts.check_mcp
Requires Qdrant running with the built index and the models in cache.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import time

from mcp import Client, StdioServerParameters

from src.api.dependencies import (
    get_dense_embedder,
    get_qdrant_client,
    get_reranker,
    get_sparse_embedder,
)
from src.retrieval.hybrid import hybrid_search
from src.retrieval.reranking import DEFAULT_RERANK_CANDIDATES, rerank

PORT = 8200
COMMAND = ["-m", "src.mcp_server.main"]
QUERIES = [
    "Quelle thèse Bergson explique-t-il à travers l'image de la fonte d'un morceau de sucre ?",
    "En quel sens le corps trie-t-il ce que nous percevons au lieu de le produire ?",
    "Pourquoi se demander pourquoi il y a quelque chose plutôt que rien est-il un faux problème ?",
    "Qu'est-ce que la durée ?",
    "Pourquoi rions-nous d'une personne qui tombe ?",
    "Quelle est la différence entre morale close et morale ouverte ?",
    "Comment Bergson critique-t-il Kant sur le temps ?",
    "Qu'est-ce que l'élan vital ?",
]


def direct_ranking(query: str) -> list[str]:
    candidates = hybrid_search(
        get_qdrant_client(),
        query,
        dense_embedder=get_dense_embedder(),
        sparse_embedder=get_sparse_embedder(),
        limit=DEFAULT_RERANK_CANDIDATES,
    )
    return [c.paragraph_ids[0] for c in rerank(query, candidates, get_reranker())[:10]]


async def mcp_rankings(target) -> list[list[str]]:
    started = time.perf_counter()
    rankings, latencies = [], []
    async with Client(target) as client:
        print(f"  handshake {time.perf_counter() - started:.1f} s, {client.protocol_version}")
        for query in QUERIES:
            before = time.perf_counter()
            result = await client.call_tool("search", {"queries": [{"query": query}], "k": 10})
            latencies.append(time.perf_counter() - before)
            assert not result.is_error, result.content
            results = result.structured_content["passages"]
            rankings.append([r["passage_id"] for r in results])
            for r in results:
                assert r["end_word"] - r["start_word"] <= 800
        top = rankings[0][0]
        before = time.perf_counter()
        span = await client.call_tool("read_span", {"passage_id": top})
        assert span.structured_content["passage_id"] == top
        print(f"  read_span {1000 * (time.perf_counter() - before):.0f} ms")
    later = sorted(latencies[1:])
    print(
        f"  search: first {latencies[0]:.1f} s (model loading), "
        f"then median {later[len(later) // 2]:.1f} s, max {later[-1]:.1f} s"
    )
    return rankings


def main() -> None:
    print("stdio")
    params = StdioServerParameters(command=sys.executable, args=COMMAND, env=dict(os.environ))
    over_stdio = asyncio.run(mcp_rankings(params))

    print("streamable HTTP")
    process = subprocess.Popen([sys.executable, *COMMAND, "--http", "--port", str(PORT)])
    try:
        over_http = asyncio.run(mcp_rankings_when_ready(f"http://127.0.0.1:{PORT}/mcp"))
    finally:
        process.terminate()
        process.wait()

    direct = [direct_ranking(query) for query in QUERIES]
    for name, rankings in (("stdio", over_stdio), ("http", over_http)):
        same = sum(a == b for a, b in zip(rankings, direct, strict=True))
        print(f"{name}: {same}/{len(QUERIES)} rankings identical to the engine")
        if same != len(QUERIES):
            sys.exit(1)


async def mcp_rankings_when_ready(url: str) -> list[list[str]]:
    for _ in range(120):
        try:
            _, writer = await asyncio.open_connection("127.0.0.1", PORT)
            writer.close()
            return await mcp_rankings(url)
        except ConnectionRefusedError:
            await asyncio.sleep(0.5)
    raise TimeoutError("the HTTP server did not start")


if __name__ == "__main__":
    main()
