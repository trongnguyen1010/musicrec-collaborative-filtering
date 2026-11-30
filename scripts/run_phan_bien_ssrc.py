"""Additional experiments answering reviewer B of the SSRC paper (review received 30/11/2026).

Phases (one per call, each writes a new directory under --output-root):

- m1-als: M1 on the locked implicit ALS checkpoints (seeds 42/43/44 of the official run).
  The predeclared M1 protocol is reused unchanged: C = 100, grid lambda x beta, selection on
  validation seed 42 (full variants only, NDCG@10 drop <= 5%, min ARP, then max ILD),
  confirmation on seeds 43/44 without retuning. The selected variant and its matched
  ablations are then scored on test. The test split was already opened on 26/10/2026, so
  these test numbers are a post-lock analysis. The locked ALS, PureSVD and M1(PureSVD)
  test aggregates are recomputed and must equal the official metrics.csv.
- ease-validation: EASE (Steck, 2019) on the official split; lambda chosen on validation
  NDCG@10 (seed-free), then scored once on test (post-lock analysis).
- splits: repeat the comparison on independent random splits. Each split seed re-splits
  the cleaned interactions (80/10/10 per user), relearns representations on its train part
  and refits every model with the configuration locked on split 42 (no retuning; epoch
  selection of biased SVD and ALS on that split's validation, as in their locked
  procedure). Split 42 is rerun through the same code as a reproduction check.
- tost: sensitivity of the M1 equivalence conclusion to the margin (relative margins on
  the test or the validation NDCG@10 of the base, absolute margins, smallest margin that
  still gives equivalence), on split 42 and on every independent split.

Every run directory records timings, machine and library versions.
"""

import os

for variable in ["OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS", "BLIS_NUM_THREADS"]:
    os.environ[variable] = "1"

import argparse  # noqa: E402
import hashlib  # noqa: E402
import importlib.metadata  # noqa: E402
import json  # noqa: E402
import platform  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402
from collections.abc import Callable  # noqa: E402
from datetime import UTC, datetime  # noqa: E402
from itertools import product  # noqa: E402
from math import fsum  # noqa: E402
from pathlib import Path  # noqa: E402
from statistics import fmean, stdev  # noqa: E402
from time import perf_counter  # noqa: E402
from typing import Any  # noqa: E402

import pandas as pd  # noqa: E402

from musicrec.data.contracts import Interaction  # noqa: E402
from musicrec.data.representations import prepare_representations  # noqa: E402
from musicrec.data.splitting import split_interactions  # noqa: E402
from musicrec.evaluation.inference import holm, resample_indices  # noqa: E402
from musicrec.evaluation.m1 import select_full_variant, within_drop  # noqa: E402
from musicrec.evaluation.paired import equivalence_test, paired_comparison  # noqa: E402
from musicrec.evaluation.ranking import evaluate_ranking, ndcg_at_k  # noqa: E402
from musicrec.recommenders.base import Recommender  # noqa: E402
from musicrec.recommenders.ease import EASERecommender  # noqa: E402
from musicrec.recommenders.implicit_als import ImplicitALSRecommender  # noqa: E402
from musicrec.recommenders.item_cf import ItemCFRecommender  # noqa: E402
from musicrec.recommenders.m1 import M1Recommender, rerank_candidates  # noqa: E402
from musicrec.recommenders.popularity import PopularityRecommender  # noqa: E402
from musicrec.recommenders.pure_svd import PureSVDRecommender  # noqa: E402
from musicrec.recommenders.random import RandomRecommender  # noqa: E402
from musicrec.recommenders.svd import SVDRecommender  # noqa: E402
from musicrec.recommenders.user_cf import UserCFRecommender  # noqa: E402

