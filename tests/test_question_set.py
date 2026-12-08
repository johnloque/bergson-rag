"""Tests for eval/scripts/question_set.py: validation on a tiny corpus, then
the real question set when data/processed/chunks is built."""

from __future__ import annotations

import json

import pytest
import yaml

from eval.scripts.question_set import CHUNKS_DIR, load_questions

ANY = {
    "id": "Q1",
    "type": "semantique",
    "style": "framed",
    "question": "q",
    "ground_truth": "any",
    "passages": [{"id": "W_A_p1", "grade": 2, "quote": "l'élan vital"}],
}
MULTI = {
    **ANY,
    "type": "multi_oeuvres",
    "ground_truth": "all",
    "expected_works": ["W_A", "W_B"],
    "passages": [{"id": "W_A_p1", "grade": 2}, {"id": "W_B_p1", "grade": 2}],
}
NONE = {
    **ANY,
    "type": "sans_reponse",
    "ground_truth": "none",
    "passages": [],
    "absent": ["Husserl"],
}


@pytest.fixture
def load(tmp_path):
    chunks = tmp_path / "chunks"
    chunks.mkdir()
    for work, text in (("W_A", "Voici l’élan\nvital."), ("W_B", "Kant et le temps.")):
        chunk = {"chunk_id": f"{work}_c1", "paragraph_ids": [f"{work}_p1"], "text": text}
        (chunks / f"{work}.json").write_text(json.dumps([chunk]), encoding="utf-8")

    def _load(*rows: dict):
        path = tmp_path / "questions.yaml"
        path.write_text(yaml.safe_dump({"questions": list(rows)}), encoding="utf-8")
        return load_questions(path, chunks)

    return _load


def test_valid_questions_resolve_to_chunks(load):
    any_, multi, none = load(ANY, {**MULTI, "id": "Q2"}, {**NONE, "id": "Q3"})
    assert any_.grades == {"W_A_c1": 2}
    assert multi.chunks_by_work == {"W_A": {"W_A_c1"}, "W_B": {"W_B_c1"}}
    assert (any_.answerable, none.answerable) == (True, False)


def test_work_coverage_only_uses_central_passages(load):
    useful = {"id": "W_A_p1", "grade": 1}
    with pytest.raises(ValueError, match="expected_works"):
        load({**MULTI, "passages": [useful, {"id": "W_B_p1", "grade": 2}]})


def test_judged_irrelevant_is_not_unjudged(load):
    (question,) = load({**ANY, "irrelevant": ["W_B_p1"]})
    assert question.grades == {"W_A_c1": 2}
    assert question.unjudged(["W_A_c1", "W_B_c1", "W_B_c2"]) == {"W_B_c2"}


@pytest.mark.parametrize(
    ("row", "message"),
    [
        ({**ANY, "passages": [{"id": "W_A_p1", "grade": 2, "quote": "autre"}]}, "quote not found"),
        ({**ANY, "passages": []}, "passages are required"),
        ({**ANY, "passages": [{"id": "W_A_pXX", "grade": 2}]}, "not a paragraph_id"),
        ({**ANY, "passages": [{"id": "W_A_p1", "grade": 1}]}, "at least one grade 2"),
        ({**ANY, "irrelevant": ["W_A_p1"]}, "judged twice"),
        ({**ANY, "type": "multi_oeuvres"}, "does not fit type"),
        ({**MULTI, "expected_works": ["W_A"]}, "expected_works"),
        ({**NONE, "absent": ["kant"]}, "occurs in W_B_c1"),
    ],
)
def test_invalid_questions_are_rejected(load, row, message):
    with pytest.raises(ValueError, match=message):
        load(row)


def test_duplicate_ids_are_rejected(load):
    with pytest.raises(ValueError, match="duplicate"):
        load(ANY, ANY)


@pytest.mark.skipif(not any(CHUNKS_DIR.glob("*.json")), reason="data/processed/chunks not built")
def test_the_real_question_set_is_valid():
    assert len(load_questions()) == 40
