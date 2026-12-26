"""What the display of an inquiry is given beside the trace (src/trace/view.py), and the read-only
routes that serve it (src/api/traces.py). Invented passages, no corpus, no Qdrant, no model."""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from qdrant_client.http.exceptions import ResponseHandlingException

from src.api.dependencies import get_qdrant_client
from src.api.main import app
from src.api.traces import get_lemma_of, get_trace_store
from src.trace import view
from src.trace.quotes import locate
from src.trace.store import JsonTraceStore

ID, OLD = "t-20260101-00000001", "t-20260102-00000002"
P1, P2, P3 = "bergson_1896_MM_s2_p6", "bergson_1907_EC_s3_p5", "bergson_1934_PM_s4_p10"
TEXTS = {
    P1: "Le phare  éclaire « la mer » ; il n’éclaire pas le port.",
    P2: "Une lampe suffit au port.",
    P3: "Le navire suit la côte.",
}
LEMMAS = {"lampes": "lampe", "lampe": "lampe", "phares": "phare", "phare": "phare"}


def call(id, tool, second, arguments, question="q1", returned=(), **more):
    return {"id": id, "question": question, "tool": tool, "arguments": arguments, "ms": 10,
            "time": f"2026-01-01T10:00:{second:02}+00:00",
            "returned": list(returned), **more}  # fmt: skip


def trace(**changes) -> dict:
    return {
        "trace_id": ID,
        "format": 2,
        "question": "Que montre le phare ?",
        "types": [2],
        "agent": "essai",
        "created": "2026-01-01T10:00:00+00:00",
        "questions": [
            {"id": "q0", "parent": None, "kind": "question", "text": "Que montre le phare ?"},
            {"id": "q1", "parent": "q0", "kind": "question", "text": "Et la mer ?"},
        ],
        "calls": [
            call("c1", "lexical_field", 1, {"terms": ["phare"], "mode": "term"},
                 leads=[], result={"neighbours": [{"word": "lampe"}, {"word": "côte"}]}),
            call("c2", "uses_by_work", 2, {"term": "phare"}, leads=[P2]),
            call("c3", "search", 5, {"query": "lampes de la côte"}, returned=[P1, P3]),
            call("c4", "read_span", 6, {"passage_id": P2, "start_word": 0}, returned=[P2]),
        ],
        "relations": [],
        "moves": [
            {"id": "m1", "kind": "answers", "question": "q1", "note": "Non.",
             "verdicts": [{"question": "q1", "verdict": "open"}],
             "rests_on": [{"passage": P1, "quote": "Le phare éclaire \"la mer\""}]},
            {"id": "m2", "kind": "astonishment", "question": "q1", "note": "Si.",
             "verdicts": [{"question": "q1", "verdict": "refuted",
                           "rests_on": [{"passage": P2, "quote": "suffit au port"}]}]},
            {"id": "m3", "kind": "answers", "question": "q1", "note": "Oui.", "rests_on": ["m2"]},
        ],
        "stop": {"reason": "natural", "note": "Fini."},
        "answer": {
            "passages": [P1],
            "parts": [{"text": f"Les phares : « Éclaire la mer » [{P1}].", "rests_on": ["m3"]}],
            "citations": [{"part": 0, "passage": P1, "quote": "Il n'éclaire pas le port."}],
        },
        **changes,
    }  # fmt: skip


def test_the_last_verdict_and_the_last_answer_hold():
    assert view.verdicts(trace()) == {"q1": {"verdict": "refuted", "move": "m2"}}
    assert view.answers(trace()) == {"q1": "m3"}


def test_words_taken_up_are_recomputed_and_said_to_be():
    taken = view.words_taken_up(trace(), LEMMAS.get)
    assert taken == {
        "c3": {
            "source": "recomputed",
            "words": [{"word": "côte", "call": "c1"},
                      {"word": "lampe", "call": "c1", "as": "lampes"}],
        }
    }  # fmt: skip


def test_words_recorded_or_declared_are_left_as_they_are():
    noted, declared = trace(), trace()
    noted["calls"][2]["repeated_words"] = [{"word": "côte", "call": "c1"}]
    declared["calls"][2]["from_words"] = [{"word": "Côte", "call": "c1"}]
    assert view.words_taken_up(noted, LEMMAS.get)["c3"] == {
        "source": "recorded", "words": [{"word": "côte", "call": "c1"}]}  # fmt: skip
    words = view.words_taken_up(declared, LEMMAS.get)["c3"]["words"]
    assert [w["word"] for w in words] == ["lampe"]


def test_a_word_that_came_back_after_the_query_was_not_taken_up():
    late = trace()
    late["calls"][0]["ms"] = 9_000
    assert view.words_taken_up(late, LEMMAS.get) == {}


def test_without_its_answer_a_lexical_call_gives_no_word():
    old = trace()
    del old["calls"][0]["result"]
    assert view.words_taken_up(old, LEMMAS.get) == {}


