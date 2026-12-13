"""Unit tests for src/generation/guardrail.py: deterministic citation and
title checks, no LLM and no Qdrant.

The two fabricated answers below are real outputs of the removed local
generation (Mistral 7B, eval/results/ragas_checkpoint.jsonl, items Q004 and
Q002, mode end_to_end), kept as fixtures because they are the cases the
title checks were built from.
"""

from __future__ import annotations

from src.generation.guardrail import (
    check_structure,
    check_title_fabrication,
    check_title_year_mismatch,
)
from src.retrieval.hybrid import RetrievedChunk

Q001_CHUNK_ID = "bergson_1907_EC_s3_c3"

# Not a real corpus chunk_id.
UNKNOWN_CHUNK_ID = "9999_XX_c1"

# Fabricates "Le comique de caractère" for the real 1900 work "Le rire", and
# attributes the real title "L'évolution créatrice" to 1934 instead of 1907.
Q004_E2E_FABRICATED_TITLE_ANSWER = (
    'Dans l\'œuvre de 1900 intitulée "Le comique de caractère", Bergson établit un '
    "rapport entre l'imagination poétique et la réalité en affirmant que la vision du "
    "poète poétique est une vision plus complète de la réalité. Selon lui, les "
    "personnages que crée le poète ne sont pas des compositions faites à partir de "
    "morceaux empruntés à droite et à gauche autour d'eux, mais des visions plus "
    "complètes de la réalité.\n\n"
    "Dans l'œuvre de 1934 intitulée \"L'évolution créatrice\", Bergson établit un "
    "rapport entre l'imagination et la réalité en affirmant que le possible est le "
    "mirage du présent dans le passé."
)

# Fabricates "De l'évolution de la vie. Mécanisme et finalité" as the title of
# 1907_EC; the local judge scored this answer faithful (1.0).
Q002_E2E_FABRICATED_TITLE_ANSWER = (
    "Dans l'œuvre de Henri Bergson intitulée \"De l'évolution de la vie. Mécanisme et "
    "finalité\" (1907_EC), Bergson utilise l'image de la fonte d'un morceau de sucre "
    "dans un verre d'eau pour expliquer sa thèse selon laquelle le temps est une durée "
    "créatrice et non pas un simple déroulement de moments successifs."
)


def _chunk(chunk_id: str) -> RetrievedChunk:
    return RetrievedChunk(
        score=1.0,
        work_id=chunk_id.rsplit("_c", 1)[0],
        chunk_id=chunk_id,
        section_id="",
        section_path="",
        paragraph_ids=[],
        page_start={},
        page_end={},
        text="",
    )


# --- citations ---------------------------------------------------------------


def test_known_citation_passes():
    structural = check_structure(f"La boule de neige [{Q001_CHUNK_ID}].", [_chunk(Q001_CHUNK_ID)])
    assert structural.citations == (Q001_CHUNK_ID,)
    assert structural.unknown_citations == ()
    assert structural.passed


def test_unknown_citation_is_flagged():
    structural = check_structure(
        f"Une citation hors des passages fournis [{UNKNOWN_CHUNK_ID}].", [_chunk(Q001_CHUNK_ID)]
    )
    assert structural.unknown_citations == (UNKNOWN_CHUNK_ID,)
    assert not structural.passed


def test_missing_citation_is_flagged():
    structural = check_structure("Une réponse sans aucune citation.", [_chunk(Q001_CHUNK_ID)])
    assert not structural.has_citation
    assert not structural.passed


def test_bracket_listing_several_ids_is_split():
    answer = (
        "Deux passages [bergson_1907_EC_s3_c3, bergson_1932_2S_s1_c62]; "
        "un autre [bergson_1896_MM_s1_c7;bergson_1907_EC_s3_c3]."
    )
    structural = check_structure(
        answer, [_chunk("bergson_1907_EC_s3_c3"), _chunk("bergson_1932_2S_s1_c62")]
    )
    assert structural.citations == (
        "bergson_1907_EC_s3_c3",
        "bergson_1932_2S_s1_c62",
        "bergson_1896_MM_s1_c7",
    )
    assert structural.unknown_citations == ("bergson_1896_MM_s1_c7",)


