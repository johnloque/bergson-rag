"""Which words are akin to a term, and which fields form around a concept?

Two ways in (exp-s10-lexical-kinship). From a term: the words of the corpus nearest to it
by fastText, the kinship of general French. From a concept: the words its passages hold
more often than the other passages of the same works, grouped by that kinship. Counts are
always shown beside a score, and nothing is given by work: that is for uses_by_work.
"""

from __future__ import annotations

from functools import cached_property
from pathlib import Path
from typing import Literal

import numpy as np
from pydantic import BaseModel, Field
from scipy.cluster.hierarchy import fcluster, linkage

from src.lexicon import expressions
from src.lexicon.build import normal
from src.lexicon.index import Lexicon, LexiconError, Term
from src.lexicon.vectors import Vectors

MAX_TERMS = 4
MAX_WORDS = 50  # past the 20th, noise grows; similarity marks no natural cut
CONTENT_POS = ("NOUN", "VERB", "ADJ")
MIN_COUNT = 3  # occurrences in the corpus for a word to be shown
MIN_PASSAGES = 10  # of the concept: under that, no ranking
MIN_Z = 3.0  # about 5,000 words are tested for one concept
PRIOR = 1_000.0  # weight, in words, of the rates of the whole corpus
GROUPED = 60  # over-represented words grouped, shown with their counts or not
DISTANCE = 0.6  # cosine distance at which groups stop merging (not validated)
MAX_EXPRESSIONS = 8
FEW = 3  # passages: under that, one page may make the word stand out


class Asked(BaseModel):
    term: str
    counted: list[str] = Field(description="Lemmas counted: a word comes with its family")
    occurrences: int
    vectors: list[str] = Field(
        default=[], description="Mode term: words whose vectors were used; left out if none"
    )


class Neighbour(BaseModel):
    word: str
    similarity: float = Field(description="Cosine in general French, not in the author's use")
    total: int = Field(description="Occurrences in the corpus, without its family")


class Around(BaseModel):
    """One word or expression over-represented in the passages of the concept."""

    word: str
    total: int = Field(description="Occurrences in the corpus, without its family")
    inside: int = Field(description="Occurrences in the passages of the concept")
    expected: float = Field(
        description="What these passages would hold at the rate of the other passages of each work"
    )
    passages: int = Field(description="Passages of the concept that hold it")
    z: float = Field(description="Gives the order only: log-odds over its standard error")


class Group(BaseModel):
    words: list[Around]
    also: list[str] = Field(default=[], description="Same group, further down the list")


class LexicalField(BaseModel):
    mode: Literal["term", "concept"]
    warnings: list[str] = []
    asked: list[Asked] = []
    neighbours: list[Neighbour] = Field(default=[], description="Mode term: nearest first")
    passages: int = Field(default=0, description="Mode concept: passages that hold the concept")
    compared_with: int = Field(default=0, description="Passages of the same works that do not")
    found: int = Field(default=0, description="Words over the threshold, shown or not")
    groups: list[Group] = Field(default=[], description="Words akin in general French; unnamed")
    alone: list[Around] = Field(default=[], description="Words akin to no other shown")
    expressions: list[Around] = Field(default=[], description="Set expressions that stand out too")
    holding_it: dict[str, int] = Field(
        default={}, description="Set expressions that hold the term itself, with their occurrences"
    )


def log_odds(inside, outside, corpus, size_in, size_out, size) -> np.ndarray:
    """z-score of the log-odds ratio with the corpus as prior (Monroe et al. 2008). Rates are
    per word, so a long passage weighs no more than its length."""
    prior = PRIOR * corpus / size
    a, b = inside + prior, outside + prior
    ratio = np.log(a / (size_in + PRIOR - a)) - np.log(b / (size_out + PRIOR - b))
    return ratio / np.sqrt(1 / a + 1 / b)


