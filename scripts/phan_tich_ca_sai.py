"""Group test users by how mainstream their known listening is and compare the misses.

Mainstream score of a user = mean number of train listeners of the artists in their train
and validation history (the input the models see). Users are split into quartiles of that
score; for each quartile and model the script reports mean NDCG@10 and the share of users
whose top-10 hits no test artist. Per-user hits come from scripts/tim_truong_hop_sai.py.

Usage (from the repository root, after scripts/tim_truong_hop_sai.py):
    python -B scripts/phan_tich_ca_sai.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from musicrec.api.main import DEFAULT_RELEASE_DIR
from musicrec.serving.release import load_release
from musicrec.serving.service import DemoService

RUN = Path("outputs/demo/truong_hop_sai_20261205")
FRONTEND = Path("frontend/src/data/error_analysis.json")
MODELS = ("pure_svd", "m1", "implicit_als")
LABELS = ("Q1 · ngách nhất", "Q2", "Q3", "Q4 · phổ biến nhất")


def main() -> None:
    svc = DemoService(load_release(Path(DEFAULT_RELEASE_DIR)))
    per_user = pd.read_csv(RUN / "theo_nguoi_dung.csv", dtype={"user_id": str})
    users = sorted(per_user.user_id.unique())
    score = {
        u: sum(svc.artist(i).listeners for i in svc.masked_items(u)) / len(svc.masked_items(u))
        for u in users
    }
    per_user["mainstream"] = per_user.user_id.map(score)
    quartile = pd.qcut(pd.Series(score), 4, labels=LABELS)
    per_user["group"] = per_user.user_id.map(quartile)

    groups = []
    for label in LABELS:
        rows = per_user[per_user.group == label]
        first = rows[rows.model == MODELS[0]]
        groups.append(
            {
                "group": label,
                "users": int(len(first)),
                "mainstream_min": float(first.mainstream.min()),
                "mainstream_max": float(first.mainstream.max()),
                "models": {
                    m: {
                        "ndcg10": float(rows[rows.model == m].ndcg10.mean()),
                        "share_zero_hits": float((rows[rows.model == m].hits == 0).mean()),
                    }
                    for m in MODELS
                },
            }
        )
    result = {
        "source": (RUN / "theo_nguoi_dung.csv").as_posix(),
        "release": svc.release.version,
        "definition": "mean train listeners of the artists in the user's train+validation history",
        "k": 10,
        "groups": groups,
    }
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    (RUN / "theo_nhom_pho_bien.json").write_text(text, encoding="utf-8")
    FRONTEND.write_text(text, encoding="utf-8")
    for g in groups:
        m = g["models"]["pure_svd"]
        print(
            g["group"].split()[0],
            g["users"],
            round(g["mainstream_min"], 1),
            round(g["mainstream_max"], 1),
            round(m["ndcg10"], 4),
            round(m["share_zero_hits"], 3),
        )


if __name__ == "__main__":
    main()
