"""Spike S9, rerun: neutral names for the 18 pages, then the report (plan: eval/s9/rerun_plan.md).

uv run python -m eval.s9.rerun blind
uv run python -m eval.s9.rerun report
"""

from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter, defaultdict

import yaml

from eval.s9.blind import control
from eval.s9.corpus import S9
from eval.s9.links import pool

KEY = S9 / "rerun_key.yaml"
BLIND = S9 / "rerun_blind"
RUNS = [f"{q}-{c}-{r}" for q in ("C02", "C10") for c in (1, 2, 3) for r in (1, 2, 3)]
CALLS = S9.parents[1] / "data" / "s9_agent_calls.jsonl"


def page(run: str) -> str:
    return (S9 / "answers" / f"{run}.md").read_text(encoding="utf-8")


def blind() -> None:
    for run in RUNS:
        control(run, page(run))
    if KEY.exists():
        raise SystemExit("rerun_key.yaml exists, pages not drawn again")
    BLIND.mkdir(exist_ok=True)
    key = {}
    for q in ("C02", "C10"):
        runs = [r for r in RUNS if r.startswith(q)]
        random.SystemRandom().shuffle(runs)
        for i, run in enumerate(runs, 1):
            key[f"{q}_{i}"] = run
            (BLIND / f"{q}_{i}.md").write_text(page(run), encoding="utf-8")
    KEY.write_text(yaml.safe_dump(key, sort_keys=False), encoding="utf-8")


def report() -> None:
    key = yaml.safe_load(KEY.read_text(encoding="utf-8"))
    ratings = defaultdict(list)
    for path in sorted(S9.glob("rerun_ratings_*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            x = json.loads(line)
            ratings[x["feature"], key[x["page"]]].append(x["verdict"])
    for feature in sorted({f for f, _ in ratings}):
        print(feature)
        for c in "123":
            cells = {r: v for (f, r), v in ratings.items() if f == feature and r[4] == c}
            print(f"  condition {c}:", {r: cells[r] for r in sorted(cells)})
    calls = [json.loads(x) for x in CALLS.read_text(encoding="utf-8").splitlines()]
    cited = {run: set(re.findall(r"\[(bergson_\w+)\]", page(run))) for run in RUNS}
    for run in RUNS:
        mine = [c for c in calls if c["run"] == run]
        found = {i for c in mine if c["tool"] == "search" for i in c["ids"]}
        n = Counter(c["tool"] for c in mine)
        outside = len(cited[run] - set(pool()))
        print(run, dict(n), "cited", len(cited[run]), "outside pool", outside)
        print("   never from search:", sorted(cited[run] - found))
    for q in ("C02", "C10"):
        for c in "123":
            same = [cited[f"{q}-{c}-{r}"] for r in (1, 2, 3)]
            print(q, c, "in all three repeats:", len(set.intersection(*same)),
                  "in at least one:", len(set.union(*same)))  # fmt: skip


if __name__ == "__main__":
    {"blind": blind, "report": report}[sys.argv[1]]()
