"""Spike S9, steps 6 and 7: check quotes, then give the pages neutral names.

Writes blind/P1..P9.md for the checking agents, blind/compare_<question>.md (conditions 2 and 3 as
pages A and B) for the user, and the key in blind_key.yaml. Never overwrites an existing key.

    uv run python -m eval.s9.blind
"""

from __future__ import annotations

import random
import re

import yaml

from eval.s9.corpus import S9, passages

CLAIM = re.compile(r"«\s*([^»]+?)\s*»[^«\[]*\[(bergson_\w+)\]")
LEAK = re.compile(r"search|links|co-?occurrence|graphe|requête|indice|attest|condition [123]", re.I)
SPACES = re.compile(r"[\s  ]+")


def normal(text: str) -> str:
    return SPACES.sub(" ", text.replace("’", "'")).strip()


def control(name: str, text: str) -> None:
    claims = CLAIM.findall(text)
    ids = re.findall(r"\[(bergson_\w+)\]", text)
    bad = []
    for quote, passage in claims:
        parts = [p for p in re.split(r"\[?(?:…|\.\.\.)\]?", normal(quote)) if p.strip()]
        source = normal(passages().get(passage, ""))
        if not all(p.strip() in source for p in parts):
            bad.append((passage, quote))
    print(f"{name}: {len(ids)} ids, {len(claims)} quotes, not verbatim: {bad}, "
          f"leaks: {LEAK.findall(text)}")  # fmt: skip


def main() -> None:
    key_path = S9 / "blind_key.yaml"
    runs = [f"{q}-{c}" for q in ("C01", "C02", "C10") for c in (1, 2, 3)]
    pages = {run: (S9 / "answers" / f"{run}.md").read_text(encoding="utf-8") for run in runs}
    for run, text in sorted(pages.items()):
        control(run, text)
    if key_path.exists():
        raise SystemExit("blind_key.yaml exists, pages not drawn again")
    draw = random.SystemRandom()
    names = [f"P{i}" for i in range(1, 10)]
    draw.shuffle(names)
    key = {"checker": dict(zip(names, runs, strict=True)), "user": {}}
    for name, run in key["checker"].items():
        (S9 / "blind" / f"{name}.md").write_text(pages[run], encoding="utf-8")
    for q in ("C01", "C02", "C10"):
        pair = [f"{q}-2", f"{q}-3"]
        draw.shuffle(pair)
        key["user"][q] = dict(zip("AB", pair, strict=True))
        title = pages[pair[0]].splitlines()[0]
        bodies = [pages[run].split("\n", 1)[1].strip().replace("\n## ", "\n### ") for run in pair]
        bodies = [re.sub(r"^## ", "### ", b) for b in bodies]
        text = f"{title}\n\n## Page A\n\n{bodies[0]}\n\n---\n\n## Page B\n\n{bodies[1]}\n"
        (S9 / "blind" / f"compare_{q}.md").write_text(text, encoding="utf-8")
    key_path.write_text(yaml.safe_dump(key, sort_keys=False), encoding="utf-8")


if __name__ == "__main__":
    main()
