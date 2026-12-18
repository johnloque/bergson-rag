"""lexical_field on a fake corpus and fake vectors: no spaCy, no fastText, no processed data."""

from __future__ import annotations

import gzip
import math

import numpy as np
import pytest

from src.lexicon import vectors
from src.lexicon.build import build
from src.lexicon.expressions import save
from src.lexicon.field import FEW, Fields, lexical_field, log_odds
from src.lexicon.index import Lexicon, LexiconError
from src.lexicon.vectors import Vectors
from tests.test_lexicon import write

VIRTUAL, VIRTUALITY = "virtuel/virtuel/ADJ", "virtualité/virtualité/NOUN"
REAL, CURRENT = "réel/réel/ADJ", "actuel/actuel/ADJ"
ACTION, UNKNOWN = "action/action/NOUN", "inextensive/inextensive/ADJ"
FILLER, RARE = "mot/mot/NOUN", "rare/rare/ADJ"
VITAL = "élan/élan/NOUN vital/vital/ADJ"
# fastText lines: word and vector. « potentialité » is not in the corpus, inextensive has none.
VECTORS = {
    "virtuel": (1, 0.1, 0), "virtualité": (1, 0.3, 0), "réel": (0.9, 0.5, 0),
    "actuel": (0.9, 0.6, 0), "action": (0, 0.3, 1), "mot": (0, 0, 1), "rare": (1, 0.1, 0),
    "élan": (0, 1, 0), "vital": (0.1, 1, 0), "potentialité": (2, 0.4, 0), "l'": (1, 1, 1),
}  # fmt: skip


def load(tmp_path, works: dict[str, list[str]]) -> Fields:
    write(tmp_path, works)
    build(tmp_path)
    lexicon = Lexicon.load(tmp_path)
    save(lexicon, tmp_path)
    source = tmp_path / "cc.vec.gz"
    lines = [f"{len(VECTORS)} 3", *(f"{w} {' '.join(map(str, v))}" for w, v in VECTORS.items())]
    with gzip.open(source, "wt", encoding="utf-8") as out:
        out.write("\n".join(lines) + "\n")
    vectors.build(lexicon, source, tmp_path)
    return Fields.load(lexicon, tmp_path)


@pytest.fixture
def fields(tmp_path):
    with_it = [f"{VIRTUAL} {REAL} {CURRENT} {ACTION} {UNKNOWN} {FILLER}"] * 30
    with_it += [f"{VIRTUALITY} {FILLER}"] * 2
    without = [" ".join([FILLER] * 5)] * 99 + [f"{REAL} {ACTION} {RARE}"]
    # A work that never holds the concept is not compared.
    return load(tmp_path, {"1896_MM": with_it + without, "1907_EC": [REAL] * 50 + [VITAL] * 4})


def names(found):
    return [w.word for w in found]


def test_vectors_are_unit_rows_with_the_corpus_first(fields):
    assert "l'" not in fields.vectors  # neither a lemma nor a plain word
    assert list(fields.vectors.row)[-1] == "potentialité"
    norms = np.linalg.norm(fields.vectors.of(["potentialité", "réel"]), axis=1)
    assert norms == pytest.approx([1, 1], abs=1e-3)


def test_missing_or_stale_vectors_say_what_to_run(fields, tmp_path):
    lemmas = fields.lexicon.columns["lemmas"].copy()
    lemmas[0] = "nouveau"
    changed = Lexicon(fields.lexicon.passages, {**fields.lexicon.columns, "lemmas": lemmas})
    with pytest.raises(LexiconError, match="stale.*build-vectors"):
        Vectors.load(changed, tmp_path)
    (tmp_path / vectors.MATRIX).unlink()
    with pytest.raises(LexiconError, match="no fastText vectors.*build-vectors"):
        Vectors.load(fields.lexicon, tmp_path)


def test_neighbours_come_from_the_corpus_nearest_first(fields):
    out = lexical_field(fields, ["virtuel"])
    # Not « virtualité » nor « rare »: under 3 occurrences.
    assert names(out.neighbours) == ["réel", "actuel", "vital", "élan", "action", "mot"]
    near = out.neighbours[0]
    assert (near.similarity, near.total) == (0.92, 81)
    assert (out.asked[0].vectors, out.asked[0].counted) == (["virtuel"], ["virtuel"])
    assert out.groups == [] and out.warnings == []
    assert names(lexical_field(fields, ["virtuel"], limit=1).neighbours) == ["réel"]


def test_a_word_absent_from_the_corpus_has_neighbours(fields):
    out = lexical_field(fields, ["potentialité"])
    assert out.asked[0].occurrences == 0
    assert names(out.neighbours)[:2] == ["virtuel", "réel"]
    assert out.warnings == ["potentialité: absent from the corpus"]


