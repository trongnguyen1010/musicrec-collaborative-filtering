"""Compare the publicly deployed API with the API served locally from the same release.

Usage (from the repository root):
    python -B scripts/kiem_tra_trien_khai.py \
        --remote https://musicrec-collaborative-filtering.onrender.com \
        --out docs/results/chuong_5/trien_khai_20261204.json

Each request is sent to both services; a pair matches when the status codes, the response
fields other than the recommendations, and the recommended item order are identical. The
largest absolute difference of the returned scores is recorded as well.
"""

from __future__ import annotations

import argparse
import json
import platform
import sys
import time
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from typing import Any

import requests
from fastapi.testclient import TestClient

from musicrec.api.main import create_app

REQUESTS: list[dict[str, Any]] = [
    *[
        {"user_id": user, "k": 10, "model": model}
        for user in ("2", "3", "100", "1000", "2100")
        for model in ("pure_svd", "m1", "implicit_als")
    ],
    {"history": [{"item_id": "89"}, {"item_id": "289"}, {"item_id": "292"}], "k": 10},
    {"history": [{"item_id": "89"}], "k": 10},
    {"history": [], "k": 10},
    {"user_id": "2", "k": 10, "model": "m1", "lambda_": 0.5, "beta": 0.25},
]


def compare(local: Any, remote: requests.Response) -> dict[str, Any]:
    a, b = local.json(), remote.json()
    ra, rb = a.get("recommendations", []), b.get("recommendations", [])
    diffs = [
        abs(x[key] - y[key])
        for x, y in zip(ra, rb, strict=False)
        for key in x
        if isinstance(x[key], float)
    ]
    rest_a = {k: v for k, v in a.items() if k != "recommendations"}
    rest_b = {k: v for k, v in b.items() if k != "recommendations"}
    return {
        "status_local": local.status_code,
        "status_remote": remote.status_code,
        "n_items": len(ra),
        "same_order": [x["item_id"] for x in ra] == [y["item_id"] for y in rb],
        "same_other_fields": rest_a == rest_b,
        "max_abs_score_diff": max(diffs, default=0.0),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--remote", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    remote = args.remote.rstrip("/")

    t0 = time.perf_counter()
    health = requests.get(f"{remote}/health", timeout=180)
    first_call_s = time.perf_counter() - t0

    rows = []
    with TestClient(create_app()) as client:
        local_health = client.get("/health").json()
        for body in REQUESTS:
            local = client.post("/recommend", json=body)
            far = requests.post(f"{remote}/recommend", json=body, timeout=60)
            row = {"request": body, **compare(local, far)}
            row["match"] = (
                row["status_local"] == row["status_remote"]
                and row["same_order"]
                and row["same_other_fields"]
            )
            rows.append(row)

    result = {
        "checked_at_utc": datetime.now(UTC).isoformat(timespec="seconds"),
        "remote": remote,
        "remote_health": health.json(),
        "local_model_version": local_health["model_version"],
        "first_health_call_seconds": round(first_call_s, 2),
        "n_requests": len(rows),
        "n_match": sum(r["match"] for r in rows),
        "max_abs_score_diff": max(r["max_abs_score_diff"] for r in rows),
        "local_environment": {
            "platform": platform.platform(),
            "python": sys.version.split()[0],
            "numpy": version("numpy"),
            "scipy": version("scipy"),
            "fastapi": version("fastapi"),
        },
        "rows": rows,
    }
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    n_match, n_req, diff = result["n_match"], result["n_requests"], result["max_abs_score_diff"]
    print(f"{n_match}/{n_req} match; max score diff {diff:.2e}")


if __name__ == "__main__":
    main()