class Fields:
    """What both modes need, prepared once."""

    def __init__(self, lexicon: Lexicon, vectors: Vectors, inventory: list[dict]) -> None:
        self.lexicon = lexicon
        self.vectors = vectors
        self.inventory = inventory
        lemmas, lemma = lexicon.columns["lemmas"], lexicon.columns["lemma"]
        # Single letters come from figures (the points A and B).
        word = np.char.isalpha(lemmas) & (np.char.str_len(lemmas) > 1)
        pos = lexicon.columns["poss"][lexicon.columns["pos"]]
        self.content = np.isin(pos, CONTENT_POS) & word[lemma]
        self.counts = np.bincount(lemma[self.content], minlength=len(lemmas))
        self.totals = np.bincount(lemma, minlength=len(lemmas))

    @classmethod
    def load(cls, lexicon: Lexicon, processed: Path) -> Fields:
        return cls(lexicon, Vectors.load(lexicon, processed), expressions.load(lexicon, processed))

    @cached_property
    def candidates(self) -> tuple[np.ndarray, np.ndarray]:
        """Lemmas that can be a neighbour, and their vectors."""
        lemmas = self.lexicon.columns["lemmas"]
        ids = [i for i in np.flatnonzero(self.counts >= MIN_COUNT) if lemmas[i] in self.vectors]
        return np.array(ids, dtype=int), self.vectors.of([str(lemmas[i]) for i in ids])

    @cached_property
    def expression_rows(self) -> tuple[np.ndarray, np.ndarray]:
        """(expression, row of its first word) of every occurrence, as consecutive lemmas."""
        lemma, follows = self.lexicon.columns["lemma"], self.lexicon.columns["follows"]
        order = np.argsort(lemma, kind="stable")
        starts = np.searchsorted(lemma[order], np.arange(len(self.totals) + 1))
        ids, rows = [], []
        for number, expression in enumerate(self.inventory):
            first, *others = (self.lexicon.lemma_id[w] for w in expression["lemmas"])
            at = order[starts[first] : starts[first + 1]]
            at = at[at + len(others) < len(lemma)]
            for k, other in enumerate(others, 1):
                at = at[(lemma[at + k] == other) & (follows[at + k] == 1)]
            ids.append(np.full(len(at), number))
            rows.append(at)
        if not ids:
            return np.array([], dtype=int), np.array([], dtype=int)
        return np.concatenate(ids), np.concatenate(rows)


def lexical_field(
    fields: Fields,
    terms: list[str],
    mode: Literal["term", "concept"] = "term",
    limit: int = 20,
) -> LexicalField:
    if not 1 <= len(terms) <= MAX_TERMS:
        raise LexiconError(f"give 1 to {MAX_TERMS} terms")
    if mode not in ("term", "concept"):
        raise LexiconError("mode is « term » or « concept »")
    lexicon = fields.lexicon
    targets = [lexicon.resolve(t, family=mode == "concept") for t in terms]
    out = LexicalField(mode=mode)
    for text, target in zip(terms, targets, strict=True):
        occurrences = len(lexicon.find(target))
        name = " ".join(target.lemmas)
        out.asked.append(
            Asked(
                term=name,
                counted=list(target.counted),
                occurrences=occurrences,
                vectors=_with_vector(fields, text, target) if mode == "term" else [],
            )
        )
        if not occurrences:
            out.warnings.append(
                f"{name}: absent from the corpus"
                + ("; mode term gives the words akin to it" if mode == "concept" else "")
            )
    limit = min(limit, MAX_WORDS)
    if mode == "term":
        _neighbours(fields, targets, limit, out)
    else:
        _around(fields, targets, limit, out)
    return out


def _with_vector(fields: Fields, text: str, target: Term) -> list[str]:
    if not target.is_expression:
        # The word as typed makes up for a wrong lemma (inexpliqué, read as inexpliquer).
        return [w for w in dict.fromkeys((*target.lemmas, normal(text))) if w in fields.vectors][:1]
    pos = fields.lexicon.pos_of_lemma
    full = [w for w in target.lemmas if pos.get(w, "NOUN") in (*CONTENT_POS, "PROPN")]
    return [w for w in full if w in fields.vectors]


