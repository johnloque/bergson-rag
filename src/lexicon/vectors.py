"""One fastText vector per word: the kinship words have in general French.

Pretrained vectors (Grave et al. 2018, CC BY-SA 3.0), not the author's: they give the
general sense of a word, the same wherever it occurs. The lemmas of the corpus are kept,
with the most frequent general words, so that a word the author never wrote has its
neighbours too. The matrix is read from disk on demand: only the corpus takes memory.
"""

from __future__ import annotations

import gzip
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.lexicon.index import Lexicon, LexiconError

URL = "https://dl.fbaipublicfiles.com/fasttext/vectors-crawl/cc.fr.300.vec.gz"
MATRIX = Path("fasttext") / "vectors.npy"
WORDS = Path("fasttext") / "words.json"
GENERAL_TOP = 200_000  # most frequent general words kept, for words absent from the corpus


@dataclass(frozen=True)
class Vectors:
    row: dict[str, int]
    matrix: np.ndarray  # unit rows, half precision, lemmas of the corpus first

    @classmethod
    def load(cls, lexicon: Lexicon, processed: Path) -> Vectors:
        if not (processed / MATRIX).exists() or not (processed / WORDS).exists():
            raise LexiconError(
                f"no fastText vectors at {processed / MATRIX}: run `make build-vectors`"
            )
        data = json.loads((processed / WORDS).read_text(encoding="utf-8"))
        matrix = np.load(processed / MATRIX, mmap_mode="r")
        if data["lemmas"] != _lemmas_hash(lexicon) or len(matrix) != len(data["words"]):
            raise LexiconError("the fastText vectors are stale: run `make build-vectors`")
        return cls({w: i for i, w in enumerate(data["words"])}, matrix)

    def __contains__(self, word: str) -> bool:
        return word in self.row

    def of(self, words: list[str]) -> np.ndarray:
        return np.asarray(self.matrix[[self.row[w] for w in words]], dtype=np.float32)


def _lemmas_hash(lexicon: Lexicon) -> str:
    """A lemma that was not looked for would pass for a word without a vector."""
    return hashlib.sha256("\0".join(lexicon.columns["lemmas"].tolist()).encode()).hexdigest()[:16]


def build(lexicon: Lexicon, source: Path, processed: Path) -> tuple[int, int]:
    """Read the pretrained file once (1.3 GB). Returns the lemmas with a vector, and all words."""
    lemmas = set(lexicon.columns["lemmas"].tolist())
    kept: dict[str, np.ndarray] = {}
    with gzip.open(source, "rt", encoding="utf-8", errors="replace") as lines:
        next(lines)  # header: count and dimension
        for rank, line in enumerate(lines):
            word, _, values = line.partition(" ")
            if word in kept or not (word in lemmas or (rank < GENERAL_TOP and word.isalpha())):
                continue
            vector = np.array(values.split(), dtype=np.float32)
            kept[word] = (vector / (np.linalg.norm(vector) or 1.0)).astype(np.float16)
    words = sorted(kept, key=lambda w: w not in lemmas)  # the corpus first, read together
    (processed / MATRIX).parent.mkdir(parents=True, exist_ok=True)
    np.save(processed / MATRIX, np.stack([kept[w] for w in words]))
    data = {"lemmas": _lemmas_hash(lexicon), "words": words}
    (processed / WORDS).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return len(lemmas & kept.keys()), len(words)
