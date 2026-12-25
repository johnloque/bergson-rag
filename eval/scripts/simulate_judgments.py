"""Test the replay's conclusions against the agent's grading errors.

dec-sampled-blind-review, step 4.

Usage:
    uv run --group eval python -m eval.scripts.simulate_judgments --replay-id 20261207T151139Z

Each agent grade the user did not review is redrawn from the user's blind grades of passages the
agent had given the same grade: P(user grade | agent grade). The probabilities are themselves
drawn from a Dirichlet over the blind counts plus 0.5, so that a sample of 20 does not pass for
certainty (an error never seen, such as 0 against 2, keeps a small chance). Grades the user gave
(questions.yaml, blind review) stay fixed. The stored rankings are rescored on every draw; nothing
is searched again.

A conclusion is a comparison of the replay on one metric: significant (p < 0.05) in a direction, or
not significant. A draw upholds the first if the difference is significant in the same direction,
the second if it stays not significant. A conclusion is robust if it holds in at least 95% of the
draws.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import Counter
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import yaml

from eval.scripts.question_set import CHUNKS_DIR, QUESTIONS_PATH, Question, load_questions
from eval.scripts.run_replay import (
    COMPARED_METRICS,
    COMPARISONS,
    DEFAULT_DB,
    RESULTS_DIR,
    score_rankings,
)
from src.ids import parse_passage_id
from src.paragraph_chunk_map import resolve_chunk_id

EVAL_DIR = QUESTIONS_PATH.parent
AGENT_FILES = (EVAL_DIR / "judgments_batch2.yaml", EVAL_DIR / "judgments_batch3.yaml")
BLIND_FILE = EVAL_DIR / "judgments_blind1.md"
# Passages picked for their weight on a fragile conclusion (step 5): fixed, never used to estimate
# the error rate, since the pick is not random.
TARGETED_FILE = EVAL_DIR / "judgments_blind2.md"
GRADES = (0, 1, 2)
PRIOR = 0.5
ALPHA = 0.05
ROBUST = 0.95
N_PERMUTATIONS = 1999
SEED = 42

Key = tuple[str, str]  # (question id, paragraph id)


def load_agent_grades() -> dict[Key, int]:
    grades = {}
    for path in AGENT_FILES:
        for row in yaml.safe_load(path.read_text(encoding="utf-8")):
            grades[(row["question"], row["passage"])] = row["grade"]
    return grades


def load_blind_grades(path: Path = BLIND_FILE) -> dict[Key, int]:
    """(question, passage) -> the user's grade, for the graded entries of the blind file."""
    grades, question, passage = {}, None, None
    for line in path.read_text(encoding="utf-8").splitlines():
        if match := re.match(r"\*(Q\d+)\.\*", line):
            question = match.group(1)
        elif match := re.match(r"### [A-Z]\d+ \((\S+)\)", line):
            passage = match.group(1)
        elif match := re.match(r"\*\*NOTE [A-Z]\d+ :\*\* \[([0-2]?)\s*\]", line):
            if match.group(1):
                grades[(question, passage)] = int(match.group(1))
    return grades


def blind_counts(agent: dict[Key, int], blind: dict[Key, int]) -> np.ndarray:
    """counts[agent grade, user grade] over the blind sample."""
    counts = np.zeros((3, 3))
    for key, user_grade in blind.items():
        counts[agent[key], user_grade] += 1
    return counts


def load_rankings(db: Path, replay_id: str) -> dict[str, dict[str, list[str]]]:
    connection = sqlite3.connect(db)
    try:
        rows = connection.execute(
            "SELECT r.config_name, i.question_id, i.retrieved_json FROM eval_items i "
            "JOIN eval_runs r USING (run_id) WHERE r.replay_id = ?",
            (replay_id,),
        ).fetchall()
    finally:
        connection.close()
    if not rows:
        raise SystemExit(f"no replay {replay_id} in {db}")
    rankings: dict[str, dict[str, list[str]]] = {}
    for config, question_id, retrieved in rows:
        rankings.setdefault(config, {})[question_id] = json.loads(retrieved)
    return rankings


def with_grades(item: Question, extra: dict[str, int]) -> Question:
    """`item` with the agent's grades (chunk id -> grade) added for the chunks the user has not
    graded; grade 0 goes to `irrelevant`."""
    grades = dict(item.grades)
    irrelevant = set(item.irrelevant)
    for chunk_id, grade in extra.items():
        if chunk_id in item.grades or chunk_id in item.irrelevant:
            continue
        if grade:
            grades[chunk_id] = max(grade, grades.get(chunk_id, 0))
        else:
            irrelevant.add(chunk_id)
    return replace(item, grades=grades, irrelevant=frozenset(irrelevant - set(grades)))


def permutation_p(diff: np.ndarray, rng: np.random.Generator) -> float:
    """Two-sided paired sign-flip test of the mean difference, as stats.compare_paired."""
    if not diff.any():
        return 1.0
    signs = rng.choice((-1.0, 1.0), size=(N_PERMUTATIONS, len(diff)))
    null = np.abs((signs * diff).mean(axis=1))
    return float((1 + (null >= abs(diff.mean()) - 1e-12).sum()) / (N_PERMUTATIONS + 1))


