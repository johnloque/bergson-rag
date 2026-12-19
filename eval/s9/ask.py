"""Spike S9, step 5: the only tools of an answering agent, same budgets for all conditions.

    uv run --group mcp python -m eval.s9.ask <run> search "<query>" [--works 1907_EC 1934_PM]
    uv run --group mcp python -m eval.s9.ask <run> read_span <passage_id> [--start 800]
    uv run --group mcp python -m eval.s9.ask <run> links "<word>" ["<word>" ...]

<run> is <question>-<condition>[-<repeat>], such as C01-1 or C02-3-2. Condition 1 has no
`links`. Calls are logged in data/s9_agent_calls.jsonl, which also holds the budgets:
5 searches, 10 calls of `links`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from mcp import Client

from eval.s9.corpus import ROOT

LOG = ROOT / "data" / "s9_agent_calls.jsonl"
BUDGET = {"search": 5, "links": 10}
MAX_WORDS = 6


def used(run: str, tool: str) -> int:
    if not LOG.exists():
        return 0
    calls = map(json.loads, LOG.read_text(encoding="utf-8").splitlines())
    return sum(c["run"] == run and c["tool"] == tool for c in calls)


async def call(tool: str, arguments: dict) -> dict:
    async with Client("http://127.0.0.1:8200/mcp") as client:
        result = await client.call_tool(tool, arguments)
    if result.is_error:
        sys.exit(str(result.content))
    return result.structured_content


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("tool", choices=["search", "read_span", "links"])
    parser.add_argument("words", nargs="+")
    parser.add_argument("--works", nargs="*")
    parser.add_argument("--start", type=int, default=0)
    args = parser.parse_args()
    condition = args.run.split("-")[1]
    if args.tool == "links" and condition == "1":
        sys.exit("this run has no `links` tool")
    if args.tool in BUDGET and used(args.run, args.tool) >= BUDGET[args.tool]:
        sys.exit(f"budget spent: {BUDGET[args.tool]} calls of {args.tool}")
    if args.tool == "search":
        query = {"query": " ".join(args.words), "work_ids": args.works}
        out = asyncio.run(call("search", {"queries": [query], "k": 10}))
        ids = [r["passage_id"] for r in out["passages"]]
    elif args.tool == "read_span":
        span = {"passage_id": args.words[0], "start_word": args.start}
        out, ids = asyncio.run(call("read_span", span)), args.words[:1]
    else:
        from eval.s9 import links

        tool = {"2": links.cooc, "3": links.graph}[condition]
        out = tool(*args.words[:MAX_WORDS])
        ids = list(dict.fromkeys(x["passage"] for x in out["links"]))
    line = {"run": args.run, "tool": args.tool, "words": args.words, "works": args.works}
    line["ids"] = ids
    with LOG.open("a", encoding="utf-8") as log:
        log.write(json.dumps(line, ensure_ascii=False) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
