"""Bounded, verbatim spans of a passage. Offsets count words from 0; a span is
always a slice of the original text, so it can be quoted as is."""

from __future__ import annotations

import re
from dataclasses import dataclass

import snowballstemmer

_WORD = re.compile(r"\S+")
_TOKEN = re.compile(r"\w+")
_STEMMER = snowballstemmer.stemmer("french")
# Shorter tokens are mostly French function words (le, de, que, une...).
_MIN_TOKEN_LENGTH = 4


@dataclass(frozen=True)
class Span:
    text: str
    start_word: int
    end_word: int  # exclusive
    total_words: int


def cut(text: str, start_word: int, max_words: int) -> Span:
    words = list(_WORD.finditer(text))
    if not 0 <= start_word < len(words):
        raise ValueError(f"start_word must be between 0 and {len(words) - 1}, got {start_word}")
    end_word = min(start_word + max_words, len(words))
    return Span(
        text=text[words[start_word].start() : words[end_word - 1].end()],
        start_word=start_word,
        end_word=end_word,
        total_words=len(words),
    )


def _stems(text: str) -> set[str]:
    tokens = [t for t in _TOKEN.findall(text.lower()) if len(t) >= _MIN_TOKEN_LENGTH]
    return set(_STEMMER.stemWords(tokens))


def excerpt(text: str, query: str, max_words: int) -> Span:
    """The window sharing the most distinct word stems with `query`; the
    earliest one on a tie."""
    wanted = _stems(query)
    found = [_stems(m.group()) & wanted for m in _WORD.finditer(text)]
    starts = range(max(len(found) - max_words, 0) + 1)
    best = max(starts, key=lambda s: (len(set().union(*found[s : s + max_words])), -s))
    return cut(text, best, max_words)
