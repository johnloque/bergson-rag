"""Spike S4: draw the 40 passages to extract (5 per work, seeded), excluding the passages the
annotation guide uses as examples, plus the polarity trap of audit 02 (ES p. 117), which is in the
guide but required by the spike. Writes eval/s4/passages.yaml in review order: works interleaved,
so any prefix spans several works."""

from __future__ import annotations

import json
import random
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
PARAGRAPHS = ROOT / "data" / "processed" / "paragraphs"
GUIDE = ROOT / "knowledge" / "bergson" / "annotation_guide.yaml"
OUT = ROOT / "eval" / "s4" / "passages.yaml"
SEED = 20261214
PER_WORK = 5
MIN_CHARS, MAX_CHARS = 400, 1600
TRAP = "bergson_1919_ES_s5_p1"


def guide_passages() -> set[str]:
    guide = yaml.safe_load(GUIDE.read_text(encoding="utf-8"))
    found = set()
    for kind in ("types", "relations"):
        for entry in guide[kind].values():
            more = entry.get("examples_more", [])
            for case in [entry["example"], entry.get("counter_example", {}), *more]:
                if "passage" in case:
                    found.add(case["passage"])
    return found


def main() -> None:
    excluded = guide_passages()
    rng = random.Random(SEED)
    per_work = []
    for path in sorted(PARAGRAPHS.glob("*.json")):
        paragraphs = [
            p["paragraph_id"]
            for p in json.loads(path.read_text(encoding="utf-8"))
            if MIN_CHARS <= len(p["text"]) <= MAX_CHARS and p["paragraph_id"] not in excluded
        ]
        per_work.append(rng.sample(paragraphs, PER_WORK))
    order = [TRAP]
    for rank in range(PER_WORK):
        for work in per_work:
            order.append(work[rank])
    order = order[:40]
    data = {"seed": SEED, "trap": TRAP, "passages": order}
    OUT.write_text(yaml.dump(data, sort_keys=False), encoding="utf-8")
    print(len(order), "passages ->", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
