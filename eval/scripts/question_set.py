"""Loader of the typed question set (eval/questions.yaml).

Ground truth is written as paragraph ids and resolved to the current chunk
ids (src/paragraph_chunk_map.py). Loading fails
on anything that would silently skew the scores: a quote missing from its
paragraph, a passage judged twice, an `absent` string found in the corpus, or expected works that do
not match the central passages.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from src.ids import parse_passage_id
from src.paragraph_chunk_map import resolve_chunk_id

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
QUESTIONS_PATH = REPO_ROOT / "eval" / "questions.yaml"
CHUNKS_DIR = REPO_ROOT / "data" / "processed" / "chunks"

TYPES = (
    "exacte",
    "semantique",
    "terminologique",
    "relationnelle",
    "multi_oeuvres",
    "image",
    "sans_reponse",
)
GROUND_TRUTH_BY_TYPE = {"multi_oeuvres": "all", "sans_reponse": "none"}  # others: any


@dataclass(frozen=True)
class Question:
    id: str
    type: str
    query: str
    style: str = "framed"
    grades: dict[str, int] = field(default_factory=dict)  # chunk id -> 1 or 2
    irrelevant: frozenset[str] = frozenset()  # chunk ids judged 0
    # expected work -> its central chunk ids; only for multi_oeuvres
    chunks_by_work: dict[str, frozenset[str]] = field(default_factory=dict)

    @property
    def answerable(self) -> bool:
        return self.type != "sans_reponse"

    @property
    def central(self) -> frozenset[str]:
        """Grade 2 chunk ids: the only ones that count as found (recall, MRR, work coverage)."""
        return frozenset(chunk_id for chunk_id, grade in self.grades.items() if grade == 2)

    def unjudged(self, chunk_ids: Iterable[str]) -> set[str]:
        return set(chunk_ids) - set(self.grades) - self.irrelevant


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'"))


def load_questions(
    path: Path = QUESTIONS_PATH, chunks_dir: Path = CHUNKS_DIR, agent_grades: bool = True
) -> tuple[Question, ...]:
    """The question set. With `agent_grades=False`, only the user's grades (no `by: agent`, no
    `irrelevant_by_agent`): what the simulation of the agent's errors starts from."""
    texts: dict[str, str] = {}
    for chunk_file in sorted(chunks_dir.glob("*.json")):
        for chunk in json.loads(chunk_file.read_text(encoding="utf-8")):
            texts[chunk["chunk_id"]] = _normalize(chunk["text"])

    rows = yaml.safe_load(path.read_text(encoding="utf-8"))["questions"]
    if not agent_grades:
        rows = [_user_only(row) for row in rows]
    questions = tuple(_parse(row, texts, chunks_dir) for row in rows)
    ids = [question.id for question in questions]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: duplicate question ids")
    return questions


def _user_only(row: dict) -> dict:
    passages = [p for p in row["passages"] if p.get("by") != "agent"]
    return {**row, "passages": passages, "irrelevant_by_agent": []}


def _parse(row: dict, texts: dict[str, str], chunks_dir: Path) -> Question:
    def fail(message: str) -> None:
        raise ValueError(f"question {row['id']}: {message}")

    if row["type"] not in TYPES:
        fail(f"unknown type {row['type']!r}")
    if row["ground_truth"] != GROUND_TRUTH_BY_TYPE.get(row["type"], "any"):
        fail(f"ground_truth {row['ground_truth']!r} does not fit type {row['type']}")
    if (row["ground_truth"] == "none") != (not row["passages"]):
        fail("passages are required, except for sans_reponse")

    grades: dict[str, int] = {}
    by_work: dict[str, set[str]] = {}
    for passage in row["passages"]:
        work_id = parse_passage_id(passage["id"]).work_id
        chunk_id = resolve_chunk_id(work_id, passage["id"], chunks_dir)
        if passage["grade"] not in (1, 2):
            fail(f"grade of {passage['id']} must be 1 or 2")
        if _normalize(passage.get("quote", "")) not in texts[chunk_id]:
            fail(f"quote not found in {passage['id']}")
        # Two paragraphs can share a chunk: keep the higher grade.
        grades[chunk_id] = max(passage["grade"], grades.get(chunk_id, 0))
        if passage["grade"] == 2:
            by_work.setdefault(work_id, set()).add(chunk_id)

    if grades and 2 not in grades.values():
        fail("at least one grade 2 passage is required")
    irrelevant = [
        resolve_chunk_id(parse_passage_id(paragraph_id).work_id, paragraph_id, chunks_dir)
        for paragraph_id in row.get("irrelevant", []) + row.get("irrelevant_by_agent", [])
    ]
    if len(set(irrelevant)) != len(irrelevant) or not grades.keys().isdisjoint(irrelevant):
        fail("a passage is judged twice")

    expected_works = row.get("expected_works", [])
    if row["type"] == "multi_oeuvres":
        if len(expected_works) < 2 or set(expected_works) != set(by_work):
            fail("expected_works must be the 2 or more works of the grade 2 passages")
    for name in row.get("absent", []):
        found = [c for c, text in texts.items() if name.lower() in text.lower()]
        if found:
            fail(f"{name!r} occurs in {', '.join(found)}")

    return Question(
        id=row["id"],
        type=row["type"],
        query=row["question"],
        style=row["style"],
        grades=grades,
        irrelevant=frozenset(irrelevant),
        chunks_by_work={work: frozenset(by_work[work]) for work in expected_works},
    )
