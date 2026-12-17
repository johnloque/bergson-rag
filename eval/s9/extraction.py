"""Spike S9, step 2: check one extraction file, then merge the two independent runs.

uv run python -m eval.s9.extraction check a C01
uv run python -m eval.s9.extraction merge
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter

from eval.s9.corpus import S9, passages

sys.path.insert(0, str(S9.parent / "s4"))
from merge_runs import key  # noqa: E402
from review import check  # noqa: E402

QUESTIONS = ("C01", "C02", "C10")


def read(run: str, question: str) -> list[dict]:
    raw = (S9 / f"run-pilot-{run}" / f"{question}.jsonl").read_text(encoding="utf-8")
    return [json.loads(x) for x in raw.splitlines() if x.strip()]


def keyed(lines: list[dict]) -> dict[tuple, dict]:
    """Lines by key. A passage may define a term twice or state a pair in two voices: the second
    line with the same key gets rank 1, and so on."""
    out, rank = {}, Counter()
    for line in lines:
        k = key(line)
        out[(*k, rank[k])] = line
        rank[k] += 1
    return out


def expected(question: str) -> list[str]:
    text = (S9 / f"input_{question}.md").read_text(encoding="utf-8")
    return re.findall(r"^## (\S+)", text, re.M)


def check_file(run: str, question: str) -> int:
    lines, ids, invalid, seen = read(run, question), expected(question), 0, set()
    for i, line in enumerate(lines, 1):
        problems = check(line, passages())
        if line["passage"] not in ids:
            problems.append("passage not in the input")
        same = (key(line), line["quote"], line["locuteur"])
        if same in seen:
            problems.append("duplicate line")
        seen.add(same)
        if problems:
            invalid += 1
            print(f"line {i}: {'; '.join(problems)}")
    empty = [p for p in ids if p not in {x["passage"] for x in lines}]
    print(f"{len(lines)} lines, {invalid} invalid; {len(empty)} of {len(ids)} passages empty")
    return invalid


def merge() -> None:
    merged = []
    for question in QUESTIONS:
        a, b = (keyed(read(run, question)) for run in "ab")
        both = a.keys() & b.keys()
        attested = sum(bool(a[k]["indice"] and b[k]["indice"]) for k in both)
        print(f"{question}: {len(a)} and {len(b)} lines, {len(both)} common, "
              f"{attested} cued; agreement {2 * len(both) / (len(a) + len(b)):.2f}")  # fmt: skip
        print("  common", dict(Counter(f"{k[1]}/{k[2]}" for k in both)))
        for k in sorted(a.keys() | b.keys(), key=str):
            runs = [r for r, found in (("a", a), ("b", b)) if k in found]
            line = a.get(k) or b[k]
            if len(runs) == 2 and not (a[k]["indice"] and b[k]["indice"]):
                line = {**line, "indice": None}
            merged.append({**line, "run": "pilot", "runs": runs})
    (S9 / "run-pilot").mkdir(exist_ok=True)
    (S9 / "run-pilot" / "evidence.jsonl").write_text(
        "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in merged), encoding="utf-8"
    )


if __name__ == "__main__":
    if sys.argv[1] == "merge":
        merge()
    else:
        sys.exit(check_file(*sys.argv[2:4]) > 0)
