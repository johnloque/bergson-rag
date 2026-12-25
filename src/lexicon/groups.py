"""What are the different types of use of a term? Its occurrences, grouped by context.

One vector per occurrence, given by a function the caller passes (the token vectors of BGE-M3),
then k-means. The groups have no name, and k-means cuts anything, even a cloud without groups:
the same cut on such a cloud is the landmark the silhouette is read against, and a cut no
clearer is said to be so, yet still shown (the four groups of virtuel read well and do not
pass it). Decisions: dec-token-vectors-sort-the-uses-of-a-term.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable

import numpy as np
from pydantic import BaseModel, Field
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

from src.lexicon.index import Lexicon, Occurrences

MAX_OCCURRENCES = 500  # about 25 s on the development machine
MIN_OCCURRENCES = 20  # under that, contexts only
MAX_GROUPS = 6
WINDOW = 60  # words given to the model on each side, inside the passage
CONTEXTS = 16  # shown in all
CONTEXTS_PER_GROUP = 5
EXTRACT = 18  # words
RARE_FORM = 5  # occurrences: under that, a mean says nothing of the form
CLOUDS = 5  # clouds without groups drawn for the landmark
FOLLOWS = 0.4  # link over which a warning is given (not validated)
SEED = 0

# (text, start, end) of each occurrence in its context -> one unit row each.
Encode = Callable[[list[tuple[str, int, int]]], np.ndarray]


class Context(BaseModel):
    passage_id: str
    extract: str = Field(description="A few words around it: a lead, not a quote")


class UseGroup(BaseModel):
    occurrences: int
    works: dict[str, int]
    forms: dict[str, int]
    central: list[Context] = Field(description="Nearest to the centre, one per passage")
    drawn: list[Context] = Field(default=[], description="Drawn at random from the rest")


class SortedUses(BaseModel):
    term: str
    occurrences: int = Field(description="In the works searched")
    compared: int = Field(description="Occurrences grouped: all, or an even sample")
    works: dict[str, int] = Field(default={}, description="Of those compared: the base rates")
    forms: dict[str, int] = Field(default={}, description="Of those compared")
    correct_form: bool
    warnings: list[str] = []
    silhouette: float | None = Field(
        default=None, description="Clearness of the cut, from -1 to 1: a hint"
    )
    silhouette_without_groups: float | None = Field(
        default=None, description="The same cut on a cloud that has no groups: read against it"
    )
    follows_form: float | None = Field(
        default=None, description="Link of the groups with the forms, 0 none to 1 the same cut"
    )
    follows_work: float | None = Field(default=None, description="The same with the works")
    groups: list[UseGroup] = Field(default=[], description="Unnamed, largest first")
    contexts: list[Context] = Field(default=[], description="When too few to group")


class TermVectors:
    """Vectors of the occurrences, the last ones kept: asking again with the correction by
    form does not call the model."""

    def __init__(self, encode: Encode) -> None:
        self._encode = encode
        self._last: tuple[tuple, np.ndarray] | None = None

    def of(self, lexicon: Lexicon, found: Occurrences) -> np.ndarray:
        key = (id(lexicon), found.first.tobytes(), found.last.tobytes())
        last = self._last  # read once: another thread may replace it
        if last and last[0] == key:
            return last[1]
        pairs = zip(found.first, found.last, strict=True)
        vectors = self._encode([lexicon.context(a, b, WINDOW) for a, b in pairs])
        self._last = (key, vectors)
        return vectors


def sort_uses(
    lexicon: Lexicon,
    vectors: TermVectors,
    term: str,
    work_ids: list[str] | None = None,
    correct_form: bool = False,
    family: bool = False,
) -> SortedUses:
    target = lexicon.resolve(term, family)
    found = lexicon.find(target, work_ids or None)
    total = len(found)
    if total > MAX_OCCURRENCES:
        # Rows are in the order of the text, so each work keeps its share.
        found = found[np.linspace(0, total - 1, MAX_OCCURRENCES).round().astype(int)]
    out = SortedUses(
        term=" ".join(target.lemmas),
        occurrences=total,
        compared=len(found),
        correct_form=correct_form,
    )
    if not total:
        out.warnings.append("absent from the works searched")
        return out
    works = np.array(lexicon.works)[lexicon.work[found.first]]
    forms = np.array(lexicon.form_of_each(found))
    out.works, out.forms = _count(works), _count(forms)
    if total > len(found):
        out.warnings.append(
            f"{total} occurrences, {len(found)} compared, spread evenly over the text; "
            "name works in work_ids to compare all of theirs"
        )
    if len(found) < MIN_OCCURRENCES:
        out.compared = 0
        out.warnings.append(f"under {MIN_OCCURRENCES} occurrences, too few to group; read them")
        rows = np.unique(np.linspace(0, len(found) - 1, CONTEXTS).round().astype(int))
        out.contexts = [_context(lexicon, found, i) for i in rows]
        return out

    matrix = vectors.of(lexicon, found)
    if correct_form:
        matrix, rare = without_form(matrix, forms)
        if rare:
            out.warnings.append(
                f"too rare to be corrected by their own mean: {', '.join(rare[:8])}"
            )
    score, labels = cut(matrix)
    if labels is None:
        out.warnings.append("no groups: the contexts are all alike")
        return out
    landmark = _without_groups(matrix)
    # Compared as shown: a gap that rounding hides is no gap.
    out.silhouette, out.silhouette_without_groups = round(score, 3), round(landmark, 3)
    out.follows_form, out.follows_work = _link(labels, forms), _link(labels, works)
    if out.silhouette <= out.silhouette_without_groups:
        out.warnings.append(
            "no clearer than a cut through a cloud without groups: the term may have no distinct "
            "types of use here; the cut is shown for you to judge"
        )
    if out.follows_form >= FOLLOWS:
        out.warnings.append(
            "the groups follow the form (number, gender or lemma), perhaps more than the use"
            + ("" if correct_form else "; compare with correct_form=true")
        )
    if out.follows_work >= FOLLOWS:
        out.warnings.append(
            "the groups follow the works: a use proper to a work, or only its subject"
        )
    sizes = Counter(labels.tolist())
    shown = min(CONTEXTS_PER_GROUP, CONTEXTS // len(sizes))
    rng = np.random.default_rng(SEED)
    for label, _ in sorted(sizes.items(), key=lambda kv: (-kv[1], kv[0])):
        members = np.flatnonzero(labels == label)
        central, drawn = _choose(
            matrix, members, lexicon.columns["passage"][found.first], shown, rng
        )
        out.groups.append(
            UseGroup(
                occurrences=len(members),
                works=_count(works[members]),
                forms=_count(forms[members]),
                central=[_context(lexicon, found, i) for i in central],
                drawn=[_context(lexicon, found, i) for i in drawn],
            )
        )
    return out


def _unit(matrix: np.ndarray) -> np.ndarray:
    return matrix / np.maximum(np.linalg.norm(matrix, axis=1, keepdims=True), 1e-9)


def without_form(matrix: np.ndarray, forms: np.ndarray) -> tuple[np.ndarray, list[str]]:
    """Each vector less the mean of its form, or the mean of all for a rare form: less its own
    mean, a form seen once would vanish. Also the rare forms."""
    out, rare = matrix - matrix.mean(axis=0), []
    for form in np.unique(forms):
        same = forms == form
        if same.sum() < RARE_FORM:
            rare.append(str(form))
        else:
            out[same] = matrix[same] - matrix[same].mean(axis=0)
    return _unit(out), rare


def cut(matrix: np.ndarray, starts: int = 10) -> tuple[float, np.ndarray | None]:
    """The k-means cut of best silhouette, from 2 to 6 groups; no labels if nothing differs."""
    best: tuple[float, np.ndarray | None] = (-1.0, None)
    different = len(np.unique(matrix.round(6), axis=0))
    for k in range(2, min(MAX_GROUPS, different, len(matrix) - 1) + 1):
        labels = KMeans(k, n_init=starts, random_state=SEED).fit_predict(matrix)
        score = float(silhouette_score(matrix, labels))
        if score > best[0]:
            best = (score, labels)
    return best


def _without_groups(matrix: np.ndarray) -> float:
    """Best silhouette found on clouds of the same mean and spread (normal, so without groups)."""
    rng = np.random.default_rng(SEED)
    size, mean = len(matrix), matrix.mean(axis=0)
    spread = (matrix - mean) / np.sqrt(size)
    clouds = (_unit(mean + rng.standard_normal((size, size)) @ spread) for _ in range(CLOUDS))
    return max(cut(cloud, starts=2)[0] for cloud in clouds)


def _link(labels: np.ndarray, values: np.ndarray) -> float:
    """Cramér's V, corrected for the link that chance gives small samples (Bergsma 2013)."""
    _, rows = np.unique(labels, return_inverse=True)
    _, cols = np.unique(values, return_inverse=True)
    r, c, n = rows.max() + 1, cols.max() + 1, len(labels)
    if r < 2 or c < 2:
        return 0.0
    table = np.bincount(rows * c + cols, minlength=r * c).reshape(r, c)
    expected = np.outer(table.sum(axis=1), table.sum(axis=0)) / n
    phi = ((table - expected) ** 2 / expected).sum() / n
    phi = max(0.0, phi - (r - 1) * (c - 1) / (n - 1))
    size = min(r - (r - 1) ** 2 / (n - 1), c - (c - 1) ** 2 / (n - 1)) - 1
    return round(min(1.0, float(np.sqrt(phi / size))), 2) if size > 0 else 0.0


def _choose(
    matrix: np.ndarray, members: np.ndarray, passage: np.ndarray, shown: int, rng
) -> tuple[list[int], list[int]]:
    """The most central members and others at random, all from different passages."""
    centre = matrix[members].mean(axis=0)
    distance = np.linalg.norm(matrix[members] - centre, axis=1)
    seen: set[int] = set()

    def take(rows, wanted: int) -> list[int]:
        taken = []
        for i in rows:
            if len(taken) == wanted:
                break
            if passage[i] not in seen:
                seen.add(passage[i])
                taken.append(int(i))
        return taken

    central = take(members[np.argsort(distance, kind="stable")], (shown + 1) // 2)
    return central, take(rng.permutation(members), shown - len(central))


def _context(lexicon: Lexicon, found: Occurrences, i: int) -> Context:
    first, last = found.first[i], found.last[i]
    return Context(
        passage_id=lexicon.passages[lexicon.columns["passage"][first]]["id"],
        extract=lexicon.extract(first, last, EXTRACT),
    )


def _count(values: np.ndarray) -> dict[str, int]:
    return dict(Counter(values.tolist()).most_common())
