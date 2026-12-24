"""What a display needs beside a stored trace, worked out without a model and without a guess.

The trace itself is never changed: what is computed here is given apart, so that a display can tell
what was recorded from what was found afterwards. A link says that something was returned and then
taken up, never that it was the cause (dec-trace-format).
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta

from src.trace.citations import locate_citation
from src.trace.quotes import locate, normal
from src.trace.service import LEAD_TOOLS, TraceService, repeated_terms, repeated_words

_WORD = re.compile(r"[^\W_]+(?:-[^\W_]+)*")
LemmaOf = Callable[[str], str | None]


def state(trace: dict) -> str:
    """answered: the final page is recorded; closed: stopped without it; unfinished: not closed."""
    if trace.get("answer"):
        return "answered"
    return "closed" if trace.get("stop") else "unfinished"


def heading(trace: dict) -> dict:
    return {
        "trace_id": trace["trace_id"],
        "question": trace["question"],
        "created": trace["created"],
        "agent": trace.get("agent"),
        "format": trace.get("format"),
        "state": state(trace),
        "questions": len(trace["questions"]),
        "calls": len(trace["calls"]),
    }


def passage_ids(trace: dict) -> list[str]:
    """Every passage the trace met: returned, or only pointed to by a lexical tool."""
    met = (p for c in trace["calls"] for p in (*(c["returned"] or ()), *c.get("leads", ())))
    return list(dict.fromkeys(met))


def verdicts(trace: dict) -> dict[str, dict]:
    """The last verdict written on each question."""
    return {v["question"]: {"verdict": v["verdict"], "move": m["id"]}
            for m in trace["moves"] for v in m.get("verdicts") or ()}  # fmt: skip


def answers(trace: dict) -> dict[str, str]:
    """The last answer written on each question."""
    return {m["question"]: m["id"] for m in trace["moves"] if m["kind"] == "answers"}


def _over_before(call: dict, later: dict) -> bool:
    """Whether a call had answered when a later one was asked; times are kept to the second."""
    end = datetime.fromisoformat(call["time"]) + timedelta(milliseconds=call.get("ms") or 0)
    return end.replace(microsecond=0) <= datetime.fromisoformat(later["time"])


def words_taken_up(trace: dict, lemma_of: LemmaOf) -> dict[str, dict]:
    """Per call, the words of earlier lexical answers it says again. `recorded` as the server noted
    them, or `recomputed` by the same rule for a trace older than that note. Words the agent
    declared itself (`from_words`) are left out. A lexical call without its `result` gives none."""
    out = {}
    for n, call in enumerate(trace["calls"]):
        if "repeated_words" in call:
            out[call["id"]] = {"source": "recorded", "words": call["repeated_words"]}
            continue
        before = [c for c in trace["calls"][:n] if _over_before(c, call)]
        declared = {(normal(w["word"]).lower(), w["call"]) for w in call.get("from_words", ())}
        words = [w for w in repeated_words({**trace, "calls": before}, call["arguments"], lemma_of)
                 if (w["word"], w["call"]) not in declared]  # fmt: skip
        if words:
            out[call["id"]] = {"source": "recomputed", "words": words}
    return out


def terms_said_again(trace: dict, lemma_of: LemmaOf) -> dict[str, dict]:
    """Per query, the terms put to earlier lexical calls that it says again; same sources as
    `words_taken_up`. An older trace needs no `result` for it: the terms are in the arguments."""
    out = {}
    for n, call in enumerate(trace["calls"]):
        if "repeated_terms" in call:
            out[call["id"]] = {"source": "recorded", "terms": call["repeated_terms"]}
            continue
        before = [c for c in trace["calls"][:n] if _over_before(c, call)]
        if found := repeated_terms({**trace, "calls": before}, call["arguments"], lemma_of):
            out[call["id"]] = {"source": "recomputed", "terms": found}
    return out


def leads_opened(trace: dict) -> dict[str, list[str]]:
    """Per read_span, the earlier lexical calls that had pointed to its passage."""
    out = {}
    for n, call in enumerate(trace["calls"]):
        if call["tool"] == "read_span":
            passage = call["arguments"]["passage_id"]
            if found := [c["id"] for c in trace["calls"][:n]
                         if passage in c.get("leads", ()) and _over_before(c, call)]:  # fmt: skip
                out[call["id"]] = found
    return out


def _terms_asked(call: dict) -> list[str]:
    asked = [call["arguments"].get("term"), *(call["arguments"].get("terms") or ())]
    return [t for t in asked if t]


def terms(trace: dict, lemma_of: LemmaOf) -> list[dict]:
    """The terms put to the lexical tools, the calls that asked them, and the forms under which the
    inquiry (questions, notes, final page) says them: the same form, an inflected one the index is
    sure of, or one a tool counted under that very term."""
    parts = (trace.get("answer") or {}).get("parts", ())
    page = " ; ".join([
        trace["question"], *(p["text"] for p in parts),
        *(q[k] for q in trace["questions"] for k in ("text", "hypothesis", "expects") if q.get(k)),
        *(m["note"] for m in trace["moves"] if m.get("note")),
        *(v["note"] for m in trace["moves"] for v in m.get("verdicts") or () if v.get("note")),
    ])  # fmt: skip
    said = {w.lower() for w in _WORD.findall(page)}
    found: dict[str, dict] = {}
    for call in trace["calls"]:
        if call["tool"] not in LEAD_TOOLS:
            continue
        for term in _terms_asked(call):
            entry = found.setdefault(normal(term).lower(), {"term": term, "calls": [], "forms": {}})
            if call["id"] not in entry["calls"]:
                entry["calls"].append(call["id"])
            for counted in call.get("result", {}).get("counted", ()):
                if isinstance(counted, dict) and counted.get("lemma") == normal(term).lower():
                    entry["forms"].update(dict.fromkeys(counted.get("forms", ())))
    for key, entry in found.items():
        forms = {key, *(normal(f).lower() for f in entry["forms"])}
        if len(_WORD.findall(key)) == 1:
            lemma = lemma_of(key) or key
            forms |= {w for w in said if lemma_of(w) == lemma}
        entry["forms"] = sorted(
            (f for f in forms if locate_word(f, page)), key=lambda f: (-len(f), f)
        )
    return list(found.values())


def locate_word(word: str, text: str) -> bool:
    return bool(re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", normal(text).lower()))


def computed(trace: dict, lemma_of: LemmaOf) -> dict:
    return {
        "state": state(trace),
        "statuses": TraceService.status(trace),
        "verdicts": verdicts(trace),
        "answers": answers(trace),
        "words_taken_up": words_taken_up(trace, lemma_of),
        "terms_said_again": terms_said_again(trace, lemma_of),
        "leads_opened": leads_opened(trace),
        "terms": terms(trace, lemma_of),
    }


def _evidence(trace: dict, passage: str) -> Iterable[str]:
    for r in trace["relations"]:
        if r["passage"] == passage:
            yield r["quote"]
    for m in trace["moves"]:
        for support in (m, *(m.get("verdicts") or ())):
            for e in support.get("rests_on", ()):
                if isinstance(e, dict) and e["passage"] == passage:
                    yield e["quote"]


def marks(trace: dict, passage: str, text: str) -> list[dict]:
    """Where the quotes of a passage stand in its text: `answer` for those of the final page,
    `inquiry` for those noted on the way. In order; they may overlap."""
    cited = (c["quote"] for c in (trace.get("answer") or {}).get("citations", ())
             if c["passage"] == passage and c.get("quote"))  # fmt: skip
    spans = {("answer", *span) for quote in cited for span in locate_citation(quote, text)}
    spans |= {("inquiry", *s) for quote in _evidence(trace, passage) for s in locate(quote, text)}
    return [{"kind": kind, "start": start, "end": end}
            for kind, start, end in sorted(spans, key=lambda s: (s[1], s[2], s[0]))]  # fmt: skip
