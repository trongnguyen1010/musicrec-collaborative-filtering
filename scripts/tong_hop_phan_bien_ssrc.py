"""Summary tables for the SSRC revision (reviewer B) from the runs of run_phan_bien_ssrc.py.

Reads outputs/phan_bien_ssrc/{splits,tost}_20261130 and writes outputs/phan_bien_ssrc/tong_hop/:
- nhieu_lan_chia_ndcg10.csv: NDCG@10, coverage and ARP per model and split, mean and sample
  standard deviation over the five independent splits (seeds 1-5; split 42 reported apart),
  rank of each model in every split.
- nhieu_lan_chia_kiem_dinh.csv: per pair, number of splits (of six) with Holm p < 0.05 in each
  direction and the range of mean differences.
- tost_tom_tat.csv: per comparison and margin, number of splits (of six) with equivalence.
- bang_iii_bo_sung.csv: split-42 test rows for M1 on ALS and EASE with the 95% bootstrap CI of
  mean NDCG@10 (1,000 user resamples, seed 42), the same rule as Table III of the paper.
"""

from pathlib import Path

import pandas as pd

from musicrec.evaluation.inference import resample_indices
from musicrec.evaluation.paired import mean_interval

ROOT = Path("outputs/phan_bien_ssrc")
SPLITS = ROOT / "splits_20261130"
TOST = ROOT / "tost_20261130"
M1_ALS = ROOT / "m1_als_20261130"
EASE = ROOT / "ease_20261130"
NEW = [1, 2, 3, 4, 5]


def main() -> None:
    out = ROOT / "tong_hop"
    out.mkdir(parents=True, exist_ok=True)
    metrics = pd.read_csv(SPLITS / "test_metrics.csv")
    rows = []
    for name in ["ndcg", "recall", "catalog_coverage", "arp", "ild"]:
        table = metrics.pivot(index="model", columns="split_seed", values=name)
        ranks = table.rank(ascending=False) if name == "ndcg" else None
        for model, values in table.iterrows():
            row = {
                "metric": name,
                "model": model,
                "split42": values[42],
                **{f"split{s}": values[s] for s in NEW},
                "mean_5": values[NEW].mean(),
                "sd_5": values[NEW].std(ddof=1),
                "min_5": values[NEW].min(),
                "max_5": values[NEW].max(),
            }
            if ranks is not None:
                row["ranks_42_1_2_3_4_5"] = " ".join(
                    str(int(ranks.loc[model, s])) for s in [42, *NEW]
                )
            rows.append(row)
    pd.DataFrame(rows).to_csv(out / "nhieu_lan_chia.csv", index=False)

    pairs = pd.read_csv(SPLITS / "paired_tests.csv")
    summary = []
    for (a, b), group in pairs.groupby(["a", "b"], sort=False):
        summary.append(
            {
                "a": a,
                "b": b,
                "splits": len(group),
                "a_higher_holm_lt_0_05": int(
                    ((group.holm_p < 0.05) & (group.mean_difference > 0)).sum()
                ),
                "b_higher_holm_lt_0_05": int(
                    ((group.holm_p < 0.05) & (group.mean_difference < 0)).sum()
                ),
                "mean_difference_min": group.mean_difference.min(),
                "mean_difference_max": group.mean_difference.max(),
                "rank_biserial_min": group.rank_biserial.min(),
                "rank_biserial_max": group.rank_biserial.max(),
            }
        )
    pd.DataFrame(summary).to_csv(out / "nhieu_lan_chia_kiem_dinh.csv", index=False)

    tost = pd.read_csv(TOST / "tost_sensitivity.csv")
    tost = tost[tost.comparison.str.match(r"split\d+_")]
    # Split 42 appears twice (locked checkpoints and the split-42 rerun); both give one CI.
    keys = ["comparison", "margin_reference", "relative_margin"]
    if tost.groupby(keys).ci90_low.nunique().max() > 1:
        raise ValueError("Duplicate comparisons disagree")
    tost = tost.drop_duplicates(keys)
    tost["pair"] = tost.comparison.str.replace(r"^split\d+_", "", regex=True)
    decided = tost[tost.margin_reference != "smallest_delta_giving_equivalence"]
    table = (
        decided.groupby(["pair", "margin_reference", "relative_margin"])["equivalent"]
        .agg(equivalent_splits="sum", splits="count")
        .reset_index()
    )
    smallest = tost[tost.margin_reference == "smallest_delta_giving_equivalence"]
    extra = smallest.groupby("pair").agg(
        smallest_delta_min=("delta", "min"),
        smallest_delta_max=("delta", "max"),
        smallest_relative_to_validation_min=("relative_margin", "min"),
        smallest_relative_to_validation_max=("relative_margin", "max"),
    )
    table.merge(extra, on="pair").to_csv(out / "tost_tom_tat.csv", index=False)
    m1 = pd.read_csv(M1_ALS / "test_ndcg10_per_user_seed42.csv", dtype={"user_id": str})
    ease = pd.read_csv(EASE / "test_ndcg10_per_user.csv", dtype={"user_id": str})
    joined = m1.merge(ease, on="user_id", validate="one_to_one")
    joined = joined.sort_values("user_id", key=lambda c: c.astype(int))
    indices = resample_indices(len(joined), 1000, 42)
    aggregates = pd.concat(
        [
            pd.read_csv(M1_ALS / "test_metrics.csv").query("seed == 42"),
            pd.read_csv(EASE / "test_metrics.csv"),
        ]
    ).set_index("model")
    table_rows = []
    for column in ["implicit_als", "m1_als_full", "ease", "pure_svd"]:
        interval = mean_interval(joined[column].to_numpy(), indices)
        table_rows.append(
            {
                "model": column,
                **aggregates.loc[column, ["recall", "ndcg", "catalog_coverage", "arp", "ild"]],
                "ci95_low": interval["ci95_low"],
                "ci95_high": interval["ci95_high"],
            }
        )
    pd.DataFrame(table_rows).to_csv(out / "bang_iii_bo_sung.csv", index=False)
    print("written", out)


if __name__ == "__main__":
    main()
