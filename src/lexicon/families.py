"""Word families: virtualité and virtuellement go with virtuel.

A suffix rule, not a meaning: a noun in -té or an adverb in -ment joins the adjective
it is formed on, when the corpus has that adjective. Counts always stay apart by
lemma, so a family that does not suit a question can be undone by the reader.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable, Iterator

# The rule finds an adjective, but the word is not formed on it or has left its sense.
# fastText does not tell them apart: qualité-quel 0.29, actualité-actuel 0.28.
EXCLUDED = {
    "NOUN": {"qualité", "quantité", "unité", "santé"},
    # Adverbs of discourse or degree.
    "ADV": set(
        "également seulement simplement autrement justement tellement évidemment effectivement "
        "certainement sûrement finalement".split()
    ),
}
NOUN_ENDINGS = (
    ("alité", ("al", "el")),
    ("arité", ("aire",)),
    ("bilité", ("ble",)),
    ("ilité", ("ile",)),
    ("cité", ("que", "ce")),
    ("osité", ("eux",)),
    ("ivité", ("if",)),
    ("éité", ("é",)),
    ("ité", ("e", "", "eux")),
    ("té", ("", "e")),
)
FEMININE_ENDINGS = (("elle", "el"), ("euse", "eux"), ("ive", "if"), ("ère", "er"), ("e", ""))


def _adjectives(word: str, pos: str) -> Iterator[str]:
    if pos == "NOUN":
        for ending, replacements in NOUN_ENDINGS:
            if word.endswith(ending):
                yield from (word[: -len(ending)] + r for r in replacements)
    elif word.endswith("emment"):
        yield word[:-6] + "ent"
    elif word.endswith("amment"):
        yield word[:-6] + "ant"
    elif word.endswith("ment"):
        stem = word[:-4]
        yield stem
        for feminine, masculine in FEMININE_ENDINGS:
            if stem.endswith(feminine):
                yield stem[: -len(feminine)] + masculine


def base(word: str, pos: str, adjectives: Collection[str]) -> str:
    """The adjective `word` is formed on, or the word itself."""
    if pos not in EXCLUDED or word in EXCLUDED[pos]:
        return word
    return next((a for a in _adjectives(word, pos) if a != word and a in adjectives), word)


def families(lemmas: Iterable[tuple[str, str]]) -> dict[str, str]:
    """Lemma -> head of its family, from (lemma, most frequent part of speech) pairs.
    Lemmas that stand alone are left out."""
    lemmas = list(lemmas)
    adjectives = {lemma for lemma, pos in lemmas if pos == "ADJ"}
    heads = {lemma: base(lemma, pos, adjectives) for lemma, pos in lemmas}
    return {lemma: head for lemma, head in heads.items() if head != lemma}
