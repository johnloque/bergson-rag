"""The trace of an agent's reasoning on one question (dec-trace-format).

Two layers kept apart: relations the text states, each with a verified quote,
and the agent's moves, signed as interpretation; a question tree rooted in the
user's question; the calls, logged by the server itself. Append-only: a change
of mind is a new move. Each write is atomic: one error and nothing is stored.
"""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable, Collection, Iterable
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from uuid import uuid4

import yaml

from src.ids import parse_passage_id
from src.trace.citations import find_citations
from src.trace.model import (
    Answer,
    End,
    Evidence,
    Move,
    Question,
    Relation,
    ResultRef,
    Stop,
    WordRef,
)
from src.trace.quotes import contains, mismatch, normal, word_count
from src.trace.store import TraceStore

# 2: what the lexical tools returned, and verdicts. 3: every sub-question has its starting point.
FORMAT = 3
SCHEMA = Path(__file__).resolve().parents[2] / "knowledge" / "schema.yaml"
MAX_CALLS = 40  # dec-tree-building-beta-then-planned: only ensures the loop stops
UNCOUNTED_TOOLS = {"read_span"}  # reading on is not a new call (eval/harness/typology_trees.md)
# Lexical tools return leads, not passages read; they have a limit of their own.
LEAD_TOOLS = {"uses_by_work", "cooccurrence", "lexical_field", "sort_uses"}
MAX_LEAD_CALLS = 40
MAX_DEPTH = 3  # below q0; a counter-check may hang one level lower
QUOTE_WORDS = (3, 80)
MAX_ASIDE = 5  # passages under one reason: a longer list says nothing precise of each
ACROSS_WORKS = 4  # query type: follow a notion across works
CONCLUSIONS = {"astonishment", "tension", "links", "answers"}  # a question may start from one
COMPUTED_MODES = {("mentionne", "simple")}
IDS = {"question": re.compile(r"q[1-9]\d*"), "relation": re.compile(r"r\d+"),
       "move": re.compile(r"m\d+")}  # fmt: skip


_TOKEN = re.compile(r"\w+(?:-\w+)*")


class TraceError(Exception):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


@cache
def text_relations() -> dict[str, dict]:
    """The relations an agent may state from a passage, from knowledge/schema.yaml."""
    relations = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))["relations"]
    return {
        name: spec
        for name, spec in relations.items()
        if spec.get("source") == "text" and spec.get("extract", True)
    }


def words_returned(call: dict) -> set[str]:
    """The words a lexical call brought, without those it was asked about."""
    result = call.get("result", {})
    words = {item["word"] for key in ("neighbours", "alone", "expressions", "partners")
             for item in result.get(key, ())}  # fmt: skip
    for group in result.get("groups", ()):  # those of sort_uses hold contexts, not words
        words.update(item["word"] for item in group.get("words", ()))
        words.update(group.get("also", ()))
    words.update(result.get("holding_it", ()))
    words.update(item["lemma"] for item in result.get("counted", ()))
    asked = [call["arguments"].get("term"), *(call["arguments"].get("terms") or ())]
    return {normal(w).lower() for w in words} - {normal(w).lower() for w in asked if w}


def works_told(result: dict) -> set[str]:
    """The works a lexical result speaks of, those where the term is absent included."""
    works = result.get("works") or ()
    counted = works if isinstance(works, dict) else (w["work_id"] for w in works)
    return {*counted, *(result.get("absent_from") or ())}


def _says(text: str, word: str) -> bool:
    """Whole word, same form: « espace » is not said by « espace-temps » nor by « espaces »."""
    return bool(re.search(rf"(?<![\w-]){re.escape(word)}(?![\w-])", normal(text).lower()))


def repeated_words(
    trace: dict, arguments: dict, lemma_of: Callable[[str], str | None] = lambda _: None
) -> list[dict]:
    """The words of earlier lexical calls that a query or a lexical call says again, but for those
    of the user's question. The same form, or, for a single word, an inflected form (`as`) that
    `lemma_of` gives without doubt; never another word of the family. A fact, not a cause: the word
    came back, then was used; the agent may have had it from elsewhere."""
    asked = [arguments.get("query"), arguments.get("term"), *(arguments.get("terms") or ())]
    text = " ; ".join(a for a in asked if a)
    brought = [(word, c["id"]) for c in trace["calls"] for word in sorted(words_returned(c))]
    if not text or not brought:
        return []

    def inflected(text: str) -> dict[str, str]:
        forms = _TOKEN.findall(normal(text).lower())
        return {lemma: form for form in forms if (lemma := lemma_of(form))}

    own, said = inflected(trace["question"]), inflected(text)
    found = []
    for word, call in brought:
        if word in own or _says(trace["question"], word):
            continue
        if _says(text, word):
            found.append({"word": word, "call": call})
        elif word in said:
            found.append({"word": word, "call": call, "as": said[word]})
    return found


