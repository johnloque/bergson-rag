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
    "passages": [{"id": "t_W_A_s1_p1", "grade": 2, "quote": "l'élan vital"}],
}
MULTI = {
    **ANY,
    "type": "multi_oeuvres",
    "ground_truth": "all",
    "expected_works": ["W_A", "W_B"],
    "passages": [{"id": "t_W_A_s1_p1", "grade": 2}, {"id": "t_W_B_s1_p1", "grade": 2}],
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
        chunk = {"chunk_id": f"t_{work}_s1_c1", "paragraph_ids": [f"t_{work}_s1_p1"], "text": text}
        (chunks / f"{work}.json").write_text(json.dumps([chunk]), encoding="utf-8")

    def _load(*rows: dict, agent_grades: bool = True):
        path = tmp_path / "questions.yaml"
        path.write_text(yaml.safe_dump({"questions": list(rows)}), encoding="utf-8")
        return load_questions(path, chunks, agent_grades=agent_grades)

    return _load


def test_valid_questions_resolve_to_chunks(load):
    any_, multi, none = load(ANY, {**MULTI, "id": "Q2"}, {**NONE, "id": "Q3"})
    assert any_.grades == {"t_W_A_s1_c1": 2}
    assert multi.chunks_by_work == {"W_A": {"t_W_A_s1_c1"}, "W_B": {"t_W_B_s1_c1"}}
    assert (any_.answerable, none.answerable) == (True, False)


def test_work_coverage_only_uses_central_passages(load):
    useful = {"id": "t_W_A_s1_p1", "grade": 1}
    with pytest.raises(ValueError, match="expected_works"):
        load({**MULTI, "passages": [useful, {"id": "t_W_B_s1_p1", "grade": 2}]})


def test_judged_irrelevant_is_not_unjudged(load):
    (question,) = load({**ANY, "irrelevant": ["t_W_B_s1_p1"]})
    assert question.grades == {"t_W_A_s1_c1": 2}
    assert question.unjudged(["t_W_A_s1_c1", "t_W_B_s1_c1", "t_W_B_s1_c2"]) == {"t_W_B_s1_c2"}


def test_agent_grades_can_be_left_out(load):
    row = {
        **ANY,
        "passages": [
            {"id": "t_W_A_s1_p1", "grade": 2},
            {"id": "t_W_B_s1_p1", "grade": 1, "by": "agent"},
        ],
    }
    (full,) = load(row)
    assert full.grades == {"t_W_A_s1_c1": 2, "t_W_B_s1_c1": 1}
    (user,) = load(row, agent_grades=False)
    assert user.grades == {"t_W_A_s1_c1": 2}
    (irrelevant,) = load({**ANY, "irrelevant_by_agent": ["t_W_B_s1_p1"]})
    assert irrelevant.irrelevant == {"t_W_B_s1_c1"}
    (none,) = load({**ANY, "irrelevant_by_agent": ["t_W_B_s1_p1"]}, agent_grades=False)
    assert none.irrelevant == frozenset()


@pytest.mark.parametrize(
    ("row", "message"),
    [
        (
            {**ANY, "passages": [{"id": "t_W_A_s1_p1", "grade": 2, "quote": "autre"}]},
            "quote not found",
        ),
        ({**ANY, "passages": []}, "passages are required"),
        ({**ANY, "passages": [{"id": "t_W_A_s1_pXX", "grade": 2}]}, "not a passage_id"),
        ({**ANY, "passages": [{"id": "t_W_A_s1_p1", "grade": 1}]}, "at least one grade 2"),
        ({**ANY, "irrelevant": ["t_W_A_s1_p1"]}, "judged twice"),
        ({**ANY, "type": "multi_oeuvres"}, "does not fit type"),
        ({**MULTI, "expected_works": ["W_A"]}, "expected_works"),
        ({**NONE, "absent": ["kant"]}, "occurs in t_W_B_s1_c1"),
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
