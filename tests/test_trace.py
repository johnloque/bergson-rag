"""Trace of the agent's reasoning (dec-trace-format): quote checks, tree rules,
the two layers, calls logged by the server. Fake passages, no corpus needed."""

from __future__ import annotations

import pytest

from src.trace.model import End, Evidence, Move, Question, Relation, Stop
from src.trace.quotes import mismatch
from src.trace.service import MAX_ASIDE, MAX_CALLS, MAX_LEAD_CALLS, TraceError, TraceService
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


def opened(service: TraceService) -> str:
    out = service.write(
        question=QUESTION,
        types=[5],
        questions=[
            Question(id="q1", parent="q0", type=2, text="Qu'est-ce que le possible ?"),
            Question(id="q2", parent="q0", kind="counter_check", text="Interchangeables ?"),
        ],
    )
    return out["trace_id"]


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
            Question(id="q5", parent="q0", type=6, origin="reading", text="raised by nothing"),
        ],
    )
    assert "q3: parent q9 does not exist" in message
    assert "q1: id already used" in message
    assert "q4: a question needs its type" in message
    assert "q5: raised by a reading" in message


def test_depth_is_capped_below_q0(service):
    trace_id = opened(service)
    chain = [Question(id=f"q{n}", parent=f"q{n - 1}" if n > 3 else "q1", type=2, text="x")
             for n in range(3, 6)]  # fmt: skip
    assert "q5: depth 4 below q0, at most 3" in problems(service, trace_id, questions=chain)
    service.write(trace_id, questions=chain[:2])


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
    service.write(trace_id, questions=[question])
    stored = service.store.load(trace_id)["questions"]
    assert [q["hypothesis"] for q in stored] == ["Deux notions distinctes.", "Un manque."]
    assert "only when opening" in problems(service, trace_id, hypothesis="Autre chose.")


def test_astonishment_rests_on_a_reading_and_carries_a_new_question(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    question = Question(id="q3", parent="q0", type=2, text="Pourquoi ?", origin="reading")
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
        questions=[Question(id="q3", parent="q1", type=2, origin="reading", text="Deux sens ?")],
        relations=[difference()],
        moves=[Move(id="m1", kind="raises", creates="q3", rests_on=["r1"], note="Deux sens.")],
    )


def test_statuses_follow_the_moves(service):
    trace_id = opened(service)
    searched(service, trace_id, "q1", "bergson_1934_PM_s4_p10")
    out = service.write(
        trace_id,
        questions=[Question(id="q3", parent="q0", type=2, text="Qu'est-ce que le virtuel ?")],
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
    service.write(
        trace_id,
        questions=[Question(id="q1", parent="q0", kind="counter_check", text="Contre ?")],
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
    out = service.write(trace_id, questions=tree)
    assert out["uncovered_works"] == ["1932_2S", "1900_R"]
    stop = Stop(reason="natural", note=".")
    assert "the term occurs in 1932_2S, 1900_R" in problems(service, trace_id, stop=stop)
    wrong = Question(id="q3", parent="q0", type=2, work="1932_DS", text="?")
    assert "unknown work 1932_DS" in problems(service, trace_id, questions=[wrong])

    last = Question(id="q3", parent="q0", type=2, work="1932_2S", text="En 1932 ?")
    answers = settled("q0", "q1", "q2", "q3")
    aside = Move(id="m1", kind="sets_aside", works=["1900_R"], note="Une seule occurrence.")
    out = service.write(trace_id, questions=[last], moves=[aside, *answers], stop=stop)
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
    service.write(trace_id, questions=[question])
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
