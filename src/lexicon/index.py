"""The lexical index in memory, and the resolution of a term into its occurrences."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np

from src.lexicon.build import INDEX, fingerprint, load_passages, normal
from src.lexicon.families import families

_QUERY_WORD = re.compile(r"[^\W_]+(?:-[^\W_]+)*'?")
_WORD = re.compile(r"\S+")
SURE = 0.95  # « dure » goes with the adjective dur 87 times in 100, and is often the verb


class LexiconError(Exception):
    """Something the caller can act on: no index, a stale one, an empty term."""


@dataclass(frozen=True)
class Term:
    """What is counted for a term: one lemma, its family, or consecutive lemmas."""

    lemmas: tuple[str, ...]  # the lemma asked for, or those of the expression in order
    counted: tuple[str, ...]  # lemmas counted: the family of a word; the expression as a whole

    @property
    def is_expression(self) -> bool:
        return len(self.lemmas) > 1


@dataclass(frozen=True)
class Occurrences:
    """First and last word of each occurrence, as rows of the index."""

    first: np.ndarray
    last: np.ndarray

    def __len__(self) -> int:
        return len(self.first)

    def __getitem__(self, keep: np.ndarray) -> Occurrences:
        return Occurrences(self.first[keep], self.last[keep])


class Lexicon:
    def __init__(self, passages: list[dict], columns: dict[str, np.ndarray]) -> None:
        self.passages = passages
        self.columns = columns
        self.lemma_id = {w: i for i, w in enumerate(columns["lemmas"].tolist())}
        self.works = list(dict.fromkeys(p["work"] for p in passages))
        number = {w: i for i, w in enumerate(self.works)}
        self.work_of_passage = np.array([number[p["work"]] for p in passages])

    @classmethod
    def load(cls, processed: Path) -> Lexicon:
        path = processed / INDEX
        if not path.exists():
            raise LexiconError(f"no lexical index at {path}: run scripts/build_lexicon.py")
        passages = load_passages(processed)
        with np.load(path) as data:
            columns = {name: data[name] for name in data.files}
        if str(columns.pop("fingerprint")) != fingerprint(passages):
            raise LexiconError("the lexical index is stale: run scripts/build_lexicon.py")
        return cls(passages, columns)

    @cached_property
    def work(self) -> np.ndarray:
        """Work of every word, as a position in `works`."""
        return self.work_of_passage[self.columns["passage"]]

    @cached_property
    def words_by_work(self) -> np.ndarray:
        return np.bincount(self.work, minlength=len(self.works))

    @cached_property
    def work_of_sentence(self) -> np.ndarray:
        """Work of every sentence, -1 for the few that hold no word."""
        works = np.full(int(self.columns["sentence"].max(initial=-1)) + 1, -1)
        works[self.columns["sentence"]] = self.work
        return works

    @cached_property
    def lemmas_of_sentences(self) -> tuple[np.ndarray, np.ndarray]:
        """(sentence, lemma) of every lemma of every sentence, each counted once."""
        size = len(self.columns["lemmas"])
        pairs = np.unique(self.columns["sentence"].astype(np.int64) * size + self.columns["lemma"])
        return pairs // size, pairs % size

    def _most_frequent(self, key: str, value: str) -> dict[str, str]:
        """For each `key` of the index, the `value` it most often goes with."""
        keys, values = self.columns[f"{key}s"], self.columns[f"{value}s"]
        pairs, counts = np.unique(
            self.columns[key].astype(np.int64) * len(values) + self.columns[value],
            return_counts=True,
        )
        order = np.argsort(counts, kind="stable")  # the most frequent is written last
        return {
            str(keys[pair // len(values)]): str(values[pair % len(values)]) for pair in pairs[order]
        }

    @cached_property
    def lemma_of_form(self) -> dict[str, str]:
        return self._most_frequent("form", "lemma")

    @cached_property
    def sure_lemmas(self) -> dict[str, str]:
        """Forms that nearly always go with one lemma: systèmes with système."""
        size = len(self.columns["lemmas"])
        pairs, counts = np.unique(
            self.columns["form"].astype(np.int64) * size + self.columns["lemma"],
            return_counts=True,
        )
        totals = np.bincount(self.columns["form"], minlength=len(self.columns["forms"]))
        forms, lemmas = self.columns["forms"], self.columns["lemmas"]
        return {
            str(forms[pair // size]): str(lemmas[pair % size])
            for pair in pairs[counts >= SURE * totals[pairs // size]]
        }

    @cached_property
    def pos_of_lemma(self) -> dict[str, str]:
        return self._most_frequent("lemma", "pos")

    @cached_property
    def head_of_lemma(self) -> dict[str, str]:
        return families(self.pos_of_lemma.items())

    def family(self, lemma: str) -> tuple[str, ...]:
        head = self.head_of_lemma.get(lemma, lemma)
        return (head, *sorted(w for w, h in self.head_of_lemma.items() if h == head))

    def resolve(self, text: str, family: bool = True) -> Term:
        """Lemmas of the words given, through the forms of the corpus. A word the corpus does
        not have is kept as it is, and occurs nowhere."""
        words = self._split(normal(text).strip())
        if not words:
            raise LexiconError("a term needs at least one word")
        lemmas = tuple(self.lemma_of_form.get(w, w) for w in words)
        while len(lemmas) > 1 and self.pos_of_lemma.get(lemmas[0]) == "DET":
            lemmas = lemmas[1:]  # l'élan vital is looked for as élan vital
        if len(lemmas) > 1:
            return Term(lemmas, (" ".join(lemmas),))
        return Term(lemmas, self.family(lemmas[0]) if family else lemmas)

    def _split(self, text: str) -> list[str]:
        """Words of a query, cut as the corpus is: aujourd'hui is one word there, and
        espace-temps two."""
        if text in self.lemma_of_form:
            return [text]
        words = []
        for word in _QUERY_WORD.findall(text):
            words += [word] if word in self.lemma_of_form else word.split("-")
        return words

    def find(self, term: Term, works: Iterable[str] | None = None) -> Occurrences:
        lemma, follows = self.columns["lemma"], self.columns["follows"]
        if term.is_expression:
            ids = [self.lemma_id.get(w, -1) for w in term.lemmas]
            size = len(lemma) - len(ids) + 1
            keep = np.ones(max(size, 0), dtype=bool)
            for k, i in enumerate(ids):
                keep &= lemma[k : k + len(keep)] == i
                if k:
                    keep &= follows[k : k + len(keep)] == 1
            first = np.flatnonzero(keep)
            found = Occurrences(first, first + len(ids) - 1)
        else:
            first = np.flatnonzero(np.isin(lemma, [self.lemma_id.get(w, -1) for w in term.counted]))
            found = Occurrences(first, first)
        if works is None:
            return found
        return found[np.isin(self.work[found.first], [self.works.index(w) for w in works])]

    def form_of_each(self, found: Occurrences) -> list[str]:
        forms, form = self.columns["forms"], self.columns["form"]
        if (found.first == found.last).all():
            return forms[form[found.first]].tolist()
        return [
            " ".join(forms[form[a : b + 1]]).replace("' ", "'")
            for a, b in zip(found.first, found.last, strict=True)
        ]

    def forms(self, found: Occurrences) -> Counter[str]:
        return Counter(self.form_of_each(found))

    def _words_around(self, first: int, last: int) -> tuple[str, list[tuple[int, int]], list[int]]:
        """Text of the passage, the spans of its words, and which of them hold the occurrence."""
        text = self.passages[self.columns["passage"][first]]["text"]
        start, end = self.columns["start"][first], self.columns["end"][last]
        spans = [m.span() for m in _WORD.finditer(text)]
        return text, spans, [i for i, (a, b) in enumerate(spans) if b > start and a < end]

    def context(self, first: int, last: int, words: int) -> tuple[str, int, int]:
        """The passage, `words` words on each side of one occurrence at most, and where the
        occurrence starts and ends in that text."""
        text, spans, inside = self._words_around(first, last)
        low = spans[max(0, inside[0] - words)][0]
        high = spans[min(len(spans) - 1, inside[-1] + words)][1]
        start, end = int(self.columns["start"][first]), int(self.columns["end"][last])
        return text[low:high], start - low, end - low

    def extract(self, first: int, last: int, words: int = 20) -> str:
        """At most `words` words of the passage around one occurrence."""
        text, spans, inside = self._words_around(first, last)
        low = max(0, inside[0] - max(0, words - len(inside)) // 2)
        high = min(len(spans), low + words)
        low = max(0, high - words)
        return " ".join(text[a:b] for a, b in spans[low:high])
