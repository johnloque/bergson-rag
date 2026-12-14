"""Spike S5 server through an in-process MCP client. The engine is faked: its
own tests cover ranking, and eval/scripts/check_mcp.py runs the real one."""

from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace

import pytest

pytest.importorskip("mcp")

from mcp import Client  # noqa: E402

from src.mcp_server import main  # noqa: E402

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
def engine(monkeypatch):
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


def test_lists_two_read_only_tools():
    async def run():
        async with Client(main.server) as client:
            return (await client.list_tools()).tools

    tools = asyncio.run(run())
    assert {tool.name for tool in tools} == {"search", "read_span"}
    assert all(tool.annotations.read_only_hint for tool in tools)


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
    search_text = by_name["search"].description
    assert search_text.startswith(f"Find the passages of {corpus.citation_author} ")
    query = by_name["search"].input_schema["properties"]["query"]["description"]
    assert query == f"Question or keywords, in {corpus.language}"
    passage = by_name["read_span"].input_schema["properties"]["passage_id"]["description"]
    assert passage.endswith(corpus.example_passage_id)


def test_search_cuts_a_long_passage_to_its_beginning_with_citation():
    results = call("search", query="la durée du sucre", k=3).structured_content["results"]
    assert len(results) == 3
    first = results[0]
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
        ("search", {"query": "durée", "work_ids": ["1907"]}, "Unknown work_ids"),
        ("search", {"query": "durée", "k": 11}, "less than or equal to 10"),
    ],
)
def test_bad_arguments_return_an_error_the_agent_can_read(tool, arguments, message):
    result = call(tool, **arguments)
    assert result.is_error
    assert message in result.content[0].text


def test_search_returns_a_short_passage_whole(monkeypatch):
    chunk = SimpleNamespace(**{**PAYLOAD, "text": "Le temps est invention."})
    monkeypatch.setattr(main, "filtered_hybrid_search", lambda *_, **__: [chunk])
    [result] = call("search", query="rien de commun").structured_content["results"]
    assert result["text"] == "Le temps est invention."
    assert not result["truncated"]


def test_call_log_records_each_call(monkeypatch, tmp_path):
    log = tmp_path / "calls.jsonl"
    monkeypatch.setattr(main, "_call_log", log)
    call("search", query="la durée", k=3)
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
    call("search", query="la durée")
    assert list(tmp_path.iterdir()) == []