RUN = Path("outputs/chinh_thuc_cloud_20261026")
REPRESENTATIONS = RUN / "chuong_3/run/representations"
LOCK = RUN / "chuong_4/test/lock.json"
OFFICIAL_TEST = Path("docs/results/chinh_thuc_cloud_20261026/test/metrics.csv")
CLEANED = RUN / "chuong_4_bo_sung/cleaning/interactions.parquet"
E7_SELECTION = Path("outputs/chuong_4_bo_sung_2/e7/selection.json")
KS = (5, 10, 20)
LAMBDAS, BETAS = [0.5, 0.75, 1.0], [0.0, 0.1, 0.25, 0.5]
SEEDS = [42, 43, 44]
RESAMPLES, BOOT_SEED = 1000, 42
EASE_GRID = [10.0, 50.0, 100.0, 200.0, 500.0, 1000.0, 2000.0]
RELATIVE_MARGINS = [0.01, 0.02, 0.03, 0.05, 0.10]
METRICS = ["precision", "recall", "ndcg", "catalog_coverage", "arp", "novelty", "ild"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_hashes(directory: Path) -> dict[str, str]:
    return {
        p.relative_to(directory).as_posix(): sha256(p)
        for p in sorted(directory.rglob("*"))
        if p.is_file()
    }


def local(path: str) -> Path:
    """Map an absolute path recorded on the cloud machine to this checkout."""
    return Path("outputs") / path.replace("\\", "/").split("/outputs/", 1)[1]


def runtime() -> dict[str, Any]:
    """Machine and library versions recorded with every run."""
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "cpu_count": os.cpu_count(),
        "blas_threads": {v: os.environ[v] for v in ["OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"]},
        **{
            p: importlib.metadata.version(p)
            for p in ["numpy", "scipy", "pandas", "pyarrow", "implicit"]
        },
        "git_sha": subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True
        ).stdout.strip(),
        "git_status": subprocess.run(
            ["git", "status", "--short"], capture_output=True, text=True
        ).stdout,
        "command": sys.argv,
    }


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def grouped(frame: pd.DataFrame) -> dict[str, set[str]]:
    return {str(u): {str(i) for i in g.item_id} for u, g in frame.groupby("user_id")}


class Data:
    """Train/validation/test views of one representations table set."""

    def __init__(self, train: pd.DataFrame, validation: pd.DataFrame, test: pd.DataFrame) -> None:
        self.histories = grouped(train)
        empty: dict[str, set[str]] = {u: set() for u in self.histories}
        self.validation = empty | grouped(validation)
        self.test = empty | grouped(test)
        self.users = sorted(self.histories, key=int)
        self.interactions = [
            Interaction(
                str(r.user_id), str(r.item_id), float(r.listening_count), float(r.proxy_score)
            )
            for r in train.itertuples(index=False)
        ]
        self.catalog = {i for h in self.histories.values() for i in h}
        self.test_masks = {u: self.histories[u] | self.validation[u] for u in self.users}

    @classmethod
    def official(cls) -> "Data":
        return cls(
            *(pd.read_parquet(REPRESENTATIONS / f"{n}.parquet") for n in ["train", "validation"]),
            pd.read_parquet(REPRESENTATIONS / "test.parquet"),
        )

    def validation_ndcg(self, model: Recommender) -> float:
        """Mean NDCG@10 on validation, the epoch-selection monitor of run_baseline.py."""
        values = []
        for user in self.users:
            relevant = self.validation[user] & self.catalog
            if relevant:
                recs = model.recommend(user, 10, self.histories[user])
                values.append(ndcg_at_k([r.item_id for r in recs], relevant, 10))
        return fsum(values) / len(values)

    def rank(self, model: Recommender, split: str) -> dict[str, list[str]]:
        masks = self.histories if split == "validation" else self.test_masks
        return {u: [r.item_id for r in model.recommend(u, 20, masks[u])] for u in self.users}

    def evaluate(self, lists: dict[str, list[str]], split: str) -> dict[str, Any]:
        if split == "validation":
            return evaluate_ranking(lists, self.validation, self.histories, ks=KS)
        return evaluate_ranking(
            lists, self.test, self.histories, ks=KS, split="test", validation=self.validation
        )


def per_user_ndcg(result: dict[str, Any]) -> dict[str, float]:
    return {u: v["at_k"]["10"]["ndcg"] for u, v in result["per_user"].items() if v["eligible"]}


def aggregate_row(label: str, result: dict[str, Any], **extra: Any) -> dict[str, Any]:
    row = {"model": label, **extra, "users_eligible": result["users_eligible"]}
    for k in ["10"]:
        row.update({m: result["at_k"][k][m] for m in METRICS})
    return row


