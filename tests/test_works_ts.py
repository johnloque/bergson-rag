"""`frontend/src/lib/works.ts` repeats by hand what the Sources page shows: checked here against
`src/works.py`, the XML of the corpus and the built chunks."""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from src.paragraph_chunk_map import DEFAULT_CHUNKS_DIR
from src.works import TEXTS, WORKS

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "corpus" / "raw" / "src"
SOURCE = (ROOT / "frontend" / "src" / "lib" / "works.ts").read_text(encoding="utf-8")
SHOWN = {
    row["id"]: row
    for row in (
        m.groupdict()
        for m in re.finditer(
            r"id: '(?P<id>\w+)', title: (['\"])(?P<title>.*?)\2, short: .*?, "
            r"year: (?P<year>\d+),\s*"
            r"words: (?P<words>\d+), edition: (?P<edition>\d+), facsimile: '(?P<facsimile>\w+)'",
            SOURCE,
        )
    )
}


def test_the_works_are_those_of_the_corpus():
    assert {i: (w["title"], int(w["year"])) for i, w in SHOWN.items()} == {
        i: (w.title, w.year) for i, w in WORKS.items()
    }


@pytest.mark.parametrize("work_id", list(TEXTS))
def test_the_texts_of_a_collection_have_their_dates(work_id):
    block = re.search(rf"'{work_id}': \[(.*?)\n  \]", SOURCE, re.S).group(1)
    assert [int(y) for y in re.findall(r"year: (\d+)", block)] == [t.year for t in TEXTS[work_id]]


@pytest.mark.skipif(not RAW.exists(), reason="corpus not fetched")
@pytest.mark.parametrize("work_id", list(WORKS))
def test_the_edition_and_the_facsimile_are_those_of_the_file(work_id):
    xml = (RAW / f"{work_id}.xml").read_text(encoding="utf-8")
    source = re.search(r"<sourceDesc>(.*?)</sourceDesc>", xml, re.S).group(1)
    assert SHOWN[work_id]["edition"] in source
    assert set(re.findall(r"bpt6k\w+", xml)) == {SHOWN[work_id]["facsimile"]}


@pytest.mark.skipif(not DEFAULT_CHUNKS_DIR.exists(), reason="chunks not built")
@pytest.mark.parametrize("work_id", list(WORKS))
def test_the_length_is_right_to_the_thousand(work_id):
    chunks = json.loads((DEFAULT_CHUNKS_DIR / f"{work_id}.json").read_text(encoding="utf-8"))
    words = sum(len(c["text"].split()) for c in chunks)
    assert int(SHOWN[work_id]["words"]) == round(words, -3)
