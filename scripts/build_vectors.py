#!/usr/bin/env python3
"""Keep the fastText vectors lexical_field needs, in data/processed/fasttext/.

Usage: make build-vectors (downloads the pretrained file, 1.3 GB, if it is missing), or
       uv run python scripts/build_vectors.py
Requires the lexical index (scripts/build_lexicon.py). Run it again when the corpus
changes. Does not touch Qdrant.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.lexicon.index import Lexicon  # noqa: E402
from src.lexicon.vectors import MATRIX, URL, build  # noqa: E402

SOURCE = REPO_ROOT / "models_cache" / "fasttext" / "cc.fr.300.vec.gz"

if __name__ == "__main__":
    if not SOURCE.exists():
        sys.exit(f"{SOURCE.relative_to(REPO_ROOT)} is missing: download {URL}")
    processed = REPO_ROOT / "data" / "processed"
    lexicon = Lexicon.load(processed)
    lemmas, words = build(lexicon, SOURCE, processed)
    size = (processed / MATRIX).stat().st_size / 1e6
    print(f"{lemmas} of {len(lexicon.columns['lemmas'])} lemmas have a vector")
    print(f"{MATRIX}: {words} vectors, {size:.0f} MB")
