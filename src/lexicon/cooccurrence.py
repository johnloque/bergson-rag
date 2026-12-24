"""With which words is a term significantly associated, and in which works?

Two words meet when one sentence holds both. G2, the log-likelihood ratio, compares
the sentences they share with what chance would give, over the works searched and
again within each of them. A score is a hint: counts are always shown beside it.
"""

from __future__ import annotations

from itertools import combinations

import numpy as np
from pydantic import BaseModel, Field

from src.lexicon.index import Lexicon, LexiconError, Occurrences, Term

MAX_TERMS = 4
MAX_PARTNERS = 24
MAX_PAIR_LEADS = 12  # shared out between the pairs
MIN_SENTENCES = 10  # of the term: under that, no G2
MIN_SHARED = 3
MIN_G2 = 10.8  # p < 0.001 with one degree of freedom
FRAGILE = 5
PARTNER_POS = ("NOUN", "ADJ", "VERB", "PROPN")
EXTRACT_WORDS = 20


class Lead(BaseModel):
    passage_id: str
    extract: str = Field(description="Where the two words are closest: a lead, not a quote")


class Link(BaseModel):
    shared: int = Field(description="Sentences that hold both")
    expected: float = Field(description="Sentences chance would give")
    g2: float | None = Field(
        description="Strength of the link; negative when they meet less than chance would give; "
        f"null when a term asked for has under {MIN_SENTENCES} sentences"
    )


class WorkLink(Link):
    """Computed again on the sentences of this work alone."""

    work_id: str


class Partner(Link):
    word: str = Field(description="One lemma, not grouped with its family")
    fragile: bool = Field(description=f"Rests on under {FRAGILE} sentences")
    by_work: list[WorkLink] = Field(description=f"Works with {MIN_SHARED} shared sentences or more")
    lead: Lead


class Pair(Link):
    terms: list[str]
    fragile: bool = Field(description=f"Rests on under {FRAGILE} sentences")
    by_work: list[WorkLink] = Field(description="Works that hold both terms")
    leads: list[Lead] = Field(description="One per work at most, works with most sentences first")


class Asked(BaseModel):
    term: str
    counted: list[str] = Field(description="Lemmas counted: a word comes with its family")
    sentences: int


class Cooccurrences(BaseModel):
    sentences: int = Field(description="Sentences of the works searched")
    asked: list[Asked]
    partners: list[Partner] = Field(description="For one term: strongest link first")
    partners_found: int = Field(description="Partners over the thresholds, shown or not")
    pairs: list[Pair] = Field(description="For several terms: every pair")
    warnings: list[str]


def g2(shared, a, b, n) -> np.ndarray:
    """Signed log-likelihood of the 2 x 2 tables of sentences with and without each word."""
    shared, a, b, n = np.broadcast_arrays(*(np.asarray(x, dtype=float) for x in (shared, a, b, n)))
    observed = np.stack([shared, a - shared, b - shared, n - a - b + shared])
    expected = np.stack([a * b, a * (n - b), (n - a) * b, (n - a) * (n - b)]) / n
    ratio = np.divide(observed, expected, out=np.ones_like(observed), where=observed > 0)
    strength = np.maximum(2 * (observed * np.log(ratio)).sum(axis=0), 0)
    return np.where(shared < expected[0], -strength, strength)


class _Searched:
    """Counts over the works searched."""

    def __init__(self, lexicon: Lexicon, work_ids: list[str] | None) -> None:
        self.lexicon = lexicon
        self.works = [w for w in lexicon.works if not work_ids or w in work_ids]
        self.numbers = [lexicon.works.index(w) for w in self.works]
        self.size = np.bincount(
            lexicon.work_of_sentence[lexicon.work_of_sentence >= 0], minlength=len(lexicon.works)
        )[self.numbers]

    def by_work(self, sentences: np.ndarray) -> np.ndarray:
        works = self.lexicon.work_of_sentence[sentences]
        return np.bincount(works, minlength=len(self.lexicon.works))[self.numbers]

    def sentences(self, found: Occurrences) -> np.ndarray:
        return np.unique(self.lexicon.columns["sentence"][found.first])

    def work_links(self, shared, a, b, least, minimum: int) -> list[WorkLink]:
        """From counts by work; `least`: sentences of the rarest term asked for."""
        return [
            WorkLink(work_id=w, **_link(shared[i], a[i], b[i], self.size[i], least[i]))
            for i, w in enumerate(self.works)
            if shared[i] >= minimum
        ]


def _link(shared, a, b, n, least) -> dict:
    strength = round(float(g2(shared, a, b, n)), 1) + 0.0 if least >= MIN_SENTENCES else None
    return {"shared": int(shared), "expected": round(float(a * b / n), 1), "g2": strength}


def _fragile(link: dict) -> bool:
    return max(link["shared"], link["expected"]) < FRAGILE


