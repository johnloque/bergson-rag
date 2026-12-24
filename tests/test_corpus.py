"""Per-corpus configuration (src/corpus.py)."""

from __future__ import annotations

import pytest

from src import corpus
from src.ids import CORPUS_ID, parse_passage_id


def test_loads_the_configuration_of_the_current_corpus():
    config = corpus.load_corpus()
    assert config.id == CORPUS_ID
    assert config.author and config.citation_author and config.language
    assert parse_passage_id(config.example_passage_id).corpus_id == CORPUS_ID


def test_unknown_corpus_names_the_known_ones():
    with pytest.raises(ValueError, match="known: \\['bergson'\\]"):
        corpus.load_corpus("nobody")


def test_rejects_an_example_id_from_another_corpus(tmp_path, monkeypatch):
    (tmp_path / "other.toml").write_text(
        'id = "other"\nauthor = "A"\ncitation_author = "A"\nlanguage = "English"\n'
        'example_passage_id = "bergson_1907_EC_s3_p15"\n'
    )
    monkeypatch.setattr(corpus, "CORPORA_DIR", tmp_path)
    with pytest.raises(ValueError, match="lacks the prefix other_"):
        corpus.load_corpus("other")
