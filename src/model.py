"""The 15:30 model: an intraday update of B3 using today's volume up to 15:29:59.

A surprise is log(expected / actual volume). The target is the surprise of B3 over the rest of
the day, y = log(B3 / v_after). The features are the surprises over the last 5, 10, 30, 60 and
120 minutes before 15:30 and at the opening auction, each measured against B3's daily volume
forecast (day_fc) times the stock's usual share of the day in that window. One OLS per size bucket;
the forecast is B3 x exp(-y_hat).

B3 (src/prior_day.py) is fitted on the same training window as this model. Running this module gives
the development check: fit DEV_START to TRAIN_END, score VALID_START to DEV_END. The test period
is scored separately, by src/run_test.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.prior_day import build_b3

INDEX_DAYS = ("quarterly", "russell", "msci")
TRAIN_END = "2022-12-31"            # dev split: train up to here, score from VALID_START
VALID_START = "2023-01-01"
BASE = "B3"                          # forecast the model updates, and the fallback when it can't run
FEATURES = ["lag_5", "lag_10", "lag_30", "lag_60", "lag_120", "open"]
# features are clipped to +/-3 (20x above or below expected volume) so that a few extreme
# windows can't dominate the fit
CLIP = 3.0


def surprise(predicted, realized):
    """log(predicted / realized), with 1 share added to both so a window with no trades stays finite."""
    return np.log((predicted + 1) / (realized + 1))


def add_features(p, train_start, train_end):
    """Add B3 (fit on [train_start, train_end]), the target y and the six features. modelled is
    False on index days, which are neither fitted nor scored."""
    p, _ = build_b3(p, train_start, train_end, INDEX_DAYS)
    p["y"] = np.log(p[BASE] / p["v_after"])
    for w in (5, 10, 30, 60, 120):
        p[f"lag_{w}"] = surprise(p["day_fc"] * p[f"s_{w}_med20"], p[f"v_{w}"])
    p["open"] = surprise(p["day_fc"] * p["s_open_med20"], p["v_open_auc"])
    p[FEATURES] = p[FEATURES].clip(-CLIP, CLIP)   # NaN stays NaN, so the missing-input fallback still applies
    p["modelled"] = ~p["day_type"].isin(INDEX_DAYS)
    return p


def design(rows, feats):
    """Regressor matrix: a constant plus the features (the constant alone if there are none)."""
    if not feats:
        return np.ones((len(rows), 1))
    return sm.add_constant(rows[feats], has_constant="add")


def fit(train, feats):
    """Unweighted OLS of y on the features. The metric is USDMDV-weighted, but weighting the fit
    the same way would let a few of the largest names set the mega-cap coefficients."""
    return sm.OLS(train["y"].to_numpy(), design(train, feats)).fit()


def fit_then_score(p, feats, train_start, train_end, start, end):
    """Fit once per bucket on modelled rows in [train_start, train_end]; return the predicted
    surprise for modelled rows in [start, end], NaN elsewhere. Rows with a missing feature are
    left out of the fit and stay NaN, so apply_forecast gives them B3."""
    out = pd.Series(np.nan, index=p.index)
    train_rows = (p["date"] >= train_start) & (p["date"] <= train_end) & p["modelled"]
    score_rows = (p["date"] >= start) & (p["date"] <= end) & p["modelled"]
    if pd.Timestamp(train_end) >= pd.Timestamp(start):
        raise ValueError("training window must end before the scoring window starts")
    for b in p["bucket"].unique():
        tr = p[train_rows & (p["bucket"] == b)].dropna(subset=feats + ["y"])
        te = p[score_rows & (p["bucket"] == b)].dropna(subset=feats)
        if te.empty:
            continue
        out.loc[te.index] = np.asarray(fit(tr, feats).predict(design(te, feats)))
    return out


def apply_forecast(p, y_hat, name="M"):
    """Model on modelled days; the baseline on index days and wherever a feature is missing.
    The total is split into continuous and auction parts in the baseline's proportions.

    exp(-y_hat) turns the predicted log(B3 / actual) back into a volume. The result is a median
    forecast, which is what a log error rewards, so no bias correction is applied."""
    p[name] = np.where(y_hat.notna(), p[BASE] * np.exp(-y_hat.fillna(0)), p[BASE])
    p[f"{name}_cont"] = p[name] * p[f"{BASE}_cont"] / p[BASE]
    p[f"{name}_auc"] = p[name] * p[f"{BASE}_auc"] / p[BASE]
    return p


def main():
    if pd.Timestamp(config.DEV_END) >= pd.Timestamp(config.TEST_START):
        raise SystemExit("dev period overlaps the test period")
    # development period only; the test period is scored once, in src/run_test.py
    p = pd.read_parquet(config.PROCESSED / "baselines.parquet")
    p = add_features(p[p["date"] <= config.DEV_END].copy(), config.DEV_START, TRAIN_END)
    p = apply_forecast(p, fit_then_score(p, FEATURES, config.DEV_START, TRAIN_END, VALID_START, config.DEV_END))
    p.to_parquet(config.PROCESSED / "model_dev_predictions.parquet", index=False)


if __name__ == "__main__":
    main()
