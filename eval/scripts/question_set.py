"""Loader of the typed question set (eval/questions.yaml).

Ground truth is written as paragraph ids and resolved to the current chunk
ids (src/paragraph_chunk_map.py). Loading fails
on anything that would silently skew the scores: a quote missing from its
paragraph, an `absent` string found in the corpus, or expected works that do
not match the central passages.
"""

from __future__ import annotations

import json
import re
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
    # expected work -> its expected chunk ids; only for multi_oeuvres
    chunks_by_work: dict[str, frozenset[str]] = field(default_factory=dict)

    @property
    def answerable(self) -> bool:
        return self.type != "sans_reponse"


def _normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("’", "'"))


def load_questions(
    path: Path = QUESTIONS_PATH, chunks_dir: Path = CHUNKS_DIR
) -> tuple[Question, ...]:
    texts: dict[str, str] = {}
    for chunk_file in sorted(chunks_dir.glob("*.json")):
        for chunk in json.loads(chunk_file.read_text(encoding="utf-8")):
            texts[chunk["chunk_id"]] = _normalize(chunk["text"])

    rows = yaml.safe_load(path.read_text(encoding="utf-8"))["questions"]
    questions = tuple(_parse(row, texts, chunks_dir) for row in rows)
    ids = [question.id for question in questions]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{path}: duplicate question ids")
    return questions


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
    central_works = set()
    for passage in row["passages"]:
        work_id = parse_passage_id(passage["id"]).work_id
        chunk_id = resolve_chunk_id(work_id, passage["id"], chunks_dir)
        if passage["grade"] not in (1, 2):
            fail(f"grade of {passage['id']} must be 1 or 2")
        if _normalize(passage.get("quote", "")) not in texts[chunk_id]:
            fail(f"quote not found in {passage['id']}")
        # Two paragraphs can share a chunk: keep the higher grade.
        grades[chunk_id] = max(passage["grade"], grades.get(chunk_id, 0))
        by_work.setdefault(work_id, set()).add(chunk_id)
        if passage["grade"] == 2:
            central_works.add(work_id)

    expected_works = row.get("expected_works", [])
    if row["type"] == "multi_oeuvres":
        if len(expected_works) < 2 or set(expected_works) != central_works:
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
        chunks_by_work={work: frozenset(by_work[work]) for work in expected_works},
    )
