"""Add the two simple baseline forecasts, and the metric weight, to the panel.

s is the stock's median share of daily volume after 15:30 over the previous 20 days, and mdv20
its median daily volume over the same days.
B2 = s * mdv20 uses nothing from today. It is the headline baseline in the results, and the
starting point that src/prior_day.py adjusts to build B3.
B1 = v_pre * s / (1 - s) scales today's volume up to 15:30 at the usual pace. It is reported
for comparison, as the simplest forecast that uses today's data.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config


def add_baselines(p):
    """Add usdmdv, B1 and B2, each baseline also split into its closing auction (_auc) and
    continuous (_cont) parts using the stock's median closing auction share."""
    # metric weight, known before the day: 20-day median volume x previous close
    p["usdmdv"] = p["mdv20"] * p["prev_close"]
    s = p["s_after_med20"]
    p["B1"] = p["v_pre"] * s / (1 - s)
    p["B2"] = s * p["mdv20"]
    p["B1_auc"] = p["v_pre"] * p["s_close_auc_med20"] / (1 - s)
    p["B1_cont"] = p["B1"] - p["B1_auc"]
    p["B2_auc"] = p["s_close_auc_med20"] * p["mdv20"]
    p["B2_cont"] = p["B2"] - p["B2_auc"]
    return p


def label_period(p):
    """warmup (before DEV_START: only fills the trailing windows), dev or test."""
    p["period"] = "warmup"
    p.loc[p["date"] >= config.DEV_START, "period"] = "dev"
    p.loc[p["date"] >= config.TEST_START, "period"] = "test"
    return p


def main():
    p = pd.read_parquet(config.PROCESSED / "panel.parquet")
    p = label_period(add_baselines(p))
    # drop rows missing an input (e.g. a stock's first 20 days, before the medians exist) and rows
    # where a log error would be undefined
    usable = p[["B1", "B2", "B1_auc", "B1_cont", "usdmdv"]].notna().all(axis=1) & (p["B1_cont"] > 0) & (p["B1"] > 0)
    p[usable].to_parquet(config.PROCESSED / "baselines.parquet", index=False)


if __name__ == "__main__":
    main()
