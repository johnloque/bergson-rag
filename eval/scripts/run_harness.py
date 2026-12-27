#!/usr/bin/env python3
"""Versions of dissect compared, a pair at a time.

v4 with the harness tools against v3: rule in eval/harness/comparison_plan.md, done. v5 against
v4: rule in eval/harness/comparison_plan_v5.md, done. v6 is v5 reworded: its questions carry a
`hypothesis`, not `expects`. v7 completes the trace: verdicts, links declared to
the words and leads of the lexical tools, final answer. v8, the skill in use, gives each
sub-question its starting point. v9, tried and not kept, sets two readings against each other in a
hypothesis when the starting point allows them. v10, not kept either, is v8 where each question
says what its answer decides for the one above it. Both run on the server of v8.
Each version runs on the server it was written for: `run` checks which one answers.

Each session is a fresh `claude -p` from an empty folder outside the repo, with a copy of its
skill, no built-in tool and only the bergson MCP server that `make mcp` started.

Usage:
  uv run --group mcp python -m eval.scripts.run_harness run --questions C09 --versions v8 --budget 2
  uv run python -m eval.scripts.run_harness blind --questions C07 --versions v4 v5
  uv run python -m eval.scripts.run_harness trees --questions C09 --versions v8 v10
  uv run python -m eval.scripts.run_harness trace --questions C07 C05 --version v5
  uv run python -m eval.scripts.run_harness report [--reveal]
`run` skips a session already saved, a failed one included; a technical incident is kept apart and
can be run again. `trees` sets the questions alone side by side, blind. `report` holds back what
would tell the versions apart, until --reveal.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
import random
import re
import shutil
import subprocess
import tempfile
import time
import unicodedata
from collections import Counter
from pathlib import Path

import yaml

from eval.scripts.provenance import git_info
from src.trace.quotes import mismatch
from src.trace.starts import starts
from src.trace.store import TRACE_ID
from src.works import WORKS

REPO_ROOT = Path(__file__).resolve().parents[2]
QUESTIONS = REPO_ROOT / "eval" / "s9" / "questions.yaml"
RUNS = REPO_ROOT / "data" / "harness"
TRACES = REPO_ROOT / "data" / "traces"
PARAGRAPHS = REPO_ROOT / "data" / "processed" / "paragraphs"
COPIED = 4  # words in a row that make a copy of the texts
URL = os.environ.get("BERGSON_MCP_URL", "http://127.0.0.1:8200/mcp")
MODEL, EFFORT = "claude-opus-5-6", "medium"  # v3, v4 and v5 ran on claude-opus-5-5
BUDGET_USD, TIMEOUT_S = 5, 20 * 60
SKILLS = {
    "v3": REPO_ROOT / "eval" / "harness" / "dissect_v3.md",
    "v4": REPO_ROOT / "eval" / "harness" / "dissect_v4.md",
    "v5": REPO_ROOT / "eval" / "harness" / "dissect_v5.md",
    "v6": REPO_ROOT / "eval" / "harness" / "dissect_v6.md",
    "v7": REPO_ROOT / "eval" / "harness" / "dissect_v7.md",
    "v8": REPO_ROOT / "eval" / "harness" / "dissect_v8.md",
    "v9": REPO_ROOT / "eval" / "harness" / "dissect_v9.md",
    "v10": REPO_ROOT / "eval" / "harness" / "dissect_v10.md",
}
READING = ["search", "read_span"]
HARNESS = ["uses_by_work", "cooccurrence", "lexical_field", "sort_uses", "write_trace"]
TRACED = ("v4", "v5", "v6", "v7", "v8", "v9", "v10")
TOOLS = {"v3": READING, **dict.fromkeys(TRACED, READING + HARNESS)}
# The fields of write_trace that tell the server of each version.
FIELDS = {"v4": set(), "v5": {"expects"}, "v6": {"hypothesis"}, "v7": {"hypothesis", "answer"},
          **dict.fromkeys(("v8", "v9", "v10"), {"hypothesis", "answer", "starts"})}  # fmt: skip
VERDICTS = {
    "confirmed": "confirmée",
    "partly": "confirmée en partie",
    "refuted": "réfutée",
    "open": "ouverte",
}
START = {"passage": "part d'un passage", "result": "part d'un résultat",
         "conclusion": "part d'une conclusion"}  # fmt: skip
LENGTH = (
    "The answer itself, what follows the `Passages:` line and its one line per passage, is at "
    "most 500 words."
)
PASSAGE_ID = re.compile(r"bergson_\d{4}_\w+?_s\d+_p\d+")
# Words that would tell which version wrote a page; looked for outside the quotes.
TELLS = re.compile(
    r"\btraces?\b|contre-épreuve|\bq\d\b|requête|recherche|sous-question|outil|cooccurrence|"
    r"occurrence|groupe|regroupe|champ lexical|sort_uses|lexical_field|uses_by_work|serveur|"
    r"passages (?:lus|ouverts|trouvés)|automatique|\btri\b|statisti|partagent|même phrase|cherché|"
    r"étonn|surpris|attendais|attendait|attente|hypothèse",
    re.I,
)


def mcp(names: list[str]) -> list[str]:
    return [f"mcp__bergson__{name}" for name in names]


# --- reading a transcript -----------------------------------------------------------------------


def tool_calls(messages: list[dict]) -> list[dict]:
    """Every tool call of the session, with the text the agent received."""
    calls: dict[str, dict] = {}
    for message in messages:
        content = message.get("message", {}).get("content")
        for block in content if isinstance(content, list) else []:
            if block.get("type") == "tool_use":
                name = block["name"].removeprefix("mcp__bergson__")
                calls[block["id"]] = {"tool": name, "input": block["input"], "text": None}
            elif block.get("type") == "tool_result" and block["tool_use_id"] in calls:
                text = block.get("content") or ""
                if isinstance(text, list):
                    text = "".join(part.get("text", "") for part in text)
                calls[block["tool_use_id"]].update(text=text, error=bool(block.get("is_error")))
    return list(calls.values())


def parsed(call: dict) -> dict | None:
    try:
        answer = json.loads(call["text"] or "")
    except json.JSONDecodeError:
        return None
    return answer if isinstance(answer, dict) else None


def cut_answers(calls: list[dict]) -> list[str]:
    """Answers that did not reach the agent whole: the server only sends complete JSON, so a
    preview, a cut or a missing answer does not parse. Errors are plain text."""
    return [
        f"{c['tool']} ({len(c['text'] or '')} characters)"
        for c in calls
        if not c.get("error") and parsed(c) is None
    ]


def texts_read(calls: list[dict]) -> dict[str, list[str]]:
    """Per passage, the texts returned by search and read_span; leads do not count."""
    texts: dict[str, dict[int, str]] = {}
    for call in calls:
        answer = parsed(call) or {}
        spans = {"search": answer.get("passages", []), "read_span": [answer]}
        for span in spans.get(call["tool"], []):
            if "text" in span:
                spans_of = texts.setdefault(span["passage_id"], {})
                spans_of[span.get("start_word", 0)] = span["text"]
    return {pid: [parts[start] for start in sorted(parts)] for pid, parts in texts.items()}


def citations(answer: str) -> list[tuple[str, list[str]]]:
    """Quotes of an answer, each with the ids given in the first brackets that follow it."""
    found = []
    for paragraph in answer.split("\n"):
        for quote in re.finditer(r"«\s*([^«»]+?)\s*»", paragraph):
            after = re.search(r"\[([^\]]*bergson_[^\]]*)\]", paragraph[quote.end() :])
            if after:
                found.append((quote[1], PASSAGE_ID.findall(after[1])))
    return found


def bad_citations(answer: str, texts: dict[str, list[str]]) -> list[str]:
    bad = []
    for quote, ids in citations(answer):
        # A quote may end on the sentence's own full stop, which is not in the passage.
        wanted = quote.rstrip(" .,;")
        # The case of the first letter may change when a quote is set inside a sentence.
        forms = (wanted, wanted[:1].upper() + wanted[1:], wanted[:1].lower() + wanted[1:])
        read = [" ".join(texts.get(pid, [])) for pid in ids]
        if all(mismatch(form, text) for form in forms for text in read):
            bad.append(f"{quote!r} {ids}")
    return bad


def works(ids) -> list[str]:
    return sorted({pid.removeprefix("bergson_").rsplit("_s", 1)[0] for pid in ids})


def trace_of(calls: list[dict]) -> dict | None:
    """The trace the session opened last."""
    ids = [a["trace_id"] for c in calls if c["tool"] == "write_trace" and (a := parsed(c))]
    path = TRACES / f"{ids[-1]}.json" if ids else None
    return json.loads(path.read_text(encoding="utf-8")) if path and path.exists() else None


# --- sessions -----------------------------------------------------------------------------------


def verdict(version: str, messages: list[dict], timed_out: bool) -> tuple[str, str]:
    """ok, failed (counts against the version) or incident (void, to run again)."""
    init = next((m for m in messages if m.get("subtype") == "init"), {})
    result = next((m for m in messages if m.get("type") == "result"), {})
    servers = {s["name"]: s["status"] for s in init.get("mcp_servers", [])}
    tools = set(init.get("tools", []))
    if servers != {"bergson": "connected"} or tools != set(mcp(TOOLS[version])):
        return "incident", f"wrong set-up: servers {servers}, tools {sorted(tools)}"
    calls = tool_calls(messages)
    if not timed_out and (cut := cut_answers(calls)):
        return "incident", f"tool answers not whole: {cut}"
    if timed_out:
        return "failed", "time exceeded"
    if str(result.get("subtype", "")).startswith("error_max"):
        return "failed", result["subtype"]
    if not result or result.get("is_error"):
        return "incident", f"session error: {str(result.get('result'))[:120]}"
    if version in TRACED:
        trace = trace_of(calls)
        if not trace or not trace.get("stop"):
            return "failed", "trace not closed"
        if "answer" in FIELDS[version] and not trace.get("answer"):
            return "failed", "answer not recorded in the trace"
    return "ok", ""


def run_session(question: dict, version: str, budget: float = BUDGET_USD) -> dict:
    root = Path(tempfile.mkdtemp(prefix="bergson-harness-"))
    skill = root / ".claude" / "skills" / "dissect" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    shutil.copy(SKILLS[version], skill)
    config = root / "mcp.json"
    config.write_text(json.dumps({"mcpServers": {"bergson": {"type": "http", "url": URL}}}))
    hidden = [tool for tool in READING + HARNESS if tool not in TOOLS[version]]
    command = [
        "claude", "-p", f"/dissect {question['question']}",
        "--model", MODEL, "--effort", EFFORT,
        "--append-system-prompt", LENGTH,
        "--output-format", "stream-json", "--verbose",
        "--tools", "",
        "--strict-mcp-config", "--mcp-config", str(config),
        "--allowedTools", *mcp(TOOLS[version]),
        *(["--disallowedTools", *mcp(hidden)] if hidden else []),
        "--setting-sources", "project",
        "--max-budget-usd", str(budget),
        "--no-session-persistence",
    ]  # fmt: skip
    started, timed_out = time.perf_counter(), False
    try:
        done = subprocess.run(
            command, cwd=root, stdin=subprocess.DEVNULL, capture_output=True, timeout=TIMEOUT_S
        )
        output, errors = done.stdout, done.stderr
    except subprocess.TimeoutExpired as late:
        output, errors, timed_out = late.stdout or b"", late.stderr or b"", True
    finally:
        shutil.rmtree(root, ignore_errors=True)
    seconds = time.perf_counter() - started
    messages = []
    for line in output.decode("utf-8", "replace").splitlines():
        try:
            messages.append(json.loads(line))
        except json.JSONDecodeError:  # last line of a session cut short
            continue
    status, why = verdict(version, messages, timed_out)
    result = next((m for m in messages if m.get("type") == "result"), {})
    return {
        "question": question,
        "version": version,
        "status": status,
        "why": why,
        "model": MODEL,
        "effort": EFFORT,
        "skill_sha256": hashlib.sha256(SKILLS[version].read_bytes()).hexdigest()[:12],
        "git": git_info(),
        "seconds": round(seconds),
        "cost_usd": result.get("total_cost_usd"),
        "answer": result.get("result", ""),
        "stderr": errors.decode("utf-8", "replace")[-2000:],
        "transcript": messages,
    }


def path_of(question_id: str, version: str) -> Path:
    return RUNS / "sessions" / f"{question_id}-{version}.json"


async def _trace_fields() -> set[str]:
    from mcp import Client

    async with Client(URL) as client:
        tools = (await client.list_tools()).tools
    schema = next(t for t in tools if t.name == "write_trace").input_schema
    # Starting points add no field to the tool: a form of what a move rests on
    return {*schema["properties"], *({"starts"} if "ResultRef" in schema.get("$defs", ()) else ())}


def check_server(version: str) -> None:
    """The fields of write_trace tell the servers apart."""
    if version not in TRACED:
        return
    served = asyncio.run(_trace_fields()) & set().union(*FIELDS.values())
    if served != FIELDS[version]:
        raise SystemExit(f"The server at {URL} is not the one {version} was written for.")


def run(args: argparse.Namespace) -> None:
    questions = yaml.safe_load(QUESTIONS.read_text(encoding="utf-8"))["questions"]
    for question in (q for q in questions if q["id"] in args.questions):
        for version in args.versions:
            path = path_of(question["id"], version)
            if path.exists():
                print(f"{path.stem}: already saved, skipped")
                continue
            check_server(version)
            record = run_session(question, version, args.budget)
            if record["status"] == "incident":
                path = path.with_suffix(f".incident-{int(time.time())}.json")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(record, ensure_ascii=False, indent=1), encoding="utf-8")
            summary(record, reveal=False)
            if record["status"] == "incident":
                raise SystemExit("Technical incident: nothing else was launched.")


def claim(question: dict) -> str | None:
    """What was noted with a question before reading: v5 traces call it `expects`."""
    return question.get("hypothesis") or question.get("expects")


# --- what the new skill asks for ----------------------------------------------------------------


def words_of(text: str) -> list[str]:
    bare = unicodedata.normalize("NFD", text.lower().replace("œ", "oe"))
    return re.findall(r"[a-z]+", "".join(c for c in bare if not unicodedata.combining(c)))


def akin(word: str, other: str) -> bool:
    """Same word up to its ending: the tools give lemmas, queries hold forms."""
    size = max(4, min(len(word), len(other)) - 2)
    return word[:size] == other[:size] and abs(len(word) - len(other)) <= 3


def field_words(answer: dict) -> set[str]:
    items = [
        *answer.get("neighbours", []),
        *answer.get("alone", []),
        *answer.get("expressions", []),
    ]
    also: list[str] = []
    for group in answer.get("groups", []):
        items += group.get("words", [])
        also += group.get("also", [])
    return {
        w for text in [*(i["word"] for i in items), *also] for w in words_of(text) if len(w) > 3
    }


def asked_words(call: dict) -> list[str]:
    """Words of a request to a tool that finds passages."""
    given = call["input"]
    texts = [q.get("query", "") for q in given.get("queries", []) if isinstance(q, dict)]
    texts += [given.get("term") or "", *(given.get("terms") or [])]
    return words_of(" ".join(texts))


def ids_in(call: dict) -> set[str]:
    return set(PASSAGE_ID.findall(call["text"] or ""))


def through_fields(calls: list[dict], question: str) -> tuple[set[str], set[str]]:
    """(words, passages) that lexical_field may have brought: a word it gave, absent until then from
    the user's question and from what the agent wrote, then asked for; the passages first met in the
    answer to that request. A hint, to check by hand: the agent may have had the word in mind."""
    known, given, met = words_of(question), set(), set()
    used: set[str] = set()
    brought: set[str] = set()
    for call in calls:
        if call["tool"] == "lexical_field":
            given |= {
                w for w in field_words(parsed(call) or {}) if not any(akin(w, k) for k in known)
            }
        elif call["tool"] not in ("write_trace", "read_span"):
            new = {w for w in given if any(akin(w, a) for a in asked_words(call))}
            if new:
                used |= new
                brought |= ids_in(call) - met
        if call["tool"] != "read_span":
            met |= ids_in(call)
        known += words_of(json.dumps(call["input"], ensure_ascii=False))
    return used, brought


def corpus_runs(size: int) -> set[tuple[str, ...]]:
    """Every run of `size` words of the corpus, but those that hold the title of a work."""
    runs: set[tuple[str, ...]] = set()
    for path in sorted(PARAGRAPHS.glob("*.json")):
        for paragraph in json.loads(path.read_text(encoding="utf-8")):
            words = words_of(paragraph["text"])
            runs.update(zip(*(words[k:] for k in range(size)), strict=False))
    titles = [words_of(work.title) for work in WORKS.values()]
    named = {tuple(t[k : k + size]) for t in titles for k in range(len(t) - size + 1)}
    short = [tuple(t) for t in titles if 2 < len(t) < size]
    return {
        run
        for run in runs - named
        if not any(run[k : k + len(t)] == t for t in short for k in range(size - len(t) + 1))
    }


def copied(text: str, question: str, runs: set[tuple[str, ...]], size: int) -> list[str]:
    """Runs of the corpus found in a text, unless the user's question holds them or they are only
    grammar (fewer than two words of five letters or more)."""
    words, own = words_of(text), " ".join(words_of(question))
    found = []
    for k in range(len(words) - size + 1):
        run = tuple(words[k : k + size])
        if run in runs and sum(len(w) > 4 for w in run) > 1 and " ".join(run) not in own:
            found.append(" ".join(run))
    return found


def loop_summary(record: dict, trace: dict, calls: list[dict], runs: set, reveal: bool) -> None:
    question = record["question"]["question"]
    modes = Counter(
        c["input"].get("mode", "term")
        for c in calls
        if c["tool"] == "lexical_field" and not c.get("error")
    )
    used, brought = through_fields(calls, question)
    cited = set(PASSAGE_ID.findall(record["answer"]))
    print(f"  lexical_field {dict(modes)}; words then asked for {sorted(used)}")
    if reveal:
        print(f"  cited passages it may have brought: {sorted(brought & cited)}")
    kinds = Counter(m["kind"] for m in trace["moves"])
    actions = Counter(m["action"] for m in trace["moves"] if m["kind"] == "reshapes")
    nodes = trace["questions"]
    without = [q["id"] for q in nodes if not claim(q)]
    print(
        f"  questions opened by a reading {kinds['raises']}, reshaped {dict(actions)}; "
        f"reports {kinds['astonishment']}; without hypothesis {len(without)} of {len(nodes)}"
    )
    print(
        f"  first level by work: {sum(q['parent'] == 'q0' and bool(q.get('work')) for q in nodes)}"
    )
    for q in nodes[1:]:
        if same := copied(q["text"], question, runs, COPIED):
            print(f"    {q['id']} copies the texts: {same}")
    queries = [c["arguments"]["query"] for c in trace["calls"] if c["tool"] == "search"]
    near = [q for q in queries if copied(q, question, runs, COPIED)]
    print(f"  queries holding a run of the texts: {len(near)} of {len(queries)}")
    if page := trace.get("answer"):
        links = [w["word"] for c in trace["calls"] for w in c.get("from_words", [])]
        leads = sum(len(q.get("from_leads", [])) for q in nodes)
        given = " ".join(record["answer"].split())
        changed = [n for n, part in enumerate(page["parts"], 1)
                   if " ".join(part["text"].split()) not in given]  # fmt: skip
        noted = [w["word"] for c in trace["calls"] for w in c.get("repeated_words", [])]
        print(f"  links declared: words {links}, leads {leads}; words said again {noted}")
        print(
            f"  parts of the recorded page the user did not get word for word: {changed or 'none'}"
        )


# --- two readings in one hypothesis -------------------------------------------------------------

READINGS = re.compile(r"(première lecture|seconde lecture|deuxième lecture|ce qui (?:les )?"
                      r"(?:départagerait|trancherait|déciderait))", re.I)  # fmt: skip
CALL_ID = re.compile(r"\bc\d+\b")


IN_PARENTHESES = re.compile(r"»,?\s*(bergson_\d{4}_\w+)")  # (« quote », id), as v9 wrote them


def two_readings(hypothesis: str) -> list[str] | None:
    """The first reading, the second and what would decide; None when it is a single claim."""
    pieces = READINGS.split(hypothesis)
    if len(pieces) < 5:
        return None
    return [pieces[2], pieces[4], "".join(pieces[6:])]


def unsupported(hypothesis: str, texts: dict[str, list[str]]) -> list[str]:
    """What fails in the supports of two readings, against what had been read by then. Whether they
    exclude each other, and whether the passage named would decide, is for a reader."""
    first, second, decides = two_readings(hypothesis)
    faults = []
    for name, reading in (("first", first), ("second", second)):
        reading = IN_PARENTHESES.sub(r"» [\1]", reading.replace("\n", " "))
        quoted = [quote for quote, ids in citations(reading) if ids]
        if not quoted and not CALL_ID.search(reading):
            faults.append(f"{name} reading: no words nor result given for it")
        faults += [f"{name} reading, not read or not exact: {bad}"
                   for bad in bad_citations(reading, texts)]  # fmt: skip
    if not decides.strip(" :."):
        faults.append("nothing said of what would decide")
    return faults


def alternatives(calls: list[dict]) -> dict[str, list[str]]:
    """Per question whose hypothesis sets two readings against each other, the faults found."""
    found = {}
    for n, call in enumerate(calls):
        if call["tool"] == "write_trace" and not call.get("error"):
            for q in call["input"].get("questions") or []:
                if isinstance(q, dict) and two_readings(q.get("hypothesis") or ""):
                    found[q["id"]] = unsupported(q["hypothesis"], texts_read(calls[:n]))
    return found


# --- report -------------------------------------------------------------------------------------


def summary(record: dict, reveal: bool, runs: set | None = None) -> None:
    calls = tool_calls(record["transcript"])
    counts = Counter(c["tool"] for c in calls)
    queries = sum(len(c["input"].get("queries", [])) for c in calls if c["tool"] == "search")
    errors = Counter(c["tool"] for c in calls if c.get("error"))
    largest = max((len(c["text"] or "") for c in calls), default=0)
    print(f"\n{record['question']['id']} {record['version']}: {record['status']} {record['why']}")
    print(f"  {record['seconds']} s, {record['cost_usd'] or 0:.2f} $")
    print(f"  calls {dict(counts)}; queries {queries}; refused or failed {dict(errors)}")
    print(f"  not whole: {cut_answers(calls) or 'none'}; largest answer {largest} characters")
    if record["version"] in TRACED and (trace := trace_of(calls)):
        aside = sum(len(m.get("passages", [])) for m in trace["moves"] if m["kind"] == "sets_aside")
        print(
            f"  trace {trace['trace_id']}: stop {(trace.get('stop') or {}).get('reason')}, "
            f"{len(trace['questions'])} questions, {len(trace['relations'])} relations, "
            f"{len(trace['moves'])} moves, {aside} passages set aside"
        )
        if reveal:
            print(f"  hypotheses with two readings, and their faults: {alternatives(calls)}")
        if runs is not None:
            loop_summary(record, trace, calls, runs, reveal)
    if reveal:
        texts = texts_read(calls)
        cited = set(PASSAGE_ID.findall(record["answer"]))
        print(f"  works opened {works(texts)}\n  works cited {works(cited)}")
        print(f"  {len(texts)} passages read, {len(cited)} cited, never read {cited - set(texts)}")
        bad = bad_citations(record["answer"], texts)
        print(f"  {len(citations(record['answer']))} quotes with an id, not exact: {bad or 'none'}")


def report(args: argparse.Namespace) -> None:
    runs = corpus_runs(COPIED)
    for path in sorted((RUNS / "sessions").glob("C??-v*.json")):
        if ".incident" in path.name:
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        if not args.questions or record["question"]["id"] in args.questions:
            summary(record, args.reveal, runs)


# --- blind pages --------------------------------------------------------------------------------


def page(answer: str) -> str:
    """The answer alone: what precedes it, the passage list and the trace id are removed."""
    lines = answer.strip().split("\n")
    starts = [i for i, x in enumerate(lines) if re.match(r"\W*Passages\W*:", x)]
    if starts:
        first = starts[-1] + 1
        while first < len(lines) and (
            not lines[first].strip()
            or set(lines[first].strip()) <= {"-", "*"}
            or re.match(r"\W*bergson_\d{4}_", lines[first])
        ):
            first += 1
        lines = lines[first:]
    lines = [x for x in lines if not TRACE_ID.search(x)]
    text = re.sub(r"^#+ ", "### ", "\n".join(lines), flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", text).strip().rstrip("-").strip()


def tells(text: str) -> list[str]:
    bare = re.sub(r"«[^«»]*»", "", text)
    return [bare[max(0, m.start() - 50) : m.end() + 50].replace("\n", " ")
            for m in TELLS.finditer(bare)]  # fmt: skip


def blind(args: argparse.Namespace) -> None:
    folder = RUNS / "blind"
    folder.mkdir(parents=True, exist_ok=True)
    key_path, edits_path = RUNS / "key.json", RUNS / "edits.yaml"
    key = json.loads(key_path.read_text()) if key_path.exists() else {}
    edits = yaml.safe_load(edits_path.read_text(encoding="utf-8")) if edits_path.exists() else {}
    for question_id in args.questions:
        records = {v: json.loads(path_of(question_id, v).read_text("utf-8")) for v in args.versions}
        if any(r["status"] != "ok" for r in records.values()):
            print(f"{question_id}: a session failed, no pair to read")
            continue
        pair = question_id
        if set(key.get(question_id, {}).values()) - set(args.versions):  # another pair was read
            pair = f"{question_id}-{'-'.join(sorted(args.versions))}"
        if pair not in key:  # drawn once
            order = list(args.versions)
            random.SystemRandom().shuffle(order)
            key[pair] = dict(zip("AB", order, strict=True))
            key_path.write_text(json.dumps(key, indent=1), encoding="utf-8")
        text = f"# {question_id}. {records[args.versions[0]]['question']['question']}\n"
        for letter, version in key[pair].items():
            body = page(records[version]["answer"])
            for edit in (edits or {}).get(pair, {}).get(letter, []):
                if body.count(edit["old"]) != 1:
                    raise SystemExit(f"{pair} {letter}: edit not found once: {edit['old']}")
                body = body.replace(edit["old"], edit["new"])
            text += f"\n---\n\n## Réponse {letter}\n\n{body}\n"
            print(f"{pair} {letter}: {len(body.split())} words; to check: {tells(body)}")
        (folder / f"{pair}.md").write_text(text, encoding="utf-8")
        print(folder / f"{pair}.md")


def questions_alone(trace: dict) -> str:
    """The tree without its notes, hypotheses, kinds or works."""
    children: dict[str | None, list[dict]] = {}
    for q in trace["questions"]:
        children.setdefault(q["parent"], []).append(q)

    def walk(parent: str, depth: int) -> list[str]:
        lines = []
        for q in children.get(parent, []):
            lines += [f"{'  ' * depth}- {q['text']}", *walk(q["id"], depth + 1)]
        return lines

    return "\n".join(walk("q0", 0))


def trees(args: argparse.Namespace) -> None:
    """Two trees of one question under letters drawn once, apart from those of the pages."""
    key_path = RUNS / "key.json"
    key = json.loads(key_path.read_text()) if key_path.exists() else {}
    for question_id in args.questions:
        records = {v: json.loads(path_of(question_id, v).read_text("utf-8")) for v in args.versions}
        pair = f"{question_id}-trees-{'-'.join(sorted(args.versions))}"
        if pair not in key:
            order = list(args.versions)
            random.SystemRandom().shuffle(order)
            key[pair] = dict(zip("AB", order, strict=True))
            key_path.write_text(json.dumps(key, indent=1), encoding="utf-8")
        text = f"# {question_id}. {records[args.versions[0]]['question']['question']}\n"
        for letter, version in key[pair].items():
            tree = questions_alone(trace_of(tool_calls(records[version]["transcript"])))
            text += f"\n## Arbre {letter}\n\n{tree}\n"
        output = RUNS / "blind" / f"{pair}.md"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(text, encoding="utf-8")
        print(f"{output}\n\n{text}")


# --- one trace to read --------------------------------------------------------------------------


def trace_page(trace: dict) -> str:
    """The tree, the answers with what they rest on, the other moves, what was set aside."""
    relations = {r["id"]: r for r in trace["relations"]}

    def supports(move: dict) -> str:
        out = []
        own = [ref for v in move.get("verdicts", []) for ref in v["rests_on"]]
        for item in [*move.get("rests_on", []), *own]:
            if isinstance(item, dict) and "call" in item:
                out.append(", ".join(str(v) for v in item.values()))
            elif isinstance(item, dict):
                out.append(f"« {item['quote']} » [{item['passage']}]")
            elif item in relations:
                r = relations[item]
                kind = f"{r['relation']} {r.get('mode') or ''}".strip()
                out.append(f"« {r['quote']} » [{r['passage']}] ({kind})")
            else:
                out.append(item)
        return "".join(f"\n    - {x}" for x in out)

    answers: dict[str, list[dict]] = {}
    for move in trace["moves"]:
        if move["kind"] == "answers":
            answers.setdefault(move["question"], []).append(move)
    lines = [f"# {trace['question']}", "", f"Types : {trace['types']}", "", "## Arbre", ""]
    # The last verdict on a question holds.
    verdicts = {v["question"]: v["verdict"] for m in trace["moves"] for v in m.get("verdicts", [])}
    begun = starts(trace)
    children: dict[str | None, list[dict]] = {}
    for q in trace["questions"]:
        children.setdefault(q["parent"], []).append(q)

    def walk(parent: str | None, depth: int) -> None:
        for q in children.get(parent, []):
            marks = [f"type {q['type']}"] if q.get("type") else []
            marks += ["contre-épreuve"] if q["kind"] == "counter_check" else []
            marks += [START[p["kind"]] for p in begun.get(q["id"], {}).get("points", ())]
            marks += [q["work"]] if q.get("work") else []
            tag = f" ({', '.join(marks)})" if marks else ""
            lines.append(f"{'  ' * depth}- **{q['id']}** {q['text']}{tag}")
            if start := begun.get(q["id"]):
                lines.append(f"{'  ' * depth}  - *Ce qui l'appelle* : {start['note']}")
            if noted := claim(q):
                said = f" ({VERDICTS[verdicts[q['id']]]})" if q["id"] in verdicts else ""
                lines.append(f"{'  ' * depth}  - *Hypothèse*{said} : {noted}")
            walk(q["id"], depth + 1)

    walk(None, 0)
    reports = [m for m in trace["moves"] if m["kind"] == "astonishment"]
    if reports:
        lines += ["", "## Rapports d'étonnement", ""]
        lines += [f"- **{m['id']}** {m['note']}{supports(m)}" for m in reports]
    lines += ["", "## Réponses aux questions", ""]
    for q in trace["questions"]:
        for m in answers.get(q["id"], []):
            lines.append(f"- **{q['id']}** ({m['id']}) {m['note']}{supports(m)}")
    lines += ["", "## Autres mouvements", ""]
    for m in trace["moves"]:
        if m["kind"] not in ("answers", "sets_aside", "astonishment"):
            about = m.get("question") or m.get("creates") or ", ".join(m.get("questions", []))
            lines.append(f"- **{m['id']}, {m['kind']}** {about or ''} : {m['note']}{supports(m)}")
    lines += ["", "## Mis de côté", ""]
    for m in trace["moves"]:
        if m["kind"] == "sets_aside":
            things = [*m.get("passages", []), *m.get("works", [])]
            lines.append(f"- {m['note']} ({', '.join(things)})")
    stop = trace["stop"]
    return "\n".join([*lines, "", "## Arrêt", "", f"{stop['reason']} : {stop['note']}", ""])


def draw_trace(args: argparse.Namespace) -> None:
    """Draw one closed trace, once, and only when every preference is recorded."""
    preferences = yaml.safe_load((RUNS / "preferences.yaml").read_text(encoding="utf-8"))
    if missing := [q for q in args.questions if q not in preferences]:
        raise SystemExit(f"No preference recorded for {missing}: the trace would give it away.")
    drawn = RUNS / f"trace_drawn{'' if args.version == 'v4' else '_' + args.version}.json"
    if not drawn.exists():
        chosen = random.SystemRandom().choice(args.questions)
        drawn.write_text(json.dumps({"from": args.questions, "drawn": chosen}), encoding="utf-8")
    question_id = json.loads(drawn.read_text(encoding="utf-8"))["drawn"]
    record = json.loads(path_of(question_id, args.version).read_text(encoding="utf-8"))
    output = RUNS / "blind" / f"{question_id}-trace.md"
    output.write_text(trace_page(trace_of(tool_calls(record["transcript"]))), encoding="utf-8")
    print(output)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("run", "blind", "trees", "trace"):
        command = sub.add_parser(name)
        command.add_argument("--questions", nargs="+", required=True)
        if name == "run":
            command.add_argument("--budget", type=float, default=BUDGET_USD, help="$ per session")
            command.add_argument("--versions", nargs="+", choices=list(SKILLS), required=True)
        elif name in ("blind", "trees"):
            command.add_argument("--versions", nargs=2, choices=list(SKILLS), required=True)
        else:
            command.add_argument("--version", choices=TRACED, required=True)
    command = sub.add_parser("report")
    command.add_argument("--questions", nargs="+", help="all those run, by default")
    command.add_argument("--reveal", action="store_true")
    args = parser.parse_args()
    commands = {"run": run, "blind": blind, "trees": trees, "trace": draw_trace, "report": report}
    commands[args.command](args)


if __name__ == "__main__":
    main()