# --- fabricated titles -------------------------------------------------------


def test_check_title_fabrication_flags_real_fabricated_titles():
    assert check_title_fabrication(Q004_E2E_FABRICATED_TITLE_ANSWER) == ("Le comique de caractère",)
    assert check_title_fabrication(Q002_E2E_FABRICATED_TITLE_ANSWER) == (
        "De l'évolution de la vie. Mécanisme et finalité",
    )


def test_check_title_fabrication_does_not_flag_genuine_titles():
    """Canonical title, alternate title and an accent/case-insensitive
    spelling variant are all genuine."""
    answer = (
        "Dans l'œuvre intitulée \"L'Évolution créatrice\", Bergson développe sa thèse. "
        'Dans l\'ouvrage intitulé "Le rire", il analyse le mécanisme du comique, aussi '
        "connu sous son sous-titre, l'ouvrage intitulé \"essai sur la signification du "
        'comique". Enfin, dans l\'œuvre intitulée "matiere et memoire" (sans accents), '
        "il distingue perception et affection."
    )
    assert check_title_fabrication(answer) == ()


def test_fabricated_title_fails_the_structural_check():
    structural = check_structure(Q004_E2E_FABRICATED_TITLE_ANSWER, [])
    assert structural.fabricated_titles == ("Le comique de caractère",)
    assert not structural.passed


def test_check_title_fabrication_recognizes_text_level_titles():
    answer = 'Dans son article intitulé "L\'effort intellectuel", Bergson développe cette thèse.'
    assert check_title_fabrication(answer) == ()


# --- title/year pairing ------------------------------------------------------


def test_check_title_year_mismatch_flags_real_title_wrong_year():
    answer = "Dans l'œuvre de 1934 intitulée \"L'évolution créatrice\", Bergson développe sa thèse."
    mismatches = check_title_year_mismatch(answer)
    assert len(mismatches) == 1
    assert mismatches[0].work_id == "1907_EC"
    assert mismatches[0].correct_year == 1907
    assert mismatches[0].claimed_years == (1934,)

    structural = check_structure(answer, [])
    assert structural.title_year_mismatches == mismatches
    assert not structural.passed


def test_check_title_year_mismatch_does_not_flag_correct_pairing():
    answer = "Dans l'œuvre de 1907 intitulée \"L'Évolution créatrice\", Bergson développe sa thèse."
    assert check_title_year_mismatch(answer) == ()


def test_check_title_year_mismatch_ignores_titles_it_does_not_recognize():
    """An unknown title is `check_title_fabrication`'s job."""
    answer = 'Dans l\'œuvre de 1900 intitulée "Le comique de caractère", Bergson écrit.'
    assert check_title_year_mismatch(answer) == ()


def test_q004_e2e_fabricated_answer_also_has_a_year_mismatch():
    mismatches = check_title_year_mismatch(Q004_E2E_FABRICATED_TITLE_ANSWER)
    assert len(mismatches) == 1
    assert mismatches[0].title == "L'évolution créatrice"
    assert mismatches[0].work_id == "1907_EC"
    assert mismatches[0].correct_year == 1907
    assert mismatches[0].claimed_years == (1934,)


def test_check_title_year_mismatch_validates_against_the_texts_own_year():
    """An anthology text is checked against its own year (1902), not the
    anthology's (1919)."""
    correct = 'Dans son article de 1902 intitulé "L\'effort intellectuel", Bergson écrit.'
    assert check_title_year_mismatch(correct) == ()

    wrong = 'Dans son article de 1919 intitulé "L\'effort intellectuel", Bergson écrit.'
    mismatches = check_title_year_mismatch(wrong)
    assert len(mismatches) == 1
    assert mismatches[0].work_id == "1919_ES"
    assert mismatches[0].correct_year == 1902
    assert mismatches[0].claimed_years == (1919,)
