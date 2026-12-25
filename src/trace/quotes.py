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


_VARIANTS = {"'": "['’‘ʼ]", '"': r'\s*["«»“”„]\s*', "-": "[-‐‑–—]", " ": r"\s+"}


def _pattern(part: str) -> str:
    """The regular expression that finds, in the text as printed, what `normal` holds equal."""
    pieces = re.split(r"(\.\.\.)", normal(part))
    out = ""
    for piece in pieces:
        if piece == "...":
            out += r"\s*(?:\.\.\.|…)"
            continue
        for char in piece:
            if char in ";:!?.,)":
                out += r"\s*" + re.escape(char)
            else:
                out += _VARIANTS.get(char) or re.escape(char)
    return out


def locate(quote: str, text: str) -> list[tuple[int, int]]:
    """Where each segment of the quote stands in the text, as (start, end); empty if one of them is
    missing. Same tolerance as `mismatch`."""
    found, position = [], 0
    for part in segments(quote):
        match = re.compile(_pattern(part)).search(text, position)
        if not match:
            return []
        start, end = match.span()
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        found.append((start, end))
        position = match.end()
    return found