def _neighbours(fields: Fields, targets: list[Term], limit: int, out: LexicalField) -> None:
    means = []
    for target, asked in zip(targets, out.asked, strict=True):
        if not asked.vectors:
            out.warnings.append(f"{asked.term}: no fastText vector, left out")
            continue
        mean = fields.vectors.of(asked.vectors).mean(axis=0)
        means.append(mean / (np.linalg.norm(mean) or 1.0))
        if target.is_expression:
            out.warnings.append(
                f"{asked.term}: mean of the vectors of {', '.join(asked.vectors)}, a vague "
                "stand-in for the expression; mode concept starts from its passages instead"
            )
    if not means:
        return
    ids, matrix = fields.candidates
    similarity = matrix @ np.mean(means, axis=0)
    similarity /= np.linalg.norm(np.mean(means, axis=0)) or 1.0
    own = {w for t, a in zip(targets, out.asked, strict=True) for w in (*t.lemmas, *a.vectors)}
    for i in np.argsort(-similarity, kind="stable"):
        word = str(fields.lexicon.columns["lemmas"][ids[i]])
        if len(out.neighbours) == limit:
            break
        if word not in own:
            out.neighbours.append(
                Neighbour(
                    word=word,
                    similarity=round(float(similarity[i]), 2),
                    total=int(fields.totals[ids[i]]),
                )
            )