def m1_grid(
    base: Recommender, data: Data, split: str, pairs: list[tuple[float, float]]
) -> dict[tuple[float, float], dict[str, list[str]]]:
    """One candidate pool per user, re-ranked by every (lambda, beta) of the list."""
    wrapper = M1Recommender(base, candidate_size=100).fit(data.interactions)
    masks = data.histories if split == "validation" else data.test_masks
    lists: dict[tuple[float, float], dict[str, list[str]]] = {p: {} for p in pairs}
    for user in data.users:
        pool = wrapper.prepare_candidates(user, masks[user])
        for pair in pairs:
            lists[pair][user] = [r.item_id for r in rerank_candidates(pool, 20, *pair)]
    return lists


def compare_family(
    rows: list[tuple[str, str]], per_user: dict[str, dict[str, float]], family: str
) -> list[dict[str, Any]]:
    """Paired tests on one shared bootstrap index matrix, Holm within the family."""
    users = len(next(iter(per_user.values())))
    indices = resample_indices(users, RESAMPLES, BOOT_SEED)
    results = [
        {"family": family, "a": a, "b": b, **paired_comparison(per_user[a], per_user[b], indices)}
        for a, b in rows
    ]
    for result, adjusted in zip(results, holm([r["wilcoxon_p"] for r in results]), strict=True):
        result["holm_p"] = adjusted
    return results


def official_lock() -> dict[str, Any]:
    lock: dict[str, Any] = json.loads(LOCK.read_text(encoding="utf-8"))
    return lock


def load_locked(model: str, seed: int, lock: dict[str, Any]) -> Recommender:
    """Load one locked checkpoint after checking its file hashes against lock.json."""
    entry = lock["models"][model]["runs"][str(seed)]
    if model == "m1":
        directory = local(entry["path"])
        if tree_hashes(directory) != entry["model_sha256"]:
            raise ValueError(f"Checkpoint hash mismatch: m1 seed {seed}")
        return M1Recommender.load(directory, base=load_locked("pure_svd", seed, lock))
    directory = local(entry["path"]) / "model"
    if tree_hashes(directory) != entry["model_sha256"]:
        raise ValueError(f"Checkpoint hash mismatch: {model} seed {seed}")
    classes: dict[str, Any] = {
        "pure_svd": PureSVDRecommender,
        "implicit_als": ImplicitALSRecommender,
    }
    loaded: Recommender = classes[model].load(directory)
    return loaded


def check_official(model: str, seed: int, result: dict[str, Any]) -> float:
    """Largest absolute difference to the official test metrics.csv (all K and metrics)."""
    official = pd.read_csv(OFFICIAL_TEST)
    official = official[(official.model == model) & (official.seed == seed)]
    worst = 0.0
    for k in KS:
        row = official[official.k == k].iloc[0]
        for name in METRICS:
            worst = max(worst, abs(float(result["at_k"][str(k)][name]) - float(row[name])))
    return worst


