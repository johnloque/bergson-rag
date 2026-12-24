"""Lexical service on a three-work fake corpus: no spaCy, no processed data."""

from __future__ import annotations

import json

import numpy as np
import pytest

from src.lexicon.build import INDEX, build
from src.lexicon.families import base
from src.lexicon.index import Lexicon, LexiconError
from src.lexicon.uses import MAX_LEADS, uses_by_work

# word/lemma/POS; a token without slashes is punctuation, absent from the lemma files.
CORPUS = {
    "1896_MM": [
        "L'/le/DET action/action/NOUN virtuelle/virtuel/ADJ . "
        "Virtuellement/virtuellement/ADV réelle/réel/ADJ",
        "Les/le/DET virtualités/virtualité/NOUN du/de/ADP corps/corps/NOUN",
    ],
    "1907_EC": [
        "L'/le/DET élan/élan/NOUN vital/vital/ADJ dure/durer/VERB . "
        "Un/un/DET élan/élan/NOUN , vital/vital/ADJ",
        "élan/élan/NOUN =/=/SYM vital/vital/ADJ",
        "espace/espace/NOUN - temps/temps/NOUN virtuel/virtuel/ADJ aujourd'hui/aujourd'hui/ADV",
    ],
    "1900_R": ["Le/le/DET rire/rire/NOUN est/être/AUX seulement/seulement/ADV seul/seul/ADJ"],
}


def write(processed, corpus=CORPUS):
    for folder in ("chunks", "lemmas"):
        (processed / folder).mkdir(exist_ok=True)
    for work, passages in corpus.items():
        chunks, lemmas = [], []
        for n, marked in enumerate(passages, 1):
            items = [item.split("/") for item in marked.split()]
            text = " ".join(item[0] for item in items).replace("L' ", "L'").replace(" - ", "-")
            chunks.append({"chunk_id": f"bergson_{work}_s1_c{n}", "work_id": work,
                           "paragraph_ids": [f"bergson_{work}_s1_p{n}"], "text": text})  # fmt: skip
            lemmas.append({"chunk_id": chunks[-1]["chunk_id"],
                           "tokens": [dict(zip(("text", "lemma", "pos"), i, strict=True))
                                      for i in items if len(i) == 3]})  # fmt: skip
        (processed / "chunks" / f"{work}.json").write_text(json.dumps(chunks))
        (processed / "lemmas" / f"{work}.json").write_text(json.dumps(lemmas))


@pytest.fixture
def processed(tmp_path):
    write(tmp_path)
    build(tmp_path)
    return tmp_path


@pytest.fixture
def lexicon(processed):
    return Lexicon.load(processed)


def by_work(uses):
    return {w.work_id: w.occurrences for w in uses.works}


def test_a_word_is_counted_with_its_family_each_lemma_apart(lexicon):
    uses = uses_by_work(lexicon, "virtualité")
    assert (uses.term, uses.occurrences, uses.passages) == ("virtualité", 4, 3)
    assert {c.lemma: c.occurrences for c in uses.counted} == {
        "virtuel": 2, "virtuellement": 1, "virtualité": 1
    }  # fmt: skip
    assert by_work(uses) == {"1896_MM": 3, "1907_EC": 1}
    assert uses.absent_from == ["1900_R"]


def test_family_can_be_undone(lexicon):
    uses = uses_by_work(lexicon, "virtuelles".removesuffix("s"), family=False)
    assert uses.occurrences == 2
    assert [c.forms for c in uses.counted] == [{"virtuelle": 1, "virtuel": 1}]


def test_rates_are_per_10000_words_of_the_work(lexicon):
    uses = uses_by_work(lexicon, "rire")
    [work] = uses.works
    assert work.per_10000_words == 2000  # 1 of 5 words
    assert uses.per_10000_words == round(10_000 / len(lexicon.columns["lemma"]), 2)


@pytest.mark.parametrize("asked", ["élan vital", "l'élan vital", "Élan vital"])
def test_an_expression_is_consecutive_lemmas_with_nothing_between(lexicon, asked):
    uses = uses_by_work(lexicon, asked)
    assert (uses.term, uses.occurrences) == ("élan vital", 1)  # not « élan, vital » nor « = »
    assert uses.counted[0].forms == {"élan vital": 1}
    assert uses.works[0].leads[0].passage_id == "bergson_1907_EC_s1_p1"