def test_a_lead_then_opened():
    assert view.leads_opened(trace()) == {"c4": ["c2"]}


def test_terms_with_the_forms_the_page_says():
    [term] = view.terms(trace(), LEMMAS.get)
    assert term == {"term": "phare", "calls": ["c1", "c2"], "forms": ["phares", "phare"]}
    assert view.terms(trace(answer=None), LEMMAS.get)[0]["forms"] == ["phare"]  # the question


@pytest.mark.parametrize(
    ("quote", "found"),
    [
        ('phare éclaire "la mer"; il', ["phare  éclaire « la mer » ; il"]),
        ("Le phare [...] pas le port", ["Le phare", "pas le port"]),
        ("n'éclaire", ["n’éclaire"]),
        ("le port [...] Le phare", []),
        ("Phare", []),
    ],
)
def test_a_quote_is_located_in_the_text_as_printed(quote, found):
    assert [TEXTS[P1][a:b] for a, b in locate(quote, TEXTS[P1])] == found


def test_marks_tell_the_answer_from_the_inquiry():
    found = view.marks(trace(), P1, TEXTS[P1])
    assert [(m["kind"], TEXTS[P1][m["start"] : m["end"]]) for m in found] == [
        ("inquiry", "Le phare  éclaire « la mer »"),
        ("answer", "il n’éclaire pas le port"),
    ]
    assert [m["kind"] for m in view.marks(trace(), P2, TEXTS[P2])] == ["inquiry"]


def test_a_question_says_what_it_starts_from_when_the_trace_recorded_it():
    begun = trace()
    assert view.starts(begun) == {}  # not recorded: said of no question
    begun["questions"] += [{"id": f"q{n}", "parent": "q0", "text": "?"} for n in (2, 3, 4)]
    begun["relations"] = [{"id": "r1", "passage": P3, "quote": "la côte"}]
    begun["calls"][0]["result"] = {"groups": [{"occurrences": 4}], "occurrences": 6}
    begun["moves"] += [
        {"id": f"m{n + 5}", "kind": "raises", "creates": f"q{n}", "note": "?", "rests_on": on}
        for n, on in ((2, ["r1"]), (3, ["m2", {"passage": P3, "quote": "suit"}]),
                      (4, [{"call": "c1", "group": 1}]))
    ]  # fmt: skip
    found = view.starts(begun)
    assert found["q2"]["points"] == [{"kind": "passage", "passage": P3, "quote": "la côte"}]
    assert [p["kind"] for p in found["q3"]["points"]] == ["conclusion", "passage"]  # an older trace
    assert found["q3"]["points"][0]["note"] == "Si."
    [group] = found["q4"]["points"]
    assert (group["terms"], group["count"], group["total"]) == (["phare"], 4, 6)
    assert (found["q2"]["shared"], found["q4"]["shared"]) == (["q3"], [])


def test_a_query_that_nearly_repeats_a_passage_not_met_before_is_marked():
    text = (
        "Longtemps le gardien solitaire allumait chaque soir la grande lampe, puis descendait vers "
        "le rivage où attendaient des pêcheurs inquiets."
    )
    memory = trace()
    search = memory["calls"][2]
    for query, marked in (
        ("le gardien solitaire allumait chaque soir", True),  # a run of words
        ("pêcheurs inquiets du rivage, gardien solitaire, lampe", True),  # most words, scattered
        ("lampe du gardien", False),
        ("solitude de l'homme devant la mer immense, gardien", False),
    ):
        search["arguments"]["query"] = query
        assert view.near_copies(memory, {P1: text}) == ({"c3": P1} if marked else {}), query
    search["arguments"]["query"] = "le gardien solitaire allumait chaque soir"
    memory["calls"][1]["leads"] = [P1]  # an extract of it had been shown
    assert view.near_copies(memory, {P1: text}) == {}
    assert view.near_copies(trace(question=search["arguments"]["query"], calls=[search]),
                            {P1: text}) == {}  # fmt: skip


# --- routes ------------------------------------------------------------------


class FakeQdrant:
    def scroll(self, _collection, scroll_filter, **_):
        page = {"display": "7"}
        return [
            SimpleNamespace(payload={"paragraph_ids": [p], "text": TEXTS[p],
                                     "page_start": page, "page_end": page})
            for p in scroll_filter.must[0].match.any if p in TEXTS and p != P3
        ], None  # fmt: skip


class DownQdrant:
    def scroll(self, *_, **__):
        raise ResponseHandlingException(ConnectionError("refused"))


@pytest.fixture
def client(tmp_path):
    store = JsonTraceStore(tmp_path)
    store.save(trace())
    old = trace(trace_id=OLD, created="2026-01-02T10:00:00+00:00", stop=None)
    for field in ("format", "answer"):
        del old[field]
    store.save(old)
    (tmp_path / "t-20260103-00000003.json").write_text("{", encoding="utf-8")
    (tmp_path / "notes.json").write_text("{}", encoding="utf-8")
    app.dependency_overrides |= {
        get_trace_store: lambda: store,
        get_lemma_of: lambda: LEMMAS.get,
        get_qdrant_client: FakeQdrant,
    }
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_what_cannot_be_read_and_what_is_older(client):
    assert client.get(f"/traces/{OLD}").json()["computed"]["state"] == "unfinished"
    assert client.get("/traces/t-20260109-00000009").status_code == 404
    assert client.get("/traces").status_code == 404  # no list: an inquiry is opened by its address