def phase_m1_als(out: Path) -> None:
    started = perf_counter()
    lock, data = official_lock(), Data.official()
    out.mkdir(parents=True, exist_ok=False)
    grid = list(product(LAMBDAS, BETAS))
    rows, timings, checks = [], {}, {}
    winner: dict[str, Any] | None = None
    matched: dict[str, tuple[float, float]] = {}
    validation_results: dict[int, dict[tuple[float, float], dict[str, Any]]] = {}
    for seed in SEEDS:
        base = load_locked("implicit_als", seed, lock)
        reference = json.loads(
            (
                local(lock["models"]["implicit_als"]["runs"][str(seed)]["path"]) / "evaluation.json"
            ).read_text(encoding="utf-8")
        )
        pairs = grid if seed == 42 else sorted(set(matched.values()))
        tick = perf_counter()
        lists = m1_grid(base, data, "validation", pairs)
        timings[f"validation_seed{seed}_seconds"] = perf_counter() - tick
        validation_results[seed] = {p: data.evaluate(lists[p], "validation") for p in pairs}
        identity = validation_results[seed][(1.0, 0.0)]
        # log2 in Novelty may differ in the last ulp from the Linux run that wrote the reference.
        gap = max(
            abs(float(identity["at_k"][k][n]) - float(v))
            for k, values in reference["at_k"].items()
            for n, v in values.items()
            if v is not None
        )
        if gap > 1e-12:
            raise RuntimeError("Identity M1 must reproduce the locked ALS validation evaluation")
        checks[f"identity_vs_als_validation_seed{seed}_max_abs_diff"] = gap
        for (lam, beta), result in validation_results[seed].items():
            rows.append({"seed": seed, "lambda": lam, "beta": beta, **result["at_k"]["10"]})
        if seed == 42:
            selection_rows = [
                {"lambda": p[0], "beta": p[1], **r["at_k"]["10"]}
                for p, r in validation_results[42].items()
            ]
            base_ndcg = identity["at_k"]["10"]["ndcg"]
            winner = select_full_variant(selection_rows, base_ndcg)
            if winner is None:
                write_json(out / "selection.json", {"winner": None, "base_ndcg": base_ndcg})
                raise SystemExit("No feasible full variant; the protocol stops here")
            matched = {
                "base": (1.0, 0.0),
                "diversity_only": (winner["lambda"], 0.0),
                "popularity_only": (1.0, winner["beta"]),
                "full": (winner["lambda"], winner["beta"]),
            }
            feasible = sum(
                within_drop(r["ndcg"], base_ndcg)
                for r in selection_rows
                if r["lambda"] < 1 and r["beta"] > 0
            )
            write_json(
                out / "selection.json",
                {
                    "base": "implicit_als (locked, seed 42)",
                    "base_validation_ndcg_at_10": base_ndcg,
                    "winner": winner,
                    "matched_ablations": matched,
                    "feasible_full_variants": feasible,
                    "full_variants": sum(1 for lam, b in grid if lam < 1 and b > 0),
                    "rule": "full variants only; validation NDCG@10 drop <= 5%; min ARP, "
                    "then max ILD, max NDCG, lambda, beta (musicrec.evaluation.m1)",
                    "frozen_before_confirmation_and_test": True,
                },
            )
    assert winner is not None
    full = matched["full"]
    confirmation = {
        str(s): within_drop(
            validation_results[s][full]["at_k"]["10"]["ndcg"],
            validation_results[s][(1.0, 0.0)]["at_k"]["10"]["ndcg"],
        )
        for s in SEEDS
    }
    mean_full = fmean(validation_results[s][full]["at_k"]["10"]["ndcg"] for s in SEEDS)
    mean_base = fmean(validation_results[s][(1.0, 0.0)]["at_k"]["10"]["ndcg"] for s in SEEDS)
    confirmation_record = {
        "per_seed_within_5pct": confirmation,
        "mean_within_5pct": within_drop(mean_full, mean_base),
        "passed": all(confirmation.values()) and within_drop(mean_full, mean_base),
    }
    write_json(out / "confirmation.json", confirmation_record)
    pd.DataFrame(rows).to_csv(out / "validation_grid.csv", index=False)

    # Test (post-lock): ALS base and ablations for all seeds; PureSVD and M1(PureSVD) seed 42.
    test_rows, per_user, test_results = [], {}, {}
    for seed in SEEDS:
        base = load_locked("implicit_als", seed, lock)
        tick = perf_counter()
        lists = m1_grid(base, data, "test", list(matched.values()))
        timings[f"test_seed{seed}_seconds"] = perf_counter() - tick
        for name, pair in matched.items():
            result = data.evaluate(lists[pair], "test")
            test_results[(name, seed)] = result
            label = "implicit_als" if name == "base" else f"m1_als_{name}"
            test_rows.append(
                aggregate_row(label, result, seed=seed, **{"lambda": pair[0], "beta": pair[1]})
            )
            if seed == 42:
                per_user[label] = per_user_ndcg(result)
                pd.DataFrame(
                    [
                        {"user_id": u, "rank": i, "item_id": it}
                        for u, items in lists[pair].items()
                        for i, it in enumerate(items, 1)
                    ]
                ).to_csv(out / f"test_recommendations_{label}_seed42.csv", index=False)
        checks[f"implicit_als_test_seed{seed}_max_abs_diff_vs_official"] = check_official(
            "implicit_als", seed, test_results[("base", seed)]
        )
    for model in ["pure_svd", "m1"]:
        recommender = load_locked(model, 42, lock)
        result = data.evaluate(data.rank(recommender, "test"), "test")
        checks[f"{model}_test_seed42_max_abs_diff_vs_official"] = check_official(model, 42, result)
        label = "m1_pure_svd" if model == "m1" else model
        per_user[label] = per_user_ndcg(result)
        test_rows.append(aggregate_row(label, result, seed=42))
    if max(v for k, v in checks.items() if k.endswith("vs_official")) > 1e-12:
        raise RuntimeError(f"Recomputed locked test metrics differ from official: {checks}")
    pd.DataFrame(test_rows).to_csv(out / "test_metrics.csv", index=False)
    pd.DataFrame(per_user).rename_axis("user_id").reset_index().to_csv(
        out / "test_ndcg10_per_user_seed42.csv", index=False
    )
    seed_summary = {}
    for name in matched:
        values = [test_results[(name, s)]["at_k"]["10"] for s in SEEDS]
        seed_summary[name] = {
            m: {"mean": fmean(v[m] for v in values), "sample_std": stdev(v[m] for v in values)}
            for m in ["ndcg", "recall", "catalog_coverage", "arp", "ild"]
        }
    write_json(out / "test_seed_summary.json", seed_summary)
    family = compare_family(
        [
            ("m1_als_full", "implicit_als"),
            ("m1_als_full", "pure_svd"),
            ("m1_als_full", "m1_pure_svd"),
        ],
        per_user,
        "post_lock_m1_on_als",
    )
    base_test = test_results[("base", 42)]["at_k"]["10"]["ndcg"]
    base_val = validation_results[42][(1.0, 0.0)]["at_k"]["10"]["ndcg"]
    row = family[0]
    tost = {
        "pair": ["m1_als_full", "implicit_als"],
        "ci90": [row["ci90_low"], row["ci90_high"]],
        "margin_5pct_of_test_base": equivalence_test(
            row["ci90_low"], row["ci90_high"], 0.05 * base_test
        ),
        "margin_5pct_of_validation_base": equivalence_test(
            row["ci90_low"], row["ci90_high"], 0.05 * base_val
        ),
    }
    write_json(out / "test_statistics.json", {"pairs": family, "tost": tost})
    write_json(
        out / "metrics.json",
        {
            "phase": "m1-als",
            "created_at_utc": datetime.now(UTC).isoformat(),
            "post_lock_test_analysis": True,
            "checks": checks,
            "timings": timings,
            "whole_run_seconds": perf_counter() - started,
            "runtime": runtime(),
        },
    )
    print(json.dumps({"winner": winner, "confirmation": confirmation_record, "tost": tost}))