def test_words_are_cut_as_the_corpus_is(lexicon):
    assert uses_by_work(lexicon, "espace-temps").occurrences == 1
    assert uses_by_work(lexicon, "aujourd'hui").occurrences == 1


def test_works_can_be_chosen_and_an_absent_word_occurs_nowhere(lexicon):
    assert by_work(uses_by_work(lexicon, "virtuel", ["1907_EC"])) == {"1907_EC": 1}
    absent = uses_by_work(lexicon, "chimériquement")
    assert (absent.occurrences, absent.works, len(absent.absent_from)) == (0, [], 3)
    with pytest.raises(LexiconError, match="at least one word"):
        uses_by_work(lexicon, " ?! ")


def test_leads_are_short_capped_and_the_most_frequent_passages(tmp_path):
    word = "durée/durée/NOUN"
    passages = [" ".join(["mot/mot/NOUN"] * 60 + [word])] * 40
    passages[7] = " ".join([word] * 2)
    write(tmp_path, {"1907_EC": passages})
    build(tmp_path)
    uses = uses_by_work(Lexicon.load(tmp_path), "durée", leads_per_work=MAX_LEADS + 10)
    leads = uses.works[0].leads
    assert len(leads) == MAX_LEADS
    assert (leads[0].passage_id, leads[0].occurrences) == ("bergson_1907_EC_s1_p8", 2)
    assert len(leads[1].extract.split()) == 20 and leads[1].extract.endswith("durée")


@pytest.mark.parametrize(
    ("word", "pos", "head"),
    [
        ("virtualité", "NOUN", "virtuel"),
        ("possibilité", "NOUN", "possible"),
        ("généralité", "NOUN", "général"),
        ("originalité", "NOUN", "original"),
        ("activité", "NOUN", "actif"),
        ("virtuellement", "ADV", "virtuel"),
        ("évidemment", "ADV", "évidemment"),
        ("seulement", "ADV", "seulement"),
        ("qualité", "NOUN", "qualité"),
        ("liberté", "NOUN", "liberté"),  # no adjective in -er: not in the rule
        ("mouvement", "NOUN", "mouvement"),
    ],
)
def test_families_follow_the_suffix_and_its_exceptions(word, pos, head):
    adjectives = {"virtuel", "possible", "général", "original", "originel", "actif", "évident",
                  "seul", "quel", "libre"}  # fmt: skip
    assert base(word, pos, adjectives) == head


def test_a_missing_or_stale_index_says_what_to_run(processed):
    write(processed, {"1907_EC": ["autre/autre/ADJ"]})
    with pytest.raises(LexiconError, match="stale: run scripts/build_lexicon.py"):
        Lexicon.load(processed)
    (processed / INDEX).unlink()
    with pytest.raises(LexiconError, match="no lexical index"):
        Lexicon.load(processed)


def test_lemmas_that_do_not_match_the_text_stop_the_build(processed):
    path = processed / "lemmas" / "1900_R.json"
    path.write_text(path.read_text().replace('"rire"', '"pleurer"'))
    with pytest.raises(ValueError, match="do not match the text"):
        build(processed)


def test_vivant_read_as_a_verb_is_an_adjective(tmp_path):
    write(tmp_path, {"1907_EC": ["être/être/AUX vivant/vivre/VERB", "vivre/vivre/VERB"]})
    build(tmp_path)
    lexicon = Lexicon.load(tmp_path)
    assert uses_by_work(lexicon, "vivre").occurrences == 1
    assert uses_by_work(lexicon, "être vivant").occurrences == 1
    assert lexicon.pos_of_lemma["vivant"] == "ADJ" and lexicon.pos_of_lemma["être"] == "NOUN"


def test_sentences_are_numbered_across_the_corpus(lexicon):
    sentence, forms = lexicon.columns["sentence"], lexicon.columns["forms"]
    first = {str(forms[f]): int(s) for f, s in zip(lexicon.columns["form"], sentence, strict=True)}
    assert first["action"] == 0 and first["réelle"] == 1 and first["corps"] == 2
    assert (np.diff(sentence) >= 0).all()


def test_a_form_shared_by_two_lemmas_is_sure_of_neither(tmp_path):
    verb, adjective = "dure/durer/VERB", "dure/dur/ADJ"
    write(tmp_path, {"1907_EC": [" ".join(["systèmes/système/NOUN", verb, *[adjective] * 6])]})
    build(tmp_path)
    assert Lexicon.load(tmp_path).sure_lemmas == {"systèmes": "système"}