def conclusions(
    items: list[Question], rankings, rng
) -> dict[tuple[str, str, str], tuple[float, float]]:
    """(baseline, treatment, metric) -> (mean difference, p)."""
    answerable = [item for item in items if item.answerable]
    scores = score_rankings(answerable, rankings)
    result = {}
    for baseline, treatment in COMPARISONS:
        for metric in COMPARED_METRICS:
            diff = np.asarray(scores[treatment][metric]) - np.asarray(scores[baseline][metric])
            result[(baseline, treatment, metric)] = (float(diff.mean()), permutation_p(diff, rng))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--replay-id", required=True)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--chunks-dir", type=Path, default=CHUNKS_DIR)
    parser.add_argument("--draws", type=int, default=1000)
    parser.add_argument("--prior", type=float, default=PRIOR, help="Dirichlet prior per cell")
    args = parser.parse_args()

    items = load_questions(QUESTIONS_PATH, args.chunks_dir, agent_grades=False)
    by_id = {item.id: item for item in items}
    rankings = load_rankings(args.db, args.replay_id)
    agent, blind = load_agent_grades(), load_blind_grades()
    counts = blind_counts(agent, blind)
    targeted = load_blind_grades(TARGETED_FILE) if TARGETED_FILE.exists() else {}

    chunk_of = {
        key: resolve_chunk_id(parse_passage_id(key[1]).work_id, key[1], args.chunks_dir)
        for key in agent
    }
    chunk = chunk_of.__getitem__

    # Agent grades for passages the user has not graded in questions.yaml.
    free: dict[Key, int] = {}
    for key, grade in agent.items():
        item = by_id[key[0]]
        if chunk(key) not in item.grades and chunk(key) not in item.irrelevant:
            free[key] = grade
    user = {**blind, **targeted}
    reviewed = {key: user[key] for key in free if key in user}
    redrawn = [key for key in free if key not in user]
    agent_grades = np.array([free[key] for key in redrawn])

    def items_with(drawn: dict[Key, int]) -> list[Question]:
        extra: dict[str, dict[str, int]] = {}
        for key, grade in drawn.items():
            extra.setdefault(key[0], {})[chunk(key)] = grade
        return [with_grades(item, extra.get(item.id, {})) for item in items]

    rng = np.random.default_rng(SEED)
    base = conclusions(items_with({**free, **reviewed}), rankings, rng)
    holds = Counter()
    same_direction = Counter()
    for _ in range(args.draws):
        transition = np.stack(
            [
                rng.dirichlet(counts[g] + args.prior) if args.prior else counts[g] / counts[g].sum()
                for g in GRADES
            ]
        )
        drawn = {
            key: int(rng.choice(GRADES, p=transition[g]))
            for key, g in zip(redrawn, agent_grades, strict=True)
        }
        result = conclusions(items_with({**drawn, **reviewed}), rankings, rng)
        for name, (diff, p) in result.items():
            base_diff, base_p = base[name]
            direction = bool(np.sign(diff) == np.sign(base_diff))
            same_direction[name] += direction
            # A significant difference must keep its direction; a non-significant one only has to
            # stay non-significant.
            holds[name] += (p < ALPHA and direction) if base_p < ALPHA else p >= ALPHA

    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = [
        f"# Robustness of the replay conclusions to the agent's grading errors ({stamp})",
        "",
        f"Replay `{args.replay_id}`, {args.draws} draws (seed {SEED}), {len(redrawn)} agent grades",
        f"redrawn, {len(reviewed)} fixed by the user's blind reviews (random and targeted). Blind",
        "counts from the random review only, agent grade",
        f"(rows) against user grade (columns 0, 1, 2), plus a Dirichlet prior of {args.prior}:",
        "",
        *[f"- agent {g}: {counts[g].astype(int).tolist()}" for g in GRADES],
        "",
        "| comparison | metric | difference | p | conclusion | same direction | holds |",
        "|---|---|---|---|---|---|---|",
    ]
    for (baseline, treatment, metric), (diff, p) in base.items():
        name = (baseline, treatment, metric)
        verdict = "better" if diff > 0 else "worse" if diff < 0 else "equal"
        claim = f"{verdict}, {'significant' if p < ALPHA else 'not significant'}"
        share = holds[name] / args.draws
        lines.append(
            f"| {treatment} vs {baseline} | {metric} | {diff:+.3f} | {p:.3f} | {claim} | "
            f"{same_direction[name] / args.draws:.0%} | {share:.0%}"
            f"{' robust' if share >= ROBUST else ''} |"
        )
    report = "\n".join(lines) + "\n"
    out = RESULTS_DIR / f"simulate_judgments_{stamp}.md"
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"Written to {out}")


if __name__ == "__main__":
    main()
