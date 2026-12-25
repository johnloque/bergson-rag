"""Write the pooled judgments into eval/questions.yaml, with their origin.

dec-sampled-blind-review: the agent graded every pooled passage left after batch 1
(judgments_batch2.yaml, judgments_batch3.yaml); the user graded 40 of them blind
(judgments_blind1.md, random; judgments_blind2.md, targeted). The user's grade wins.
Passages the user graded in questions.yaml before stay as they are.

Written as text so that the file keeps its comments and layout:
- grade 1 or 2 -> a line in `passages`, with `by: agent` (and `doubtful: true`) when the
  grade is the agent's; no `by` means the user's;
- grade 0 -> `irrelevant` (user) or `irrelevant_by_agent` (agent).

Idempotent: a passage already present in the question is skipped.

Usage:
    uv run --group eval python -m eval.scripts.merge_judgments [--chunks-dir DIR] [--dry-run]
"""

from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import yaml

from eval.scripts.question_set import CHUNKS_DIR, QUESTIONS_PATH, load_questions
from eval.scripts.simulate_judgments import (
    AGENT_FILES,
    TARGETED_FILE,
    load_blind_grades,
)
from src.ids import parse_passage_id
from src.paragraph_chunk_map import resolve_chunk_id

WIDTH = 108


def load_agent_rows() -> dict[tuple[str, str], dict]:
    rows = {}
    for path in AGENT_FILES:
        for row in yaml.safe_load(path.read_text(encoding="utf-8")):
            rows[(row["question"], row["passage"])] = row
    return rows


def flow_list(key: str, ids: list[str]) -> list[str]:
    """`    key:` then a flow list wrapped like the existing `irrelevant` lists."""
    lines, current = [f"    {key}:"], "      ["
    for i, passage in enumerate(ids):
        item = passage + (", " if i < len(ids) - 1 else "]")
        if len(current) + len(item) > WIDTH:
            lines.append(current.rstrip())
            current = "       "
        current += item
    lines.append(current)
    return lines


def plan(chunks_dir: Path) -> tuple[dict[str, dict], Counter]:
    """question id -> {"passages": [lines], "irrelevant": [ids], "irrelevant_by_agent": [ids]}."""
    questions = {q.id: q for q in load_questions(QUESTIONS_PATH, chunks_dir, agent_grades=False)}
    raw = {row["id"]: row for row in yaml.safe_load(QUESTIONS_PATH.read_text())["questions"]}
    agent = load_agent_rows()
    user = {**load_blind_grades(), **load_blind_grades(TARGETED_FILE)}

    def chunk(passage: str) -> str:
        return resolve_chunk_id(parse_passage_id(passage).work_id, passage, chunks_dir)

    # Per question and chunk, the passage to write; two paragraphs of a chunk keep the higher grade.
    stats: Counter = Counter()
    chosen: dict[str, dict[str, tuple[str, int, dict]]] = {}
    for (question_id, passage), row in agent.items():
        item = questions[question_id]
        chunk_id = chunk(passage)
        if chunk_id in item.grades or chunk_id in item.irrelevant:
            stats["already judged in questions.yaml"] += 1
            continue
        by_user = (question_id, passage) in user
        grade = user[(question_id, passage)] if by_user else row["grade"]
        stats[f"{'user' if by_user else 'agent'} grade {grade}"] += 1
        previous = chosen.setdefault(question_id, {}).get(chunk_id)
        if previous is None or grade > previous[1]:
            chosen[question_id][chunk_id] = (passage, grade, {"by_user": by_user, **row})

    out: dict[str, dict] = {}
    for question_id, by_chunk in chosen.items():
        present = {p["id"] for p in raw[question_id]["passages"]}
        present |= set(raw[question_id].get("irrelevant", []))
        present |= set(raw[question_id].get("irrelevant_by_agent", []))
        additions = {"passages": [], "irrelevant": [], "irrelevant_by_agent": []}
        for passage, grade, row in sorted(by_chunk.values()):
            if passage in present:
                continue
            if grade == 0:
                key = "irrelevant" if row["by_user"] else "irrelevant_by_agent"
                additions[key].append(passage)
                continue
            if not raw[question_id]["passages"] and raw[question_id]["ground_truth"] == "none":
                stats["positive grade on a sans_reponse question, skipped"] += 1
                continue
            extra = "" if row["by_user"] else ", by: agent"
            if not row["by_user"] and row.get("doubtful"):
                extra += ", doubtful: true"
            additions["passages"].append(f"      - {{id: {passage}, grade: {grade}{extra}}}")
        if any(additions.values()):
            out[question_id] = additions
    return out, stats


def rewrite(text: str, additions: dict[str, dict]) -> str:
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith("  - id: Q")]
    ends = [*starts[1:], len(lines)]
    blocks = list(zip(starts, ends, strict=True))
    result: list[str] = lines[: starts[0]]
    for start, end in blocks:
        block = lines[start:end]
        question_id = block[0].split(":", 1)[1].strip()
        todo = additions.get(question_id)
        if todo:
            block = insert(block, todo)
        result += block
    return "\n".join(result) + "\n"


def key_end(block: list[str], key: str) -> int | None:
    """Index just after the `    key:` entry (its continuation lines included)."""
    for i, line in enumerate(block):
        if line.startswith(f"    {key}:"):
            j = i + 1
            while j < len(block) and block[j].startswith("      "):
                j += 1
            return j
    return None


def merge_flow(block: list[str], key: str, ids: list[str]) -> list[str]:
    for i, line in enumerate(block):
        if line.startswith(f"    {key}:"):
            end = key_end(block, key)
            existing = yaml.safe_load("\n".join(block[i:end]).strip())[key] or []
            return block[:i] + flow_list(key, existing + ids) + block[end:]
    after = key_end(block, "irrelevant") or key_end(block, "passages")
    return block[:after] + flow_list(key, ids) + block[after:]


def insert(block: list[str], todo: dict) -> list[str]:
    if todo["passages"]:
        end = key_end(block, "passages")
        block = block[:end] + todo["passages"] + block[end:]
    for key in ("irrelevant", "irrelevant_by_agent"):
        if todo[key]:
            block = merge_flow(block, key, todo[key])
    return block


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--chunks-dir", type=Path, default=CHUNKS_DIR)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    additions, stats = plan(args.chunks_dir)
    for name, count in sorted(stats.items()):
        print(f"{name}: {count}")
    lines = sum(len(v) for todo in additions.values() for v in todo.values())
    print(f"{lines} entries to write in {len(additions)} questions")
    if not args.dry_run:
        text = rewrite(QUESTIONS_PATH.read_text(encoding="utf-8"), additions)
        QUESTIONS_PATH.write_text(text, encoding="utf-8")
        load_questions(QUESTIONS_PATH, args.chunks_dir)  # fails loudly if the file is now invalid
        print(f"{QUESTIONS_PATH} updated and valid")


if __name__ == "__main__":
    main()