class _Split:
    """Passages that hold the concept, against the others of the same works."""

    def __init__(self, lexicon: Lexicon, holds: np.ndarray) -> None:
        self.works = len(lexicon.works)
        self.work = lexicon.work_of_passage
        both = [
            w
            for w in range(self.works)
            if holds[self.work == w].any() and not holds[self.work == w].all()
        ]
        compared = np.isin(self.work, both)
        self.inside, self.outside = holds & compared, ~holds & compared

    def count(self, ids: np.ndarray, passage: np.ndarray, size: int) -> tuple[np.ndarray, ...]:
        """Occurrences of each id by work, inside then outside; passages inside that hold it."""
        cells = ids.astype(np.int64) * self.works + self.work[passage]
        inside, outside = (
            np.bincount(cells[side[passage]], minlength=size * self.works).reshape(size, -1)
            for side in (self.inside, self.outside)
        )
        here = self.inside[passage]
        width = len(self.work)
        pairs = np.unique(ids[here].astype(np.int64) * width + passage[here])
        return inside, outside, np.bincount(pairs // width, minlength=size)


def _around(fields: Fields, targets: list[Term], limit: int, out: LexicalField) -> None:
    lexicon = fields.lexicon
    lemmas, lemma = lexicon.columns["lemmas"], lexicon.columns["lemma"]
    passage = lexicon.columns["passage"]
    holds = np.zeros(len(lexicon.passages), dtype=bool)
    for target in targets:
        holds[passage[lexicon.find(target).first]] = True
    if not holds.any():
        return
    out.holding_it = _holding(fields, targets)
    split = _Split(lexicon, holds)
    out.passages, out.compared_with = int(holds.sum()), int(split.outside.sum())
    if split.inside.sum() < MIN_PASSAGES:
        out.warnings.append(
            f"{int(split.inside.sum())} passages to compare, under {MIN_PASSAGES}, too few to "
            "rank anything; read them (uses_by_work, search)"
        )
        return

    # The concept itself is not counted, neither as a word nor in the length.
    own = {w for t in targets for w in (t.lemmas if t.is_expression else t.counted)}
    mine = np.isin(lemma, [lexicon.lemma_id[w] for w in own if w in lexicon.lemma_id])
    keep = fields.content & ~mine
    inside, outside, within = split.count(lemma[keep], passage[keep], len(lemmas))
    sizes = (inside.sum(axis=0), outside.sum(axis=0))

    def ranked(inside, outside, corpus, possible) -> tuple[np.ndarray, np.ndarray]:
        z = log_odds(
            inside.sum(1), outside.sum(1), corpus, sizes[0].sum(), sizes[1].sum(),
            fields.counts.sum(),
        )  # fmt: skip
        over = np.flatnonzero(possible & (z >= MIN_Z))
        return over[np.argsort(-z[over], kind="stable")], z

    rate = np.divide(sizes[0], sizes[1], out=np.zeros(split.works), where=sizes[1] > 0)
    seen = fields.counts >= MIN_COUNT
    # A word never seen as a noun, verb or adjective has no rate; its z is not looked at.
    order, z = ranked(inside, outside, np.maximum(fields.counts, 1), seen)
    out.found = len(order)
    words = {
        i: Around(
            word=str(lemmas[i]),
            total=int(fields.totals[i]),
            inside=int(inside[i].sum()),
            expected=round(float(outside[i] @ rate), 1),
            passages=int(within[i]),
            z=round(float(z[i]), 1),
        )
        for i in order[:limit].tolist()
    }
    _group(fields, order[: max(GROUPED, limit)].tolist(), words, out)

    ids, rows = fields.expression_rows
    if len(ids):
        size = len(fields.inventory)
        e_in, e_out, e_within = split.count(ids, passage[rows], size)
        totals = np.bincount(ids, minlength=size)
        apart = np.array([not _touches(e["lemmas"], targets) for e in fields.inventory])
        order, z = ranked(e_in, e_out, np.maximum(totals, 1), apart)
        out.expressions = [
            Around(
                word=fields.inventory[i]["form"],
                total=int(totals[i]),
                inside=int(e_in[i].sum()),
                expected=round(float(e_out[i] @ rate), 1),
                passages=int(e_within[i]),
                z=round(float(z[i]), 1),
            )
            for i in order[:MAX_EXPRESSIONS]
        ]
    narrow = [a.word for a in (*words.values(), *out.expressions) if a.passages < FEW]
    if narrow:
        named = ", ".join(narrow) if len(narrow) <= 5 else f"{len(narrow)} items, see `passages`"
        out.warnings.append(
            f"in fewer than {FEW} passages of the concept, one page may explain them: {named}"
        )


def _group(fields: Fields, order: list[int], words: dict[int, Around], out: LexicalField) -> None:
    """Average linkage on the vectors; groups and words keep the order of the list."""
    names = [str(fields.lexicon.columns["lemmas"][i]) for i in order]
    known = [k for k, w in enumerate(names) if w in fields.vectors]
    label = {k: -k - 1 for k in range(len(order))}  # each alone
    if len(known) > 1:
        vectors = fields.vectors.of([names[k] for k in known])
        tree = linkage(vectors, method="average", metric="cosine")
        labels = fcluster(tree, t=DISTANCE, criterion="distance")
        label |= dict(zip(known, labels.tolist(), strict=True))
    groups: dict[int, list[int]] = {}
    for k in range(len(order)):
        groups.setdefault(label[k], []).append(k)
    for members in groups.values():
        shown = [words[order[k]] for k in members if order[k] in words]
        also = [names[k] for k in members if order[k] not in words]
        if shown and len(members) > 1:
            out.groups.append(Group(words=shown, also=also))
        else:
            out.alone += shown
    missing = [a.word for a in words.values() if a.word not in fields.vectors]
    if missing:
        out.warnings.append(f"no fastText vector, so not grouped: {', '.join(missing)}")


def _inside(short: tuple[str, ...], long: list[str]) -> bool:
    size = len(short)
    return any(tuple(long[k : k + size]) == short for k in range(len(long) - size + 1))


def _touches(lemmas: list[str], targets: list[Term]) -> bool:
    """Does the expression hold one of the terms, or is it held by one?"""
    return any(
        _inside(t.lemmas, lemmas) or _inside(tuple(lemmas), list(t.lemmas))
        if t.is_expression
        else bool(set(t.counted) & set(lemmas))
        for t in targets
    )


def _holding(fields: Fields, targets: list[Term]) -> dict[str, int]:
    totals = np.bincount(fields.expression_rows[0], minlength=len(fields.inventory))
    whole = {t.lemmas for t in targets}
    found = {
        e["form"]: int(n)
        for e, n in zip(fields.inventory, totals, strict=True)
        if _touches(e["lemmas"], targets) and tuple(e["lemmas"]) not in whole
    }
    return dict(sorted(found.items(), key=lambda kv: -kv[1])[:MAX_EXPRESSIONS])
