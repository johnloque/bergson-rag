"""Deterministic citation checks on an answer written from retrieved chunks.
No LLM call. Kept from the removed local pipeline to check an agent's cited
answers (task-trace-metrics).

`check_structure` reports:

- citations: chunk_ids cited in `[chunk_id]` brackets, and those absent
  from the chunks the answer was written from (`unknown_citations`);
- fabricated titles: a title cued by "intitulé(e)" that matches none of the
  corpus's works or anthology texts (`src.works.WORKS`, `src.works.TEXTS`);
- title/year mismatches: a known title with a wrong year within
  `_YEAR_CONTEXT_WINDOW` characters of the cue, checked against the text's
  own year for anthology texts (1919_ES, 1934_PM).

Title extraction is cue-anchored on purpose, so genuine quotations are not
flagged; a fabrication phrased without the cue is not caught.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Sequence
from dataclasses import dataclass

from src.retrieval.confidence import SelectedChunk
from src.works import TEXTS, WORKS

# Any bracketed text; see `_extract_citations` for why it is not shaped
# like a chunk_id.
CITATION_PATTERN = re.compile(r"\[([^\[\]]+)\]")

# The corpus's fixed, closed set of 8 works (docs/legacy/ROADMAP.md scope
# decision) — canonical title plus any alternate/subtitle actually present
# in the source XML. Derived from `src.works.WORKS` (`fix/title-year-grounding`)
# rather than an independently hardcoded copy, so this and
# `check_title_year_mismatch` below can't drift apart on what a "real" title
# is; `WORKS` itself is still hardcoded, not read from
# `data/processed/works/*.json` (a gitignored build artifact) — this module
# must work before any ingestion has run (a fresh checkout, CI).
KNOWN_WORK_TITLES: dict[str, tuple[str, ...]] = {
    work_id: (metadata.title, *metadata.alt_titles) for work_id, metadata in WORKS.items()
}

# The individually-dated texts within 1919_ES/1934_PM (Sprint 11,
# `feat/backend-reference-data`) — see "Text-level titles" above. Derived
# from `src.works.TEXTS`, same drift-avoidance reasoning as
# `KNOWN_WORK_TITLES`.
KNOWN_TEXT_TITLES: dict[str, tuple[str, ...]] = {
    work_id: tuple(text.title for text in texts) for work_id, texts in TEXTS.items()
}


def _normalize_title(title: str) -> str:
    """Accent/case/punctuation-insensitive comparison key — a judge-free
    string match still has to tolerate "L'Évolution créatrice" vs. "l
    evolution creatrice", not just byte-identical strings."""
    decomposed = unicodedata.normalize("NFKD", title)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    stripped = stripped.replace("’", "'").lower()
    stripped = re.sub(r"[^a-z0-9']+", " ", stripped)
    return re.sub(r"\s+", " ", stripped).strip()


_KNOWN_TITLES_NORMALIZED = frozenset(
    _normalize_title(title)
    for titles in (*KNOWN_WORK_TITLES.values(), *KNOWN_TEXT_TITLES.values())
    for title in titles
)

# Anchored on the "intitulé(e)" cue specifically, not any quoted span — see
# this module's docstring ("Prose-embedded title fabrication") for why: a
# quoted span without this cue is often a genuine verbatim quotation from a
# chunk, which must not be flagged. Both real fabrications this check was
# built from actually used this exact cue word.
_TITLE_CUE_PATTERN = re.compile(r"intitulée?\s*[«\"“]([^»\"”]{2,150})[»\"”]", re.IGNORECASE)


def _extract_cited_titles(answer: str) -> tuple[str, ...]:
    """Quoted work titles `answer` introduces with "intitulé(e)" —
    order-preserved, de-duplicated."""
    found = [match.group(1).strip() for match in _TITLE_CUE_PATTERN.finditer(answer)]
    return tuple(dict.fromkeys(t for t in found if t))