def phase_ease(out: Path) -> None:
    started = perf_counter()
    data = Data.official()
    out.mkdir(parents=True, exist_ok=False)
    rows, best = [], None
    for value in EASE_GRID:
        tick = perf_counter()
        model = EASERecommender(regularization=value).fit(data.interactions)
        fit_seconds = perf_counter() - tick
        result = data.evaluate(data.rank(model, "validation"), "validation")
        row = {"regularization": value, "fit_seconds": fit_seconds, **result["at_k"]["10"]}
        rows.append(row)
        print(json.dumps({k: row[k] for k in ["regularization", "ndcg", "fit_seconds"]}))
        if best is None or row["ndcg"] > best["ndcg"]:
            best = row
        del model
    assert best is not None
    pd.DataFrame(rows).to_csv(out / "validation_grid.csv", index=False)
    selection = {
        "rule": "max validation NDCG@10 over the grid, ties first in grid order",
        "grid": EASE_GRID,
        "selected_regularization": best["regularization"],
        "validation_ndcg_at_10": best["ndcg"],
        "at_grid_edge": best["regularization"] in (EASE_GRID[0], EASE_GRID[-1]),
    }
    write_json(out / "selection.json", selection)
    model = EASERecommender(regularization=best["regularization"]).fit(data.interactions)
    result = data.evaluate(data.rank(model, "test"), "test")
    pd.DataFrame([aggregate_row("ease", result, seed=42)]).to_csv(
        out / "test_metrics.csv", index=False
    )
    pd.DataFrame({"ease": per_user_ndcg(result)}).rename_axis("user_id").reset_index().to_csv(
        out / "test_ndcg10_per_user.csv", index=False
    )
    write_json(
        out / "metrics.json",
        {
            "phase": "ease-validation",
            "created_at_utc": datetime.now(UTC).isoformat(),
            "post_lock_test_analysis": True,
            "whole_run_seconds": perf_counter() - started,
            "runtime": runtime(),
        },
    )


