"""Test run: fit B3 and the model once on the whole development period, score the test period,
apply the fallback rule, and save the predictions and coefficients that report.py prints.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.prior_day import build_b3, coefficient_table
from src.fallback import apply_fallback
from src.metrics import BUCKETS
from src.model import FEATURES, INDEX_DAYS, add_features, apply_forecast, fit, fit_then_score


def oos_r2(t):
    """Out-of-sample R2 of the predicted surprise on test rows where the model was used,
    dollar-weighted like the RMSE: 1 - sum w (y - y_hat)^2 / sum w (y - mean_w(y))^2."""
    g = t[t["fallback_reason"].isna() & t["y_hat"].notna()]
    w, y, yh = g["usdmdv"], g["y"], g["y_hat"]
    ybar = np.sum(w * y) / np.sum(w)
    return 1 - np.sum(w * (y - yh) ** 2) / np.sum(w * (y - ybar) ** 2)


def main():
    p = add_features(pd.read_parquet(config.PROCESSED / "baselines.parquet"), config.DEV_START, config.DEV_END)
    y_hat = fit_then_score(p, FEATURES, config.DEV_START, config.DEV_END, config.TEST_START, config.TEST_END)
    p = apply_forecast(p, y_hat)
    p["y_hat"] = y_hat
    train = p[(p["date"] >= config.DEV_START) & (p["date"] <= config.DEV_END) & p["modelled"]]
    t = apply_fallback(p[(p["date"] >= config.TEST_START) & (p["date"] <= config.TEST_END)])

    # refit on the same rows to get the coefficients, plus the out-of-sample R2 by bucket
    rows = ["const"] + FEATURES + ["n (dev rows)", "R2 out of sample"]
    coef = pd.DataFrame(index=rows)
    for b in [b for b in BUCKETS if b in set(train["bucket"])]:
        tr = train[train["bucket"] == b].dropna(subset=FEATURES + ["y"])
        res = fit(tr, FEATURES)
        est = [f"{c:.3f}" for c in np.asarray(res.params)]
        coef[b] = est + [f"{len(tr):,}", f"{oos_r2(t[t['bucket'] == b]):.3f}"]
    # there is no pooled fit, so the "all" column holds only the overall R2
    coef["all"] = [""] * (len(rows) - 1) + [f"{oos_r2(t):.3f}"]

    t.to_parquet(config.PROCESSED / "test_predictions.parquet", index=False)
    coef.to_csv(config.PROCESSED / "test_coefficients.csv")
    # B3's coefficients, refit on the same rows as inside add_features
    _, fits = build_b3(pd.read_parquet(config.PROCESSED / "baselines.parquet"),
                       config.DEV_START, config.DEV_END, INDEX_DAYS)
    coefficient_table(fits).to_csv(config.PROCESSED / "test_b3_coefficients.csv")


if __name__ == "__main__":
    main()
