"""Trace of the agent's reasoning (dec-trace-format): quote checks, tree rules,
the two layers, calls logged by the server. Fake passages, no corpus needed."""

from __future__ import annotations

import pytest

from src.trace.citations import find_citations
from src.trace.model import (
    Answer,
    AnswerPart,
    End,
    Evidence,
    Move,
    Question,
    Relation,
    ResultRef,
    Stop,
    Verdict,
    WordRef,
)
from src.trace.quotes import mismatch
from src.trace.service import (
    MAX_ASIDE,
    MAX_CALLS,
    MAX_LEAD_CALLS,
    TraceError,
    TraceService,
    words_returned,
)
from src.trace.store import JsonTraceStore

PASSAGES = {
    "bergson_1934_PM_s4_p10": (
        "Dans ce sens particulier, on appelle possible ce qui n’est pas impossible. Mais le "
        "possible ainsi entendu n’est à aucun degré du virtuel, de l’idéalement préexistant."
    ),
    "bergson_1896_MM_s2_p6": "Elle mesure les actions virtuelles ou possibles de mon corps.",
    "bergson_1896_MM_s6_p16": "Dans cet état virtuel consiste le souvenir pur.",
}
WORKS = ("1896_MM", "1900_R", "1932_2S", "1934_PM")
QUESTION = "Le virtuel est-il chez Bergson autre chose que le possible ?"


@pytest.fixture
def service(tmp_path):
    return TraceService(JsonTraceStore(tmp_path), PASSAGES.get, "bergson", WORKS)


def plant(service: TraceService, trace_id: str, *questions: Question) -> None:
    """Questions put in the trace without their starting point, which is tested apart."""
    trace = service.store.load(trace_id)
    trace["questions"] += [service._node(q) for q in questions]
    service.store.save(trace)


def opened(service: TraceService) -> str:
    trace_id = service.write(question=QUESTION, types=[5])["trace_id"]
    plant(
        service,
        trace_id,
        Question(id="q1", parent="q0", type=2, text="Qu'est-ce que le possible ?"),
        Question(id="q2", parent="q0", kind="counter_check", text="Interchangeables ?"),
    )
    return trace_id


def searched(service: TraceService, trace_id: str, question: str, *passages: str) -> str:
    call_id = service.begin_call(trace_id, question, "search", {"query": "possible"})
    service.end_call(trace_id, call_id, list(passages))
    return call_id


def difference(**changes) -> Relation:
    fields = {
        "id": "r1",
        "relation": "affinite",
        "mode": "difference",
        "from": End(type="Terme", words="possible"),
        "to": End(type="Terme", words="virtuel"),
        "passage": "bergson_1934_PM_s4_p10",
        "quote": "le possible ainsi entendu n'est à aucun degré du virtuel",
        "cue": "n'est à aucun degré",
        "locuteur": "auteur",
        "question": "q1",
    }
    return Relation(**{**fields, **changes})


def settled(*questions: str) -> list[Move]:
    """Drops or, for q0, answers each question: what a natural stop asks for."""
    dropped = [Move(id=f"m9{n}", kind="reshapes", action="drop", questions=[q], note="Redite.")
               for n, q in enumerate(questions) if q != "q0"]  # fmt: skip
    rests = [dropped[0].id] if dropped else []
    return [*dropped, Move(id="m99", kind="answers", question="q0", rests_on=rests, note="Oui.")]


def problems(service, trace_id, **items) -> str:
    with pytest.raises(TraceError) as error:
        service.write(trace_id, **items)
    return str(error.value)


# --- quotes ------------------------------------------------------------------


def test_typography_is_forgiven_words_are_not():
    text = "on appelle « possible » ce qui n’est pas impossible ; voilà"
    assert mismatch('on appelle "possible" ce qui n\'est pas impossible; voilà', text) is None
    assert mismatch("on appelle possible", text) == "the passage matches «on appelle» then differs"
    assert mismatch("On appelle", text) == "«On appelle» is not in the passage"


def test_gaps_split_the_quote_into_segments_in_order():
    text = PASSAGES["bergson_1934_PM_s4_p10"]
    assert mismatch("on appelle possible [...] de l'idéalement préexistant", text) is None
    assert mismatch("de l'idéalement préexistant (…) on appelle possible", text) is not None


# --- opening and the tree ------------------------------------------------------


def test_opening_needs_the_question_and_its_types(service):
    message = problems(service, None, question=" ", types=[10])
    assert "user's question" in message and "query types" in message


def test_the_user_question_is_the_root_q0(service):
    trace = service.store.load(opened(service))
    assert trace["questions"][0] == {"id": "q0", "text": QUESTION, "kind": "question",
                                     "parent": None}  # fmt: skip
    assert trace["types"] == [5] and trace["corpus_id"] == "bergson"


def test_tree_rules(service):
    trace_id = opened(service)
    message = problems(
        service,
        trace_id,
        questions=[
            Question(id="q3", parent="q9", type=2, text="orphan"),
            Question(id="q1", parent="q0", type=2, text="reused id"),
            Question(id="q4", parent="q0", text="no type"),
            Question(id="q5", parent="q0", type=6, text="raised by nothing"),
        ],
    )
    assert "q3: parent q9 does not exist" in message
    assert "q1: id already used" in message
    assert "q4: a question needs its type" in message
    assert "q5: one `raises` move of this call must create it" in message


