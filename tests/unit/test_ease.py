import numpy as np
import pytest

from musicrec.data.contracts import Interaction
from musicrec.recommenders.ease import EASERecommender

ROWS = [
    ("1", "10", 5),
    ("1", "20", 1),
    ("2", "20", 3),
    ("2", "30", 2),
    ("3", "10", 1),
    ("3", "30", 7),
    ("3", "40", 2),
    ("4", "40", 9),
]


def interactions() -> list[Interaction]:
    return [Interaction(u, i, float(c)) for u, i, c in ROWS]


def reference_scores(regularization: float) -> np.ndarray:
    users, items = ["1", "2", "3", "4"], ["10", "20", "30", "40"]
    x = np.zeros((4, 4))
    for u, i, _ in ROWS:
        x[users.index(u), items.index(i)] = 1.0
    p = np.linalg.inv(x.T @ x + regularization * np.eye(4))
    b = -p / np.diag(p)[None, :]
    np.fill_diagonal(b, 0.0)
    return x @ b


def test_scores_match_closed_form() -> None:
    model = EASERecommender(regularization=0.5).fit(interactions())
    np.testing.assert_allclose(model._scores, reference_scores(0.5), rtol=0, atol=1e-12)


def test_recommend_excludes_history_and_seen_items() -> None:
    model = EASERecommender(regularization=0.5).fit(interactions())
    ids = [r.item_id for r in model.recommend("1", 4, {"30"})]
    assert ids == ["40"]
    ranked = [r.item_id for r in model.recommend("4", 3, set())]
    expected = reference_scores(0.5)[3, :3]
    order = np.argsort(-np.round(expected, 12), kind="stable")
    assert ranked == [["10", "20", "30"][i] for i in order]


def test_unknown_user_and_validation() -> None:
    model = EASERecommender(regularization=1.0).fit(interactions())
    recs = model.recommend("99", 2, set())
    assert [r.item_id for r in recs] == ["10", "20"]
    assert all(r.reason == "ease_zero_profile_cold_start" for r in recs)
    with pytest.raises(ValueError):
        EASERecommender(regularization=0.0)
    with pytest.raises(ValueError):
        model.predict("1", "missing")
    with pytest.raises(ValueError):
        EASERecommender().fit([*interactions(), Interaction("1", "10", 2.0)])