def split_models(
    m1_als: tuple[float, float], ease_lambda: float | None
) -> dict[str, Callable[[Data], Recommender]]:
    """Factories with the configurations locked on split 42 (no retuning)."""
    e7 = json.loads(E7_SELECTION.read_text(encoding="utf-8"))["winners"]

    def svd(data: Data) -> Recommender:
        model = SVDRecommender(16, 0.001925, 0.01025, 100, 5, 42, 0.1)
        return model.fit(data.interactions, validation_score=data.validation_ndcg)

    def als(data: Data) -> Recommender:
        model = ImplicitALSRecommender(32, 0.1, 1.0, 50, 5, 42)
        return model.fit(data.interactions, validation_score=data.validation_ndcg)

    def topn(cls: Any, model: str) -> Callable[[Data], Recommender]:
        point = e7[model]["selected"]
        return lambda data: cls(
            point["neighbors"], float(point["shrinkage"]), "sum", point["representation"]
        ).fit(data.interactions)

    factories: dict[str, Callable[[Data], Recommender]] = {
        "random": lambda d: RandomRecommender(seed=42).fit(d.interactions),
        "popularity": lambda d: PopularityRecommender().fit(d.interactions),
        "user_cf": lambda d: UserCFRecommender(neighbors=20, shrinkage=0).fit(d.interactions),
        "item_cf": lambda d: ItemCFRecommender(neighbors=20, shrinkage=0).fit(d.interactions),
        "svd": svd,
        "pure_svd": lambda d: PureSVDRecommender(16, 42, 1e-10, 10000, representation="binary").fit(
            d.interactions
        ),
        "implicit_als": als,
        "user_cf_topn": topn(UserCFRecommender, "user_cf"),
        "item_cf_topn": topn(ItemCFRecommender, "item_cf"),
    }
    if ease_lambda is not None:
        factories["ease"] = lambda d: EASERecommender(ease_lambda).fit(d.interactions)
    return factories


SPLIT_PAIRS = [
    ("pure_svd", "popularity"),
    ("svd", "pure_svd"),
    ("m1_pure_svd", "pure_svd"),
    ("implicit_als", "pure_svd"),
    ("m1_als", "implicit_als"),
    ("user_cf_topn", "pure_svd"),
    ("item_cf_topn", "pure_svd"),
    ("ease", "pure_svd"),
    ("ease", "implicit_als"),
]


