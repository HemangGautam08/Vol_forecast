"""B3: forecast of volume after 15:30, made from earlier days only (no data from today).

B3 = day_fc x share_fc, where each part adjusts B2's 20-day median by recent surprises:
    day_fc   = mdv20 x exp(-u_hat), u = log(mdv20 / v_day),   lags day_1, day_2, day_5, mkt_1
    share_fc = s20 x exp(-p_hat),   p = log(s20 / share after 15:30), lags share_1, share_2, share_5
One OLS per size bucket on non-index training days. A missing lag leaves that part unadjusted
(day_fc = mdv20 or share_fc = s20); with both parts missing, B3 = B2.
Past index days enter the lags at their normal volume and share (mdv20, s20).
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm

DAY_FEATURES = ["day_1", "day_2", "day_5", "mkt_1"]
SHARE_FEATURES = ["share_1", "share_2", "share_5"]


def _trailing_sum(p, col, k):
    """Sum of col over the previous k rows (valid days) of the same ticker, today left out."""
    return p.groupby("ticker")[col].transform(lambda s: s.shift(1).rolling(k, min_periods=k).sum())


def add_interday_lags(p, index_days):
    """Add the targets day_y (u) and share_y (p) and the lag columns.
    p must be sorted by ticker and date, since the lags are taken over preceding rows."""
    s20 = p["s_after_med20"]
    idx = p["day_type"].isin(index_days)
    # a past index day counts with its normal volume and share, not its real ones, so a
    # scheduled rebalance spike doesn't push up the next days' forecasts
    p["_vd"] = np.where(idx, p["mdv20"], p["v_day"])
    p["_va"] = np.where(idx, p["mdv20"] * s20, p["v_after"])

    p["day_y"] = np.log(p["mdv20"] / p["v_day"])
    p["share_y"] = np.log(s20 / (p["v_after"] / p["v_day"]))
    for k in (1, 2, 5):
        p[f"day_{k}"] = np.log(k * p["mdv20"] / _trailing_sum(p, "_vd", k))
    p["mkt_1"] = p.groupby("date")["day_1"].transform("mean")
    for k in (1, 2, 5):
        share = _trailing_sum(p, "_va", k) / _trailing_sum(p, "_vd", k)
        p[f"share_{k}"] = np.log(s20 / share)
    return p.drop(columns=["_vd", "_va"])


def _ols(rows, target, feats):
    """OLS of target on a constant and feats, on the rows where none of them is missing."""
    rows = rows.dropna(subset=feats + [target])
    return sm.OLS(rows[target].to_numpy(), sm.add_constant(rows[feats], has_constant="add")).fit()


def fit_b3(p, train_start, train_end, index_days):
    """Fit the day and late share regressions per bucket on non-index days in [train_start, train_end].
    Returns {bucket: {"day": result, "share": result}}."""
    train = p[(p["date"] >= train_start) & (p["date"] <= train_end) & ~p["day_type"].isin(index_days)]
    return {b: {"day": _ols(g, "day_y", DAY_FEATURES), "share": _ols(g, "share_y", SHARE_FEATURES)}
            for b, g in train.groupby("bucket")}


def _predict(rows, res, feats):
    """Fitted values of res for rows; 0 (no adjustment) where a feature is missing."""
    ok = rows[feats].notna().all(axis=1)
    out = pd.Series(0.0, index=rows.index)
    if ok.any():
        X = sm.add_constant(rows.loc[ok, feats], has_constant="add")
        out[ok] = np.asarray(res.predict(X))
    return out


def add_b3(p, fits):
    """Add u_hat, p_hat, day_fc (the day forecast), B3, B3_cont and B3_auc."""
    p["u_hat"], p["p_hat"] = 0.0, 0.0
    for b, f in fits.items():
        rows = p[p["bucket"] == b]
        p.loc[rows.index, "u_hat"] = _predict(rows, f["day"], DAY_FEATURES)
        p.loc[rows.index, "p_hat"] = _predict(rows, f["share"], SHARE_FEATURES)
    p["day_fc"] = p["mdv20"] * np.exp(-p["u_hat"])
    p["B3"] = p["day_fc"] * p["s_after_med20"] * np.exp(-p["p_hat"])
    p["B3_auc"] = p["B3"] * p["B2_auc"] / p["B2"]
    p["B3_cont"] = p["B3"] - p["B3_auc"]
    return p


def build_b3(p, train_start, train_end, index_days):
    """Lags, fit on the training window, then B3 for every row. Returns (p, fits)."""
    p = add_interday_lags(p.sort_values(["ticker", "date"]).reset_index(drop=True), index_days)
    fits = fit_b3(p, train_start, train_end, index_days)
    return add_b3(p, fits), fits


def coefficient_table(fits):
    """Day and late share coefficients per bucket, for the report."""
    cols = {}
    for b, f in fits.items():
        vals = {}
        for part in ("day", "share"):
            r = f[part]
            for name, c in zip(r.params.index, r.params):
                vals[f"{part} {name}"] = f"{c:.3f}"
            vals[f"{part} n"] = f"{int(r.nobs):,}"
            vals[f"{part} R2"] = f"{r.rsquared:.3f}"
        cols[b] = vals
    order = [b for b in ("mega", "large", "mid") if b in cols] + [b for b in cols if b not in ("mega", "large", "mid")]
    return pd.DataFrame(cols)[order]