def cooccurrence(
    lexicon: Lexicon, terms: list[str], work_ids: list[str] | None = None, limit: int = 10
) -> Cooccurrences:
    if not 1 <= len(terms) <= MAX_TERMS:
        raise LexiconError(f"give 1 to {MAX_TERMS} terms")
    searched = _Searched(lexicon, work_ids)
    targets = [lexicon.resolve(t) for t in terms]
    found = [lexicon.find(t, searched.works) for t in targets]
    sentences = [searched.sentences(f) for f in found]
    out = Cooccurrences(
        sentences=int(searched.size.sum()),
        asked=[
            Asked(term=" ".join(t.lemmas), counted=list(t.counted), sentences=len(s))
            for t, s in zip(targets, sentences, strict=True)
        ],
        partners=[],
        partners_found=0,
        pairs=[],
        warnings=[
            f"{' '.join(t.lemmas)}: {len(s)} sentences, under {MIN_SENTENCES}, too few to rank "
            "or score anything; read them (uses_by_work, search)"
            for t, s in zip(targets, sentences, strict=True)
            if len(s) < MIN_SENTENCES
        ],
    )
    if len(terms) == 1:
        if len(sentences[0]) >= MIN_SENTENCES:
            _partners(searched, targets[0], found[0], sentences[0], limit, out)
        return out
    indices = list(combinations(range(len(terms)), 2))
    for i, j in indices:
        if _overlap(targets[i], targets[j]):
            out.warnings.append(
                f"{out.asked[i].term} / {out.asked[j].term}: one is counted in the other, "
                "pair left out"
            )
            continue
        a, b = searched.by_work(sentences[i]), searched.by_work(sentences[j])
        common = np.intersect1d(sentences[i], sentences[j], assume_unique=True)
        shared = searched.by_work(common)
        sizes = (len(sentences[i]), len(sentences[j]))
        link = _link(len(common), *sizes, out.sentences, min(sizes))
        out.pairs.append(
            Pair(
                terms=[out.asked[i].term, out.asked[j].term],
                **link,
                fragile=_fragile(link),
                by_work=searched.work_links(shared, a, b, np.minimum(a, b), minimum=1),
                leads=_leads(searched, found[i], found[j], shared, MAX_PAIR_LEADS // len(indices)),
            )
        )
    return out


def _overlap(a: Term, b: Term) -> bool:
    if a.is_expression and b.is_expression:  # mémoire pure and perception pure may be crossed
        return set(a.lemmas) <= set(b.lemmas) or set(b.lemmas) <= set(a.lemmas)
    return bool(_words(a) & _words(b))


def _words(term: Term) -> set[str]:
    return set(term.lemmas if term.is_expression else term.counted)


def _partners(
    searched: _Searched,
    target: Term,
    found: Occurrences,
    sentences: np.ndarray,
    limit: int,
    out: Cooccurrences,
) -> None:
    lexicon = searched.lexicon
    size = len(lexicon.columns["lemmas"])
    sentence, lemma = lexicon.lemmas_of_sentences
    work = lexicon.work_of_sentence[sentence]
    # Sentences of every lemma, by work: all of them, then those that hold the term.
    cells, inside = lemma * len(lexicon.works) + work, np.isin(sentence, sentences)
    shape = (size, len(lexicon.works))
    total, shared = (
        np.bincount(c, minlength=size * shape[1]).reshape(shape)[:, searched.numbers]
        for c in (cells, cells[inside])
    )
    strength = g2(shared.sum(1), len(sentences), total.sum(1), out.sentences)
    keep = (shared.sum(1) >= MIN_SHARED) & (strength >= MIN_G2) & _can_be_partner(lexicon)
    keep[[lexicon.lemma_id[w] for w in _words(target) if w in lexicon.lemma_id]] = False
    ranked = np.flatnonzero(keep)
    ranked = ranked[np.argsort(-strength[ranked], kind="stable")]
    out.partners_found = len(ranked)
    own = searched.by_work(sentences)
    for i in ranked[: min(limit, MAX_PARTNERS)]:
        rows = np.flatnonzero(lexicon.columns["lemma"] == i)
        link = _link(shared[i].sum(), len(sentences), total[i].sum(), out.sentences, len(sentences))
        [lead] = _leads(searched, found, Occurrences(rows, rows), shared[i], 1)
        out.partners.append(
            Partner(
                word=str(lexicon.columns["lemmas"][i]),
                **link,
                fragile=_fragile(link),
                by_work=searched.work_links(shared[i], own, total[i], own, minimum=MIN_SHARED),
                lead=lead,
            )
        )


def _can_be_partner(lexicon: Lexicon) -> np.ndarray:
    """Lemmas that carry sense, by their most frequent part of speech."""
    pos = lexicon.pos_of_lemma
    return np.array([pos[w] in PARTNER_POS for w in lexicon.columns["lemmas"].tolist()])


def _leads(
    searched: _Searched, a: Occurrences, b: Occurrences, shared: np.ndarray, limit: int
) -> list[Lead]:
    """The sentence where the two are closest, in each of the works that share most."""
    lexicon = searched.lexicon
    sentence = lexicon.columns["sentence"]
    near = np.searchsorted(b.first, a.first)
    pairs = []  # (distance, row in a, row in b), with the b just before and just after each a
    for side in (near - 1, near):
        ok = np.flatnonzero((side >= 0) & (side < len(b)))
        ok = ok[sentence[a.first[ok]] == sentence[b.first[side[ok]]]]
        pairs.append(np.stack([np.abs(a.first[ok] - b.first[side[ok]]), ok, side[ok]]))
    distance, i, j = np.concatenate(pairs, axis=1)
    work = lexicon.work[a.first[i]]
    leads = []
    for k in np.argsort(-shared, kind="stable")[:limit]:
        here = np.flatnonzero(work == searched.numbers[k])
        if len(here):
            best = here[np.argmin(distance[here])]
            leads.append(_lead(lexicon, a, b, i[best], j[best]))
    return leads


def _lead(lexicon: Lexicon, a: Occurrences, b: Occurrences, i: int, j: int) -> Lead:
    (first, last), (then, end) = sorted([(a.first[i], a.last[i]), (b.first[j], b.last[j])])
    if then - first < EXTRACT_WORDS // 2:
        extract = lexicon.extract(first, max(last, end), EXTRACT_WORDS)
    else:  # too far apart for one extract
        halves = ((first, last), (then, end))
        extract = " [...] ".join(lexicon.extract(x, y, EXTRACT_WORDS // 2) for x, y in halves)
    passage = lexicon.passages[lexicon.columns["passage"][first]]
    return Lead(passage_id=passage["id"], extract=extract)
