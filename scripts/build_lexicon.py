#!/usr/bin/env python3
"""Build the lexical index (data/processed/lexicon/) from the chunks and lemmas.

Usage: uv run python scripts/build_lexicon.py
Requires the corpus ingested and indexed (scripts/run_ingestion.py, then
scripts/build_index.py, which writes the lemmas). Does not touch Qdrant.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from src.lexicon.build import build  # noqa: E402

if __name__ == "__main__":
    path = build(REPO_ROOT / "data" / "processed")
    print(f"{path.relative_to(REPO_ROOT)}: {path.stat().st_size / 1e6:.1f} MB")
