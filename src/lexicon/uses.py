"""In which works does the author use this term? Counts, rates and a few leads."""

from __future__ import annotations

from collections import Counter

import numpy as np
from pydantic import BaseModel, Field

from src.lexicon.index import Lexicon, Occurrences, Term

MAX_LEADS = 24
MAX_FORMS = 12


class Lead(BaseModel):
    passage_id: str
    occurrences: int = Field(description="Of the term, in this passage")
    extract: str = Field(description="A few words around the first one: a lead, not a quote")


class Counted(BaseModel):
    lemma: str
    occurrences: int
    forms: dict[str, int] = Field(description="Forms counted, most frequent first")


class WorkUses(BaseModel):
    work_id: str
    occurrences: int
    per_10000_words: float
    passages: int = Field(description="Passages that hold the term")
    by_lemma: dict[str, int] = Field(description="When several lemmas are counted")
    leads: list[Lead] = Field(description="Passages where it is most frequent")


class Uses(BaseModel):
    term: str = Field(description="The lemma or consecutive lemmas looked for")
    occurrences: int
    passages: int
    per_10000_words: float
    counted: list[Counted] = Field(
        description="What was counted. A word comes with its family (virtualité with virtuel)"
    )
    works: list[WorkUses] = Field(description="In order of publication")
    absent_from: list[str] = Field(description="Works searched that never use it")


def rate(occurrences: int, words: int) -> float:
    return round(10_000 * occurrences / words, 2) if words else 0.0


def uses_by_work(
    lexicon: Lexicon,
    term: str,
    work_ids: list[str] | None = None,
    family: bool = True,
    leads_per_work: int = 2,
) -> Uses:
    target = lexicon.resolve(term, family)
    searched = [w for w in lexicon.works if not work_ids or w in work_ids]
    found = lexicon.find(target, searched)
    work = lexicon.work[found.first]
    present = [w for w in searched if (work == lexicon.works.index(w)).any()]
    if present:
        leads_per_work = min(leads_per_work, max(1, MAX_LEADS // len(present)))
    words = {w: int(lexicon.words_by_work[lexicon.works.index(w)]) for w in searched}
    return Uses(
        term=" ".join(target.lemmas),
        occurrences=len(found),
        passages=len(_passages(lexicon, found)),
        per_10000_words=rate(len(found), sum(words.values())),
        counted=_counted(lexicon, target, found),
        works=[
            _work(lexicon, target, w, found[work == lexicon.works.index(w)], words[w],
                  leads_per_work)
            for w in present
        ],
        absent_from=[w for w in searched if w not in present],
    )  # fmt: skip


def _passages(lexicon: Lexicon, found: Occurrences) -> Counter[int]:
    return Counter(lexicon.columns["passage"][found.first].tolist())


def _lemmas(lexicon: Lexicon, found: Occurrences) -> np.ndarray:
    return lexicon.columns["lemmas"][lexicon.columns["lemma"][found.first]]


def _counted(lexicon: Lexicon, target: Term, found: Occurrences) -> list[Counted]:
    if target.is_expression:
        groups = {target.counted[0]: found}
    else:
        lemmas = _lemmas(lexicon, found)
        groups = {w: found[lemmas == w] for w in target.counted}
    counted = [
        Counted(lemma=w, occurrences=len(g), forms=dict(lexicon.forms(g).most_common(MAX_FORMS)))
        for w, g in groups.items()
        if len(g)
    ]
    return sorted(counted, key=lambda c: -c.occurrences)


def _work(
    lexicon: Lexicon, target: Term, work_id: str, found: Occurrences, words: int, leads: int
) -> WorkUses:
    passages = _passages(lexicon, found)
    # Most occurrences first, then the order of the text.
    chosen = sorted(passages, key=lambda p: (-passages[p], p))[:leads]
    where = lexicon.columns["passage"][found.first]
    firsts = {p: int(np.argmax(where == p)) for p in chosen}
    several = len(target.counted) > 1
    return WorkUses(
        work_id=work_id,
        occurrences=len(found),
        per_10000_words=rate(len(found), words),
        passages=len(passages),
        by_lemma=dict(Counter(_lemmas(lexicon, found).tolist()).most_common()) if several else {},
        leads=[
            Lead(
                passage_id=lexicon.passages[p]["id"],
                occurrences=passages[p],
                extract=lexicon.extract(found.first[i], found.last[i]),
            )
            for p, i in firsts.items()
        ],
    )
