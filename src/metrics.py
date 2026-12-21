"""Error metric: RMSE of log(forecast / actual), each stock-day weighted by its median daily
dollar volume (USDMDV). Also builds the results table used in the report.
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


def results_table(df, forecast=None, bases=("B2", "B1"), fallback_days=()):
    """Results table for one set of forecasts.

    Rows: all, each size bucket, each day type, and each part of the target (continuous trading
    and closing auction, scored with the forecasts' _cont and _auc columns).
    Columns: days, RMSE of the forecast, then for each base its RMSE and, if forecast is given,
    the improvement 1 - RMSE_forecast / RMSE_base. B2, the headline baseline, comes first.
    fallback_days: day types where the forecast is the baseline; their rows are noted."""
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
            add(f"day type: {k}", df[df["day_type"] == k], note=f"uses {bases[0]}" if k in fallback_days else "")
    for name, actual, sfx in PARTS:
        add(f"part: {name}", df, actual, sfx)
    return pd.DataFrame(rows).T


def format_table(t, rename=None):
    """RMSE to 3 decimals, improvements as percentages."""
    t = t.rename(columns=rename or {}).copy()
    for c in t.columns:
        if c.startswith("RMSE"):
            t[c] = t[c].map(lambda x: f"{x:.3f}")
        elif c.startswith("better than"):
            t[c] = t[c].map(lambda x: f"{100 * x:.1f}%")
    t["days"] = t["days"].astype(int)
    return t.to_string()


DEFINITIONS = {
    "B2": "usual share of the day after 15:30 x 20-day median daily volume (uses nothing from today)",
    "B1": "today's volume to 15:30, scaled to the close at the usual pace",
    "model": "B2 x exp(-predicted log(B2 / actual))",
    "RMSE": "dollar-weighted RMSE of log(forecast / actual)",
}


def definitions(keys, extra=None):
    """The definitions block printed at the top of each report."""
    d = {k: DEFINITIONS[k] for k in keys}
    d.update(extra or {})
    width = max(len(k) for k in d) + 3
    return ["Definitions"] + [f"  {k.ljust(width)}{v}" for k, v in d.items()]
