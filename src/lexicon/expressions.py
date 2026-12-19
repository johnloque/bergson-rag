"""The expressions of the corpus: élan vital, libre arbitre, état de conscience.

Computed once at ingestion, from parts of speech: noun + adjective, adjective + noun,
noun + de + noun, with or without an article. An expression is kept when its two words
choose each other (G2) and when it stands by itself, not only inside a longer one
(C-value). It is linked to its head noun and to its modifier: they share a form, which
says nothing of their sense.
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from src.lexicon.build import fingerprint
from src.lexicon.cooccurrence import MIN_G2, g2
from src.lexicon.index import Lexicon, LexiconError

INVENTORY = Path("lexicon") / "expressions.json"
MIN_COUNT = 5
# N noun, A adjective, d the word « de », l the article after it.
# Each with the position of the head and of the modifier.
PATTERNS = {"NA": (0, 1), "AN": (1, 0), "NdN": (0, 2), "NdlN": (0, 3)}
LONGER = ("NAA", "ANA", "NAdN", "ANdN", "NdNA", "NdAN", "NdNdN")
LONGER += ("NAdlN", "ANdlN", "NdlNA", "NdlAN", "NdNdlN", "NdlNdN", "NdlNdlN")
# Tagged as adjectives or nouns (les unes des autres), but they only point or count.
POINTING = set(
    "un autre même tel tout certain nul aucun quelque quel celui seul pareil divers différent "
    "premier second deuxième troisième dernier".split()
)


def extract(lexicon: Lexicon) -> list[dict]:
    """Expressions over the thresholds, strongest G2 first."""
    masks = _masks(lexicon)
    counts = {p: _count(lexicon, masks, p) for p in PATTERNS}
    longer = _inside_longer(lexicon, masks)
    found = []
    for pattern, (head, modifier) in PATTERNS.items():
        rows = counts[pattern]
        total = sum(map(len, rows.values()))
        first, last = Counter(), Counter()
        for key, at in rows.items():
            first[key[0]] += len(at)
            last[key[-1]] += len(at)
        for key, at in rows.items():
            count = len(at)
            if count < MIN_COUNT:
                continue
            around = longer.get((pattern, key), [])
            # Two content words: the length factor log2(2) is 1.
            c_value = count - (sum(around) / len(around) if around else 0)
            strength = float(g2(count, first[key[0]], last[key[-1]], total))
            if strength < MIN_G2 or c_value < MIN_COUNT:
                continue
            words = [str(lexicon.columns["lemmas"][i]) for i in key]
            found.append(
                {
                    "lemmas": words,
                    "form": _form(lexicon, at, len(key)),
                    "pattern": pattern,
                    "head": words[head],
                    "modifier": words[modifier],
                    "count": count,
                    "g2": round(strength, 1),
                    "c_value": round(c_value, 1),
                }
            )
    return sorted(found, key=lambda e: (-e["g2"], e["lemmas"]))


def save(lexicon: Lexicon, processed: Path) -> Path:
    path = processed / INVENTORY
    data = {"fingerprint": fingerprint(lexicon.passages), "expressions": extract(lexicon)}
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def load(lexicon: Lexicon, processed: Path) -> list[dict]:
    path = processed / INVENTORY
    if not path.exists():
        raise LexiconError(f"no inventory at {path}: run scripts/build_lexicon.py")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data["fingerprint"] != fingerprint(lexicon.passages):
        raise LexiconError("the inventory is stale: run scripts/build_lexicon.py")
    return data["expressions"]


def _masks(lexicon: Lexicon) -> dict[str, np.ndarray]:
    lemmas, pos = lexicon.columns["lemmas"], lexicon.columns["poss"][lexicon.columns["pos"]]
    lemma = lexicon.columns["lemma"]
    full = ~np.isin(lemmas, list(POINTING))[lemma]
    return {
        "N": (pos == "NOUN") & full,
        "A": (pos == "ADJ") & full,
        "d": (lemmas == "de")[lemma],
        "l": (lemmas == "le")[lemma] & (pos == "DET"),
    }


def _count(lexicon: Lexicon, masks: dict, pattern: str) -> dict[tuple[int, ...], list[int]]:
    """Lemmas of each sequence that fits the pattern, with the rows where it starts."""
    follows, lemma = lexicon.columns["follows"] == 1, lexicon.columns["lemma"]
    size = max(len(lemma) - len(pattern) + 1, 0)
    keep = np.ones(size, dtype=bool)
    for k, tag in enumerate(pattern):
        keep &= masks[tag][k : k + size]
        if k:
            keep &= follows[k : k + size]
    rows = np.flatnonzero(keep)
    keys = np.stack([lemma[rows + k] for k in range(len(pattern))], axis=1).tolist()
    out = defaultdict(list)
    for key, row in zip(keys, rows.tolist(), strict=True):
        out[tuple(key)].append(row)
    return out


def _inside_longer(lexicon: Lexicon, masks: dict) -> dict[tuple, list[int]]:
    """For each expression, the counts of the longer ones that hold it."""
    out = defaultdict(list)
    for longer in LONGER:
        for key, rows in _count(lexicon, masks, longer).items():
            if len(rows) < MIN_COUNT:
                continue
            for pattern in PATTERNS:
                for k in range(len(longer) - len(pattern) + 1):
                    if longer[k : k + len(pattern)] == pattern:
                        out[pattern, key[k : k + len(pattern)]].append(len(rows))
    return out


def _form(lexicon: Lexicon, rows: list[int], size: int) -> str:
    """The way it is most often written."""
    forms, form = lexicon.columns["forms"], lexicon.columns["form"]
    seen = Counter(" ".join(forms[form[r : r + size]]).replace("' ", "'") for r in rows)
    return seen.most_common(1)[0][0]