def test_a_word_without_vector_is_reported(fields):
    out = lexical_field(fields, ["inextensive"])
    assert (out.neighbours, out.asked[0].vectors) == ([], [])
    assert out.warnings == ["inextensive: no fastText vector, left out"]
    both = lexical_field(fields, ["inextensive", "virtuel"])
    assert names(both.neighbours)[0] == "réel" and len(both.warnings) == 1


def test_the_vector_of_an_expression_is_called_vague(fields):
    out = lexical_field(fields, ["élan vital"])
    assert (out.asked[0].term, out.asked[0].occurrences) == ("élan vital", 4)
    assert out.asked[0].vectors == ["élan", "vital"]
    assert "vague" in out.warnings[0]
    assert not {"élan", "vital"} & set(names(out.neighbours))


def test_log_odds_compares_rates_with_the_corpus_as_prior():
    # 20 of 100 words against 10 of 400; the prior adds 1000 * 30 / 1000 = 30 to each.
    by_hand = math.log(50 / 1050) - math.log(40 / 1360)
    z = log_odds(np.array([20]), np.array([10]), np.array([30]), 100, 400, 1000)
    assert z[0] == pytest.approx(by_hand / math.sqrt(1 / 50 + 1 / 40))


def test_words_around_a_concept_are_counted_and_grouped(tmp_path, fields):
    out = lexical_field(fields, ["virtuel"], mode="concept")
    # With its family; the other work is not compared.
    assert (out.passages, out.compared_with) == (32, 100)
    [group] = out.groups
    assert names(group.words) == ["actuel", "réel"]
    real = group.words[1]
    # One occurrence for 498 words outside; 152 words inside, the concept not counted.
    assert (real.total, real.inside, real.expected, real.passages) == (81, 30, 0.3, 30)
    assert set(names(out.alone)) == {"action", "inextensive"}  # not mot, nor the family
    assert out.found == 4
    assert out.warnings == ["no fastText vector, so not grouped: inextensive"]


def test_the_rest_of_a_group_is_named_without_counts(fields):
    out = lexical_field(fields, ["virtuel"], mode="concept", limit=2)
    assert out.found == 4
    shown = [*(w for g in out.groups for w in g.words), *out.alone]
    assert len(shown) == 2
    assert [names(g.words) + g.also for g in out.groups] == [["actuel", "réel"]]


def test_too_few_passages_are_not_ranked(fields):
    out = lexical_field(fields, ["rare"], mode="concept")
    assert (out.passages, out.groups, out.alone) == (1, [], [])
    assert "too few to rank" in out.warnings[0]
    absent = lexical_field(fields, ["potentialité"], mode="concept")
    assert absent.warnings == [
        "potentialité: absent from the corpus; mode term gives the words akin to it"
    ]


def test_expressions_stand_out_and_those_of_the_concept_are_set_apart(tmp_path):
    pairs = [f"objet{i}/objet{i}/NOUN rond{i}/rond{i}/ADJ" for i in range(60)]
    pure = "souvenir/souvenir/NOUN pur/pur/ADJ"
    with_it = [f"{ACTION} {VIRTUAL} {FILLER} . {pure}"] * 12
    fields = load(tmp_path, {"1896_MM": with_it + pairs + [" ".join([FILLER] * 10)] * 200})
    out = lexical_field(fields, ["virtuel"], mode="concept")
    assert out.holding_it == {"action virtuel": 12}
    [found] = out.expressions
    assert (found.word, found.total, found.inside, found.passages) == ("souvenir pur", 12, 12, 12)
    # From an expression: neither itself nor its own words.
    own = lexical_field(fields, ["souvenir pur"], mode="concept")
    shown = names(own.alone) + [w for g in own.groups for w in names(g.words)]
    assert own.holding_it == {} and not {"souvenir", "pur"} & set(shown)
    assert "souvenir pur" not in names(own.expressions)


def test_a_word_of_one_page_is_flagged(tmp_path):
    page = " ".join([VIRTUAL, *["clan/clan/NOUN"] * 12])
    fields = load(tmp_path, {"1896_MM": [page] + [VIRTUAL] * 11 + [" ".join([FILLER] * 10)] * 200})
    out = lexical_field(fields, ["virtuel"], mode="concept")
    assert [(w.word, w.passages) for w in out.alone] == [("clan", 1)]
    assert out.warnings[-1].startswith(f"in fewer than {FEW} passages")
    assert out.warnings[-1].endswith(": clan")


def test_bad_arguments(fields):
    for terms in ([], list("abcde")):
        with pytest.raises(LexiconError, match="1 to 4"):
            lexical_field(fields, terms)
    with pytest.raises(LexiconError, match="mode"):
        lexical_field(fields, ["virtuel"], mode="image")