def test_depth_is_capped_below_q0(service):
    trace_id = opened(service)
    chain = [Question(id=f"q{n}", parent=f"q{n - 1}" if n > 3 else "q1", type=2, text="x")
             for n in range(3, 6)]  # fmt: skip
    assert "q5: depth 4 below q0, at most 3" in problems(service, trace_id, questions=chain)
    plant(service, trace_id, *chain[:2])
    assert "q5: depth 4 below q0" in problems(service, trace_id, questions=chain[2:])


# --- the text layer --------------------------------------------------------------


def test_a_relation_with_a_verbatim_quote_is_stored_in_the_text_layer(service):
    trace_id = opened(service)
    call_id = searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    out = service.write(trace_id, relations=[difference(call=call_id)])
    assert out["added"] == ["r1"]
    [stored] = service.store.load(trace_id)["relations"]
    assert stored["layer"] == "text" and stored["from"]["words"] == "possible"


def test_one_bad_item_and_nothing_is_stored(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    message = problems(
        service,
        trace_id,
        questions=[Question(id="q3", parent="q0", type=2, text="fine")],
        relations=[difference(quote="le possible ainsi entendu est du virtuel")],
    )
    assert "quote not verbatim" in message and "«le possible ainsi entendu» then differs" in message
    trace = service.store.load(trace_id)
    assert [q["id"] for q in trace["questions"]] == ["q0", "q1", "q2"]
    assert trace["relations"] == []


def test_the_passage_must_come_from_a_call_of_the_trace(service):
    trace_id = opened(service)
    assert "returned by no call of this trace" in problems(
        service, trace_id, relations=[difference()]
    )
    other = searched(service, trace_id, "q1", "bergson_1896_MM_s2_p6")
    assert f"{other} did not return" in problems(
        service, trace_id, relations=[difference(call=other)]
    )


@pytest.mark.parametrize(
    ("changes", "expected"),
    [
        ({"cue": "aucunement"}, "cue «aucunement» is not in the quote"),
        ({"mode": "contraste"}, "mode contraste of affinite"),
        ({"to": End(type="Terme", words="actuel")}, "`to` is not made of words of the passage"),
        ({"to": End(type="Personne", words="virtuel")}, "ends of different types"),
        ({"quote": "le possible"}, "quote of 2 words"),
        ({"question": "q7"}, "unknown question q7"),
        (
            {"relation": "mentionne", "mode": "simple", "from": None},
            "mode simple of mentionne, expected one of ['definition']",
        ),
        ({"relation": "critique", "mode": None}, "Terme not allowed as `from` of critique"),
    ],
)
def test_text_relations_follow_the_schema(service, changes, expected):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    assert expected in problems(service, trace_id, relations=[difference(**changes)])


def test_a_definition_starts_from_the_passage_itself(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1896_MM_s6_p16")
    definition = difference(
        relation="mentionne",
        mode="definition",
        **{"from": None},
        to=End(type="Terme", words="souvenir pur"),
        passage="bergson_1896_MM_s6_p16",
        quote="Dans cet état virtuel consiste le souvenir pur.",
        cue="consiste",
    )
    service.write(trace_id, relations=[definition])


# --- the agent layer -------------------------------------------------------------


def test_moves_are_signed_and_their_quotes_checked_too(service):
    trace_id = opened(service)
    searched(service, trace_id, "q2", "bergson_1934_PM_s4_p10", "bergson_1896_MM_s2_p6")
    evidence = Evidence(passage="bergson_1896_MM_s2_p6", quote="actions virtuelles ou possibles")
    tension = Move(id="m1", kind="tension", question="q2", rests_on=["r1", evidence], note="?")
    service.write(trace_id, relations=[difference()], moves=[tension])
    assert service.store.load(trace_id)["moves"][0]["signed"] == "interpretation"

    wrong = Evidence(passage="bergson_1896_MM_s2_p6", quote="les actions possibles ou virtuelles")
    message = problems(
        service,
        trace_id,
        moves=[Move(id="m2", kind="links", rests_on=[wrong, "r9"], note="x"),
               Move(id="m3", kind="answers", rests_on=["r1"], note="x")],
    )  # fmt: skip
    assert "m2: quote not verbatim" in message and "m2: rests on unknown r9" in message
    assert "m3: answers names its question" in message


def test_a_hypothesis_is_noted_with_its_question(service):
    out = service.write(question=QUESTION, types=[5], hypothesis="Deux notions distinctes.")
    trace_id = out["trace_id"]
    question = Question(id="q1", parent="q0", type=2, text="Qu'est-ce ?", hypothesis="Un manque.")
    plant(service, trace_id, question)
    stored = service.store.load(trace_id)["questions"]
    assert [q["hypothesis"] for q in stored] == ["Deux notions distinctes.", "Un manque."]
    assert "only when opening" in problems(service, trace_id, hypothesis="Autre chose.")


def test_astonishment_rests_on_a_reading_and_carries_a_new_question(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    question = Question(id="q3", parent="q0", type=2, text="Pourquoi ?")
    raises = Move(id="m2", kind="raises", creates="q3", rests_on=["m1"], note="À reprendre.")

    def report(*rests_on):
        return Move(id="m1", kind="astonishment", rests_on=rests_on, note="Je les croyais unis.")

    assert "rests on at least 1" in problems(service, trace_id, moves=[report()])
    circular = problems(service, trace_id, questions=[question], moves=[report("m2"), raises])
    assert "astonishment rests on a reading" in circular
    service.write(
        trace_id, questions=[question], relations=[difference()], moves=[report("r1"), raises]
    )
    assert service.store.load(trace_id)["moves"][0]["kind"] == "astonishment"


def test_a_reading_raises_a_question(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    service.write(
        trace_id,
        questions=[Question(id="q3", parent="q1", type=2, text="Deux sens ?")],
        relations=[difference()],
        moves=[Move(id="m1", kind="raises", creates="q3", rests_on=["r1"], note="Deux sens.")],
    )


def test_statuses_follow_the_moves(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    plant(service, trace_id, Question(id="q3", parent="q0", type=2, text="Et le virtuel ?"))
    out = service.write(
        trace_id,
        relations=[difference()],
        moves=[
            Move(id="m1", kind="answers", question="q1", rests_on=["r1"], note="Rétrospectif."),
            Move(id="m2", kind="reshapes", action="merge", questions=["q3", "q1"], note="Même."),
        ],
    )
    assert out["open_questions"] == ["q0", "q2"]
    status = service.status(service.store.load(trace_id))
    assert (status["q1"], status["q3"]) == ("resolved", "merged")


# --- calls and stop ----------------------------------------------------------------


def test_calls_are_logged_for_a_known_question_of_an_open_trace(service):
    trace_id = opened(service)
    with pytest.raises(TraceError, match="unknown question q8"):
        service.begin_call(trace_id, "q8", "search", {})
    with pytest.raises(TraceError, match="unknown trace_id"):
        service.begin_call("t-20261217-00000000", "q1", "search", {})
    call_id = searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    [call] = service.store.load(trace_id)["calls"]
    assert call["id"] == call_id == "c1" and call["question"] == "q1"
    assert call["returned"] == ["bergson_1934_PM_s4_p10"] and "ms" in call


def test_the_hard_limit_counts_searches_not_reading_on(service):
    trace_id = opened(service)
    for _ in range(MAX_CALLS):
        searched(service, trace_id, "q1")
    read = service.begin_call(trace_id, "q1", "read_span", {})
    service.end_call(trace_id, read, ["bergson_1934_PM_s4_p10"])
    with pytest.raises(TraceError, match="write stop with reason limit"):
        service.begin_call(trace_id, "q1", "search", {})
    aside = Move(id="m1", kind="sets_aside", passages=["bergson_1934_PM_s4_p10"], note="Hors.")
    assert service.write(trace_id, moves=[aside], stop=Stop(reason="limit", note="40."))["closed"]


def test_searches_are_reserved_together_or_not_at_all(service):
    trace_id = opened(service)
    for _ in range(MAX_CALLS - 2):
        searched(service, trace_id, "q1")
    with pytest.raises(TraceError, match="3 searches asked, 2 left"):
        service.begin_calls(trace_id, "search", [("q1", {})] * 3)
    with pytest.raises(TraceError, match="unknown question q8"):
        service.begin_calls(trace_id, "search", [("q1", {}), ("q8", {})])
    assert len(service.store.load(trace_id)["calls"]) == MAX_CALLS - 2
    last = [f"c{MAX_CALLS - 1}", f"c{MAX_CALLS}"]
    assert service.begin_calls(trace_id, "search", [("q1", {})] * 2) == last


def test_leads_failed_running_and_later_calls_give_no_text(service):
    passage = "bergson_1934_PM_s4_p10"
    trace_id = opened(service)
    lead = service.begin_call(trace_id, "q1", "uses_by_work", {})
    service.end_call(trace_id, lead, [], leads=[passage])
    failed = service.begin_call(trace_id, "q1", "search", {})
    service.end_call(trace_id, failed, None)
    running = service.begin_call(trace_id, "q1", "search", {})
    together = searched(service, trace_id, "q1", passage)
    assert service.texts_given(trace_id, before=together) == {}
    service.end_call(trace_id, running, [passage])
    assert service.texts_given(trace_id, before=running) == {}
    last = searched(service, trace_id, "q1", passage)
    assert service.texts_given(trace_id, before=last) == {passage: running}


def test_stop_needs_a_counter_check_then_closes_the_trace(service):
    out = service.write(question=QUESTION, types=[2])
    trace_id = out["trace_id"]
    message = problems(service, trace_id, stop=Stop(reason="limit", note="."))
    assert "at least one counter_check" in message and "reason limit before 40" in message
    plant(service, trace_id, Question(id="q1", parent="q0", kind="counter_check", text="Contre ?"))
    service.write(
        trace_id,
        moves=settled("q0", "q1"),
        stop=Stop(reason="natural", note="Rien de neuf."),
    )
    assert service.store.load(trace_id)["stop"]["calls"] == 0
    assert "is closed" in problems(service, trace_id, moves=[])
    with pytest.raises(TraceError, match="is closed"):
        service.begin_call(trace_id, "q1", "search", {})


def test_every_returned_passage_is_used_or_set_aside_before_stop(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10", "bergson_1896_MM_s2_p6",
             "bergson_1896_MM_s6_p16")  # fmt: skip
    out = service.write(trace_id, relations=[difference()])
    assert out["unaccounted_passages"] == ["bergson_1896_MM_s2_p6", "bergson_1896_MM_s6_p16"]
    message = problems(service, trace_id, stop=Stop(reason="natural", note="."))
    assert "2 returned passages neither used nor set aside" in message

    evidence = Evidence(passage="bergson_1896_MM_s2_p6", quote="actions virtuelles ou possibles")
    message = problems(
        service,
        trace_id,
        moves=[Move(id="m1", kind="sets_aside", passages=[], note="Rien."),
               Move(id="m2", kind="sets_aside", passages=["bergson_1919_ES_s5_p32"], note="."),
               Move(id="m3", kind="links", rests_on=["r1", evidence], passages=["x"], note=".")],
    )  # fmt: skip
    assert "m1: sets_aside names the passages" in message
    assert "m2: bergson_1919_ES_s5_p32 was returned by no call" in message
    assert "m3: passages and works belong to sets_aside" in message

    aside = Move(id="m2", kind="sets_aside", passages=["bergson_1896_MM_s6_p16"],
                 note="Souvenir pur : hors de la question du possible.")  # fmt: skip
    used = Move(id="m1", kind="links", rests_on=["r1", evidence], note="Synonymes en 1896.")
    answers = settled("q0", "q1", "q2")
    out = service.write(
        trace_id, moves=[used, aside, *answers], stop=Stop(reason="natural", note=".")
    )
    assert out["closed"] and out["unaccounted_passages"] == []


def test_one_reason_sets_aside_a_few_passages_only(service):
    trace_id = opened(service)
    many = [f"bergson_1896_MM_s1_p{n}" for n in range(MAX_ASIDE + 1)]
    searched(service, trace_id, "q1", *many)
    message = problems(
        service,
        trace_id,
        moves=[Move(id="m1", kind="sets_aside", passages=many, note="Hors sujet.")],
    )
    assert "at most 5 per reason" in message
    halves = [Move(id="m1", kind="sets_aside", passages=many[:5], note="Sur la matière."),
              Move(id="m2", kind="sets_aside", passages=many[5:], note="La mémoire.")]  # fmt: skip
    assert service.write(trace_id, moves=halves)["unaccounted_passages"] == []


def found_in(service: TraceService, trace_id: str, *works: str) -> None:
    call_id = service.begin_call(trace_id, "q0", "uses_by_work", {"term": "virtuel"})
    service.end_call(trace_id, call_id, [], leads=[], works=list(works))


def test_a_notion_followed_across_works_gets_one_question_per_work(service):
    trace_id = service.write(question=QUESTION, types=[5, 4])["trace_id"]
    found_in(service, trace_id, "1896_MM", "1932_2S")
    found_in(service, trace_id, "1900_R", "1896_MM")
    tree = [Question(id="q1", parent="q0", type=2, work="1896_MM", text="En 1896 ?"),
            Question(id="q2", parent="q0", kind="counter_check", text="Contre ?")]  # fmt: skip
    plant(service, trace_id, *tree)
    out = service.write(trace_id)
    assert out["uncovered_works"] == ["1932_2S", "1900_R"]
    stop = Stop(reason="natural", note=".")
    assert "the term occurs in 1932_2S, 1900_R" in problems(service, trace_id, stop=stop)
    wrong = Question(id="q3", parent="q0", type=2, work="1932_DS", text="?")
    assert "unknown work 1932_DS" in problems(service, trace_id, questions=[wrong])

    last = Question(id="q3", parent="q0", type=2, work="1932_2S", text="En 1932 ?")
    answers = settled("q0", "q1", "q2", "q3")
    aside = Move(id="m1", kind="sets_aside", works=["1900_R"], note="Une seule occurrence.")
    plant(service, trace_id, last)
    out = service.write(trace_id, moves=[aside, *answers], stop=stop)
    assert out["closed"] and out["uncovered_works"] == []


def test_works_are_not_asked_for_outside_type_4(service):
    trace_id = opened(service)
    found_in(service, trace_id, "1896_MM")
    answers = settled("q0", "q1", "q2")
    out = service.write(trace_id, moves=answers, stop=Stop(reason="natural", note="."))
    assert out["closed"]


def test_a_natural_stop_leaves_no_question_open(service):
    trace_id = opened(service)
    stop = Stop(reason="natural", note=".")
    message = problems(service, trace_id, moves=settled("q0", "q1"), stop=stop)
    assert "q2 still open" in message
    assert service.write(trace_id, moves=settled("q0", "q1", "q2"), stop=stop)["closed"]


def test_the_search_limit_closes_a_trace_with_open_questions(service):
    trace_id = opened(service)
    for _ in range(MAX_CALLS):
        searched(service, trace_id, "q1")
    out = service.write(trace_id, stop=Stop(reason="limit", note="."))
    assert out["closed"] and out["open_questions"] == ["q0", "q1", "q2"]


def test_a_work_is_not_answered_for_without_being_read(service):
    trace_id = opened(service)
    question = Question(id="q3", parent="q0", type=2, work="1934_PM", text="En 1934 ?")
    plant(service, trace_id, question)
    searched(service, trace_id, "q1", "bergson_1896_MM_s2_p6")
    led(service, trace_id, "bergson_1934_PM_s4_p10")  # a lead is not a reading
    aside = Move(id="m1", kind="sets_aside", passages=["bergson_1896_MM_s2_p6"], note="1896.")
    answer = Move(id="m2", kind="answers", question="q3", rests_on=["m1"], note="Rien.")
    moves = [aside, answer, *settled("q0", "q1", "q2")]
    stop = Stop(reason="natural", note=".")
    message = problems(service, trace_id, moves=moves, stop=stop)
    assert "q3 is answered but no passage of 1934_PM was read" in message
    read = service.begin_call(trace_id, "q3", "read_span", {})
    service.end_call(trace_id, read, ["bergson_1934_PM_s4_p10"])
    moves[0] = aside.model_copy(
        update={"passages": ["bergson_1896_MM_s2_p6", "bergson_1934_PM_s4_p10"]}
    )
    assert service.write(trace_id, moves=moves, stop=stop)["closed"]


def test_store_refuses_ids_that_are_not_trace_ids(tmp_path):
    store = JsonTraceStore(tmp_path)
    with pytest.raises(KeyError):
        store.load("../secrets")
    assert not store.exists("../secrets")


# --- leads of the lexical tools ------------------------------------------------


def led(service: TraceService, trace_id: str, *passages: str) -> str:
    call_id = service.begin_call(trace_id, "q1", "uses_by_work", {"term": "possible"})
    service.end_call(trace_id, call_id, [], leads=list(passages))
    return call_id


def test_a_lead_is_quotable_only_once_read(service):
    trace_id = opened(service)
    led(service, trace_id, "bergson_1934_PM_s4_p10")
    message = problems(service, trace_id, relations=[difference()])
    assert "only a lead: open it with read_span" in message
    read = service.begin_call(trace_id, "q1", "read_span", {})
    service.end_call(trace_id, read, ["bergson_1934_PM_s4_p10"])
    assert service.write(trace_id, relations=[difference()])["added"] == ["r1"]


def test_leads_need_no_account_and_do_not_use_up_searches(service):
    trace_id = opened(service)
    led(service, trace_id, "bergson_1934_PM_s4_p10")
    out = service.write(trace_id)
    assert (out["calls"], out["unaccounted_passages"]) == (0, [])


def test_lexical_calls_have_their_own_limit(service):
    trace_id = opened(service)
    for _ in range(MAX_LEAD_CALLS):
        led(service, trace_id)
    with pytest.raises(TraceError, match="lexical calls reached"):
        led(service, trace_id)
    searched(service, trace_id, "q1")  # search still open


# --- what a question or a call starts from ---------------------------------------


def test_words_returned_come_from_every_shape_of_answer():
    field = {"neighbours": [{"word": "irréel"}], "alone": [{"word": "nain"}],
             "expressions": [{"word": "temps réel"}], "holding_it": {"temps fictif": 3},
             "groups": [{"words": [{"word": "système"}], "also": ["conventionnel"]}]}  # fmt: skip
    call = {"arguments": {"terms": ["fictif"]}, "result": field}
    assert words_returned(call) == {
        "irréel", "nain", "temps réel", "temps fictif", "système", "conventionnel"
    }  # fmt: skip
    uses = {"counted": [{"lemma": "Virtuel"}, {"lemma": "virtualité"}]}
    assert words_returned({"arguments": {"term": "virtuel"}, "result": uses}) == {"virtualité"}
    sorted_uses = {"groups": [{"central": [], "forms": {"virtuels": 2}}]}
    assert words_returned({"arguments": {"term": "virtuel"}, "result": sorted_uses}) == set()
    assert words_returned({"arguments": {"terms": ["virtuel"]}}) == set()  # an older trace


def test_from_words_are_checked_against_the_call_named(service):
    trace_id = opened(service)
    field = service.begin_call(trace_id, "q1", "lexical_field", {"terms": ["virtuel"]})
    with pytest.raises(TraceError, match="c1 did not bring «latent»"):  # still running
        service.begin_call(trace_id, "q1", "search", {}, [WordRef(word="latent", call=field)])
    service.end_call(trace_id, field, [], leads=[], result={"neighbours": [{"word": "latent"}]})
    with pytest.raises(TraceError, match="unknown call c7"):
        service.begin_call(trace_id, "q1", "search", {}, [WordRef(word="latent", call="c7")])
    taken = [[WordRef(word="Latent", call=field)], []]
    service.begin_calls(trace_id, "search", [("q1", {}), ("q1", {})], taken)
    _, first, second = service.store.load(trace_id)["calls"]
    assert first["from_words"] == [{"word": "Latent", "call": "c1"}]
    assert "from_words" not in second and "looking_for" not in second


def test_a_word_said_again_in_the_same_form_is_noted_by_the_server(service):
    trace_id = opened(service)  # the question holds « virtuel » and « possible »
    result = {"neighbours": [{"word": w} for w in ("latent", "possible", "acte", "élan vital")]}
    field = service.begin_call(trace_id, "q1", "lexical_field", {"terms": ["virtuel"]})
    service.end_call(trace_id, field, [], leads=[], result=result)
    asked = [
        ("q1", {"query": "L’élan  vital, l'Acte et le possible"}),
        ("q1", {"query": "les actes, un acte-image, latente"}),  # other forms, other words
        ("q1", {"query": "un état latent"}),
    ]
    taken = [[], [WordRef(word="acte", call=field)], [WordRef(word="Latent", call=field)]]
    service.begin_calls(trace_id, "search", asked, taken)
    service.begin_call(trace_id, "q1", "uses_by_work", {"term": "acte"})
    _, first, changed, declared, lexical = service.store.load(trace_id)["calls"]
    assert first["repeated_words"] == [{"word": "acte", "call": "c1"},
                                       {"word": "élan vital", "call": "c1"}]  # fmt: skip
    assert "repeated_words" not in changed and changed["from_words"][0]["word"] == "acte"
    assert "repeated_words" not in declared  # already named by the agent
    assert lexical["repeated_words"] == [{"word": "acte", "call": "c1"}]


def test_an_inflected_form_counts_as_the_word_only_without_doubt(service):
    sure = {"systèmes": "système", "actes": "acte", "possibles": "possible"}
    service.lemma_of = sure.get
    trace_id = opened(service)
    result = {"neighbours": [{"word": w} for w in ("système", "acte", "dur", "possible")]}
    field = service.begin_call(trace_id, "q1", "lexical_field", {"terms": ["virtuel"]})
    service.end_call(trace_id, field, [], leads=[], result=result)
    # « dure » is not sure, « contre-actes » is another word, « possible » is the user's
    query = {"query": "des systèmes possibles, l'univers dure, contre-actes"}
    service.begin_call(trace_id, "q1", "search", query)
    call = service.store.load(trace_id)["calls"][-1]
    assert call["repeated_words"] == [{"word": "système", "call": "c1", "as": "systèmes"}]


def test_a_term_asked_then_said_again_is_noted_by_the_server(service):
    service.lemma_of = {"virtuels": "virtuel", "virtuel": "virtuel"}.get
    trace_id = opened(service)  # the question holds « virtuel »: the term counts all the same
    running = service.begin_call(trace_id, "q1", "lexical_field", {"terms": ["virtuel"]})
    service.begin_call(trace_id, "q1", "search", {"query": "le virtuel"})
    service.end_call(trace_id, running, [], leads=[], result={})
    asked = [("q1", {"query": "des états virtuels"}), ("q1", {"query": "la virtualité"})]
    service.begin_calls(trace_id, "search", asked, [[], []])
    service.begin_call(trace_id, "q1", "uses_by_work", {"term": "virtuel"})
    _, early, again, other, lexical = service.store.load(trace_id)["calls"]
    assert again["repeated_terms"] == [{"term": "virtuel", "calls": ["c1"], "as": "virtuels"}]
    assert all("repeated_terms" not in c for c in (early, other, lexical))


def test_a_search_needs_no_lexical_index_without_a_lexical_call(service):
    def no_index(_):
        raise AssertionError("the lexical index was asked for")

    service.lemma_of = no_index
    trace_id = opened(service)
    assert service.begin_call(trace_id, "q1", "search", {"query": "le virtuel"}) == "c1"


# --- what a question starts from ---------------------------------------------------


def counted(service: TraceService, trace_id: str) -> str:
    call_id = service.begin_call(trace_id, "q0", "uses_by_work", {"term": "virtuel"})
    result = {"works": [{"work_id": "1896_MM", "occurrences": 9}], "absent_from": ["1900_R"],
              "groups": [{"occurrences": 7}, {"occurrences": 2}],
              "partners": [{"word": "pur"}]}  # fmt: skip
    service.end_call(trace_id, call_id, [], leads=[], result=result)
    return call_id


def starting(*rests_on, **changes) -> dict:
    fields = {"id": "m9", "kind": "raises", "creates": "q3", "note": "Reste obscur."}
    return {
        "questions": [Question(id="q3", parent="q0", type=2, text="Pourquoi ?")],
        "moves": [Move(**{**fields, "rests_on": list(rests_on), **changes})],
    }


@pytest.mark.parametrize(
    "start",
    [
        {"passage": "bergson_1934_PM_s4_p10", "quote": "n'est à aucun degré du virtuel"},
        {"call": "c1"},
        {"call": "c1", "word": "Pur"},
        {"call": "c1", "work": "1896_MM"},
        {"call": "c1", "work": "1900_R"},  # an absence is a result
        {"call": "c1", "group": 2},
        "m1",
    ],
)
def test_a_question_starts_from_a_passage_a_result_or_a_conclusion(service, start):
    trace_id = opened(service)
    counted(service, trace_id)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    report = Move(id="m1", kind="answers", question="q1", rests_on=["r1"], note="Rien de réel.")
    service.write(trace_id, relations=[difference()], moves=[report])
    service.write(trace_id, **starting(start))
    trace = service.store.load(trace_id)
    assert trace["questions"][-1]["id"] == "q3"
    assert trace["moves"][-1]["rests_on"] == [start]
    service.summary(trace)  # a result is no passage to account for


def test_what_cannot_be_a_starting_point_is_refused(service):
    trace_id = opened(service)
    counted(service, trace_id)
    read = searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    running = service.begin_call(trace_id, "q1", "sort_uses", {"term": "virtuel"})
    led(service, trace_id, "bergson_1896_MM_s2_p6")
    aside = Move(id="m1", kind="sets_aside", passages=["bergson_1934_PM_s4_p10"], note="Non.")
    service.write(trace_id, moves=[aside])
    for rests_on, expected in (
        ([], "one starting point, 0 given"),
        (["m1"], "m1 (sets_aside) is not a conclusion"),
        (["m7"], "rests on unknown m7"),
        ([ResultRef(call="c1"), ResultRef(call="c1", group=1)], "one starting point, 2 given"),
        ([ResultRef(call="c9")], "unknown call c9"),
        ([ResultRef(call=read)], f"{read} is not a lexical call"),
        ([ResultRef(call=running)], f"{running} returned nothing"),
        ([ResultRef(call="c1", word="virtuel")], "c1 did not bring «virtuel»"),  # what was asked
        ([ResultRef(call="c1", work="1932_2S")], "c1 says nothing of 1932_2S"),
        ([ResultRef(call="c1", group=3)], "c1 has 2 groups, not 3"),
        ([ResultRef(call="c1", group=1, work="1896_MM")], "one word, one work or one group"),
        ([Evidence(passage="bergson_1896_MM_s2_p6", quote="Elle mesure les actions")], "a lead"),
        ([Evidence(passage="bergson_1934_PM_s4_p10", quote="le possible est réel")], "verbatim"),
    ):
        assert expected in problems(service, trace_id, **starting(*rests_on)), expected
    late = starting(creates="q1")
    assert "creates a question of the same call" in problems(service, trace_id, **late)
    link = Move(id="m2", kind="links", rests_on=["m1", ResultRef(call="c1")], note="x")
    assert "only raises rests on the result" in problems(service, trace_id, moves=[link])


def test_a_conclusion_comes_before_the_question_it_raises_and_is_not_about_it(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    given = starting("m1")
    report = Move(id="m1", kind="answers", question="q1", rests_on=["r1"], note="Rien de réel.")
    given["relations"] = [difference()]
    after = {**given, "moves": [*given["moves"], report]}
    assert "m1 comes after" in problems(service, trace_id, **after)
    own = report.model_copy(update={"question": "q3"})
    circular = {**given, "moves": [own, *given["moves"]]}
    assert "m1 is already about q3" in problems(service, trace_id, **circular)
    service.write(trace_id, **{**given, "moves": [report, *given["moves"]]})


# --- verdicts --------------------------------------------------------------------

PURE = Evidence(passage="bergson_1896_MM_s6_p16", quote="Dans cet état virtuel consiste")
BODY = Evidence(passage="bergson_1896_MM_s2_p6", quote="Elle mesure les actions virtuelles")


def supposed(service: TraceService) -> str:
    """q0 and a counter-check without hypothesis, q1 and q3 with one, two passages read."""
    trace_id = opened(service)
    asked = [Question(id=q, parent="q0", type=2, text="?", hypothesis="Oui.") for q in ("q3", "q4")]
    plant(service, trace_id, *asked)
    searched(service, trace_id, "q3", PURE.passage, BODY.passage)
    return trace_id


def test_a_report_on_several_questions_gives_each_its_verdict(service):
    trace_id = supposed(service)

    def report(*verdicts, **changes):
        fields = {"id": "m1", "kind": "astonishment", "note": "Deux états.", "question": "q0"}
        return Move(**{**fields, "verdicts": verdicts, **changes})

    pure = Verdict(question="q3", verdict="partly", note="Un état.", rests_on=[PURE])
    silent = Verdict(question="q4", verdict="open", note="Rien.")
    for move, expected in (
        (report(pure, silent.model_copy(update={"note": None})), "q4: several verdicts, each need"),
        (report(pure, silent.model_copy(update={"verdict": "refuted"})), "rests on its own"),
        (report(pure, pure), "one verdict per question"),
        (report(pure.model_copy(update={"question": "q1"})), "q1, which has no hypothesis"),
        (report(pure.model_copy(update={"question": "q8"})), "unknown question q8"),
        (report(silent), "rests on at least 1"),
        (report(pure, kind="tension"), "verdicts belong to"),
        (report(pure, kind="answers", question="q4"), "its own question only"),
        (report(pure.model_copy(update={"rests_on": [
            Evidence(passage=PURE.passage, quote="un autre état virtuel")]})), "not verbatim"),
    ):  # fmt: skip
        assert expected in problems(service, trace_id, moves=[move]), expected
    out = service.write(trace_id, moves=[report(pure, silent)])
    assert out["unaccounted_passages"] == [BODY.passage]  # the evidence of a verdict is used
    [stored] = service.store.load(trace_id)["moves"]
    assert [v["verdict"] for v in stored["verdicts"]] == ["partly", "open"]


def test_one_verdict_leans_on_its_move_and_a_natural_stop_asks_for_it(service):
    trace_id = supposed(service)
    moves = [
        Move(id="m1", kind="astonishment", question="q3", note="Un état.", rests_on=[PURE, BODY],
             verdicts=[Verdict(question="q3", verdict="confirmed")]),
        Move(id="m2", kind="answers", question="q3", note="Oui.", rests_on=["m1"]),
        Move(id="m3", kind="answers", question="q4", note="Oui.", rests_on=["m1"]),
        *settled("q0", "q1", "q2"),
    ]  # fmt: skip
    stop = Stop(reason="natural", note=".")
    message = problems(service, trace_id, moves=moves, stop=stop)
    assert "no verdict on the hypothesis of q4:" in message
    moves[2] = moves[2].model_copy(update={"verdicts": [Verdict(question="q4", verdict="open")]})
    assert service.write(trace_id, moves=moves, stop=stop)["closed"]


def test_children_an_answer_does_not_take_up_are_named(service):
    trace_id = supposed(service)

    def answers(number, question, *rests_on):
        return Move(id=f"m{number}", kind="answers", question=question, note="Oui.",
                    rests_on=list(rests_on))  # fmt: skip

    report = Move(id="m1", kind="astonishment", question="q3", note="Un état.", rests_on=[PURE])
    out = service.write(trace_id, moves=[report, answers(2, "q3", BODY), answers(3, "q4", BODY)])
    assert out["left_out"] == {}  # q0 is not answered yet
    # q3 is taken up through its report, though not through its answer; q1 is still open
    assert service.write(trace_id, moves=[answers(4, "q0", "m1")])["left_out"] == {"q0": ["q4"]}
    again = [answers(5, "q0", "m1", "m6"), answers(6, "q1", "m3")]  # the last answer holds
    assert service.write(trace_id, moves=again)["left_out"] == {}


# --- the final answer ------------------------------------------------------------


def test_each_quote_finds_its_passage():
    texts = {
        "bergson_1896_MM_s2_p6": PASSAGES["bergson_1896_MM_s2_p6"],
        "bergson_1896_MM_s6_p16": PASSAGES["bergson_1896_MM_s6_p16"],
    }
    body, pure = texts
    page = [
        f"*L'image* : « elle mesure les actions virtuelles » [{body}]. Tout tient à "
        f"« virtuelles », mais « le souvenir pur. » [{pure}]\n"
        f"Sans citation [{pure}, {body}] ; « à moi ».",
        "Une reprise : “les actions”, et le mot « actions ».",
    ]
    citations, wrong = find_citations(page, texts.get)
    assert wrong == []
    assert citations == [
        {"part": 0, "passage": body, "quote": "elle mesure les actions virtuelles"},
        {"part": 0, "passage": body, "quote": "virtuelles"},
        {"part": 0, "passage": pure, "quote": "le souvenir pur."},
        {"part": 0, "passage": pure},
        {"part": 0, "passage": body},
        {"part": 1, "passage": body, "quote": "les actions"},
    ]
    _, wrong = find_citations([f"« un mot de trop » [{body}]"], texts.get)
    [(part, message, _)] = wrong
    assert part == 1 and "«un mot de trop» is word for word in no passage cited" in message


def test_the_answer_comes_once_after_the_stop(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", PURE.passage)
    led(service, trace_id, BODY.passage)
    move = Move(id="m1", kind="answers", question="q1", note="Un état.", rests_on=[PURE])

    def page(text, *rests_on, passages=(PURE.passage,)):
        return Answer(passages=passages, parts=[AnswerPart(text=text, rests_on=rests_on)])

    good = page(f"Le virtuel est « cet état » [{PURE.passage}].", "m1")
    assert "close the trace" in problems(service, trace_id, answer=good)
    stop = Stop(reason="natural", note=".")
    moves = [move, *settled("q0", "q2")]
    assert "alone" in problems(service, trace_id, moves=moves, stop=stop, answer=good)
    assert not service.write(trace_id, moves=moves, stop=stop)["answered"]
    for answer, expected in (
        (page("Rien.", "m7"), "part 1: rests on unknown m7"),
        (page(f"Voir [{BODY.passage}]."), "part 1: bergson_1896_MM_s2_p6 is only a lead"),
        (page("Rien.", passages=["bergson_1934_PM_s4_p10"]), "returned by no call"),
        (page("Rien.", passages=[PURE.passage] * 2), "same passage twice"),
        (page(f"« Cet autre état » [{PURE.passage}]"), "in no passage cited"),
        (page("Le début seul."), "the page cites 0 of the 1 passages"),
    ):
        assert expected in problems(service, trace_id, answer=answer)
    assert service.write(trace_id, answer=good)["answered"]
    stored = service.store.load(trace_id)["answer"]
    assert stored["citations"] == [{"part": 0, "passage": PURE.passage, "quote": "cet état"}]
    assert stored["parts"][0]["rests_on"] == ["m1"]
    assert "already has its answer" in problems(service, trace_id, answer=good)


def test_a_trace_of_the_first_format_is_still_read(service):
    trace_id = opened(service)
    call_id = led(service, trace_id, BODY.passage)
    service.write(trace_id, moves=settled("q0", "q1", "q2"))
    trace = service.store.load(trace_id)
    assert trace.pop("format") == 3
    service.store.save(trace)  # no format, no result, no verdict, no answer
    out = service.summary(service.store.load(trace_id))
    assert (out["answered"], out["left_out"]) == (False, {})
    with pytest.raises(TraceError, match="did not bring"):
        service.begin_call(trace_id, "q1", "search", {}, [WordRef(word="acte", call=call_id)])