def check_title_fabrication(answer: str) -> tuple[str, ...]:
    """Titles `answer` names (via the "intitulé(e)" cue) that don't match,
    after normalization, any of the corpus's known 8 work titles/alternate
    titles — purely deterministic, no LLM call, no dependency on `chunks`
    (the check is against the whole corpus, not just the chunks the answer
    was written from)."""
    return tuple(
        title
        for title in _extract_cited_titles(answer)
        if _normalize_title(title) not in _KNOWN_TITLES_NORMALIZED
    )


# normalized title -> (work_id, correct_year) — the year is the *text's*
# own year for a text-level title, the *work's* for a work-level one (see
# "Text-level titles" above). Text-level entries are added after work-level
# ones so a (real, not observed) collision would resolve to the more
# specific text-level year rather than the coarser work-level one.
_TITLE_ATTRIBUTION: dict[str, tuple[str, int]] = {
    _normalize_title(title): (work_id, metadata.year)
    for work_id, metadata in WORKS.items()
    for title in (metadata.title, *metadata.alt_titles)
}
_TITLE_ATTRIBUTION.update(
    {
        _normalize_title(text.title): (work_id, text.year)
        for work_id, texts in TEXTS.items()
        for text in texts
    }
)

# A 4-digit year, anchored so it doesn't match inside a work_id/chunk_id
# token like "1907_EC" or "bergson_1907_EC_s1_c5" (the trailing "_" is a word
# character, same class as the preceding digit, so \b doesn't fall between
# them — deliberate, not an oversight: a chunk_id mentioned near a title is
# not the model's own year claim about that title).
_YEAR_PATTERN = re.compile(r"(?<!\d)(1[89]\d{2})(?!\d)(?!_)")

# Characters searched before/after each "intitulé(e)" cue match for a year
# claim — see the module docstring ("Title+year pairing") for why this is a
# documented placeholder, not a fit threshold.
_YEAR_CONTEXT_WINDOW = 60


@dataclass(frozen=True)
class TitleYearMismatch:
    """A known, real title (`title`, matching `work_id`) that `answer`
    pairs with a year other than that work's real `correct_year` —
    `claimed_years` holds whichever wrong year(s) appeared near the title's
    "intitulé(e)" mention."""

    title: str
    work_id: str
    correct_year: int
    claimed_years: tuple[int, ...]


def check_title_year_mismatch(answer: str) -> tuple[TitleYearMismatch, ...]:
    """For each "intitulé(e)"-cued title in `answer` that matches a real
    known work (an unmatched one is `check_title_fabrication`'s job, not
    this check's), flags it if a year mentioned within
    `_YEAR_CONTEXT_WINDOW` characters of the cue doesn't match that work's
    real publication year. Purely deterministic, no LLM call, no dependency
    on `chunks` — same discipline as `check_title_fabrication`."""
    mismatches = []
    for match in _TITLE_CUE_PATTERN.finditer(answer):
        title = match.group(1).strip()
        attribution = _TITLE_ATTRIBUTION.get(_normalize_title(title))
        if attribution is None:
            continue
        work_id, correct_year = attribution
        start = max(0, match.start() - _YEAR_CONTEXT_WINDOW)
        end = min(len(answer), match.end() + _YEAR_CONTEXT_WINDOW)
        context = answer[start:end]
        claimed_years = tuple(
            sorted({int(year) for year in _YEAR_PATTERN.findall(context)} - {correct_year})
        )
        if claimed_years:
            mismatches.append(
                TitleYearMismatch(
                    title=title,
                    work_id=work_id,
                    correct_year=correct_year,
                    claimed_years=claimed_years,
                )
            )
    return tuple(mismatches)


