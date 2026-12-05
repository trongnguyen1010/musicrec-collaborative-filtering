"""Export the official test artists per user for the demo's after-the-fact check.

Only targets inside the train catalog are kept (the official evaluator drops the rest), so
the hits a page counts against this file give the same NDCG@10 as the reported test run.
The file sits outside the release directory: the models and their manifest are unchanged.

Usage (from the repository root):
    python -B scripts/export_test_targets.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

SOURCE = Path("outputs/chinh_thuc_cloud_20261026/chuong_3/run/split/test.parquet")
OUT = Path("artifacts/evaluation/test_targets_chinh_thuc_20261026.json")


def main() -> None:
    test = pd.read_parquet(SOURCE)
    kept = test[test.item_index.notna()]
    users = {
        str(user): sorted(map(str, group.item_id), key=lambda i: (len(i), i))
        for user, group in kept.groupby("user_id")
    }
    result = {
        "source": SOURCE.as_posix(),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "rows_in_source": len(test),
        "rows_kept_in_train_catalog": len(kept),
        "users": dict(sorted(users.items(), key=lambda kv: (len(kv[0]), kv[0]))),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(users)} users, {len(kept)} of {len(test)} targets -> {OUT}")


if __name__ == "__main__":
    main()