def phase_splits(out: Path, seeds: list[int], m1_dir: Path, ease_dir: Path | None) -> None:
    started = perf_counter()
    winner = json.loads((m1_dir / "selection.json").read_text(encoding="utf-8"))["winner"]
    m1_als = (float(winner["lambda"]), float(winner["beta"]))
    ease_lambda = None
    if ease_dir is not None:
        ease_lambda = float(
            json.loads((ease_dir / "selection.json").read_text(encoding="utf-8"))[
                "selected_regularization"
            ]
        )
    cleaned = pd.read_parquet(CLEANED)[["user_id", "item_id", "listening_count"]]
    out.mkdir(parents=True, exist_ok=False)
    factories = split_models(m1_als, ease_lambda)
    all_rows, all_pairs, checks = [], [], {}
    for split_seed in seeds:
        directory = out / f"split_{split_seed}"
        directory.mkdir()
        tables, mappings, summary = split_interactions(cleaned, split_seed)
        splits = {n: tables[n] for n in ["train", "validation", "test"]}
        prepared, _, transform = prepare_representations(splits, mappings)
        if split_seed == 42:
            for name in ["train", "validation", "test"]:
                official = pd.read_parquet(REPRESENTATIONS / f"{name}.parquet")
                mine = prepared[name][official.columns].reset_index(drop=True)
                official = official.reset_index(drop=True)
                exact = [c for c in official.columns if c != "log_count"]
                # log2 may differ in the last ulp between the Linux run and this machine.
                gap = float((official.log_count - mine.log_count).abs().max())
                same = official[exact].equals(mine[exact]) and gap <= 1e-12
                checks[f"split42_{name}_equals_official"] = bool(same)
                checks[f"split42_{name}_log_count_max_abs_diff"] = gap
                if not same:
                    raise RuntimeError(f"Split 42 {name} does not reproduce the official table")
        data = Data(prepared["train"], prepared["validation"], prepared["test"])
        write_json(
            directory / "split_summary.json",
            {"split_seed": split_seed, **summary, "transform": transform["transform"]},
        )
        per_user: dict[str, dict[str, float]] = {}
        val_ndcg: dict[str, float] = {}
        timings: dict[str, float] = {}
        fitted: dict[str, Recommender] = {}
        for name, factory in factories.items():
            tick = perf_counter()
            model = factory(data)
            fit_seconds = perf_counter() - tick
            tick = perf_counter()
            result = data.evaluate(data.rank(model, "test"), "test")
            timings[name] = fit_seconds + perf_counter() - tick
            extra: dict[str, Any] = {"split_seed": split_seed, "fit_seconds": fit_seconds}
            if isinstance(model, (SVDRecommender, ImplicitALSRecommender)):
                extra["best_epoch"] = model.best_epoch
            all_rows.append(aggregate_row(name, result, **extra))
            per_user[name] = per_user_ndcg(result)
            print(
                f"split={split_seed} {name} NDCG@10={result['at_k']['10']['ndcg']:.6f} "
                f"({timings[name]:.1f}s)",
                flush=True,
            )
            if name in {"pure_svd", "implicit_als"}:
                fitted[name] = model
                val_ndcg[name] = data.validation_ndcg(model)
            else:
                del model
        for name, base_name, pair in [
            ("m1_pure_svd", "pure_svd", (0.75, 0.5)),
            ("m1_als", "implicit_als", m1_als),
        ]:
            tick = perf_counter()
            lists = m1_grid(fitted[base_name], data, "test", [pair])[pair]
            result = data.evaluate(lists, "test")
            timings[name] = perf_counter() - tick
            all_rows.append(aggregate_row(name, result, split_seed=split_seed, fit_seconds=0.0))
            per_user[name] = per_user_ndcg(result)
            print(
                f"split={split_seed} {name} NDCG@10={result['at_k']['10']['ndcg']:.6f}", flush=True
            )
        pd.DataFrame(per_user).rename_axis("user_id").reset_index().to_csv(
            directory / "test_ndcg10_per_user.csv", index=False
        )
        pairs = [p for p in SPLIT_PAIRS if p[0] in per_user and p[1] in per_user]
        family = compare_family(pairs, per_user, f"split_{split_seed}")
        for row in family:
            row["split_seed"] = split_seed
        all_pairs.extend(family)
        write_json(
            directory / "validation_base_ndcg.json",
            {"validation_ndcg_at_10": val_ndcg, "timings_seconds": timings},
        )
    pd.DataFrame(all_rows).to_csv(out / "test_metrics.csv", index=False)
    pd.DataFrame(all_pairs).to_csv(out / "paired_tests.csv", index=False)
    write_json(
        out / "metrics.json",
        {
            "phase": "splits",
            "split_seeds": seeds,
            "model_seed": 42,
            "m1_als_parameters": m1_als,
            "ease_regularization": ease_lambda,
            "configs": "locked on split 42; no retuning on the new splits",
            "created_at_utc": datetime.now(UTC).isoformat(),
            "checks": checks,
            "whole_run_seconds": perf_counter() - started,
            "runtime": runtime(),
        },
    )


