"""EASE (Steck, 2019): closed-form item-item linear model on binary train presence.

B = I - P diag(1 / diag(P)) with P = (X^T X + lambda I)^-1, so diag(B) = 0 and a user's
score vector is x_u B. The Gram matrix is inverted in place with LAPACK Cholesky
(dpotrf/dpotri) to keep one dense items x items array in memory. Only the train users'
score rows are kept after fitting; B itself is discarded. Unknown users get a zero
profile and the numeric mapping-order fallback, as in the other latent models.
"""

from collections.abc import Iterable
from math import isfinite

import numpy as np
from numpy.typing import NDArray
from scipy.linalg import lapack
from scipy.sparse import csr_matrix

from musicrec.data.contracts import Interaction
from musicrec.recommenders.base import Recommendation, Recommender


class EASERecommender(Recommender):
    """Rank the full unseen train catalog by x_u B; ties broken by numeric item order."""

    def __init__(self, regularization: float = 500.0) -> None:
        if not isfinite(regularization) or regularization <= 0:
            raise ValueError("regularization must be finite and positive")
        self.regularization = float(regularization)
        self._users: list[str] = []
        self._items: list[str] = []
        self._binary: csr_matrix
        self._scores: NDArray[np.float64]

    @staticmethod
    def _id_key(value: str) -> tuple[bool, int, str]:
        return not value.isdecimal(), int(value) if value.isdecimal() else 0, value

    def fit(self, interactions: Iterable[Interaction]) -> "EASERecommender":
        """Fit on binary presence only; listening magnitude is ignored."""
        rows = list(interactions)
        if not rows or len({(r.user_id, r.item_id) for r in rows}) != len(rows):
            raise ValueError("Expected non-empty interactions with unique user-artist pairs")
        self._users = sorted({r.user_id for r in rows}, key=self._id_key)
        self._items = sorted({r.item_id for r in rows}, key=self._id_key)
        self._user_index = {u: i for i, u in enumerate(self._users)}
        self._item_index = {v: i for i, v in enumerate(self._items)}
        binary = csr_matrix(
            (
                np.ones(len(rows), dtype=np.float64),
                (
                    [self._user_index[r.user_id] for r in rows],
                    [self._item_index[r.item_id] for r in rows],
                ),
            ),
            shape=(len(self._users), len(self._items)),
        )
        binary.sort_indices()
        self._binary = binary
        gram = np.asarray((binary.T @ binary).toarray(), dtype=np.float64, order="F")
        gram[np.diag_indices_from(gram)] += self.regularization
        factor, info = lapack.dpotrf(gram, lower=0, overwrite_a=1, clean=0)
        if info != 0:
            raise np.linalg.LinAlgError(f"Cholesky failed (info={info})")
        inverse, info = lapack.dpotri(factor, lower=0, overwrite_c=1)
        if info != 0:
            raise np.linalg.LinAlgError(f"Inversion failed (info={info})")
        del gram, factor
        upper = np.triu_indices_from(inverse, 1)
        inverse[(upper[1], upper[0])] = inverse[upper]
        diagonal = inverse.diagonal().copy()
        if not (np.isfinite(diagonal).all() and (diagonal > 0).all()):
            raise FloatingPointError("Inverse Gram diagonal must be finite and positive")
        inverse /= -diagonal[None, :]
        inverse[np.diag_indices_from(inverse)] = 0.0
        self._scores = np.asarray(binary @ inverse, dtype=np.float64)
        del inverse
        if not np.isfinite(self._scores).all():
            raise FloatingPointError("Non-finite EASE scores")
        return self

    def _score_catalog(self, user_id: str) -> NDArray[np.float64]:
        if not self._users:
            raise RuntimeError("Fit EASE before inference")
        if not user_id:
            raise ValueError("user_id must be non-empty")
        if user_id not in self._user_index:
            return np.zeros(len(self._items), dtype=np.float64)
        row: NDArray[np.float64] = self._scores[self._user_index[user_id]]
        return row

    def predict(self, user_id: str, item_id: str) -> float:
        """Return the linear item-item score, not a probability."""
        if not self._users:
            raise RuntimeError("Fit EASE before inference")
        if item_id not in self._item_index:
            raise ValueError("Artist is outside the train catalog")
        return float(self._score_catalog(user_id)[self._item_index[item_id]])

    def recommend(self, user_id: str, k: int, seen_item_ids: set[str]) -> list[Recommendation]:
        """Exclude train history and the given seen items, then rank the remaining catalog."""
        if type(k) is not int or k <= 0:
            raise ValueError("k must be a positive integer")
        scores = self._score_catalog(user_id)
        mask = np.ones(len(self._items), dtype=bool)
        mask[[self._item_index[i] for i in seen_item_ids if i in self._item_index]] = False
        if user_id in self._user_index:
            mask[self._binary.getrow(self._user_index[user_id]).indices] = False
        candidates = np.flatnonzero(mask)
        ranked = candidates[np.argsort(-np.round(scores[candidates], 12), kind="stable")[:k]]
        reason = "ease" if user_id in self._user_index else "ease_zero_profile_cold_start"
        return [Recommendation(self._items[i], float(scores[i]), reason) for i in ranked]
