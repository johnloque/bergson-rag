"""Co-occurrence by sentence on a fake corpus: no spaCy, no processed data."""

from __future__ import annotations

import math

import pytest

from src.lexicon.build import build
from src.lexicon.cooccurrence import cooccurrence, g2
from src.lexicon.index import Lexicon, LexiconError
from tests.test_lexicon import write

VIRTUAL, REAL = "virtuel/virtuel/ADJ", "réel/réel/ADJ"
REALITY, VIRTUALITY = "réalité/réalité/NOUN", "virtualité/virtualité/NOUN"
OF, FILLER = "de/de/ADP", "mot/mot/NOUN"


def load(tmp_path, **works: list[str]) -> Lexicon:
    """One sentence per passage; keys are work ids with a leading underscore."""
    write(tmp_path, {w.removeprefix("_"): sentences for w, sentences in works.items()})
    build(tmp_path)
    return Lexicon.load(tmp_path)


@pytest.fixture
def lexicon(tmp_path):
    mm = [f"{VIRTUAL} {OF} {REAL}"] * 6 + [f"{VIRTUALITY} {REALITY}"] * 4 + [FILLER] * 90
    ec = [f"{VIRTUAL} {OF}"] * 2 + [REAL] * 5 + [FILLER] * 93
    return load(tmp_path, _1896_MM=mm, _1907_EC=ec)


def test_g2_is_the_signed_log_likelihood():
    # 10, 10, 20 and 60 sentences; expected 6, 14, 24 and 56.
    by_hand = 2 * (10 * math.log(10 / 6) + 10 * math.log(10 / 14)
                   + 20 * math.log(20 / 24) + 60 * math.log(60 / 56))  # fmt: skip
    assert g2(10, 20, 30, 100) == pytest.approx(by_hand)
    assert g2(6, 20, 30, 100) == pytest.approx(0)
    assert g2(0, 20, 30, 100) < 0


def test_the_term_is_grouped_with_its_family_its_partners_are_not(lexicon):
    out = cooccurrence(lexicon, ["virtuel"])
    assert (out.sentences, out.asked[0].sentences) == (200, 12)
    assert out.asked[0].counted == ["virtuel", "virtualité"]
    found = {p.word: (p.shared, p.expected, p.fragile) for p in out.partners}
    # Not virtualité, counted with the term; nor « de », which carries no sense.
    assert found == {"réel": (6, 0.7, False), "réalité": (4, 0.2, True)}
    assert out.partners[0].g2 > out.partners[1].g2 >= 10.8


def test_g2_is_computed_again_in_each_work(lexicon):
    [pair] = cooccurrence(lexicon, ["virtuel", "réalité"]).pairs
    assert (pair.shared, pair.expected) == (10, 0.9)  # 12 and 15 sentences of 200
    [work] = pair.by_work
    assert (work.work_id, work.shared, work.expected) == ("1896_MM", 10, 1.0)
    assert work.g2 == round(float(g2(10, 10, 10, 100)), 1)
    alone = cooccurrence(lexicon, ["virtuel", "réel"], ["1896_MM"])
    assert alone.sentences == 100
    assert (alone.pairs[0].expected, alone.pairs[0].g2) == (work.expected, work.g2)


def test_nothing_is_ranked_nor_scored_under_ten_sentences(lexicon):
    out = cooccurrence(lexicon, ["virtuel"], ["1907_EC"])
    assert (out.partners, out.partners_found) == ([], 0)
    assert "virtuel: 2 sentences, under 10" in out.warnings[0]
    [pair] = cooccurrence(lexicon, ["virtuel", "réel"], ["1907_EC"]).pairs
    assert (pair.shared, pair.g2, pair.by_work, pair.leads) == (0, None, [], [])


def test_a_partner_needs_three_shared_sentences(tmp_path):
    rare = "rare/rare/ADJ"
    sentences = [f"{VIRTUAL} {rare}"] * 2 + [VIRTUAL] * 8 + [FILLER] * 990
    assert cooccurrence(load(tmp_path, _1896_MM=sentences), ["virtuel"]).partners == []


def test_partners_shown_are_limited_and_the_others_counted(lexicon):
    out = cooccurrence(lexicon, ["virtuel"], limit=1)
    assert ([p.word for p in out.partners], out.partners_found) == (["réalité"], 2)


def test_an_expression_is_one_term(tmp_path):
    vital, life = "élan/élan/NOUN vital/vital/ADJ", "vie/vie/NOUN"
    sentences = (
        [f"{vital} {life}"] * 10 + [f"élan/élan/NOUN {life} vital/vital/ADJ"] + ([FILLER] * 100)
    )
    lexicon = load(tmp_path, _1907_EC=sentences)
    out = cooccurrence(lexicon, ["élan vital"])
    assert (out.asked[0].term, out.asked[0].sentences) == ("élan vital", 10)
    assert [(p.word, p.shared) for p in out.partners] == [("vie", 10)]  # not its own words
    crossed = cooccurrence(lexicon, ["élan", "élan vital", "vie"])
    assert [p.terms for p in crossed.pairs] == [["élan", "vie"], ["élan vital", "vie"]]
    assert "one is counted in the other" in crossed.warnings[0]


def test_two_words_of_one_family_are_not_crossed(lexicon):
    out = cooccurrence(lexicon, ["virtuel", "virtualité"])
    assert out.pairs == [] and len(out.warnings) == 1


def test_leads_show_the_closest_meeting_of_each_work(tmp_path):
    far = " ".join([VIRTUAL, *[FILLER] * 40, REAL])
    near = f"{REAL} {OF} {VIRTUAL}"
    lexicon = load(tmp_path, _1896_MM=[far, near], _1907_EC=[far] * 3)
    [pair] = cooccurrence(lexicon, ["virtuel", "réel"]).pairs
    assert [(lead.passage_id, lead.extract) for lead in pair.leads] == [
        ("bergson_1907_EC_s1_p1", f"virtuel{' mot' * 9} [...]{' mot' * 9} réel".strip()),
        ("bergson_1896_MM_s1_p2", "réel de virtuel"),
    ]


def test_one_to_four_terms(lexicon):
    with pytest.raises(LexiconError, match="1 to 4"):
        cooccurrence(lexicon, [])
    with pytest.raises(LexiconError, match="1 to 4"):
        cooccurrence(lexicon, ["a", "b", "c", "d", "e"])