def tost_rows(
    label: str, comparison: dict[str, Any], base_test: float, base_val: float
) -> list[dict[str, Any]]:
    low, high = comparison["ci90_low"], comparison["ci90_high"]
    rows = []
    for reference, base in [("test", base_test), ("validation", base_val)]:
        for fraction in RELATIVE_MARGINS:
            decision = equivalence_test(low, high, fraction * base)
            rows.append(
                {
                    "comparison": label,
                    "margin_reference": f"{reference}_base_ndcg10",
                    "relative_margin": fraction,
                    "delta": fraction * base,
                    "ci90_low": low,
                    "ci90_high": high,
                    "equivalent": decision["equivalent"],
                }
            )
    smallest = max(abs(low), abs(high))
    rows.append(
        {
            "comparison": label,
            "margin_reference": "smallest_delta_giving_equivalence",
            "relative_margin": smallest / base_val,
            "delta": smallest,
            "ci90_low": low,
            "ci90_high": high,
            "equivalent": None,
        }
    )
    return rows


def phase_tost(out: Path, m1_dir: Path, splits_dir: Path | None) -> None:
    lock = official_lock()
    out.mkdir(parents=True, exist_ok=False)
    per_user = pd.read_csv(m1_dir / "test_ndcg10_per_user_seed42.csv", dtype={"user_id": str})
    per_user = per_user.set_index("user_id")
    indices = resample_indices(len(per_user), RESAMPLES, BOOT_SEED)
    rows = []
    m1 = paired_comparison(
        per_user["m1_pure_svd"].to_dict(), per_user["pure_svd"].to_dict(), indices
    )
    rows += tost_rows(
        "split42_m1_pure_svd_vs_pure_svd",
        m1,
        float(per_user["pure_svd"].mean()),
        float(lock["models"]["pure_svd"]["validation_ndcg_at_10_seed42"]),
    )
    selection = json.loads((m1_dir / "selection.json").read_text(encoding="utf-8"))
    als = paired_comparison(
        per_user["m1_als_full"].to_dict(), per_user["implicit_als"].to_dict(), indices
    )
    rows += tost_rows(
        "split42_m1_als_vs_implicit_als",
        als,
        float(per_user["implicit_als"].mean()),
        float(selection["base_validation_ndcg_at_10"]),
    )
    if splits_dir is not None:
        pairs = pd.read_csv(splits_dir / "paired_tests.csv")
        for split_dir in sorted(splits_dir.glob("split_*")):
            seed = int(split_dir.name.split("_")[1])
            bases = json.loads((split_dir / "validation_base_ndcg.json").read_text("utf-8"))
            for a, b in [("m1_pure_svd", "pure_svd"), ("m1_als", "implicit_als")]:
                row = pairs[(pairs.split_seed == seed) & (pairs.a == a) & (pairs.b == b)].iloc[0]
                rows += tost_rows(
                    f"split{seed}_{a}_vs_{b}",
                    row.to_dict(),
                    float(row["mean_b"]),
                    float(bases["validation_ndcg_at_10"][b]),
                )
    pd.DataFrame(rows).to_csv(out / "tost_sensitivity.csv", index=False)
    write_json(
        out / "metrics.json",
        {
            "phase": "tost",
            "created_at_utc": datetime.now(UTC).isoformat(),
            "rule": "equivalent iff the 90% paired bootstrap CI (1,000 user resamples, seed 42) "
            "lies strictly inside (-delta, delta)",
            "split42_m1_pure_svd_ci90": [m1["ci90_low"], m1["ci90_high"]],
            "runtime": runtime(),
        },
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase", choices=["m1-als", "ease-validation", "splits", "tost"])
    parser.add_argument("--output-root", type=Path, default=Path("outputs/phan_bien_ssrc"))
    parser.add_argument("--name", required=True, help="New run directory name")
    parser.add_argument("--split-seeds", type=int, nargs="+", default=[42, 1, 2, 3, 4, 5])
    parser.add_argument("--m1-run", type=Path)
    parser.add_argument("--ease-run", type=Path)
    parser.add_argument("--splits-run", type=Path)
    args = parser.parse_args()
    out = args.output_root / args.name
    if args.phase == "m1-als":
        phase_m1_als(out)
    elif args.phase == "ease-validation":
        phase_ease(out)
    elif args.phase == "splits":
        if args.m1_run is None:
            raise SystemExit("--m1-run is required")
        phase_splits(out, args.split_seeds, args.m1_run, args.ease_run)
    else:
        if args.m1_run is None:
            raise SystemExit("--m1-run is required")
        phase_tost(out, args.m1_run, args.splits_run)


if __name__ == "__main__":
    main()
