"""Pick the agent grades that weigh most on a fragile conclusion, for a blind review by the user.

dec-sampled-blind-review, step 5. A grade weighs by how much the per-question difference between two
configurations (nDCG@10 and MRR@10) would move if the user graded the passage otherwise, weighted by
how often the blind review saw the agent's grade change that way. Only passages in the top 10 of
either configuration can weigh. Writes a blind sheet in the format of judgments_blind1.md, without
the agent's grade, the configuration or the rank.

Usage:
    uv run --group eval python -m eval.scripts.pick_fragile_passages --replay-id 20261207T151139Z \\
        --baseline hybrid --treatment hybrid_rerank --count 20 --out eval/judgments_blind2.md
"""

from __future__ import annotations

import argparse
import json
import random
import textwrap
from pathlib import Path

import numpy as np
import yaml

from eval.scripts.question_set import CHUNKS_DIR, QUESTIONS_PATH, load_questions
from eval.scripts.run_replay import DEFAULT_DB, score_rankings
from eval.scripts.simulate_judgments import (
    GRADES,
    PRIOR,
    blind_counts,
    load_agent_grades,
    load_blind_grades,
    load_rankings,
    with_grades,
)
from src.ids import parse_passage_id
from src.paragraph_chunk_map import resolve_chunk_id

METRICS = ("nDCG@10", "MRR@10")
SEED = 42


def paragraph_text(paragraph_id: str, chunks_dir: Path) -> str:
    work_id = parse_passage_id(paragraph_id).work_id
    paragraphs_dir = chunks_dir.parent / "paragraphs"
    for record in json.loads((paragraphs_dir / f"{work_id}.json").read_text(encoding="utf-8")):
        if record["paragraph_id"] == paragraph_id:
            return record["text"]
    raise KeyError(paragraph_id)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--replay-id", required=True)
    parser.add_argument("--baseline", default="hybrid")
    parser.add_argument("--treatment", default="hybrid_rerank")
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--chunks-dir", type=Path, default=CHUNKS_DIR)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--label", default="C", help="prefix of the sheet's entry numbers")
    args = parser.parse_args()

    user_only = load_questions(QUESTIONS_PATH, args.chunks_dir, agent_grades=False)
    items = {item.id: item for item in user_only}
    rankings = load_rankings(args.db, args.replay_id)
    agent, blind = load_agent_grades(), load_blind_grades()
    counts = blind_counts(agent, blind) + PRIOR
    change = counts / counts.sum(axis=1, keepdims=True)  # mean P(user grade | agent grade)

    def chunk(key):
        return resolve_chunk_id(parse_passage_id(key[1]).work_id, key[1], args.chunks_dir)

    # Every agent grade the user has not given, by question: the state the replay is scored with.
    free = {
        key: grade
        for key, grade in agent.items()
        if key not in blind
        and chunk(key) not in items[key[0]].grades
        and chunk(key) not in items[key[0]].irrelevant
    }
    current = {k: v for k, v in agent.items() if chunk(k) not in items[k[0]].grades}
    current.update(blind)

    def gap(question_id: str, grades: dict) -> np.ndarray:
        extra = {chunk(k): g for k, g in grades.items() if k[0] == question_id}
        item = with_grades(items[question_id], extra)
        configs = {name: rankings[name] for name in (args.baseline, args.treatment)}
        scores = score_rankings([item], configs)
        return np.array(
            [scores[args.treatment][m][0] - scores[args.baseline][m][0] for m in METRICS]
        )

    weights = []
    for key, grade in free.items():
        question_id = key[0]
        top = set(rankings[args.baseline][question_id]) | set(rankings[args.treatment][question_id])
        if not items[question_id].answerable or chunk(key) not in top:
            continue
        base = gap(question_id, current)
        weight = sum(
            change[grade, other] * np.abs(gap(question_id, {**current, key: other}) - base).sum()
            for other in GRADES
            if other != grade
        )
        weights.append((weight, key))
    weights.sort(reverse=True)
    picked = [key for weight, key in weights[: args.count] if weight > 0]
    total = sum(w for w, _ in weights)
    share = sum(w for w, _ in weights[: len(picked)]) / total if total else 0.0
    print(
        f"{len(weights)} weighing grades; the {len(picked)} picked carry {share:.0%} of the weight"
    )
    cumulative = np.cumsum([w for w, _ in weights]) / total if total else []
    for n in (10, 20, 30, 40, 60):
        if n <= len(weights):
            print(f"  top {n}: {cumulative[n - 1]:.0%}")

    rows = {
        r["id"]: r for r in yaml.safe_load(QUESTIONS_PATH.read_text(encoding="utf-8"))["questions"]
    }
    by_question: dict[str, list[str]] = {}
    for question_id, paragraph_id in picked:
        by_question.setdefault(question_id, []).append(paragraph_id)
    order = list(by_question)
    random.Random(SEED).shuffle(order)

    lines = [
        "# Passages à juger à l'aveugle (2)",
        "",
        f"{len(picked)} passages choisis parce que leur note pèse le plus sur une conclusion"
        " fragile. Cette fiche ne contient aucune note de l'agent ; ne pas ouvrir"
        " `judgments_batch2.*` ni `judgments_batch3.yaml` avant d'avoir fini.",
        "",
        "- **2** : répond à la question, même en une seule phrase d'un passage qui parle d'autre"
        " chose, ou donne clairement le rôle de la notion à définir.",
        "- **1** : donne une autre réponse vraie que celle attendue, emploie ou approche la notion,"
        " ou énonce la thèse sans l'image demandée.",
        "- **0** : ne partage que le thème ou le vocabulaire.",
        "",
        "Écrire la note entre les crochets sous chaque passage, par exemple `[2]`, puis enregistrer"
        " le fichier.",
        "Un commentaire peut suivre sur la même ligne. Pour passer au champ suivant :"
        " rechercher `[ ]`.",
        "",
    ]
    number = 0
    for question_id in order:
        row = rows[question_id]
        lines += [
            f"## {row['question']}",
            "",
            f"*{question_id}.* Réponse attendue : {row['answer']}",
            "",
        ]
        for paragraph_id in sorted(by_question[question_id]):
            number += 1
            label = f"{args.label}{number}"
            text = textwrap.wrap(paragraph_text(paragraph_id, args.chunks_dir), width=98)
            lines += [f"### {label} ({paragraph_id})", "", *[f"> {t}" for t in text], ""]
            lines += [f"**NOTE {label} :** [ ]", "", "---", ""]
    args.out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Written to {args.out}")


if __name__ == "__main__":
    main()
