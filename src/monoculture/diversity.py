# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""Diversity metrics for a set of ideas.

All embedding metrics assume L2-normalised rows. Because every metric
depends on sample size, callers must compare equal-n subsamples
(see `subsampled`).

* vendi           Vendi score (Friedman & Dieng 2023): exp(entropy of the
                  eigenvalues of K/n), K = cosine similarity. "Effective
                  number of distinct ideas". q=1 by default.
* mean_pairwise_distance   mean cosine distance over all pairs.
* dispersion      mean distance to the centroid.
* cluster_entropy Hill-1 number (exp Shannon) of the distribution over a
                  FIXED codebook of k-means clusters fit on pre-period data.
* hill            Hill numbers of any categorical label (topics, methods).
* rarefied_richness  expected number of distinct labels in a draw of m.
"""
from __future__ import annotations
import numpy as np
from scipy.special import gammaln


def vendi(X: np.ndarray, q: float = 1.0) -> float:
    n = X.shape[0]
    if n < 2:
        return float(n)
    # eigenvalues of K/n equal squared singular values of X/sqrt(n): cheaper for n > d
    s = np.linalg.svd(X / np.sqrt(n), compute_uv=False)
    lam = s ** 2
    lam = lam[lam > 1e-12]
    lam = lam / lam.sum()
    if q == 1:
        return float(np.exp(-(lam * np.log(lam)).sum()))
    return float((lam ** q).sum() ** (1 / (1 - q)))


def mean_pairwise_distance(X: np.ndarray) -> float:
    n = X.shape[0]
    if n < 2:
        return 0.0
    s = X.sum(0)
    # sum_{i!=j} x_i.x_j = |sum x|^2 - sum |x_i|^2
    tot = float(s @ s - (X * X).sum())
    return 1.0 - tot / (n * (n - 1))


def dispersion(X: np.ndarray) -> float:
    c = X.mean(0)
    return float(np.linalg.norm(X - c, axis=1).mean())


def hill(labels, q: float = 1.0) -> float:
    _, cnt = np.unique(np.asarray(labels, dtype=object).astype(str), return_counts=True)
    p = cnt / cnt.sum()
    if q == 1:
        return float(np.exp(-(p * np.log(p)).sum()))
    if q == 0:
        return float(len(p))
    return float((p ** q).sum() ** (1 / (1 - q)))


def cluster_entropy(assign: np.ndarray) -> float:
    return hill(assign, 1.0)


def rarefied_richness(labels, m: int) -> float:
    """Hurlbert (1971) expected distinct labels in a random draw of m items."""
    _, cnt = np.unique(np.asarray(labels, dtype=object).astype(str), return_counts=True)
    N = cnt.sum()
    if m >= N:
        return float(len(cnt))
    def lc(a, b):
        return gammaln(a + 1) - gammaln(b + 1) - gammaln(a - b + 1)
    base = lc(N, m)
    probs = []
    for c in cnt:
        if N - c < m:
            probs.append(1.0)
        else:
            probs.append(1.0 - np.exp(lc(N - c, m) - base))
    return float(np.sum(probs))


def embedding_metrics(X: np.ndarray, q: float = 1.0) -> dict:
    return {"vendi": vendi(X, q), "mean_pairwise_distance": mean_pairwise_distance(X),
            "dispersion": dispersion(X)}


def subsampled(idx: np.ndarray, n: int, reps: int, rng: np.random.Generator):
    """Yield `reps` equal-size subsamples (without replacement) of idx."""
    for _ in range(reps):
        yield rng.choice(idx, size=n, replace=False)
