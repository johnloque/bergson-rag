"""Spike S4: agreement of two extraction runs, and their union as one run to review.

Two lines agree when they have the same passage, relation, mode and ends; a leading article or
preposition does not count, and the ends of `affinite` have no order. The union keeps one line per
agreement, with `runs` naming who found it; the review sheet does not show it.

    uv run python eval/s4/merge_runs.py claude-3a claude-3b claude-3
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter

from review import S4

LEADING = re.compile(r"^(?:(?:dans|le|la|les|un|une|des) |l')+", re.I)


def key(line: dict) -> tuple:
    ends = [
        (x["type"], LEADING.sub("", x.get("words", "")).casefold())
        for x in (line["from"], line["to"])
    ]
    if line["relation"] == "affinite":
        ends.sort()
    return line["passage"], line["relation"], line["mode"], *ends


def read(run: str) -> dict[tuple, dict]:
    raw = (S4 / f"run-{run}" / "evidence.jsonl").read_text(encoding="utf-8")
    lines = [json.loads(x) for x in raw.splitlines()]
    out = {key(x): x for x in lines}
    assert len(out) == len(lines), f"{run}: duplicate lines"
    return out


def main() -> None:
    first, second, merged = sys.argv[1:]
    a, b = read(first), read(second)
    both = a.keys() & b.keys()
    print(f"{first}: {len(a)}, {second}: {len(b)}, common: {len(both)}, union: {len(a | b)}")
    print(f"agreement 2c / (a + b): {2 * len(both) / (len(a) + len(b)):.2f}")
    for name, keys in (("common", both), (first, a.keys() - both), (second, b.keys() - both)):
        print(name, dict(Counter(f"{k[1]}/{k[2]}" for k in keys)))
    pairs = [{(k[0], *k[3:]): k[2] for k in x if k[1] == "affinite"} for x in (a, b)]
    same = pairs[0].keys() & pairs[1].keys()
    differ = [k for k in same if pairs[0][k] != pairs[1][k]]
    print(f"affinite: {len(same)} pairs found by both, {len(differ)} with different modes")
    order = list(dict.fromkeys(k[0] for k in a | b))
    lines = []
    for k, line in sorted((b | a).items(), key=lambda x: (order.index(x[0][0]), str(x[0]))):
        runs = [run for run, found in ((first, a), (second, b)) if k in found]
        lines.append(json.dumps({**line, "run": merged, "runs": runs}, ensure_ascii=False) + "\n")
    (S4 / f"run-{merged}").mkdir(exist_ok=True)
    (S4 / f"run-{merged}" / "evidence.jsonl").write_text("".join(lines), encoding="utf-8")


if __name__ == "__main__":
    main()
