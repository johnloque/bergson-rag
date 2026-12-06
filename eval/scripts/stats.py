"""Uncertainty on per-question scores: bootstrap intervals on means and
paired comparisons between two configurations. The resampling unit is the
question.

scipy rather than ranx for the significance test: ranx 0.3.21's Fisher
randomization test returns a different p-value on each call with the same
`random_seed`, which breaks a deterministic replay. scipy's paired
permutation test enumerates every sign flip (exact p-value) while
2**n <= N_RESAMPLES, i.e. up to 13 questions, and is seeded beyond that.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy import stats

N_RESAMPLES = 9999
SEED = 42


@dataclass(frozen=True)
class Estimate:
    mean: float
    low: float
    high: float


@dataclass(frozen=True)
class PairedComparison:
    diff: Estimate  # treatment - baseline
    p_value: float  # two-sided, not corrected for multiple comparisons
    wins: int
    ties: int
    losses: int


def bootstrap_mean(values: Sequence[float], confidence: float = 0.95) -> Estimate:
    """Mean with its percentile bootstrap interval. Percentile, not BCa: BCa
    is undefined when all values are equal, common for recall on a small set.
    In that case the interval has zero width, which is not certainty."""
    data = np.asarray(values, dtype=float)
    if len(data) < 2:
        raise ValueError("a bootstrap interval needs at least 2 questions")
    interval = stats.bootstrap(
        (data,),
        np.mean,
        confidence_level=confidence,
        n_resamples=N_RESAMPLES,
        method="percentile",
        rng=np.random.default_rng(SEED),
    ).confidence_interval
    return Estimate(float(data.mean()), float(interval.low), float(interval.high))


def compare_paired(baseline: Sequence[float], treatment: Sequence[float]) -> PairedComparison:
    """Both sequences must list the same questions in the same order."""
    if len(baseline) != len(treatment):
        raise ValueError("paired comparison needs the same questions on both sides")
    before = np.asarray(baseline, dtype=float)
    after = np.asarray(treatment, dtype=float)
    diff = after - before
    test = stats.permutation_test(
        (after, before),
        lambda x, y, axis: np.mean(x - y, axis=axis),
        permutation_type="samples",
        vectorized=True,
        n_resamples=N_RESAMPLES,
        rng=np.random.default_rng(SEED),
    )
    return PairedComparison(
        diff=bootstrap_mean(diff),
        p_value=float(test.pvalue),
        wins=int((diff > 0).sum()),
        ties=int((diff == 0).sum()),
        losses=int((diff < 0).sum()),
    )
