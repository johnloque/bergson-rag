"""Word-for-word check of a quote against its passage.

Only typographic variants are forgiven: apostrophes, quotation marks, dashes,
the ellipsis character, spacing (no-break spaces, spaces before French
punctuation and inside quotation marks). A gap marker, [...] or (...), splits a
quote into segments that must occur in order. Case and words are never forgiven.
"""

from __future__ import annotations

import re

_SAME = str.maketrans(
    {
        "’": "'",
        "‘": "'",
        "ʼ": "'",
        "«": '"',
        "»": '"',
        "“": '"',
        "”": '"',
        "„": '"',
        "‐": "-",
        "‑": "-",
        "–": "-",
        "—": "-",
        "…": "...",
    }
)
_SPACES = re.compile(r"\s+")
_AROUND_QUOTE_MARK = re.compile(r'\s*"\s*')
_BEFORE_PUNCTUATION = re.compile(r"\s+([;:!?.,)])")
_GAP = re.compile(r"\s*[\[(](?:\.\.\.|…)[\])]\s*")
_WORD = re.compile(r"\S+")


def normal(text: str) -> str:
    text = _SPACES.sub(" ", text.translate(_SAME))
    text = _AROUND_QUOTE_MARK.sub('"', text)
    return _BEFORE_PUNCTUATION.sub(r"\1", text).strip()


def segments(quote: str) -> list[str]:
    return [part for part in _GAP.split(quote) if normal(part)]


def word_count(quote: str) -> int:
    return sum(len(_WORD.findall(part)) for part in segments(quote))


def contains(text: str, words: str) -> bool:
    """True if `words` (no gap allowed) occur in `text`."""
    return bool(normal(words)) and normal(words) in normal(text)


def mismatch(quote: str, text: str) -> str | None:
    """None if every segment of the quote occurs in the text, in order; otherwise
    what went wrong, with the longest start of the failing segment that matches."""
    source = normal(text)
    position = 0
    for part in segments(quote):
        wanted = normal(part)
        found = source.find(wanted, position)
        if found >= 0:
            position = found + len(wanted)
            continue
        words = _WORD.findall(part)
        matched = ""
        for n in range(1, len(words)):
            start = normal(" ".join(words[:n]))
            if source.find(start, position) < 0:
                break
            matched = start
        if not matched:
            return f"«{part.strip()}» is not in the passage"
        return f"the passage matches «{matched}» then differs"
    return None
