"""sort_uses on a fake corpus and a fake model: no BGE-M3, no processed data."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pytest
import torch

from src.indexing.embeddings import DenseEmbedder
from src.lexicon import groups
from src.lexicon.build import build
from src.lexicon.groups import TermVectors, sort_uses, without_form
from src.lexicon.index import Lexicon
from tests.test_lexicon import write

ONE, MANY = "virtuel/virtuel/ADJ", "virtuels/virtuel/ADJ"
NOUN = "virtualité/virtualité/NOUN"
BODY, SPACE = "corps/corps/NOUN", "espace/espace/NOUN"


class Model:
    """A vector from the words around: one axis per sense, one for the plural, and noise."""

    def __init__(self, sense: float = 1.0, plural: float = 0.0) -> None:
        self.sense, self.plural, self.calls = sense, plural, 0
        self.rng = np.random.default_rng(1)

    def __call__(self, contexts):
        self.calls += 1
        rows = self.rng.normal(0, 0.1, (len(contexts), 12))
        for row, (text, start, end) in zip(rows, contexts, strict=True):
            assert text[start:end].startswith("virtu")
            row[0 if "corps" in text else 1] += self.sense
            row[2 if text[start:end].endswith("s") else 3] += self.plural
        return rows / np.linalg.norm(rows, axis=1, keepdims=True)


def load(tmp_path, works) -> Lexicon:
    write(tmp_path, works)
    build(tmp_path)
    return Lexicon.load(tmp_path)


@pytest.fixture
def lexicon(tmp_path):
    # Two senses and two numbers, crossed evenly; each sense mostly in one work.
    return load(
        tmp_path,
        {
            "1896_MM": [f"{ONE} {BODY}", f"{MANY} {BODY}"] * 15 + [f"{ONE} {SPACE}"] * 2,
            "1907_EC": [f"{ONE} {SPACE}", f"{MANY} {SPACE}"] * 10 + [f"{NOUN} {SPACE}"],
        },
    )


def said(out, words):
    return any(words in w for w in out.warnings)


def test_groups_follow_the_contexts_and_show_what_to_judge(lexicon):
    out = sort_uses(lexicon, TermVectors(Model()), "virtuels")
    assert (out.term, out.occurrences, out.compared) == ("virtuel", 52, 52)  # not virtualité
    assert out.works == {"1896_MM": 32, "1907_EC": 20}
    body, space = out.groups
    assert (body.occurrences, body.works) == (30, {"1896_MM": 30})
    assert space.works == {"1907_EC": 20, "1896_MM": 2}
    assert body.forms == {"virtuel": 15, "virtuels": 15}
    assert out.silhouette > out.silhouette_without_groups
    assert out.follows_form < 0.2 and out.follows_work > 0.8
    assert said(out, "follow the works") and not said(out, "follow the form")
    shown = [*body.central, *body.drawn]
    assert len(shown) == len({c.passage_id for c in shown}) == 5
    assert all("corps" in c.extract for c in shown)


def test_groups_that_follow_the_number_are_flagged_and_corrected(lexicon):
    model = Model(sense=0.4, plural=1.0)
    vectors = TermVectors(model)
    raw = sort_uses(lexicon, vectors, "virtuel")
    assert [len(g.forms) for g in raw.groups] == [1, 1]
    assert said(raw, "correct_form=true")
    corrected = sort_uses(lexicon, vectors, "virtuel", correct_form=True)
    assert [g.occurrences for g in corrected.groups] == [30, 22]
    assert not said(corrected, "follow the form")
    assert model.calls == 1  # the vectors were kept
    sort_uses(lexicon, vectors, "virtuel", work_ids=["1896_MM"])
    assert model.calls == 2


def test_the_absence_of_groups_is_said_and_the_cut_still_shown(lexicon):
    out = sort_uses(lexicon, TermVectors(Model(sense=0.0)), "virtuel")
    assert out.silhouette <= out.silhouette_without_groups
    assert said(out, "cloud without groups") and out.groups


def test_identical_contexts_give_no_group(lexicon):
    same = TermVectors(lambda contexts: np.ones((len(contexts), 4)) / 2)
    out = sort_uses(lexicon, same, "virtuel")
    assert (out.groups, out.silhouette) == ([], None)
    assert said(out, "all alike")


def test_results_are_reproducible(lexicon):
    first, second = (sort_uses(lexicon, TermVectors(Model()), "virtuel") for _ in range(2))
    assert first == second


def test_too_few_occurrences_are_shown_without_the_model(lexicon):
    model = Model()
    out = sort_uses(lexicon, TermVectors(model), "virtualité")
    assert (out.occurrences, out.compared, out.groups, model.calls) == (1, 0, [], 0)
    assert [c.extract for c in out.contexts] == ["virtualité espace"]
    absent = sort_uses(lexicon, TermVectors(model), "potentialité")
    assert (absent.occurrences, absent.contexts) == (0, [])
    assert absent.warnings == ["absent from the works searched"]


def test_the_family_is_an_option_and_an_expression_one_term(lexicon):
    vectors = TermVectors(Model())
    assert sort_uses(lexicon, vectors, "virtuel", family=True).occurrences == 53
    out = sort_uses(lexicon, vectors, "virtuel corps")
    assert (out.term, out.occurrences) == ("virtuel corps", 30)
    assert out.forms == {"virtuel corps": 15, "virtuels corps": 15}


def test_a_frequent_word_is_sampled_evenly(lexicon, monkeypatch):
    monkeypatch.setattr(groups, "MAX_OCCURRENCES", 26)
    out = sort_uses(lexicon, TermVectors(Model()), "virtuel")
    assert (out.occurrences, out.compared) == (52, 26)
    assert out.works == {"1896_MM": 16, "1907_EC": 10}
    assert out.warnings[0].startswith("52 occurrences, 26 compared")


def test_a_rare_form_does_not_vanish_under_its_own_mean():
    matrix = np.random.default_rng(0).normal(size=(11, 4))
    out, rare = without_form(matrix, np.array(["a"] * 10 + ["b"]))
    assert rare == ["b"]
    assert np.linalg.norm(out, axis=1) == pytest.approx(np.ones(11))


def test_a_context_is_cut_on_words_around_the_occurrence(tmp_path):
    words = [f"mot{i}/mot{i}/NOUN" for i in range(9)]
    lexicon = load(tmp_path, {"1896_MM": [" ".join([*words[:5], ONE, *words[5:]])]})
    found = lexicon.find(lexicon.resolve("virtuel"))
    text, start, end = lexicon.context(found.first[0], found.last[0], 2)
    assert (text, text[start:end]) == ("mot3 mot4 virtuel mot5 mot6", "virtuel")


def test_token_vectors_average_the_tokens_of_the_word_in_the_given_order():
    """A token per character, whose vector says which character it is."""

    def tokenizer(texts, **_):
        width = max(map(len, texts)) + 1  # a special token first, with an empty span
        ids = [[0] + [ord(c) - 96 for c in t] + [0] * (width - 1 - len(t)) for t in texts]
        spans = [[[0, 0]] + [[k, k + 1] if k < len(t) else [0, 0] for k in range(width - 1)]
                 for t in texts]  # fmt: skip
        return {"input_ids": torch.tensor(ids), "offset_mapping": torch.tensor(spans)}

    class Sentence(list):
        device = torch.device("cpu")

    def network(input_ids):
        return SimpleNamespace(last_hidden_state=torch.eye(4)[input_ids])

    embedder = DenseEmbedder.__new__(DenseEmbedder)
    embedder._model = Sentence([SimpleNamespace(tokenizer=tokenizer, auto_model=network)])
    embedder._colbert = torch.nn.Identity()
    out = embedder.token_vectors([("abc", 1, 3), ("a", 0, 1)])
    assert out == pytest.approx(np.array([[0, 0, 0.5**0.5, 0.5**0.5], [0, 1, 0, 0]]))
    with pytest.raises(ValueError, match="no token"):
        embedder.token_vectors([("abc", 7, 9)])
