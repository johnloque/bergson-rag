"""The inventory of expressions on a fake corpus: no spaCy, no processed data."""

from __future__ import annotations

import json

import pytest

from src.lexicon.build import build
from src.lexicon.expressions import INVENTORY, extract, load, save
from src.lexicon.index import Lexicon, LexiconError
from tests.test_lexicon import write

VITAL = "élan/élan/NOUN vital/vital/ADJ"
FREE = "libre/libre/ADJ arbitre/arbitre/NOUN"
STATES = "états/état/NOUN de/de/ADP conscience/conscience/NOUN"
OTHER = "autre/autre/ADJ chose/chose/NOUN"
# Other pairs of each pattern: without them G2 has nothing to compare with.
PAIRS = [f"objet{i}/objet{i}/NOUN rond{i}/rond{i}/ADJ" for i in range(40)]
PAIRS += [f"grand{i}/grand{i}/ADJ arbre{i}/arbre{i}/NOUN" for i in range(40)]
PAIRS += [f"fin{i}/fin{i}/NOUN de/de/ADP jeu{i}/jeu{i}/NOUN" for i in range(40)]


def load_corpus(tmp_path, passages):
    write(tmp_path, {"1907_EC": passages})
    build(tmp_path)
    return Lexicon.load(tmp_path)


def test_three_patterns_linked_to_head_and_modifier(tmp_path):
    lexicon = load_corpus(tmp_path, [VITAL] * 6 + [FREE] * 6 + [STATES] * 6 + [OTHER] * 9 + PAIRS)
    found = {e["form"]: (e["pattern"], e["head"], e["modifier"]) for e in extract(lexicon)}
    assert found == {  # « autre chose » only points
        "élan vital": ("NA", "élan", "vital"),
        "libre arbitre": ("AN", "arbitre", "libre"),
        "états de conscience": ("NdN", "état", "conscience"),
    }


def test_the_article_after_de_is_kept(tmp_path):
    theory = "théorie/théorie/NOUN de/de/ADP la/le/DET relativité/relativité/NOUN"
    others = [f"a{i}/a{i}/NOUN de/de/ADP la/le/DET b{i}/b{i}/NOUN" for i in range(40)]
    lexicon = load_corpus(tmp_path, [theory] * 6 + others)
    [found] = extract(lexicon)
    assert (found["form"], found["head"], found["modifier"]) == (
        "théorie de la relativité", "théorie", "relativité")  # fmt: skip
    # Its lemmas are consecutive, so the other tools find it.
    assert len(lexicon.find(lexicon.resolve(found["form"]))) == 6


def test_an_expression_needs_five_occurrences_side_by_side(tmp_path):
    apart = "élan/élan/NOUN , vital/vital/ADJ"
    lexicon = load_corpus(tmp_path, [VITAL] * 4 + [apart] * 5 + PAIRS)
    assert extract(lexicon) == []


def test_two_frequent_words_that_do_not_choose_each_other_are_left_out(tmp_path):
    nouns, adjectives = [f"n{i}/n{i}/NOUN" for i in range(4)], [f"a{i}/a{i}/ADJ" for i in range(4)]
    lexicon = load_corpus(tmp_path, [f"{n} {a}" for n in nouns for a in adjectives] * 6)
    assert extract(lexicon) == []


def test_c_value_lowers_what_lives_inside_a_longer_expression(tmp_path):
    central = "système/système/NOUN nerveux/nerveux/ADJ central/central/ADJ"
    alone = central.removesuffix(" central/central/ADJ")
    lexicon = load_corpus(tmp_path, [central] * 6 + [alone] * 2 + PAIRS)
    assert extract(lexicon) == []  # 8 occurrences, 2 by itself
    lexicon = load_corpus(tmp_path, [central] * 6 + [alone] * 7 + PAIRS)
    [kept] = extract(lexicon)
    assert (kept["form"], kept["count"], kept["c_value"]) == ("système nerveux", 13, 7)


def test_a_missing_or_stale_inventory_says_what_to_run(tmp_path):
    lexicon = load_corpus(tmp_path, [VITAL] * 6 + PAIRS)
    with pytest.raises(LexiconError, match="run scripts/build_lexicon.py"):
        load(lexicon, tmp_path)
    path = save(lexicon, tmp_path)
    assert path == tmp_path / INVENTORY
    assert [e["lemmas"] for e in load(lexicon, tmp_path)] == [["élan", "vital"]]
    path.write_text(json.dumps({**json.loads(path.read_text()), "fingerprint": "old"}))
    with pytest.raises(LexiconError, match="stale"):
        load(lexicon, tmp_path)
