"""Spike S5 server through an in-process MCP client. The engine is faked: its
own tests cover ranking, and eval/scripts/check_mcp.py runs the real one."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("mcp")

from mcp import Client  # noqa: E402

from src.lexicon.field import Fields  # noqa: E402
from src.lexicon.index import Lexicon, LexiconError  # noqa: E402
from src.lexicon.vectors import Vectors  # noqa: E402
from src.mcp_server import main  # noqa: E402
from src.trace.store import JsonTraceStore  # noqa: E402

TEXT = " ".join(f"mot{i}" for i in range(1000)) + "  la durée\nréelle du sucre."
PAGE = {"number": 10, "display": "10"}
PAYLOAD = {
    "work_id": "1907_EC",
    "paragraph_ids": ["bergson_1907_EC_s3_p15"],
    "page_start": PAGE,
    "page_end": {"number": 11, "display": "11"},
    "text": TEXT,
}


def call(tool: str, **arguments):
    async def run():
        async with Client(main.server) as client:
            return await client.call_tool(tool, arguments)

    return asyncio.run(run())


@pytest.fixture(autouse=True)
def engine(monkeypatch, tmp_path):
    monkeypatch.setattr(main.traces, "store", JsonTraceStore(tmp_path / "traces"))

    def scroll(_collection, scroll_filter, **_):
        wanted = scroll_filter.must[0].match.value
        found = wanted in PAYLOAD["paragraph_ids"]
        return ([SimpleNamespace(payload=PAYLOAD)] if found else []), None

    for name in ("get_dense_embedder", "get_sparse_embedder", "get_reranker"):
        monkeypatch.setattr(main, name, lambda: None)
    monkeypatch.setattr(main, "get_qdrant_client", lambda: SimpleNamespace(scroll=scroll))
    monkeypatch.setattr(
        main, "filtered_hybrid_search", lambda *_, **__: [SimpleNamespace(**PAYLOAD)] * 20
    )
    monkeypatch.setattr(main, "rerank", lambda _query, chunks, _reranker: chunks)


def test_only_write_trace_writes():
    async def run():
        async with Client(main.server) as client:
            return (await client.list_tools()).tools

    tools = {tool.name: tool for tool in asyncio.run(run())}
    assert set(tools) == {
        "search", "read_span", "uses_by_work", "cooccurrence", "lexical_field", "sort_uses",
        "write_trace",
    }  # fmt: skip
    assert [name for name, tool in tools.items() if not tool.annotations.read_only_hint] == [
        "write_trace"
    ]
    # Beyond this, Claude Code would give the agent a preview instead of the passages.
    longest = main.MAX_QUERIES * main.MAX_RESULTS * main.MAX_WORDS * 7
    assert tools["search"].meta["anthropic/maxResultSizeChars"] >= longest


def test_texts_come_from_the_corpus_configuration():
    async def run():
        async with Client(main.server) as client:
            return client.server_info, client.instructions, (await client.list_tools()).tools

    server_info, instructions, tools = asyncio.run(run())
    corpus = main.CORPUS
    assert server_info.name == corpus.id
    assert f"works of {corpus.author}, in {corpus.language}" in instructions
    assert f"[{corpus.example_passage_id}]" in instructions
    by_name = {tool.name: tool for tool in tools}
    search = by_name["search"]
    assert search.description.startswith(f"Find the passages of {corpus.citation_author} ")
    query = search.input_schema["$defs"]["SearchQuery"]["properties"]["query"]["description"]
    assert query == f"Question or keywords, in {corpus.language}"
    passage = by_name["read_span"].input_schema["properties"]["passage_id"]["description"]
    assert passage.endswith(corpus.example_passage_id)


def test_search_cuts_a_long_passage_to_its_beginning_with_citation():
    results = call("search", queries=[{"query": "la durée du sucre"}], k=3).structured_content[
        "passages"
    ]
    [first] = results  # the same passage three times, given once
    assert first["ranks"] == {"s1": 1}
    assert TEXT.startswith(first["text"])
    assert (first["start_word"], first["end_word"]) == (0, main.MAX_WORDS)
    assert first["truncated"]
    assert (
        first["citation"]
        == "Bergson, L'Évolution créatrice (1907), p. 10-11 [bergson_1907_EC_s3_p15]"
    )


def test_read_span_pages_through_the_whole_passage():
    first = call("read_span", passage_id="bergson_1907_EC_s3_p15").structured_content
    assert (first["start_word"], first["end_word"]) == (0, main.MAX_WORDS)
    second = call(
        "read_span", passage_id="bergson_1907_EC_s3_p15", start_word=first["end_word"]
    ).structured_content
    assert second["end_word"] == second["total_words"]
    assert f"{first['text']} {second['text']}" == TEXT


@pytest.mark.parametrize(
    ("tool", "arguments", "message"),
    [
        ("read_span", {"passage_id": "1907_EC_p9999"}, "Unknown passage_id"),
        (
            "read_span",
            {"passage_id": "bergson_1907_EC_s3_p15", "start_word": 9999},
            "start_word must be",
        ),
        ("search", {"queries": [{"query": "durée", "work_ids": ["1907"]}]}, "Unknown work_ids"),
        ("search", {"queries": [{"query": "durée"}] * 5}, "at most 4"),
        ("search", {"queries": []}, "at least 1"),
        ("search", {"queries": [{"query": "durée"}], "k": 11}, "less than or equal to 10"),
    ],
)
def test_bad_arguments_return_an_error_the_agent_can_read(tool, arguments, message):
    result = call(tool, **arguments)
    assert result.is_error
    assert message in result.content[0].text


def test_search_returns_a_short_passage_whole(monkeypatch):
    chunk = SimpleNamespace(**{**PAYLOAD, "text": "Le temps est invention."})
    monkeypatch.setattr(main, "filtered_hybrid_search", lambda *_, **__: [chunk])
    [result] = call("search", queries=[{"query": "rien de commun"}]).structured_content["passages"]
    assert result["text"] == "Le temps est invention."
    assert not result["truncated"]


def test_call_log_records_each_call(monkeypatch, tmp_path):
    log = tmp_path / "calls.jsonl"
    monkeypatch.setattr(main, "_call_log", log)
    call("search", queries=[{"query": "la durée"}], k=3)
    call("read_span", passage_id="bergson_1907_EC_s3_p15", start_word=800)
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert [line["tool"] for line in lines] == ["search", "read_span"]
    assert lines[0]["arguments"] == {"query": "la durée", "k": 3, "work_ids": None}
    assert lines[0]["passage_ids"] == ["bergson_1907_EC_s3_p15"] * 3
    assert lines[1]["passage_ids"] == ["bergson_1907_EC_s3_p15"]
    assert lines[0]["run"] is None  # in-process client: no HTTP headers
    assert {line["corpus_id"] for line in lines} == {"bergson"}


def test_no_call_log_by_default(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    call("search", queries=[{"query": "la durée"}])
    assert list(tmp_path.iterdir()) == []


def test_traced_calls_feed_the_quote_check():
    passage = "bergson_1907_EC_s3_p15"
    q1 = {"id": "q1", "parent": "q0", "type": 2, "text": "Définir la durée"}
    asked = {"question": "Qu'est-ce que la durée ?", "types": [2]}
    refused = call("write_trace", **asked, questions=[q1])
    assert refused.is_error and "q1" in refused.content[0].text  # it starts from nothing
    trace_id = call("write_trace", **asked).structured_content["trace_id"]
    relation = {
        "id": "r1",
        "relation": "mentionne",
        "mode": "definition",
        "to": {"type": "Terme", "words": "durée"},
        "passage": passage,
        "quote": "la durée réelle du sucre",
        "cue": "réelle",
        "locuteur": "auteur",
        "question": "q0",
    }
    refused = call("write_trace", trace_id=trace_id, relations=[relation])
    assert refused.is_error and "returned by no call of this trace" in refused.content[0].text

    queries = [{"query": "durée", "question_id": "q0"}]
    searched = call("search", queries=queries, k=2, trace_id=trace_id)
    assert searched.structured_content["searches"] == [
        {"id": "c1", "question_id": "q0", "found": 2}
    ]
    raises = {
        "id": "m1", "kind": "raises", "creates": "q1", "note": "« réelle » s'oppose à quoi ?",
        "rests_on": [{"passage": passage, "quote": "la durée réelle"}],
    }  # fmt: skip
    stored = call(
        "write_trace",
        trace_id=trace_id,
        relations=[{**relation, "call": "c1"}],
        questions=[q1],
        moves=[raises],
    )
    assert set(stored.structured_content["added"]) == {"r1", "q1", "m1"}
    trace = main.traces.store.load(trace_id)
    assert trace["calls"][0]["returned"] == [passage] * 2


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        ({"question_id": "q1"}, "question_id goes with a trace_id"),
        ({"trace_id": "t-20261217-00000000"}, "names the question it serves"),
        ({"trace_id": "t-20261217-00000000", "question_id": "q1"}, "unknown trace_id"),
    ],
)
def test_traced_call_arguments(arguments, message):
    query = {"query": "durée", "question_id": arguments.get("question_id")}
    result = call("search", queries=[query], trace_id=arguments.get("trace_id"))
    assert result.is_error and message in result.content[0].text


def chunks_by_query(monkeypatch, found: dict[str, list[str]]) -> None:
    def retrieve(_client, query, **_):
        if query not in found:
            raise RuntimeError("engine down")
        return [SimpleNamespace(**{**PAYLOAD, "paragraph_ids": [p]}) for p in found[query]]

    monkeypatch.setattr(main, "filtered_hybrid_search", retrieve)


P1, P2, P3 = (f"bergson_1907_EC_s3_p{n}" for n in (15, 16, 17))


def open_trace() -> str:
    """A trace with a question q1, put in the store: writing it would need a call to start from."""
    opened = call("write_trace", question="La durée ?", types=[2])
    trace = main.traces.store.load(opened.structured_content["trace_id"])
    trace["questions"].append(
        {"id": "q1", "parent": "q0", "kind": "question", "type": 2, "text": "Définir la durée"}
    )
    main.traces.store.save(trace)
    return opened.structured_content["trace_id"]


def test_several_queries_give_each_passage_once(monkeypatch, tmp_path):
    log = tmp_path / "calls.jsonl"
    monkeypatch.setattr(main, "_call_log", log)
    chunks_by_query(monkeypatch, {"a": [P1, P2], "b": [P3, P1], "c": []})
    trace_id = open_trace()
    queries = [
        {"query": "a", "question_id": "q0"},
        {"query": "b", "question_id": "q1", "work_ids": ["1907_EC"]},
        {"query": "c", "question_id": "q1"},
    ]
    out = call("search", queries=queries, trace_id=trace_id).structured_content
    assert out["searches"] == [
        {"id": "c1", "question_id": "q0", "found": 2},
        {"id": "c2", "question_id": "q1", "found": 2},
        {"id": "c3", "question_id": "q1", "found": 0},
    ]
    assert [(p["passage_id"], p["ranks"]) for p in out["passages"]] == [
        (P1, {"c1": 1, "c2": 2}), (P2, {"c1": 2}), (P3, {"c2": 1}),
    ]  # fmt: skip
    calls = main.traces.store.load(trace_id)["calls"]
    assert [(c["question"], c["returned"]) for c in calls] == [
        ("q0", [P1, P2]), ("q1", [P3, P1]), ("q1", []),
    ]  # fmt: skip
    assert calls[1]["arguments"] == {"query": "b", "k": 5, "work_ids": ["1907_EC"]}
    assert all(c["counted"] for c in calls)
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    assert [line["passage_ids"] for line in lines] == [[P1, P2], [P3, P1], []]


def search_in(trace_id: str | None, query: str) -> list[dict]:
    asked = {"query": query, "question_id": "q1" if trace_id else None}
    out = call("search", queries=[asked], trace_id=trace_id)
    assert not out.is_error, out.content[0].text
    return out.structured_content["passages"]


def test_a_text_already_given_in_the_trace_is_not_repeated(monkeypatch):
    chunks_by_query(monkeypatch, {"a": [P1, P2], "b": [P3, P1]})
    trace_id = open_trace()
    search_in(trace_id, "a")
    new, seen = search_in(trace_id, "b")
    assert new["passage_id"] == P3 and new["text"]
    assert seen == {
        "passage_id": P1,
        "citation": f"Bergson, L'Évolution créatrice (1907), p. 10-11 [{P1}]",
        "ranks": {"c2": 2},
        "text_in": "c1",
    }
    assert all(p["text_in"] == "c1" for p in search_in(trace_id, "a"))
    # The call that gave no text still returned the passage, and read_span gives it again.
    assert main.traces.store.load(trace_id)["calls"][1]["returned"] == [P3, P1]
    traced = {"trace_id": trace_id, "question_id": "q1"}
    again = call("read_span", passage_id=P1, **traced).structured_content
    assert TEXT.startswith(again["text"])
    quote = {"passage": P1, "quote": "la durée réelle du sucre"}
    answer = {"id": "m1", "kind": "answers", "question": "q1", "note": ".", "rests_on": [quote]}
    stored = call("write_trace", trace_id=trace_id, moves=[answer])
    assert not stored.is_error, stored.content[0].text


def test_texts_are_repeated_without_a_trace_and_in_another_one(monkeypatch):
    chunks_by_query(monkeypatch, {"a": [P1]})
    for trace_id in (None, None, open_trace(), open_trace()):
        assert search_in(trace_id, "a")[0]["text"]


@pytest.mark.parametrize(("start_word", "seen"), [(0, True), (800, False)])
def test_read_span_counts_as_seen_only_from_the_beginning(monkeypatch, start_word, seen):
    chunks_by_query(monkeypatch, {"a": [P1]})
    trace_id = open_trace()
    traced = {"trace_id": trace_id, "question_id": "q1"}
    call("read_span", passage_id=P1, start_word=start_word, **traced)
    [passage] = search_in(trace_id, "a")
    assert (passage.get("text_in"), "text" in passage) == (("c1", False) if seen else (None, True))


def test_a_failed_query_leaves_no_search_counted(monkeypatch):
    chunks_by_query(monkeypatch, {"a": [P1]})
    trace_id = open_trace()
    queries = [{"query": q, "question_id": "q1"} for q in ("a", "unknown")]
    assert call("search", queries=queries, trace_id=trace_id).is_error
    trace = main.traces.store.load(trace_id)
    assert [(c["returned"], c["failed"]) for c in trace["calls"]] == [([], True)] * 2
    assert main.traces.summary(trace)["calls"] == 0


@pytest.fixture
def lexicon(monkeypatch):
    columns = {
        "lemmas": np.array(["durée", "la"]), "forms": np.array(["durée", "la"]),
        "poss": np.array(["DET", "NOUN"]), "lemma": np.array([1, 0]), "form": np.array([1, 0]),
        "pos": np.array([0, 1]), "passage": np.array([0, 0]), "sentence": np.array([0, 0]),
        "start": np.array([0, 3]), "end": np.array([2, 8]), "follows": np.array([0, 1]),
    }  # fmt: skip
    passages = [{"id": "bergson_1907_EC_s3_p15", "work": "1907_EC", "text": "la durée"}]
    monkeypatch.setattr(main, "get_lexicon", lambda: Lexicon(passages, columns))


def test_uses_by_work_is_traced_as_leads(lexicon, monkeypatch, tmp_path):
    log = tmp_path / "calls.jsonl"
    monkeypatch.setattr(main, "_call_log", log)
    trace_id = call("write_trace", question="La durée ?", types=[4]).structured_content["trace_id"]
    out = call("uses_by_work", term="la durée", trace_id=trace_id, question_id="q0")
    uses = out.structured_content
    assert (uses["call_id"], uses["term"], uses["occurrences"]) == ("c1", "durée", 1)
    [logged] = main.traces.store.load(trace_id)["calls"]
    assert (logged["returned"], logged["leads"]) == ([], ["bergson_1907_EC_s3_p15"])
    assert not logged["counted"]
    assert json.loads(log.read_text())["leads"] == ["bergson_1907_EC_s3_p15"]


def test_cooccurrence_is_traced_as_leads(lexicon):
    trace_id = call("write_trace", question="La durée ?", types=[5]).structured_content["trace_id"]
    traced = {"trace_id": trace_id, "question_id": "q0"}
    out = call("cooccurrence", terms=["la", "durée"], **traced).structured_content
    assert (out["call_id"], out["pairs"][0]["shared"]) == ("c1", 1)
    [logged] = main.traces.store.load(trace_id)["calls"]
    assert (logged["returned"], logged["leads"]) == ([], ["bergson_1907_EC_s3_p15"])
    assert not logged["counted"]
    assert call("cooccurrence", terms=[]).is_error
    assert call("cooccurrence", terms=list("abcde")).is_error


def test_lexical_field_is_compact_and_traced(lexicon, monkeypatch):
    vectors = Vectors({"durée": 0, "temps": 1}, np.array([[1, 0], [0.6, 0.8]]))
    fields = Fields(main.get_lexicon(), vectors, [])
    fields.counts[:] = 3
    monkeypatch.setattr(main, "get_fields", lambda: fields)
    trace_id = call("write_trace", question="Le temps ?", types=[9]).structured_content["trace_id"]
    out = call("lexical_field", terms=["temps"], trace_id=trace_id, question_id="q0")
    found = out.structured_content
    assert json.loads(out.content[0].text) == found
    assert found["neighbours"] == [{"word": "durée", "similarity": 0.6, "total": 1}]
    assert found["call_id"] == "c1" and "groups" not in found  # empty fields are left out
    [logged] = main.traces.store.load(trace_id)["calls"]
    assert (logged["returned"], logged["leads"], logged["counted"]) == ([], [], False)
    assert call("lexical_field", terms=["temps"], mode="image").is_error


def test_missing_vectors_reach_the_agent(lexicon, monkeypatch, tmp_path):
    monkeypatch.setattr(main, "PROCESSED", tmp_path)
    main._load_fields.cache_clear()
    out = call("lexical_field", terms=["durée"], trace_id=open_trace(), question_id="q1")
    assert out.is_error and "make build-vectors" in out.content[0].text


def test_sort_uses_is_compact_and_traced(lexicon, monkeypatch):
    trace_id = call("write_trace", question="La durée ?", types=[2]).structured_content["trace_id"]
    out = call("sort_uses", term="durée", trace_id=trace_id, question_id="q0")
    found = out.structured_content
    assert json.loads(out.content[0].text) == found
    assert found["contexts"] == [{"passage_id": "bergson_1907_EC_s3_p15", "extract": "la durée"}]
    assert found["call_id"] == "c1" and "groups" not in found
    [logged] = main.traces.store.load(trace_id)["calls"]
    assert (logged["returned"], logged["leads"]) == ([], ["bergson_1907_EC_s3_p15"])
    assert not logged["counted"]


def test_token_vectors_hold_the_engine_lock_and_refuse_a_remote_model(monkeypatch):
    held = SimpleNamespace(token_vectors=lambda _: main._engine_lock.locked())
    monkeypatch.setattr(main, "get_dense_embedder", lambda: held)
    assert main.encode_tokens([]) and not main._engine_lock.locked()
    monkeypatch.setattr(main, "get_dense_embedder", lambda: SimpleNamespace(embed=None))
    with pytest.raises(LexiconError, match="ML_SERVICE_URL"):
        main.encode_tokens([])


def test_lexical_errors_reach_the_agent(monkeypatch):
    def missing():
        raise LexiconError("no lexical index: run scripts/build_lexicon.py")

    monkeypatch.setattr(main, "get_lexicon", missing)
    traced = {"trace_id": open_trace(), "question_id": "q1"}
    assert "build_lexicon.py" in call("uses_by_work", term="durée", **traced).content[0].text
    unknown = call("uses_by_work", term="x", work_ids=["1907"], **traced)
    assert "Unknown work_ids" in unknown.content[0].text
    [failed] = main.traces.store.load(traced["trace_id"])["calls"]
    assert failed["failed"] and "result" not in failed


@pytest.mark.parametrize(
    ("tool", "asked"),
    [
        ("uses_by_work", {"term": "durée"}),
        ("sort_uses", {"term": "durée"}),
        ("cooccurrence", {"terms": ["durée"]}),
        ("lexical_field", {"terms": ["durée"]}),
    ],
)
def test_a_lexical_tool_answers_only_for_a_question_of_a_trace(lexicon, tool, asked):
    trace_id = open_trace()
    for given, missing in (
        ({}, "trace_id"),
        ({"trace_id": trace_id}, "question_id"),
        ({"question_id": "q1"}, "trace_id"),
    ):
        out = call(tool, **asked, **given)
        assert out.is_error and f"{missing}\n  Field required" in out.content[0].text
    assert main.traces.store.load(trace_id)["calls"] == []


def test_a_query_names_the_words_it_takes_from_a_lexical_call(lexicon, monkeypatch):
    vectors = Vectors({"durée": 0, "temps": 1}, np.array([[1, 0], [0.6, 0.8]]))
    fields = Fields(main.get_lexicon(), vectors, [])
    fields.counts[:] = 3
    monkeypatch.setattr(main, "get_fields", lambda: fields)
    traced = {"trace_id": open_trace(), "question_id": "q1"}
    purpose = "le mot par lequel les textes disent le temps"
    assert not call("lexical_field", terms=["temps"], looking_for=purpose, **traced).is_error
    query = {"query": "durée vécue", "question_id": "q1"}
    taken = [{"word": "durée", "call": "c1"}]

    def search(words):
        return call("search", queries=[{**query, "from_words": words}], trace_id=traced["trace_id"])

    refused = search([{"word": "temps", "call": "c1"}])
    assert refused.is_error and "c1 did not bring «temps»" in refused.content[0].text
    assert not search(taken).is_error
    assert not call("uses_by_work", term="durée", from_words=taken, **traced).is_error
    field, searched, uses = main.traces.store.load(traced["trace_id"])["calls"]
    assert field["looking_for"] == purpose and "from_words" not in field
    assert field["result"]["neighbours"] == [{"word": "durée", "similarity": 0.6, "total": 1}]
    assert searched["from_words"] == uses["from_words"] == taken
    assert uses["result"]["works"][0]["leads"][0]["extract"] == "la durée"
    alone = call("search", queries=[{"query": "durée", "from_words": taken}])
    assert alone.is_error and "from_words" in alone.content[0].text


def test_answers_are_compact_and_keep_the_empty_values_that_tell_something(lexicon):
    asked = {
        "search": {"queries": [{"query": "durée"}]},
        "read_span": {"passage_id": P1},
        "uses_by_work": {"term": "durée"},
        "cooccurrence": {"terms": ["la", "durée"]},
        "write_trace": {"question": "La durée ?", "types": [2]},
    }
    out = {}
    traced = {"trace_id": open_trace(), "question_id": "q1"}
    for tool, arguments in asked.items():
        lexical = tool in ("uses_by_work", "cooccurrence")
        result = call(tool, **arguments, **(traced if lexical else {}))
        text, out[tool] = result.content[0].text, result.structured_content
        assert text == json.dumps(out[tool], ensure_ascii=False, separators=(",", ":"))
        assert ("call_id" in out[tool]) == lexical  # the others are called without a trace
    assert out["search"]["passages"][0]["start_word"] == 0
    assert out["read_span"]["truncated"] is True
    assert out["uses_by_work"]["absent_from"] == []
    assert out["cooccurrence"]["pairs"][0]["g2"] is None  # under 10 sentences
    assert out["cooccurrence"]["partners"] == []
    assert (out["write_trace"]["calls"], out["write_trace"]["closed"]) == (0, False)


def test_a_passage_given_whole_says_so(monkeypatch):
    chunk = SimpleNamespace(**{**PAYLOAD, "text": "Le temps est invention."})
    monkeypatch.setattr(main, "filtered_hybrid_search", lambda *_, **__: [chunk])
    assert '"truncated":false' in call("search", queries=[{"query": "a"}]).content[0].text
