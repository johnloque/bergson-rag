"""RERANK_BATCH_SIZE parsing (src/retrieval/reranking.py), and its use when
scoring. Apart from tests/test_reranking.py, which loads the real model."""

from __future__ import annotations

import pytest

from src.retrieval import reranking


@pytest.mark.parametrize("raw,expected", [(None, 1), ("", 1), ("1", 1), ("16", 16)])
def test_batch_size_from_environment(monkeypatch, raw, expected):
    if raw is None:
        monkeypatch.delenv("RERANK_BATCH_SIZE", raising=False)
    else:
        monkeypatch.setenv("RERANK_BATCH_SIZE", raw)
    assert reranking.rerank_batch_size() == expected


@pytest.mark.parametrize("raw", ["0", "-1", "abc", "1.5"])
def test_invalid_batch_size_is_refused(monkeypatch, raw):
    monkeypatch.setenv("RERANK_BATCH_SIZE", raw)
    with pytest.raises(ValueError, match="RERANK_BATCH_SIZE"):
        reranking.rerank_batch_size()


def test_batch_size_reaches_the_model(monkeypatch):
    calls = []

    class FakeCrossEncoder:
        def __init__(self, *args, **kwargs): ...

        def predict(self, pairs, batch_size):
            calls.append(batch_size)
            return [0.5] * len(pairs)

    monkeypatch.setattr(reranking, "CrossEncoder", FakeCrossEncoder)
    monkeypatch.setenv("RERANK_BATCH_SIZE", "4")
    assert reranking.CrossEncoderReranker().score("q", ["a", "b"]) == [0.5, 0.5]
    assert calls == [4]
