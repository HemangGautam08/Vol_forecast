"""Error metric: RMSE of log(forecast / actual), each stock-day weighted by USDMDV (20-day median
daily volume x previous close, both known before the day), so that names where more dollars trade
count more. Also builds the results table used in the report.
"""
import numpy as np
import pandas as pd

MIN_EVENT_DAYS = 10   # groups with fewer days than this are flagged as too few to interpret


def log_err(pred, actual):
    return np.log(pred / actual)


def rmse(x, w):
    """Weighted RMSE: sqrt(sum(w * x^2) / sum(w))."""
    x, w = np.asarray(x, dtype=float), np.asarray(w, dtype=float)
    return float(np.sqrt(np.sum(w * x ** 2) / np.sum(w)))


BUCKETS = ["mega", "large", "mid"]
DAY_TYPES = ["normal", "monthly_opex", "quarterly", "russell", "msci"]
PARTS = [("continuous 15:30-15:59", "v_cont_after", "_cont"), ("closing auction", "v_close_auc", "_auc")]


def results_table(df, forecast=None, bases=("B2", "B1"), fallback_days=(), fallback_base="B3"):
    """Results table for one set of forecasts.

    Rows: all, each size bucket, each day type, and each part of the target (continuous trading
    and closing auction, scored with the forecasts' _cont and _auc columns).
    Columns: days, RMSE of the forecast, then for each base its RMSE and, if forecast is given,
    the improvement 1 - RMSE_forecast / RMSE_base. Bases appear in the order given; the report
    lists B2, the headline baseline, first.
    fallback_days: day types where the forecast is fallback_base; their rows are noted."""
    preds = ([forecast] if forecast else []) + list(bases)
    rows = {}

    def add(label, g, actual="v_after", sfx="", note=""):
        errs = {p: rmse(log_err(g[p + sfx], g[actual]), g["usdmdv"]) for p in preds}
        r = {"days": g["date"].nunique()}
        if forecast:
            r[f"RMSE {forecast}"] = errs[forecast]
        for b in bases:
            r[f"RMSE {b}"] = errs[b]
            if forecast:
                r[f"better than {b}"] = 1 - errs[forecast] / errs[b]
        days = r["days"]
        r["note"] = "; ".join(x for x in [note, "too few days" if days < MIN_EVENT_DAYS else ""] if x)
        rows[label] = r

    add("all", df)
    for k in BUCKETS:
        if (df["bucket"] == k).any():
            add(f"bucket: {k}", df[df["bucket"] == k])
    for k in DAY_TYPES:
        if (df["day_type"] == k).any():
            add(f"day type: {k}", df[df["day_type"] == k], note=f"uses {fallback_base}" if k in fallback_days else "")
    for name, actual, sfx in PARTS:
        add(f"part: {name}", df, actual, sfx)
    return pd.DataFrame(rows).T
