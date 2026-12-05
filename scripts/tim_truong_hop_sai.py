"""Find concrete failure and success cases of the demo models on the official test split.

The demo shows an existing user's top-10 with train and validation masked, exactly as in the
official test; this script compares those lists with the user's test artists (which the web
page never shows) so the cases can be replayed on the deployed demo.

Usage (from the repository root):
    python -B scripts/tim_truong_hop_sai.py --out outputs/demo/truong_hop_sai_20261205
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
from importlib.metadata import version
from pathlib import Path
from typing import Any

import pandas as pd

from musicrec.api.main import DEFAULT_RELEASE_DIR
from musicrec.evaluation.ranking import ndcg_at_k
from musicrec.serving.release import load_release
from musicrec.serving.service import DemoService

TEST = Path("outputs/chinh_thuc_cloud_20261026/chuong_3/run/split/test.parquet")
MODELS = ("pure_svd", "m1", "implicit_als")
K = 10


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    svc = DemoService(load_release(Path(DEFAULT_RELEASE_DIR)))
    test = pd.read_parquet(TEST)
    test["user_id"] = test.user_id.astype(str)
    test["item_id"] = test.item_id.astype(str)
    # Targets outside the train catalog cannot be recommended; the official evaluator drops
    # them, and users left without targets, so the mean NDCG matches the report.
    test = test[test.item_index.notna()]
    relevant = {u: set(g.item_id) for u, g in test.groupby("user_id")}
    users = [u for u in svc.users if u in relevant]

    rows: list[dict[str, Any]] = []
    for user in users:
        n_hist = len(svc.masked_items(user))
        for model in MODELS:
            recs = [r.item_id for r in svc.recommend_existing(user, K, model).recommendations]
            hits = [i for i in recs if i in relevant[user]]
            rows.append(
                {
                    "user_id": user,
                    "model": model,
                    "history_size": n_hist,
                    "n_test": len(relevant[user]),
                    "hits": len(hits),
                    "ndcg10": ndcg_at_k(recs, relevant[user], K),
                    "mean_listeners_recs": sum(svc.artist(i).listeners for i in recs) / K,
                    "recs": recs,
                    "hit_items": hits,
                }
            )
    frame = pd.DataFrame(rows)
    frame.drop(columns=["recs", "hit_items"]).to_csv(out / "theo_nguoi_dung.csv", index=False)

    summary = {
        model: {
            "users": int((g := frame[frame.model == model]).shape[0]),
            "mean_ndcg10": float(g.ndcg10.mean()),
            "users_zero_hits": int((g.hits == 0).sum()),
            "share_zero_hits": float((g.hits == 0).mean()),
            "hits_distribution": {
                int(k): int(v) for k, v in g.hits.value_counts().sort_index().items()
            },
        }
        for model in MODELS
    }

    def describe(user: str) -> dict[str, Any]:
        hist = sorted(
            ((svc.artist(i), c) for i, c in _counts(svc, user).items()), key=lambda x: -x[1]
        )
        per_model = {}
        for model in MODELS:
            r = frame[(frame.user_id == user) & (frame.model == model)].iloc[0]
            per_model[model] = {
                "hits": int(r.hits),
                "ndcg10": float(r.ndcg10),
                "top10": [svc.artist(i).name for i in r.recs],
                "hit_names": [svc.artist(i).name for i in r.hit_items],
            }
        return {
            "user_id": user,
            "history_size": len(hist),
            "top_history": [
                {"name": a.name, "listeners": a.listeners, "count": c} for a, c in hist[:8]
            ],
            "test_artists": sorted(
                (
                    {"name": svc.artist(i).name, "listeners": svc.artist(i).listeners}
                    for i in relevant[user]
                ),
                key=lambda d: -d["listeners"],
            ),
            "models": per_model,
        }

    wide = frame.pivot(index="user_id", columns="model", values="hits")
    all_zero = wide[(wide == 0).all(axis=1)].index.tolist()
    m1_only_fix = wide[(wide.pure_svd == 0) & (wide.m1 > 0)].index.tolist()
    best = wide.sum(axis=1).sort_values(ascending=False).index[:5].tolist()
    cases = {
        "all_models_zero_hits": [describe(u) for u in all_zero[:8]],
        "pure_svd_zero_m1_hits": [describe(u) for u in m1_only_fix[:4]],
        "most_hits": [describe(u) for u in best],
    }
    counts = {"all_models_zero_hits": len(all_zero), "pure_svd_zero_m1_hits": len(m1_only_fix)}

    result = {
        "release": svc.release.version,
        "test_split": str(TEST),
        "k": K,
        "summary": summary,
        "case_counts": counts,
        "cases": cases,
        "environment": {
            "platform": platform.platform(),
            "python": sys.version.split()[0],
            "numpy": version("numpy"),
            "pandas": version("pandas"),
        },
    }
    (out / "truong_hop.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    for model, s in summary.items():
        print(
            model,
            round(s["mean_ndcg10"], 4),
            "zero-hit users:",
            s["users_zero_hits"],
            "/",
            s["users"],
        )
    print(counts)


def _counts(svc: DemoService, user: str) -> dict[str, float]:
    known = pd.concat([svc.release.train, svc.release.validation])
    rows = known[known.user_id == user]
    return dict(zip(rows.item_id, rows.listening_count.astype(float), strict=True))


if __name__ == "__main__":
    main()
