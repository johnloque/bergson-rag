"""Spike S9: passages, lemmas and sentences of the pilot (brain: exp-s9-graph-queries)."""

from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
S9 = ROOT / "eval" / "s9"
PROCESSED = ROOT / "data" / "processed"
WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[«\"A-ZÀ-Ý])")
# One node per word family, the same for both conditions: nouns and adjectives of the questions.
VARIANTS = {
    "virtualité": "virtuel", "virtuellement": "virtuel", "possibilité": "possible",
    "actualité": "actuel", "réalité": "réel", "automatique": "automatisme",
    "automate": "automatisme", "automatiquement": "automatisme", "raide": "raideur",
    "mécaniquement": "mécanique", "obligatoire": "obligation", "libre": "liberté",
}  # fmt: skip


@cache
def passages() -> dict[str, str]:
    """Text of every passage, in corpus order."""
    return {
        p["paragraph_id"]: p["text"]
        for path in sorted((PROCESSED / "paragraphs").glob("*.json"))
        for p in json.loads(path.read_text(encoding="utf-8"))
    }


@cache
def tokens() -> dict[str, list[dict]]:
    """spaCy tokens of every chunk, by section."""
    out = defaultdict(list)
    for path in sorted((PROCESSED / "lemmas").glob("*.json")):
        for chunk in json.loads(path.read_text(encoding="utf-8")):
            out[chunk["chunk_id"].rsplit("_", 1)[0]] += chunk["tokens"]
    return dict(out)


@cache
def lemma_table() -> dict[str, tuple[str, str]]:
    """Form -> its most frequent (lemma, part of speech): spaCy errs on isolated tokens."""
    seen = defaultdict(Counter)
    for section in tokens().values():
        for t in section:
            seen[t["text"].casefold()][t["lemma"].casefold(), t["pos"]] += 1
    return {form: counts.most_common(1)[0][0] for form, counts in seen.items()}


def lemma(form: str) -> tuple[str, str]:
    form = form.casefold()
    found, pos = lemma_table().get(form, (form, "X"))
    return VARIANTS.get(found, VARIANTS.get(form, found)), pos


def content_lemmas(text: str) -> list[str]:
    """Lemmas of the words that carry sense, in order."""
    pairs = [lemma(w) for w in WORD.findall(text)]
    kept = {"NOUN", "ADJ", "VERB", "PROPN", "ADV", "X"}
    return [x for x, pos in pairs if pos in kept and len(x) > 1]


def sentences(text: str) -> list[str]:
    return SENTENCE_END.split(text)


def work(passage: str) -> str:
    return "_".join(passage.split("_")[1:3])


def neighbours(passage: str) -> tuple[str | None, str | None]:
    """Previous and next passage of the same section."""
    ids = list(passages())
    i = ids.index(passage)
    section = passage.rsplit("_", 1)[0]
    return tuple(
        ids[j] if 0 <= j < len(ids) and ids[j].rsplit("_", 1)[0] == section else None
        for j in (i - 1, i + 1)
    )
