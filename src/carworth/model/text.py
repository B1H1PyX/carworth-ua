"""How much the words of a description move the price.

A ridge regression on what the form fields could not explain: one weight per word code, in log
price. It is linear on purpose. The browser needs only 64 KB of weights, and every word's own
contribution can be shown to the visitor.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr

from carworth.domain.words import CODES

Array = npt.NDArray[np.float64]

RIDGE = 150.0
# One wild price must not teach the model that its every word is precious.
MAX_RESIDUAL = 0.7


@dataclass(frozen=True, slots=True)
class TextModel:
    """Weights are int8 times ``scale``: the published file and training use the same numbers."""

    weights: npt.NDArray[np.int8]
    scale: float

    @classmethod
    def fit(cls, words: Sequence[bytes], residuals: Array) -> TextModel:
        matrix = word_matrix(words)
        used = np.asarray(matrix.sum(axis=1)).ravel() > 0
        if not used.any():
            return cls(np.zeros(CODES, np.int8), 1.0)
        target = np.clip(residuals[used], -MAX_RESIDUAL, MAX_RESIDUAL)
        target = target - target.mean()
        weights = lsqr(matrix[used], target, damp=RIDGE**0.5, iter_lim=80)[0]
        scale = float(np.abs(weights).max()) / 127 or 1.0
        return cls(np.round(weights / scale).astype(np.int8), scale)

    def scores(self, words: Sequence[bytes]) -> Array:
        totals = word_matrix(words) @ self.weights.astype(np.float64)
        return np.asarray(totals * self.scale, dtype=np.float64)

    def score(self, codes: Sequence[int]) -> float:
        return float(sum(int(self.weights[code]) for code in codes) * self.scale)


def word_matrix(words: Sequence[bytes]) -> sp.csr_matrix:
    lengths = np.fromiter((len(item) // 2 for item in words), np.int64, len(words))
    columns = np.frombuffer(b"".join(words), "<u2").astype(np.int32)
    starts = np.concatenate([[0], np.cumsum(lengths)])
    return sp.csr_matrix((np.ones(len(columns)), columns, starts), shape=(len(words), CODES))