def _extract_citations(answer: str) -> tuple[str, ...]:
    """chunk_ids cited in `answer`, in the `[chunk_id]` bracket form
    answers are asked to use — order-preserved, de-duplicated. A single bracket may list more
    than one chunk_id (comma/semicolon-separated); each is extracted
    individually.

    `CITATION_PATTERN` is deliberately shape-agnostic —
    `\\[([^\\[\\]]+)\\]`, any bracketed text, not a chunk_id-shaped pattern
    like `\\d+_[A-Z]+_c\\d+`. Two reasons, not one:

    1. A shape pattern would be wrong on real data. `1932_2S` is a real
       work_id (`data/processed/chunks/1932_2S.json`) whose segment after
       the first underscore starts with a digit, not a letter — an
       `[A-Z]+`-style pattern would fail to recognize a genuine citation
       like `1932_2S_c62` (a real legacy chunk_id seen in this project's own
       `eval/results/ragas_checkpoint.jsonl` output, now
       `bergson_1932_2S_s1_c62`) as a citation at all.
    2. Even a token that *is* shaped exactly like a chunk_id can still be
       wrong — out of range, or naming a real chunk_id from outside this
       answer's `chunks`. The question this check actually needs answered
       is "was this exact id in the chunks the answer was written from,"
       which only the `known_ids` set-membership test in `check_structure`
       below can answer; a shape regex could never substitute for it, so
       adding one would only add a way to be wrong (case 1) without removing
       the need for the real check.

    A side benefit of staying shape-agnostic: a malformed or hallucinated
    id still gets extracted as a citation candidate and then correctly
    lands in `unknown_citations` (surfaced to the user via
    `CitationFlag.tsx`) rather than silently failing to match and
    disappearing as if no citation were there at all — a guardrail should
    flag an unresolved reference, not lose it. `frontend/src/lib/
    citationLinkPlugin.ts` mirrors this same two-step (shape-agnostic
    bracket/token extraction, then membership) for the same reasons, since
    it has to agree with this function on what counts as a citation."""
    found: list[str] = []
    for bracket in CITATION_PATTERN.findall(answer):
        for token in re.split(r"[,;]\s*", bracket):
            token = token.strip()
            if token:
                found.append(token)
    return tuple(dict.fromkeys(found))


@dataclass(frozen=True)
class StructuralCheck:
    """Layer 1: deterministic, no LLM call. `has_citation`/`passed` are
    derived from `citations`/`unknown_citations`/`fabricated_titles`, not
    stored redundantly."""

    citations: tuple[str, ...]
    unknown_citations: tuple[str, ...]  # cited chunk_ids absent from `chunks`
    # Quoted work titles the answer names that don't match any of the
    # corpus's 8 real works (`check_title_fabrication`, Sprint 10).
    fabricated_titles: tuple[str, ...] = ()
    # Real, known titles the answer pairs with the wrong publication year
    # (`check_title_year_mismatch`, `fix/title-year-grounding`).
    title_year_mismatches: tuple[TitleYearMismatch, ...] = ()

    @property
    def has_citation(self) -> bool:
        return bool(self.citations)

    @property
    def passed(self) -> bool:
        return (
            self.has_citation
            and not self.unknown_citations
            and not self.fabricated_titles
            and not self.title_year_mismatches
        )


def check_structure(answer: str, chunks: Sequence[SelectedChunk]) -> StructuralCheck:
    """Every citation `answer` makes must name a chunk_id present in
    `chunks`, and at least one citation must be present — purely structural,
    no LLM call. Also runs `check_title_fabrication` and
    `check_title_year_mismatch` (see module docstring)."""
    known_ids = {chunk.chunk_id for chunk in chunks}
    citations = _extract_citations(answer)
    unknown = tuple(citation for citation in citations if citation not in known_ids)
    fabricated_titles = check_title_fabrication(answer)
    title_year_mismatches = check_title_year_mismatch(answer)
    return StructuralCheck(
        citations=citations,
        unknown_citations=unknown,
        fabricated_titles=fabricated_titles,
        title_year_mismatches=title_year_mismatches,
    )
