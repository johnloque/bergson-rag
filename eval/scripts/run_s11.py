#!/usr/bin/env python3
"""Spike S11: how the agent restates and decomposes questions
(brain: exp-s11-agent-query-strategy).

Variants, on the questions of eval/questions.yaml:
  A  raw: `search` with the question as typed, k=10; no agent.
  B  one restatement in Bergson's vocabulary, one search.
  C  one decomposition into sub-questions, one search each, no further step.
  D  the first dissect skill (eval/s11/dissect_v1.md), iterating, at most 8 searches.
  E  dissect v2 (eval/s11/dissect_v2.md): one pass of sub-questions, no author
     named, at most 5 searches; non-regression against D.
  F  v2 without the answer: ends with the passage list (does writing the answer
     change the ranking?).
  G  dissect v3 (eval/harness/dissect_v3.md): v2 with passages ranked by relevance
     alone, listed before the answer. One rule on images was added after the run.

B, C and D run as fresh `claude -p` sessions started from an empty folder
outside the repo, with no built-in tools and only the bergson MCP server: the
agent cannot read the expected passages. One shared MCP server over HTTP logs
every call (src/mcp_server/main.py --log), tagged with an X-Run-Id header.
Every variant ends with at most 10 passage ids, ranked; the report scores
that final set, and the union of everything `search` returned in the run.

Usage:
  uv run --group eval --group mcp python -m eval.scripts.run_s11 run [--variants B D] [--runs 1]
  uv run --group eval --group mcp python -m eval.scripts.run_s11 report
Default: every variant, runs 1 and 2.
`run` resumes: a run already saved is skipped. Requires Qdrant with the built
index, the models in cache and a logged-in `claude`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from functools import cache
from pathlib import Path

from eval.scripts.provenance import git_info
from eval.scripts.question_set import QUESTIONS_PATH, Question, load_questions
from scripts.migrate_ids import load_mapping, rewrite
from src.ids import PASSAGE_ID_IN_TEXT, parse_passage_id
from src.paragraph_chunk_map import resolve_chunk_id

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
RUNS_DIR = REPO_ROOT / "data" / "s11"
CALL_LOG = RUNS_DIR / "calls.jsonl"
RESULTS_DIR = REPO_ROOT / "eval" / "results"
SKILLS = {
    "D": REPO_ROOT / "eval" / "s11" / "dissect_v1.md",
    "E": REPO_ROOT / "eval" / "s11" / "dissect_v2.md",
    "F": REPO_ROOT / "eval" / "s11" / "dissect_v2_no_answer.md",
    "G": REPO_ROOT / "eval" / "harness" / "dissect_v3.md",
}
PORT = 8200
URL = f"http://127.0.0.1:{PORT}/mcp"
MODEL = "claude-sonnet-5-5"
TOOLS = ("mcp__bergson__search", "mcp__bergson__read_span")
DEPTH = 10
TIMEOUT_S = 20 * 60
VARIANTS = ("A", "B", "C", "D", "E", "F", "G")
AGENT_VARIANTS = ("B", "C", "D", "E", "F", "G")
PASSAGE_RECALL = "passages found"
MAIN_HEADERS = [
    "run", "recall@10", "nDCG@10", PASSAGE_RECALL, "work cov.", "union recall", "dropped",
    "searches", "over cap", "reads", "out tokens", "cost $", "median s", "no list",
    "unknown ids", "not returned",
]  # fmt: skip
COMPARED = ("recall@10", "nDCG@10", PASSAGE_RECALL)
SEARCH_CAPS = {"A": 1, "B": 1, "D": 8, "E": 5, "F": 5, "G": 5}  # C: one per sub-question, at most 4

FINAL_LINE = "Last line, exactly: `Passages: id1, id2, ...` with the passage_ids, best first."
PROMPTS = {
    "B": (
        "Question about Henri Bergson: « {question} »\n\n"
        "Rewrite this question as one search query in Bergson's own vocabulary, in French. Call "
        "`search` exactly once, with that query and k=10, and make no other tool call. Then list "
        "the passage_ids you would cite to answer the question, at most 10, best first, chosen "
        "among the passages returned. Do not write the answer. " + FINAL_LINE
    ),
    "C": (
        "Question about Henri Bergson: « {question} »\n\n"
        "Split this question into 2 to 4 sub-questions, ordered from the definition of each "
        "notion, to what each work claims about it, to the relation the question asks about. "
        "Call `search` once per sub-question, in French, with k=10, and make no other tool call. "
        "Then list the passage_ids you would cite to answer the question, at most 10, best "
        "first, chosen among all the passages returned. Do not write the answer. " + FINAL_LINE
    ),
    "D": "/dissect {question}",
    "E": "/dissect {question}",
    "F": "/dissect {question}",
    "G": "/dissect {question}",
}


def run_id(variant: str, run: int, question_id: str) -> str:
    return f"{variant}{run}/{question_id}"


def run_path(variant: str, run: int, question_id: str) -> Path:
    return RUNS_DIR / f"{variant}{run}" / f"{question_id}.json"


PASSAGES_LINE = re.compile(r"Passages[\s\u00a0\u202f]*:")


def final_passages(text: str) -> list[str] | None:
    """The ids of the last `Passages:` line, in order, or None if there is none."""
    # French typography puts a space, often non-breaking, before the colon: `Passages :`.
    lines = [line for line in text.splitlines() if PASSAGES_LINE.match(line.strip().strip("*`"))]
    if not lines:
        return None
    # Answers stored before the id migration carry legacy ids: translate them.
    line = rewrite(lines[-1], _id_mapping(), set())
    ids = PASSAGE_ID_IN_TEXT.findall(line)
    return list(dict.fromkeys(ids))


@cache
def _id_mapping() -> dict[str, str]:
    return load_mapping()


# --- server -------------------------------------------------------------------------------------


def start_server() -> subprocess.Popen:
    RUNS_DIR.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "src.mcp_server.main",
            "--http",
            "--port",
            str(PORT),
            "--log",
            str(CALL_LOG),
        ],
        cwd=REPO_ROOT,
    )
    asyncio.run(wait_ready())
    return process


async def wait_ready() -> None:
    from mcp import Client

    for _ in range(240):
        try:
            async with Client(URL) as client:
                tools = sorted(tool.name for tool in (await client.list_tools()).tools)
                # Models load in the background: the first search waits for them.
                await client.call_tool("search", {"queries": [{"query": "durée"}], "k": 1})
            (RUNS_DIR / "tools.json").write_text(json.dumps(tools) + "\n", encoding="utf-8")
            print(f"server ready, tools: {tools}", flush=True)
            return
        except Exception:  # noqa: BLE001 - not up yet
            await asyncio.sleep(1)
    raise TimeoutError("the MCP server did not start")


# --- variant A ----------------------------------------------------------------------------------


async def raw_search(question: str) -> list[str]:
    from mcp import Client

    async with Client(URL) as client:
        result = await client.call_tool("search", {"queries": [{"query": question}], "k": DEPTH})
    assert not result.is_error, result.content
    return [r["passage_id"] for r in result.structured_content["passages"]]


def run_a(item: Question, run: int) -> None:
    started = time.perf_counter()
    ids = asyncio.run(raw_search(item.query))
    save(
        item,
        "A",
        run,
        {
            "final": ids,
            "searched": [ids],
            "read": [],
            "tools": TOOLS,
            "status": "ok",
            "seconds": time.perf_counter() - started,
            "usage": {},
            "cost_usd": 0.0,
            "turns": 0,
        },
    )


# --- agent variants -----------------------------------------------------------------------------


def workdir(variant: str, root: Path) -> Path:
    """One empty folder per variant, outside the repo; D and E get a copy of their skill."""
    path = root / variant
    if not path.exists():
        path.mkdir(parents=True, exist_ok=True)
        if variant in SKILLS:
            (path / ".claude" / "skills" / "dissect").mkdir(parents=True)
            shutil.copy(SKILLS[variant], path / ".claude" / "skills" / "dissect" / "SKILL.md")
    return path


def run_agent(item: Question, variant: str, run: int, root: Path) -> None:
    folder = workdir(variant, root)
    rid = run_id(variant, run, item.id)
    config = folder / f"mcp-{rid.replace('/', '-')}.json"
    config.write_text(
        json.dumps(
            {"mcpServers": {"bergson": {"type": "http", "url": URL, "headers": {"X-Run-Id": rid}}}}
        ),
        encoding="utf-8",
    )
    command = [
        "claude",
        "-p",
        PROMPTS[variant].format(question=item.query),
        "--model",
        MODEL,
        "--output-format",
        "stream-json",
        "--verbose",
        "--tools",
        "",
        "--strict-mcp-config",
        "--mcp-config",
        str(config),
        "--allowedTools",
        *TOOLS,
        "--setting-sources",
        "project",
        "--no-session-persistence",
    ]
    started = time.perf_counter()
    since = datetime.now(UTC)
    try:
        done = subprocess.run(
            command, cwd=folder, capture_output=True, text=True, timeout=TIMEOUT_S, check=False
        )
    except subprocess.TimeoutExpired:
        print(f"{rid}: timeout, not saved", flush=True)
        return
    seconds = time.perf_counter() - started
    messages = [json.loads(line) for line in done.stdout.splitlines() if line.startswith("{")]
    init = next((m for m in messages if m.get("subtype") == "init"), {})
    result = next((m for m in messages if m.get("type") == "result"), {})
    servers = {s["name"]: s["status"] for s in init.get("mcp_servers", [])}
    tools = sorted(t for t in init.get("tools", []) if t.startswith("mcp__"))
    # A session cut short (usage limit, API error) ends with is_error: not a run of the variant.
    if result.get("is_error"):
        print(f"{rid}: session error ({result.get('result', '')[:80]!r}), not saved", flush=True)
        return
    if servers.get("bergson") != "connected" or set(tools) != set(TOOLS) or not result:
        print(f"{rid}: no usable session (servers {servers}, tools {tools}), not saved", flush=True)
        return
    searched, read = calls_of(rid, since)
    final = final_passages(result.get("result", ""))
    save(
        item,
        variant,
        run,
        {
            "final": final or [],
            "searched": searched,
            "read": read,
            "tools": tools,
            "status": "ok" if final is not None else "no Passages line",
            "seconds": seconds,
            "usage": result.get("usage", {}),
            "cost_usd": result.get("total_cost_usd"),
            "turns": result.get("num_turns"),
            "answer": result.get("result", ""),
            "transcript": messages,
        },
    )


def calls_of(rid: str, since: datetime) -> tuple[list[list[str]], list[str]]:
    """Ids returned by each search of the run, and the passages read with read_span. Only calls
    made since the session started: an attempt cut short and rerun leaves its calls in the log."""
    searched, read = [], []
    if CALL_LOG.exists():
        for line in CALL_LOG.read_text(encoding="utf-8").splitlines():
            call = json.loads(line)
            if call["run"] == rid and datetime.fromisoformat(call["time"]) >= since:
                if call["tool"] == "search":
                    searched.append(call["passage_ids"])
                else:
                    read.append(call["passage_ids"][0])
    return searched, read


def save(item: Question, variant: str, run: int, record: dict) -> None:
    path = run_path(variant, run, item.id)
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"question_id": item.id, "variant": variant, "run": run, "model": MODEL, **record}
    path.write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(
        f"{run_id(variant, run, item.id)}: {record['status']}, {len(record['searched'])} "
        f"searches, {len(record['final'])} kept, {record['seconds']:.0f} s",
        flush=True,
    )


def run(args: argparse.Namespace) -> None:
    items = [i for i in load_questions() if not args.questions or i.id in args.questions]
    # A has no agent and is deterministic: one run is enough.
    todo = [
        (item, v, r)
        for v in args.variants
        for r in args.runs
        for item in items
        if not (v == "A" and r != args.runs[0]) and not run_path(v, r, item.id).exists()
    ]
    print(f"{len(todo)} runs to do", flush=True)
    if not todo:
        return
    server = start_server()
    root = Path(tempfile.mkdtemp(prefix="bergson-s11-"))
    try:
        for item, v, r in todo:
            if v == "A":
                run_a(item, r)
        agent_runs = [(item, v, r) for item, v, r in todo if v != "A"]
        for v in {v for _, v, _ in agent_runs}:
            workdir(v, root)  # before the threads: they would race to create it
        with ThreadPoolExecutor(args.jobs) as pool:
            for future in [pool.submit(run_agent, item, v, r, root) for item, v, r in agent_runs]:
                future.result()
    finally:
        server.terminate()
        server.wait()
        shutil.rmtree(root, ignore_errors=True)


# --- report -------------------------------------------------------------------------------------


def to_chunks(passage_ids: list[str]) -> tuple[list[str], int]:
    """Chunk ids of the passages, in order and without repeats, and how many ids are unknown."""
    chunks, unknown = [], 0
    for pid in passage_ids:
        try:
            chunk = resolve_chunk_id(parse_passage_id(pid).work_id, pid)
        except (ValueError, KeyError, FileNotFoundError):
            unknown += 1
            continue
        if chunk not in chunks:
            chunks.append(chunk)
    return chunks, unknown


def report(args: argparse.Namespace) -> None:
    import numpy as np

    from eval.scripts.run_replay import hash_files, score_rankings, work_coverage
    from eval.scripts.stats import compare_paired

    items = list(load_questions())
    answerable = [i for i in items if i.answerable]
    labels = sorted(
        {p.parent.name for p in RUNS_DIR.glob("*/Q*.json")},
        key=lambda name: (name[0], int(name[1:])),
    )
    records = {label: {} for label in labels}
    for label in labels:
        for item in items:
            path = RUNS_DIR / label / f"{item.id}.json"
            if path.exists():
                record = json.loads(path.read_text(encoding="utf-8"))
                if "answer" in record:  # agent runs: re-read the list, so parser fixes apply
                    parsed = final_passages(record["answer"])
                    record["final"] = parsed or []
                    record["status"] = "ok" if parsed is not None else "no Passages line"
                records[label][item.id] = record
    if args.partial:  # only the questions that every run has, to follow a run in progress
        items = [i for i in items if all(i.id in records[label] for label in labels)]
        answerable = [i for i in items if i.answerable]
    complete = [label for label in labels if all(i.id in records[label] for i in items)]
    missing = {label: len(items) - len(records[label]) for label in labels if label not in complete}

    final: dict[str, dict[str, list[str]]] = {}
    union: dict[str, dict[str, list[str]]] = {}
    unknown: dict[str, int] = {}
    unreturned: dict[str, int] = {}
    for label in complete:
        final[label], union[label], unknown[label], unreturned[label] = {}, {}, 0, 0
        for item in items:
            record = records[label][item.id]
            seen = [pid for ids in record["searched"] for pid in ids]
            unreturned[label] += sum(pid not in seen for pid in record["final"])
            final[label][item.id], bad = to_chunks(record["final"][:DEPTH])
            unknown[label] += bad
            union[label][item.id], _ = to_chunks(seen)
    scores = score_rankings(answerable, final)
    for label in complete:  # share of the expected passages found, not only the first
        scores[label][PASSAGE_RECALL] = [
            len(set(i.grades) & set(final[label][i.id])) / len(i.grades) for i in answerable
        ]

    def table(headers: list[str], rows: list[list[str]]) -> str:
        lines = [headers, ["---"] * len(headers), *rows]
        return "\n".join("| " + " | ".join(line) + " |" for line in lines)

    def hit(item: Question, chunks: list[str]) -> bool:
        return not set(item.grades).isdisjoint(chunks)

    multi = [i for i in items if i.chunks_by_work]
    main_rows = []
    for label in complete:
        recs = [records[label][i.id] for i in items]
        found = sum(hit(i, final[label][i.id]) for i in answerable)
        seen = sum(hit(i, union[label][i.id]) for i in answerable)
        dropped = sum(
            hit(i, union[label][i.id]) and not hit(i, final[label][i.id]) for i in answerable
        )
        searches = [len(r["searched"]) for r in recs]
        over = sum(len(r["searched"]) > SEARCH_CAPS.get(label[0], 4) for r in recs)
        tokens = [r["usage"].get("output_tokens", 0) for r in recs]
        coverage = [work_coverage(i, final[label][i.id]) for i in multi]
        main_rows.append(
            [
                label,
                f"{found}/{len(answerable)}",
                f"{np.mean(scores[label]['nDCG@10']):.3f}",
                f"{np.mean(scores[label][PASSAGE_RECALL]):.3f}",
                f"{np.mean(coverage):.2f}" if coverage else "-",
                f"{seen}/{len(answerable)}",
                str(dropped),
                f"{np.mean(searches):.1f} (max {max(searches)})",
                str(over),
                f"{np.mean([len(r['read']) for r in recs]):.1f}",
                f"{np.mean(tokens):.0f}",
                f"{sum(r['cost_usd'] or 0 for r in recs):.2f}",
                f"{np.median([r['seconds'] for r in recs]):.0f}",
                str(sum(r["status"] != "ok" for r in recs)),
                str(unknown[label]),
                str(unreturned[label]),
            ]
        )

    paired, threshold = [], []
    for label in complete:
        if label[0] == "A":
            continue
        baseline = next((b for b in complete if b[0] == "A"), None)
        if baseline is None:
            break
        for metric in COMPARED:
            m = compare_paired(scores[baseline][metric], scores[label][metric])
            paired.append(
                [
                    f"{baseline} → {label}",
                    metric,
                    f"{m.diff.mean:+.3f} [{m.diff.low:+.3f}, {m.diff.high:+.3f}]",
                    f"{m.p_value:.4f}",
                    f"{m.wins}/{m.ties}/{m.losses}",
                ]
            )
        c = compare_paired(scores[baseline]["recall@10"], scores[label]["recall@10"])
        if label[0] in SKILLS:
            ndcg = compare_paired(scores[baseline]["nDCG@10"], scores[label]["nDCG@10"])
            found = compare_paired(scores[baseline][PASSAGE_RECALL], scores[label][PASSAGE_RECALL])
            met = (ndcg.diff.mean >= 0.05 or found.wins - found.losses >= 2) and c.losses <= 1
            threshold.append(
                f"- {label}: nDCG@10 {ndcg.diff.mean:+.3f}; passages found {found.wins} better, "
                f"{found.losses} worse; recall@10 {c.losses} lost: {'met' if met else 'not met'}."
            )

    # Skill versions against each other and against one decomposition step (C).
    bases = {"E": "CD", "F": "CE", "G": "CE"}
    against_d = []
    for label in complete:
        if label[0] not in bases:
            continue
        for base in (b for b in complete if b[0] in bases[label[0]]):
            for metric in COMPARED:
                m = compare_paired(scores[base][metric], scores[label][metric])
                against_d.append(
                    [
                        f"{base} → {label}",
                        metric,
                        f"{m.diff.mean:+.3f} [{m.diff.low:+.3f}, {m.diff.high:+.3f}]",
                        f"{m.p_value:.4f}",
                        f"{m.wins}/{m.ties}/{m.losses}",
                    ]
                )

    by_type = []
    for question_type in dict.fromkeys(i.type for i in answerable):
        group = [i for i in answerable if i.type == question_type]
        by_type.append(
            [question_type, str(len(group))]
            + [str(sum(hit(i, final[label][i.id]) for i in group)) for label in complete]
        )

    spread = []
    for variant in VARIANTS:
        runs = [label for label in complete if label[0] == variant]
        if len(runs) >= 2:
            differ = [
                i.id for i in answerable if len({hit(i, final[label][i.id]) for label in runs}) > 1
            ]
            spread.append([variant, ", ".join(runs), str(len(differ)), ", ".join(differ) or "-"])

    ranks = []
    for item in answerable:
        row = [item.id, item.type]
        for label in complete:
            chunks = final[label][item.id]
            rank = next((n for n, c in enumerate(chunks, 1) if c in item.grades), None)
            row.append(str(rank) if rank else ("seen" if hit(item, union[label][item.id]) else "-"))
        ranks.append(row)

    tools_file = RUNS_DIR / "tools.json"
    tools = json.loads(tools_file.read_text()) if tools_file.exists() else []
    git = git_info()
    dirty = " with uncommitted changes" if git["dirty"] != "no" else ""
    question_set = hash_files([QUESTIONS_PATH])
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    skills = ", ".join(f"{v} `{hash_files([f])}`" for v, f in SKILLS.items())
    against_d_text = (
        table(["comparison", "metric", "difference [95%]", "p", "wins/ties/losses"], against_d)
        if against_d
        else "No complete E, F or G run."
    )
    missing_text = ", ".join(f"{k} ({v} missing)" for k, v in missing.items()) or "none"
    text = f"""# Spike S11 {stamp}: how the agent restates and decomposes questions

