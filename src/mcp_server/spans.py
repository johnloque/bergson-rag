"""Bounded, verbatim spans of a passage. Offsets count words from 0; a span is
always a slice of the original text, so it can be quoted as is."""

from __future__ import annotations

import re
from dataclasses import dataclass

_WORD = re.compile(r"\S+")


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
