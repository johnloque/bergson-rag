"""Spike S4: precision of a reviewed run, from eval/s4/verdicts_<run>.jsonl.

That file keeps the user's verdicts and notes; the review sheets hold whole passages and stay local.
`line` is the rank of the line in the run's evidence. A line counts as right when its verdict starts
with `ok`; any other verdict is wrong, an empty one is left out.

    uv run python eval/s4/score.py claude-3
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from math import sqrt

from review import S4


def wilson(right: int, total: int, z: float = 1.96) -> tuple[float, float]:
    p = right / total
    centre = p + z * z / (2 * total)
    margin = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return tuple((centre + sign * margin) / (1 + z * z / total) for sign in (-1, 1))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    args = parser.parse_args()
    reviewed = (S4 / f"verdicts_{args.run}.jsonl").read_text(encoding="utf-8")
    verdicts = [x["verdict"] for row in reviewed.splitlines() for x in json.loads(row)["verdicts"]]
    raw = (S4 / f"run-{args.run}" / "evidence.jsonl").read_text(encoding="utf-8")
    lines = [json.loads(x) for x in raw.splitlines()]
    assert len(verdicts) == len(lines), "the verdicts and the run have different lines"
    groups: dict[str, list[bool]] = defaultdict(list)
    for number, (line, verdict) in enumerate(zip(lines, verdicts, strict=True), 1):
        if not verdict.strip():
            print(f"{number}: no verdict")
            continue
        right = verdict.strip().lower().startswith("ok")
        if not right:
            print(f"{number}: {line['relation']}/{line['mode']}: {verdict}")
        found_by = "found by both runs" if len(line.get("runs", [])) > 1 else "found by one run"
        for group in ("all", found_by, f"{line['relation']}/{line['mode']}"):
            groups[group].append(right)
    for group, marks in groups.items():
        low, high = wilson(sum(marks), len(marks))
        share = sum(marks) / len(marks)
        print(f"{group}: {sum(marks)}/{len(marks)} = {share:.2f} [{low:.2f}, {high:.2f}]")


if __name__ == "__main__":
    main()
