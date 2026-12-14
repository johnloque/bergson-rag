"""Tests for eval/scripts/simulate_judgments.py: blind file parsing and grade merging."""

from __future__ import annotations

import numpy as np

from eval.scripts.question_set import Question
from eval.scripts.simulate_judgments import (
    blind_counts,
    load_blind_grades,
    permutation_p,
    with_grades,
)

BLIND = """## Question
*Q021.* Réponse attendue : ...
### B1 (1896_MM_p18)
> text
**NOTE B1 :** [1] un commentaire
### B2 (1934_PM_p298)
**NOTE B2 :** [ ]
*Q010.* Réponse attendue : ...
### B3 (1907_EC_p1)
**NOTE B3 :** [2]
"""


def test_only_graded_blind_entries_are_read(tmp_path):
    path = tmp_path / "blind.md"
    path.write_text(BLIND, encoding="utf-8")
    grades = load_blind_grades(path)
    assert grades == {("Q021", "1896_MM_p18"): 1, ("Q010", "1907_EC_p1"): 2}
    agent = {("Q021", "1896_MM_p18"): 0, ("Q010", "1907_EC_p1"): 2}
    assert blind_counts(agent, grades).tolist() == [[0, 1, 0], [0, 0, 0], [0, 0, 1]]


def test_agent_grades_never_override_a_user_grade():
    item = Question(
        id="Q1", type="semantique", query="q", grades={"c1": 2}, irrelevant=frozenset({"c9"})
    )
    merged = with_grades(item, {"c1": 0, "c2": 1, "c3": 0, "c9": 2})
    assert merged.grades == {"c1": 2, "c2": 1}
    assert merged.irrelevant == frozenset({"c3", "c9"})


def test_permutation_p_separates_a_clear_effect_from_none():
    rng = np.random.default_rng(0)
    assert permutation_p(np.zeros(10), rng) == 1.0
    assert permutation_p(np.full(12, 0.5), rng) < 0.01