def repeated_terms(
    trace: dict, arguments: dict, lemma_of: Callable[[str], str | None] = lambda _: None
) -> list[dict]:
    """The terms put to earlier lexical calls that a query says again, with those calls: the same
    form, or an inflected one (`as`) for a single word. Those of the user's question are kept: the
    agent chose to look into them. A fact, not a cause."""
    query = arguments.get("query")
    if not query:
        return []
    asked: dict[str, list[str]] = {}
    for c in trace["calls"]:
        # A call still running or failed has told the agent nothing yet
        if c["tool"] in LEAD_TOOLS and c["returned"] is not None and not c.get("failed"):
            for term in (c["arguments"].get("term"), *(c["arguments"].get("terms") or ())):
                if term:
                    calls = asked.setdefault(normal(term).lower(), [])
                    calls += [c["id"]] if c["id"] not in calls else []
    if not asked:  # `lemma_of` loads the lexical index: not for a trace with no lexical call
        return []
    forms = {lemma: form for form in _TOKEN.findall(normal(query).lower())
             if (lemma := lemma_of(form))}  # fmt: skip
    found = []
    for term, calls in asked.items():
        if _says(query, term):
            found.append({"term": term, "calls": calls})
        elif said := forms.get(lemma_of(term) or term):
            found.append({"term": term, "calls": calls, "as": said})
    return found


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class TraceService:
    def __init__(
        self,
        store: TraceStore,
        passage_text: Callable[[str], str | None],
        corpus_id: str,
        works: Collection[str],
        lemma_of: Callable[[str], str | None] = lambda _: None,
    ) -> None:
        self.store = store
        self.passage_text = passage_text
        self.corpus_id = corpus_id
        self.works = works
        self.lemma_of = lemma_of
        self._lock = threading.Lock()

    # --- writing the trace -------------------------------------------------

    def write(
        self,
        trace_id: str | None = None,
        question: str | None = None,
        types: list[int] | None = None,
        agent: str | None = None,
        questions: Iterable[Question] = (),
        relations: Iterable[Relation] = (),
        moves: Iterable[Move] = (),
        stop: Stop | None = None,
        hypothesis: str | None = None,
        answer: Answer | None = None,
    ) -> dict:
        """Open a trace (no trace_id), append to one, or give a closed one its answer. Returns a
        summary."""
        with self._lock:
            if trace_id is None:
                trace = self._new(question, types, agent, hypothesis)
            else:
                trace = self._load(trace_id)
                if question or types or agent or hypothesis:
                    raise TraceError(
                        [
                            "question, types, agent and hypothesis are given only when opening; a "
                            "new question has its own hypothesis"
                        ]
                    )
            if answer:
                if trace_id is None or questions or relations or moves or stop:
                    raise TraceError(["the answer goes alone, in a call after the one that stops"])
                self._answer(trace, answer)
                self.store.save(trace)
                return {**self.summary(trace), "added": []}
            if trace["stop"]:
                raise TraceError([f"trace {trace['trace_id']} is closed"])
            added = self._append(trace, list(questions), list(relations), list(moves), stop)
            self.store.save(trace)
            return {**self.summary(trace), "added": added}

    def _new(
        self,
        question: str | None,
        types: list[int] | None,
        agent: str | None,
        hypothesis: str | None,
    ) -> dict:
        problems = []
        if not question or not question.strip():
            problems.append("opening a trace needs the user's question, word for word")
        if not types or any(not 1 <= t <= 9 for t in types):
            problems.append("opening a trace needs its query types, each from 1 to 9")
        if problems:
            raise TraceError(problems)
        root = {"id": "q0", "text": question, "kind": "question", "parent": None}
        if hypothesis:
            root["hypothesis"] = hypothesis
        return {
            "trace_id": f"t-{datetime.now(UTC):%Y%m%d}-{uuid4().hex[:8]}",
            "format": FORMAT,
            "question": question,
            "types": list(dict.fromkeys(types)),
            "corpus_id": self.corpus_id,
            "agent": agent,
            "created": now(),
            "questions": [root],
            "calls": [],
            "relations": [],
            "moves": [],
            "stop": None,
        }

    def _load(self, trace_id: str) -> dict:
        try:
            return self.store.load(trace_id)
        except KeyError:
            raise TraceError([f"unknown trace_id {trace_id!r}"]) from None

    def _append(
        self,
        trace: dict,
        questions: list[Question],
        relations: list[Relation],
        moves: list[Move],
        stop: Stop | None,
    ) -> list[str]:
        problems: list[str] = []
        taken = {item["id"] for part in ("questions", "relations", "moves") for item in trace[part]}
        for kind, items in (("question", questions), ("relation", relations), ("move", moves)):
            for item in items:
                if not IDS[kind].fullmatch(item.id):
                    problems.append(f"{item.id}: a {kind} id looks like {IDS[kind].pattern}")
                elif item.id in taken:
                    problems.append(f"{item.id}: id already used")
                taken.add(item.id)

        nodes = {q["id"]: q for q in trace["questions"]}
        for q in questions:
            problems += [f"{q.id}: {p}" for p in self._check_question(q, nodes)]
            nodes[q.id] = self._node(q)

        returned = self._returned(trace)
        relation_ids = {r["id"] for r in trace["relations"]} | {r.id for r in relations}
        move_ids = {m["id"] for m in trace["moves"]} | {m.id for m in moves}
        for r in relations:
            problems += [f"{r.id}: {p}" for p in self._check_relation(r, nodes, returned)]
        for m in moves:
            problems += [
                f"{m.id}: {p}" for p in self._check_move(m, nodes, returned, relation_ids, move_ids)
            ]
        problems += self._check_starts(trace, questions, moves)
        if stop:
            new_relations = [r.model_dump(by_alias=True) for r in relations]
            new_moves = [m.model_dump() for m in moves]
            problems += self._check_stop(trace, stop, nodes, new_relations, new_moves)
        if problems:
            raise TraceError(problems)

        trace["questions"] += [self._node(q) for q in questions]
        trace["relations"] += [
            {**r.model_dump(by_alias=True, exclude_none=True), "layer": "text"} for r in relations
        ]
        trace["moves"] += [
            {**m.model_dump(exclude_none=True, exclude_defaults=True), "kind": m.kind,
             "signed": "interpretation"}
            for m in moves
        ]  # fmt: skip
        if stop:
            trace["stop"] = {**stop.model_dump(), "calls": self._counted(trace), "time": now()}
        return [item.id for item in (*questions, *relations, *moves)]

    @staticmethod
    def _node(q: Question) -> dict:
        return q.model_dump(exclude_none=True)

    def _check_starts(self, trace: dict, questions: list[Question], moves: list[Move]) -> list[str]:
        """Each new question has one starting point, found in the inquiry before it. That it did
        give rise to the question cannot be checked."""
        problems = []
        new = {q.id for q in questions}
        raised = [m.creates for m in moves if m.kind == "raises"]
        for q in questions:
            if raised.count(q.id) != 1:
                problems.append(
                    f"{q.id}: one `raises` move of this call must create it, resting on what it "
                    "starts from: a passage, a result of a lexical tool or an earlier conclusion"
                )
        kinds = {m["id"]: m["kind"] for m in trace["moves"]}
        about: dict[str, set[str | None]] = {}
        later = {m.id for m in moves}
        for m in moves:
            later.discard(m.id)
            if m.kind == "raises":
                if m.creates not in new:
                    problems.append(f"{m.id}: raises creates a question of the same call")
                if len(m.rests_on) != 1:
                    problems.append(
                        f"{m.id}: a question has one starting point, {len(m.rests_on)} given; if "
                        "two readings call for it together, write the tension or links first"
                    )
                for ref in m.rests_on:
                    if isinstance(ref, ResultRef):
                        problems += [f"{m.id}: {p}" for p in self._check_result(trace, ref)]
                    elif not isinstance(ref, str):
                        continue  # a passage, checked with the quotes of all moves
                    elif ref in later:
                        problems.append(f"{m.id}: {ref} comes after: a starting point comes first")
                    elif ref in kinds:
                        if kinds[ref] not in CONCLUSIONS:
                            problems.append(f"{m.id}: {ref} ({kinds[ref]}) is not a conclusion")
                        elif m.creates in about.get(ref, ()):
                            problems.append(f"{m.id}: {ref} is already about {m.creates}")
            elif any(isinstance(ref, ResultRef) for ref in m.rests_on):
                problems.append(f"{m.id}: only raises rests on the result of a lexical tool")
            kinds[m.id] = m.kind
            about[m.id] = {m.question, *(v.question for v in m.verdicts)}
        return problems

    def _check_result(self, trace: dict, ref: ResultRef) -> list[str]:
        call = next((c for c in trace["calls"] if c["id"] == ref.call), None)
        if call is None:
            return [f"unknown call {ref.call}"]
        if call["tool"] not in LEAD_TOOLS:
            return [f"{ref.call} is not a lexical call: start from a passage it returned"]
        if call["returned"] is None or call.get("failed") or "result" not in call:
            return [f"{ref.call} returned nothing"]
        if sum(v is not None for v in (ref.word, ref.work, ref.group)) > 1:
            return ["a result is one word, one work or one group"]
        result = call["result"]
        if ref.word and normal(ref.word).lower() not in words_returned(call):
            return [f"{ref.call} did not bring «{ref.word}»: give a word as the tool returned it"]
        if ref.work and ref.work not in works_told(result):
            return [f"{ref.call} says nothing of {ref.work}"]
        if ref.group and ref.group > len(result.get("groups", ())):
            return [f"{ref.call} has {len(result.get('groups', ()))} groups, not {ref.group}"]
        return []

    def _check_question(self, q: Question, nodes: dict) -> list[str]:
        if q.parent not in nodes:
            return [f"parent {q.parent} does not exist (yet)"]
        problems = self._check_works([q.work] if q.work else [])
        depth = self._depth(q.parent, nodes) + 1
        if q.kind == "question":
            if q.type is None:
                problems.append("a question needs its type")
            if depth > MAX_DEPTH:
                problems.append(f"depth {depth} below q0, at most {MAX_DEPTH}")
        else:
            if q.type is not None:
                problems.append("a counter_check has no type")
            if depth > MAX_DEPTH + 1:
                problems.append(f"counter_check at depth {depth}, at most {MAX_DEPTH + 1}")
        return problems

    def _check_works(self, works: list[str]) -> list[str]:
        return [f"unknown work {w}, known: {', '.join(self.works)}"
                for w in works if w not in self.works]  # fmt: skip

    @staticmethod
    def _depth(question_id: str, nodes: dict) -> int:
        depth = 0
        while nodes[question_id].get("parent"):
            question_id = nodes[question_id]["parent"]
            depth += 1
        return depth

    def _check_quote(self, passage: str, quote: str, returned: dict) -> list[str]:
        text = self.passage_text(passage)
        if text is None:
            return [f"unknown passage {passage}"]
        problems = []
        if passage not in returned["all"]:
            problems.append(self._not_returned(passage, returned))
        low, high = QUOTE_WORDS
        if not low <= word_count(quote) <= high:
            problems.append(f"quote of {word_count(quote)} words, {low} to {high} expected")
        if wrong := mismatch(quote, text):
            problems.append(f"quote not verbatim in {passage}: {wrong}")
        return problems

    @staticmethod
    def _not_returned(passage: str, returned: dict) -> str:
        if passage in returned["leads"]:
            return f"{passage} is only a lead: open it with read_span before relying on it"
        return f"{passage} was returned by no call of this trace"

    def _check_relation(self, r: Relation, nodes: dict, returned: dict) -> list[str]:
        spec = text_relations()[r.relation]
        problems = []
        if r.question not in nodes:
            problems.append(f"unknown question {r.question}")
        if r.call is not None:
            if r.call not in returned["by_call"]:
                problems.append(f"unknown call {r.call}")
            elif r.passage not in returned["by_call"][r.call]:
                problems.append(f"{r.call} did not return {r.passage}")
        modes = spec.get("attributes", {}).get("mode")
        if modes is None and r.mode is not None:
            problems.append(f"{r.relation} has no mode")
        if modes is not None and (r.mode not in modes or (r.relation, r.mode) in COMPUTED_MODES):
            allowed = [m for m in modes if (r.relation, m) not in COMPUTED_MODES]
            problems.append(f"mode {r.mode} of {r.relation}, expected one of {allowed}")
        problems += self._check_quote(r.passage, r.quote, returned)
        text = self.passage_text(r.passage)
        if text is None:
            return problems
        if not contains(r.quote, r.cue):
            problems.append(f"cue «{r.cue}» is not in the quote")
        if r.rapporte and not contains(text, r.rapporte):
            problems.append(f"holder «{r.rapporte}» is not in the passage")
        source = r.source
        if source is None and spec["domain"] == ["Passage"]:
            source = End(type="Passage")
        if source is None:
            problems.append(f"{r.relation} needs its `from` end")
            return problems
        targets = spec.get("mode_range", {}).get(r.mode, spec["range"])
        for side, end, allowed in (("from", source, spec["domain"]), ("to", r.target, targets)):
            if end.type not in allowed:
                problems.append(f"{end.type} not allowed as `{side}` of {r.relation}: {allowed}")
            if end.type == "Passage":
                continue
            if not end.words or not contains(text, end.words):
                problems.append(f"`{side}` is not made of words of the passage: {end.words}")
            if end.antecedent:
                problems += [
                    f"antecedent of `{side}`: {p}"
                    for p in self._check_words(end.antecedent.passage, end.antecedent.words,
                                               returned)
                ]  # fmt: skip
        if spec.get("same_type") and source.type != r.target.type:
            problems.append("ends of different types")
        return problems

    def _check_words(self, passage: str, words: str, returned: dict) -> list[str]:
        text = self.passage_text(passage)
        if text is None:
            return [f"unknown passage {passage}"]
        if passage not in returned["all"]:
            return [self._not_returned(passage, returned)]
        return [] if contains(text, words) else [f"«{words}» is not in {passage}"]

    def _check_move(
        self, m: Move, nodes: dict, returned: dict, relation_ids: set, move_ids: set
    ) -> list[str]:
        problems = self._check_verdicts(m, nodes)
        # A report on several questions keeps its evidence with each verdict.
        rests_on = [*m.rests_on, *(ref for v in m.verdicts for ref in v.rests_on)]
        for ref in rests_on:
            if isinstance(ref, Evidence):
                problems += self._check_quote(ref.passage, ref.quote, returned)
            elif isinstance(ref, ResultRef):
                continue  # see _check_starts
            elif ref == m.id:
                problems.append("a move cannot rest on itself")
            elif ref not in relation_ids | move_ids:
                problems.append(f"rests on unknown {ref}")
        for ref in [m.question, m.creates, *m.questions]:
            if ref is not None and ref not in nodes:
                problems.append(f"unknown question {ref}")
        needs = {"astonishment": 1, "raises": 1, "tension": 1, "links": 2, "answers": 1,
                 "reshapes": 0, "sets_aside": 0}[m.kind]  # fmt: skip
        if len(rests_on) < needs:
            problems.append(f"{m.kind} rests on at least {needs} relation, move or quote")
        elif m.kind == "astonishment" and not any(
            isinstance(ref, Evidence) or ref in relation_ids for ref in rests_on
        ):
            problems.append("astonishment rests on a reading: a relation or a {passage, quote}")
        if m.kind in ("tension", "answers") and m.question is None:
            problems.append(f"{m.kind} names its question")
        if m.kind == "reshapes":
            least = {"merge": 2, "redirect": 2, "split": 3, "drop": 1}.get(m.action)
            if least is None:
                problems.append("reshapes needs an action: merge, redirect, split or drop")
            elif len(m.questions) < least:
                problems.append(f"{m.action} concerns at least {least} questions")
            if "q0" in m.questions[:1]:
                problems.append("the user's question q0 cannot be reshaped")
        elif m.action or m.questions:
            problems.append("action and questions belong to reshapes")
        if m.kind != "raises" and m.creates:
            problems.append("creates belongs to raises")
        if m.kind == "sets_aside":
            if not m.passages and not m.works:
                problems.append("sets_aside names the passages or works it leaves unused")
            if len(m.passages) > MAX_ASIDE:
                problems.append(
                    f"sets aside {len(m.passages)} passages, at most {MAX_ASIDE} per reason: split "
                    "them and say of each group what it lacks"
                )
            problems += self._check_works(m.works)
            problems += [
                self._not_returned(p, returned) for p in m.passages if p not in returned["all"]
            ]
        elif m.passages or m.works:
            problems.append("passages and works belong to sets_aside")
        return problems

    @staticmethod
    def _check_verdicts(m: Move, nodes: dict) -> list[str]:
        if not m.verdicts:
            return []
        if m.kind not in ("astonishment", "answers"):
            return ["verdicts belong to astonishment and answers"]
        problems = []
        judged = [v.question for v in m.verdicts]
        if len(set(judged)) < len(judged):
            problems.append("one verdict per question")
        if m.kind == "answers" and judged != [m.question]:
            problems.append("answers gives the verdict of its own question only")
        for v in m.verdicts:
            if v.question not in nodes:
                problems.append(f"verdict on unknown question {v.question}")
            elif not nodes[v.question].get("hypothesis"):
                problems.append(f"verdict on {v.question}, which has no hypothesis")
            if len(m.verdicts) > 1:
                if not v.note:
                    problems.append(f"verdict on {v.question}: several verdicts, each needs a note")
                if not v.rests_on and v.verdict != "open":
                    problems.append(
                        f"verdict on {v.question}: several verdicts, each rests on its own passages"
                    )
        return problems

    def _answer(self, trace: dict, answer: Answer) -> None:
        """Add the page given to the user, its citations found and checked."""
        if not trace["stop"]:
            raise TraceError(["close the trace with stop before recording the answer"])
        if trace.get("answer"):
            raise TraceError([f"trace {trace['trace_id']} already has its answer"])
        returned = self._returned(trace)
        known = {item["id"] for part in ("relations", "moves") for item in trace[part]}
        problems = [self._not_returned(p, returned)
                    for p in answer.passages if p not in returned["all"]]  # fmt: skip
        if len(set(answer.passages)) < len(answer.passages):
            problems.append("passages: the same passage twice")
        # A page holds every paragraph; an agent once sent its first two, and it is kept only once.
        page = " ".join(part.text for part in answer.parts)
        ranked, absent = len(answer.passages), [p for p in answer.passages if p not in page]
        if len(absent) * 2 > ranked:
            problems.append(
                f"the page cites {ranked - len(absent)} of the {ranked} passages "
                f"said to answer best, {', '.join(absent)} left out: send the whole page, "
                "every paragraph in `parts`, each passage with its id; it is recorded only once"
            )
        for number, part in enumerate(answer.parts, 1):
            problems += [
                f"part {number}: rests on unknown {r}" for r in part.rests_on if r not in known
            ]
        citations, wrong = find_citations(
            [part.text for part in answer.parts],
            lambda p: self.passage_text(p) if p in returned["all"] else None,
        )
        problems += [
            f"part {number}: {self._not_returned(problem, returned) if passage else problem}"
            for number, problem, passage in wrong
        ]
        if problems:
            raise TraceError(problems)
        trace["answer"] = {**answer.model_dump(), "citations": citations, "time": now()}

    def _check_stop(
        self, trace: dict, stop: Stop, nodes: dict, relations: list[dict], moves: list[dict]
    ) -> list[str]:
        problems = []
        ended = {**trace, "questions": list(nodes.values()),
                 "relations": trace["relations"] + relations,
                 "moves": trace["moves"] + moves}  # fmt: skip
        left = self.unaccounted(ended)
        if left:
            shown = ", ".join(left[:10]) + (f" and {len(left) - 10} more" if len(left) > 10 else "")
            problems.append(
                f"stop: {len(left)} returned passages neither used nor set aside: {shown}"
            )
        if works := self.uncovered_works(ended):
            problems.append(
                f"stop: the term occurs in {', '.join(works)}: give each work its own question "
                "(`work`), or set it aside (`works`) and say why"
            )
        if not any(q.get("kind") == "counter_check" for q in nodes.values()):
            problems.append("stop: the tree needs at least one counter_check")
        if stop.reason == "natural":
            problems += self._check_settled(ended)
        if stop.reason == "limit" and self._counted(trace) < MAX_CALLS:
            problems.append(f"stop: reason limit before {MAX_CALLS} calls")
        if any(c["returned"] is None for c in trace["calls"]):
            problems.append("stop: a call is still running")
        return problems

    def _check_settled(self, trace: dict) -> list[str]:
        """A natural stop leaves no question open, nor a work answered for without being read."""
        problems = []
        status = self.status(trace)
        if still := [q for q, s in status.items() if s == "open"]:
            problems.append(
                f"stop: {', '.join(still)} still open: answer (the texts may say nothing) or "
                "reshape each question before a natural stop"
            )
        judged = {v["question"] for m in trace["moves"] for v in m.get("verdicts") or ()}
        if unjudged := [q["id"] for q in trace["questions"] if q.get("hypothesis")
                        and status[q["id"]] == "resolved" and q["id"] not in judged]:  # fmt: skip
            problems.append(
                f"stop: no verdict on the hypothesis of {', '.join(unjudged)}: give it in the "
                "`verdicts` of an astonishment or answers move"
            )
        read = {parse_passage_id(p).work_id for p in self._returned(trace)["all"]}
        problems += [
            f"stop: {q['id']} is answered but no passage of {q['work']} was read: search it or "
            "open a lead with read_span"
            for q in trace["questions"]
            if q.get("work") and status[q["id"]] == "resolved" and q["work"] not in read
        ]
        return problems

    # --- calls, logged by the server ----------------------------------------

    def begin_call(
        self,
        trace_id: str,
        question_id: str,
        tool: str,
        arguments: dict,
        from_words: Iterable[WordRef] = (),
        looking_for: str | None = None,
    ) -> str:
        """Reserve a call in the trace before running the tool; returns its id."""
        asked = [(question_id, arguments)]
        return self.begin_calls(trace_id, tool, asked, [from_words], looking_for)[0]

    def begin_calls(
        self,
        trace_id: str,
        tool: str,
        asked: list[tuple[str, dict]],
        from_words: Iterable[Iterable[WordRef]] = (),
        looking_for: str | None = None,
    ) -> list[str]:
        """Reserve one call per (question_id, arguments), all or none; returns their ids.
        `from_words`, one list per call: the words it takes from earlier lexical calls, checked."""
        taken = [list(words) for words in from_words] or [[] for _ in asked]
        with self._lock:
            trace = self._load(trace_id)
            if trace["stop"]:
                raise TraceError([f"trace {trace_id} is closed"])
            known = {q["id"] for q in trace["questions"]}
            if unknown := [q for q, _ in asked if q not in known]:
                raise TraceError([f"unknown question {q}: write it first" for q in unknown])
            if wrong := self._check_from_words(trace, [ref for refs in taken for ref in refs]):
                raise TraceError(wrong)
            counted = tool not in UNCOUNTED_TOOLS | LEAD_TOOLS
            if tool in LEAD_TOOLS and self._lead_calls(trace) >= MAX_LEAD_CALLS:
                raise TraceError(
                    [f"limit of {MAX_LEAD_CALLS} lexical calls reached: go on with search"]
                )
            left = MAX_CALLS - self._counted(trace)
            if counted and left <= 0:
                raise TraceError(
                    [f"limit of {MAX_CALLS} searches reached: write stop with reason limit"]
                )
            if counted and len(asked) > left:
                raise TraceError(
                    [f"{len(asked)} searches asked, {left} left of {MAX_CALLS}: none was run"]
                )
            first = len(trace["calls"]) + 1
            repeated = [repeated_words(trace, arguments, self.lemma_of) for _, arguments in asked]
            terms = [repeated_terms(trace, arguments, self.lemma_of) for _, arguments in asked]
            for number, ((question_id, arguments), refs, again, said) in enumerate(
                zip(asked, taken, repeated, terms, strict=True), first
            ):
                named = {(normal(ref.word).lower(), ref.call) for ref in refs}
                declared = {"from_words": [ref.model_dump() for ref in refs],
                            "repeated_words": [w for w in again
                                               if (w["word"], w["call"]) not in named],
                            "repeated_terms": said,
                            "looking_for": looking_for}  # fmt: skip
                trace["calls"].append({
                    "id": f"c{number}", "question": question_id, "tool": tool,
                    "arguments": arguments, "counted": counted, "time": now(), "returned": None,
                    "started": time.time(), **{k: v for k, v in declared.items() if v},
                })  # fmt: skip
            self.store.save(trace)
            return [f"c{number}" for number in range(first, first + len(asked))]

    @staticmethod
    def _check_from_words(trace: dict, refs: list[WordRef]) -> list[str]:
        calls = {c["id"]: c for c in trace["calls"]}
        problems = []
        for ref in refs:
            if ref.call not in calls:
                problems.append(f"from_words: unknown call {ref.call}")
            elif normal(ref.word).lower() not in words_returned(calls[ref.call]):
                problems.append(
                    f"from_words: {ref.call} did not bring «{ref.word}»: give a word as the tool "
                    "returned it, not one it was asked about, or leave the link out"
                )
        return problems

    def end_call(
        self,
        trace_id: str,
        call_id: str,
        returned: list[str] | None,
        leads: list[str] | None = None,
        ms: int | None = None,
        works: list[str] | None = None,
        result: dict | None = None,
    ) -> None:
        """Record the passages the call returned whole, None if it failed, and its leads:
        passages it only pointed to, neither quotable nor to account for. `ms` is the time of
        this call alone, when it was reserved with others; `works`, those where the term occurs;
        `result`, what a lexical tool answered: its words, groups, counts and extracts."""
        with self._lock:
            trace = self.store.load(trace_id)
            call = next(c for c in trace["calls"] if c["id"] == call_id)
            elapsed = round((time.time() - call.pop("started")) * 1000)
            call["ms"] = elapsed if ms is None else ms
            call["returned"] = returned if returned is not None else []
            if leads is not None:
                call["leads"] = leads
            if works is not None:
                call["works"] = works
            if result is not None:
                call["result"] = result
            if returned is None:
                call["failed"] = True
            self.store.save(trace)

    # --- reading -------------------------------------------------------------

    def texts_given(self, trace_id: str, before: str) -> dict[str, str]:
        """Passages whose beginning a call earlier than `before` already gave, with the first such
        call. A read_span opened further on does not count, nor do leads, nor a call still running.
        Later calls are left out: two searches run together would each send back to the other."""
        with self._lock:
            calls = self._load(trace_id)["calls"]
        given: dict[str, str] = {}
        for call in calls:
            if call["id"] == before:
                break
            if call["tool"] == "read_span" and call["arguments"].get("start_word", 0) > 0:
                continue
            for passage in call["returned"] or ():
                given.setdefault(passage, call["id"])
        return given

    @staticmethod
    def _counted(trace: dict) -> int:
        return sum(c["counted"] and not c.get("failed") for c in trace["calls"])

    @staticmethod
    def _lead_calls(trace: dict) -> int:
        return sum(c["tool"] in LEAD_TOOLS and not c.get("failed") for c in trace["calls"])

    @staticmethod
    def _returned(trace: dict) -> dict:
        by_call = {c["id"]: set(c["returned"] or ()) for c in trace["calls"]}
        leads = set().union(*(c.get("leads", ()) for c in trace["calls"]))
        return {"by_call": by_call, "all": set().union(*by_call.values()), "leads": leads}

    @classmethod
    def unaccounted(cls, trace: dict) -> list[str]:
        """Returned passages that no relation, quote or sets_aside move accounts for."""
        used = set()
        for r in trace["relations"]:
            used.add(r["passage"])
            for end in (r.get("from"), r.get("to")):
                if end and end.get("antecedent"):
                    used.add(end["antecedent"]["passage"])
        for m in trace["moves"]:
            used.update(e["passage"] for e in cls._supports(m)
                        if isinstance(e, dict) and "passage" in e)  # fmt: skip
            used.update(m.get("passages", ()))
        returned = []
        for call in trace["calls"]:
            returned += [p for p in call["returned"] or () if p not in returned]
        return [p for p in returned if p not in used]

    @staticmethod
    def _supports(move: dict) -> list[str | dict]:
        """All a move rests on, the evidence of its verdicts included."""
        verdicts = move.get("verdicts") or ()
        return [*move.get("rests_on", ()), *(r for v in verdicts for r in v.get("rests_on", ()))]

    @classmethod
    def left_out(cls, trace: dict) -> dict[str, list[str]]:
        """Per answered question, its settled children that the answer does not take up: it rests,
        directly or not, on no move about them. A hint for the agent, never a refusal."""
        moves = {m["id"]: m for m in trace["moves"]}
        about: dict[str, set[str]] = {}
        for m in trace["moves"]:
            for q in {m.get("question"), *(v["question"] for v in m.get("verdicts") or ())}:
                about.setdefault(q, set()).add(m["id"])
        answers = {m["question"]: m["id"] for m in trace["moves"] if m["kind"] == "answers"}
        status = cls.status(trace)
        out = {}
        for parent, answer in answers.items():
            reached, left = set(), [answer]
            while left:
                if (move := left.pop()) in moves and move not in reached:
                    reached.add(move)
                    left += [r for r in cls._supports(moves[move]) if isinstance(r, str)]
            missing = [q["id"] for q in trace["questions"] if q.get("parent") == parent
                       and status[q["id"]] == "resolved"
                       and not about[q["id"]] & reached]  # fmt: skip
            if missing:
                out[parent] = missing
        return out

    @staticmethod
    def uncovered_works(trace: dict) -> list[str]:
        """In a tree that follows a notion across works, the works where uses_by_work found a term
        and that neither a question of their own nor a sets_aside move covers."""
        types = {*trace["types"], *(q.get("type") for q in trace["questions"])}
        if ACROSS_WORKS not in types:
            return []
        covered = {q.get("work") for q in trace["questions"]}
        for m in trace["moves"]:
            covered.update(m.get("works", ()))
        found = dict.fromkeys(w for c in trace["calls"] for w in c.get("works", ()))
        return [w for w in found if w not in covered]

    @staticmethod
    def status(trace: dict) -> dict[str, str]:
        """Each question's status, from the moves: open unless a move settled it."""
        out = {q["id"]: "open" for q in trace["questions"]}
        for m in trace["moves"]:
            if m["kind"] == "answers":
                out[m["question"]] = "resolved"
            elif m["kind"] == "reshapes":
                first = m["questions"][0]
                out[first] = {"merge": "merged", "redirect": "redirected", "split": "split",
                              "drop": "dropped"}[m["action"]]  # fmt: skip
                if m["action"] == "drop":
                    for q in m["questions"][1:]:
                        out[q] = "dropped"
        return out

    def summary(self, trace: dict) -> dict:
        status = self.status(trace)
        return {
            "trace_id": trace["trace_id"],
            "calls": self._counted(trace),
            "calls_left": MAX_CALLS - self._counted(trace),
            "open_questions": [q for q, s in status.items() if s == "open"],
            "unaccounted_passages": self.unaccounted(trace),
            "uncovered_works": self.uncovered_works(trace),
            "left_out": self.left_out(trace),
            "closed": trace["stop"] is not None,
            "answered": bool(trace.get("answer")),
        }