def test_the_trace_is_served_as_stored_with_what_is_computed_apart(client, tmp_path):
    body = client.get(f"/traces/{ID}").json()
    assert body["trace"] == json.loads((tmp_path / f"{ID}.json").read_text(encoding="utf-8"))
    assert body["computed"]["words_taken_up"]["c3"]["source"] == "recomputed"
    assert body["passages"][P1]["pages"] == "7"
    assert body["passages"][P3]["pages"] is None  # no longer in the index
    assert body["passages_available"] is True
    assert body["works"]["1896_MM"] == "Matière et mémoire"
    assert "éclaire pas" not in json.dumps(body["passages"], ensure_ascii=False)


def test_an_inquiry_is_served_without_the_index(client):
    app.dependency_overrides[get_qdrant_client] = DownQdrant
    body = client.get(f"/traces/{ID}").json()
    assert body["passages_available"] is False
    assert body["passages"][P1]["work_title"] == "Matière et mémoire"
    assert client.get(f"/traces/{ID}/passages/{P1}").status_code == 503


def test_the_text_of_a_passage_of_the_trace_only(client):
    body = client.get(f"/traces/{ID}/passages/{P1}").json()
    assert body["text"] == TEXTS[P1] and len(body["marks"]) == 2
    assert client.get(f"/traces/{ID}/passages/{P3}").status_code == 404
    assert client.get(f"/traces/{ID}/passages/bergson_1900_R_s1_p1").status_code == 404


@pytest.mark.parametrize("trace_id", ["t-20260109-00000009", "..%2Fapp", "notes"])
def test_an_unknown_trace_is_a_404(client, trace_id):
    assert client.get(f"/traces/{trace_id}").status_code == 404


def test_the_routes_write_nothing(client):
    assert client.post(f"/traces/{ID}", json={}).status_code == 405
    assert client.delete(f"/traces/{ID}").status_code == 405


def test_a_term_asked_then_said_again_is_linked_even_when_the_user_said_it():
    again = trace()
    again["calls"][2]["arguments"]["query"] = "les phares de la côte"
    assert view.terms_said_again(again, LEMMAS.get) == {
        "c3": {"source": "recomputed",
               "terms": [{"term": "phare", "calls": ["c1", "c2"], "as": "phares"}]}
    }  # fmt: skip
    again["calls"][0]["ms"] = again["calls"][1]["ms"] = 9_000  # still running when c3 was asked
    assert view.terms_said_again(again, LEMMAS.get) == {}
    again["calls"][2]["repeated_terms"] = [{"term": "phare", "calls": ["c1"]}]
    assert view.terms_said_again(again, LEMMAS.get)["c3"]["source"] == "recorded"


# --- analyses asked by the reader ---------------------------------------------


def test_an_analysis_is_computed_for_the_reader_and_leaves_the_trace_alone(
    client, tmp_path, monkeypatch
):
    from src.api import lexicon
    from src.lexicon.index import LexiconError

    class Result:
        def model_dump(self, **_):
            return {"mode": "concept"}

    asked = []
    app.dependency_overrides[lexicon.get_fields] = lambda: SimpleNamespace(lexicon=None)
    monkeypatch.setattr(
        lexicon, "lexical_field", lambda _, t, mode: asked.append((t, mode)) or Result()
    )
    before = (tmp_path / f"{ID}.json").read_bytes()
    body = client.get("/lexicon/specificities", params={"term": "phare"}).json()
    assert asked == [(["phare"], "concept")]
    assert body == {"tool": "lexical_field", "arguments": {"terms": ["phare"], "mode": "concept"},
                    "result": {"mode": "concept"}, "passages": {}}  # fmt: skip
    assert (tmp_path / f"{ID}.json").read_bytes() == before

    class Links:
        partners = [SimpleNamespace(lead=SimpleNamespace(passage_id=P2))]

        def model_dump(self, **_):
            return {"partners": []}

    monkeypatch.setattr(lexicon, "cooccurrence", lambda *_: Links())
    body = client.get("/lexicon/associations", params={"term": "phare"}).json()
    assert (body["tool"], body["arguments"]) == ("cooccurrence", {"terms": ["phare"]})
    assert body["passages"][P2]["work_year"] == 1907

    def unknown(*_):
        raise LexiconError("no such word")

    monkeypatch.setattr(lexicon, "uses_by_work", unknown)
    assert client.get("/lexicon/uses", params={"term": "xyz"}).status_code == 422
    assert client.get("/lexicon/sort", params={"term": "phare"}).status_code == 422
