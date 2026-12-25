"""The citations of a final answer: which passage each quote comes from.

A quote stands between quotation marks; the passage ids stand in square brackets
after it, on the same line. A quote that the passage named after it does not hold
may take up a word quoted elsewhere in the page: it is then looked for in the
other passages cited, the nearest before it first. With no id after it, a single
word is left alone: it may be a word spoken of, not a quote.
"""

from __future__ import annotations

import re
from collections.abc import Callable

from src.ids import PASSAGE_ID_IN_TEXT
from src.trace.quotes import locate, mismatch, word_count

_QUOTE = re.compile(r"«([^«»]+)»|“([^“”]+)”|\"([^\"]+)\"")
_BRACKETS = re.compile(r"\[([^\[\]]*)\]")


def quoted_in(quote: str, text: str) -> bool:
    """Word for word, but for what setting a quote inside a sentence changes: the case of its first
    letter, and the punctuation at its end."""
    forms = _forms(quote)
    return bool(forms[0]) and any(mismatch(form, text) is None for form in forms)


def _forms(quote: str) -> list[str]:
    bare = quote.strip().rstrip(" .,;")
    return [bare, bare[:1].upper() + bare[1:], bare[:1].lower() + bare[1:]]


def locate_citation(quote: str, text: str) -> list[tuple[int, int]]:
    """Where a quote of the final answer stands in its passage, as tolerant as `quoted_in`."""
    return next((spans for form in _forms(quote) if form and (spans := locate(form, text))), [])


def find_citations(
    parts: list[str], text_of: Callable[[str], str | None]
) -> tuple[list[dict], list[tuple[int, str, bool]]]:
    """(citations, problems). A citation: its part, counted from 0, its passage, and the quote if
    there is one. A problem: its part, counted from 1, then a sentence, or, when the last item is
    true, the id of a passage that `text_of` does not give."""
    cited = [(p, m[0]) for p, text in enumerate(parts) for m in PASSAGE_ID_IN_TEXT.finditer(text)]
    texts = {passage: text_of(passage) for _, passage in cited}
    problems = [(p + 1, i, True) for p, i in dict.fromkeys(cited) if texts[i] is None]
    citations: list[dict] = []
    before: list[str] = []  # passages cited so far, in order
    for number, part in enumerate(parts):
        for line in part.split("\n"):
            named = [(m.start(), ids) for m in _BRACKETS.finditer(line)
                     if (ids := PASSAGE_ID_IN_TEXT.findall(m[1]))]  # fmt: skip
            marks = [(m.start(), m, None) for m in _QUOTE.finditer(line)]
            marks += [(start, None, ids) for start, ids in named]
            quoted: set[str] = set()
            for start, quote, ids in sorted(marks, key=lambda mark: mark[0]):
                if quote is None:
                    citations += [{"part": number, "passage": i} for i in ids if i not in quoted]
                    before += ids
                    quoted = set()
                    continue
                words = next(group for group in quote.groups() if group is not None).strip()
                after = next((ids for at, ids in named if at > start), [])
                if not after and word_count(words) < 2:
                    continue
                order = [*after, *reversed(before), *(i for _, i in cited)]
                source = next((i for i in order if texts[i] and quoted_in(words, texts[i])), None)
                if source:
                    citations.append({"part": number, "passage": source, "quote": words})
                    quoted.add(source)
                elif after and all(texts[i] is not None for i in after):
                    problems.append((
                        number + 1,
                        f"«{words}» is word for word in no passage cited; correct it, or, if it is "
                        "a title or your own word, take off the quotation marks",
                        False,
                    ))  # fmt: skip
    return citations, problems