- Questions: {len(items)}, {len(answerable)} answerable; question set `{question_set}`
- Agent: `claude -p`, {MODEL}, no built-in tools; MCP tools: {", ".join(tools)}
- Skills: {skills}; commit `{git['commit']}`{dirty}
- Incomplete runs, left out: {missing_text}

## Final set of at most 10 passages

{table(MAIN_HEADERS, main_rows)}

recall@10: questions with at least one expected passage in the final set. Passages found: mean share
of the expected passages in the final set. Union recall: the same
over every passage `search` returned in the run (what the agent saw); dropped: found in the union,
not kept. Over cap: runs with more searches than allowed (A, B: 1; C: 4; D: 8; E, F, G: 5). No
list: no `Passages:` line, scored as an empty set. Unknown ids: ids that name no passage; not
returned: kept ids that no search of the run returned (read_span or memory).

## Paired differences against A

{table(["comparison", "metric", "difference [95%]", "p", "wins/ties/losses"], paired)}

Success threshold (exp-s11-agent-query-strategy, revised 2026-12-10): over A, D gains at least
+0.05 nDCG@10 or improves the share of expected passages found on 2 more questions than it worsens
it, and loses at most 1 question on recall@10. Permutation tests not corrected for the number of
comparisons.

{chr(10).join(threshold) or "- No complete D run."}

## Skill versions: E against C and D; F and G against C and E

{against_d_text}

## By question type (questions found)

{table(["type", "n", *complete], by_type)}

## Spread between runs of the same variant

{table(["variant", "runs", "questions that differ", "ids"], spread)}

## Rank of the first expected passage in the final set

{table(["id", "type", *complete], ranks)}

`seen`: returned by a search of the run but not kept; `-`: never returned.
"""
    output = args.output or RESULTS_DIR / f"s11_agent_query_{stamp}.md"
    output.write_text(text, encoding="utf-8")
    print(output)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run")
    run_parser.add_argument("--variants", nargs="+", choices=VARIANTS, default=list(VARIANTS))
    run_parser.add_argument("--runs", nargs="+", type=int, default=[1, 2])
    run_parser.add_argument("--questions", nargs="+", help="question ids, default all")
    run_parser.add_argument("--jobs", type=int, default=3, help="agent sessions at once")
    report_parser = sub.add_parser("report")
    report_parser.add_argument("--output", type=Path)
    report_parser.add_argument(
        "--partial", action="store_true", help="score only the questions every run has"
    )
    args = parser.parse_args()
    {"run": run, "report": report}[args.command](args)


if __name__ == "__main__":
    main()
