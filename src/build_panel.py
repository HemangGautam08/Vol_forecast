"""Build one row per stock-day from the raw downloads: volumes before and after 15:30, the
opening and closing auctions, and trailing 20-day medians that use earlier days only.
Unusable stock-days (non-session dates, half days, no closing print, no daily bar) go to
exclusions.parquet.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.daytypes import day_types
from src.common import has_condition

BARS = config.RAW / "bars_1min"
AUC = config.RAW / "auctions.parquet"
TRAIL = 20                      # days in every trailing window
OPEN_MIN_DAYS = 15              # s_open_med20 needs 15 of the 20 days (an opening print can be missing)
DECISION = pd.Timedelta(hours=15, minutes=30)


def minute_of_day(ts):
    return ts.dt.hour * 60 + ts.dt.minute


def aggregate_month(path):
    """Per stock-day volumes from one month of minute bars. Alpaca stamps a bar with its start
    time, so the 15:29 bar (15:29:00-15:29:59) is the last one known at 15:30."""
    b = pd.read_parquet(path, columns=["ticker", "ts", "close", "volume"])
    b["date"] = b["ts"].dt.normalize()
    b["m"] = minute_of_day(b["ts"])
    t930, t1330, t1430, t1500, t1530, t1600 = (9 * 60 + 30, 13 * 60 + 30, 14 * 60 + 30,
                                               15 * 60, 15 * 60 + 30, 16 * 60)
    t1520, t1525 = 15 * 60 + 20, 15 * 60 + 25
    pre = b[(b["m"] >= t930) & (b["m"] < t1530)]
    g = pre.groupby(["ticker", "date"])
    out = pd.DataFrame({
        "v_pre": g["volume"].sum(),
        "n_pre_minutes": g["volume"].size(),
        "px_1529": g["close"].last(),   # close of the last bar before 15:30
    })
    # trailing windows ending at 15:29:59, nested: each longer window contains the shorter ones
    for name, lo in [("v_5", t1525), ("v_10", t1520), ("v_30", t1500), ("v_60", t1430), ("v_120", t1330)]:
        w = pre[pre["m"] >= lo]
        out[name] = w.groupby(["ticker", "date"])["volume"].sum()
    after = b[(b["m"] >= t1530) & (b["m"] < t1600)]
    out["v_cont_after"] = after.groupby(["ticker", "date"])["volume"].sum()
    out["v_bar16"] = b[b["m"] == t1600].groupby(["ticker", "date"])["volume"].sum()

    # a window with no bars had no trades
    cols = ["v_5", "v_10", "v_30", "v_60", "v_120", "v_cont_after", "v_bar16"]
    out[cols] = out[cols].fillna(0)
    return out.reset_index()


def auction_volumes(factors):
    """Opening and closing cross per stock-day, split-adjusted.

    v_{kind}_auc         largest print with the kind's condition ('O' open, '6' close)
    v_{kind}_prints_sum  sum of those prints, used only in the data checks
    n_{kind}_prints      number of those prints
    t_{kind}_auc         time of the largest print

    The largest print is taken rather than the sum: the listing exchange's cross can be reported
    more than once, and other venues report small matches with the same condition code, so a sum
    would overcount. Sizes from the auctions endpoint are raw shares; they are multiplied by the
    day's split factor (1 where none is saved) to match the split-adjusted minute bars.
    """
    a = pd.read_parquet(AUC)
    a = a.merge(factors, on=["ticker", "date"], how="left")
    a["split_factor"] = a["split_factor"].fillna(1.0)
    a["adj_size"] = a["size"] * a["split_factor"]
    out = []
    for kind, cond in (("open", "O"), ("close", "6")):
        k = a[(a["kind"] == kind) & has_condition(a["condition"], cond)]
        top = k.loc[k.groupby(["ticker", "date"])["adj_size"].idxmax(), ["ticker", "date", "adj_size", "ts"]]
        g = k.groupby(["ticker", "date"])
        agg = pd.DataFrame({f"v_{kind}_prints_sum": g["adj_size"].sum(),
                            f"n_{kind}_prints": g.size()}).reset_index()
        top = top.rename(columns={"adj_size": f"v_{kind}_auc", "ts": f"t_{kind}_auc"})
        out.append(top.merge(agg, on=["ticker", "date"]).set_index(["ticker", "date"]))
    return pd.concat(out, axis=1).reset_index()


def trailing_median(df, col, n=TRAIL, min_periods=TRAIL):
    """Median of col over the previous n rows of the same ticker. shift(1) leaves today out, so
    the value is known before the day. Called after exclusions, so rows are valid days."""
    return df.groupby("ticker")[col].transform(
        lambda s: s.shift(1).rolling(n, min_periods=min_periods).median())


def main():
    universe = pd.read_csv(config.REPO / "universe.csv")[["ticker", "bucket"]]
    parts = []
    for f in sorted(BARS.glob("*.parquet")):
        parts.append(aggregate_month(f))
        print(f"aggregated {f.stem}")
    p = pd.concat(parts, ignore_index=True)

    factors = pd.read_parquet(config.RAW / "split_factors.parquet").rename(columns={"day": "date"})
    p = p.merge(auction_volumes(factors), on=["ticker", "date"], how="left")
    p[["n_close_prints", "n_open_prints"]] = p[["n_close_prints", "n_open_prints"]].fillna(0)
    # an opening cross at or after 15:30 is not known at the decision time
    p["open_after_1530"] = (p["t_open_auc"] - p["date"]) >= DECISION
    p.loc[p["open_after_1530"], ["v_open_auc", "t_open_auc"]] = np.nan

    daily = pd.read_parquet(config.RAW / "daily_candidates.parquet", columns=["ticker", "date", "close", "volume"])
    daily = daily.rename(columns={"close": "close_official", "volume": "v_daily_alpaca"})
    # previous close from the full daily series, so an excluded day still supplies its close
    daily = daily.sort_values(["ticker", "date"])
    daily["prev_close"] = daily.groupby("ticker")["close_official"].shift(1)
    p = p.merge(daily, on=["ticker", "date"], how="left")
    p = p.merge(day_types(), on="date", how="left").merge(universe, on="ticker", how="left")
    p["half_day"] = p["half_day"].fillna(False).astype(bool)
    p["day_type"] = p["day_type"].fillna("not_a_session")

    p["v_after"] = p["v_cont_after"] + p["v_close_auc"]
    p["v_day"] = p["v_pre"] + p["v_after"]

    # exclusions, each with a reason (first reason that applies)
    reason = pd.Series(pd.NA, index=p.index, dtype="object")
    for cond, why in [
        (p["day_type"] == "not_a_session", "not_a_session"),
        (p["half_day"], "half_day"),
        (p["n_close_prints"] == 0, "no_closing_print"),
        (p["close_official"].isna(), "no_daily_bar"),
    ]:
        cond = cond.fillna(False).astype(bool)
        reason = reason.where(reason.notna() | ~cond, why)
    p["exclude_reason"] = reason
    excl = p[p["exclude_reason"].notna()]
    p = p[p["exclude_reason"].isna()].drop(columns=["exclude_reason", "half_day"])
    assert (p["v_pre"] > 0).all(), "a stock-day with no volume before 15:30 reached the panel"

    # trailing statistics on valid days only, each from the previous TRAIL valid days.
    # s_<x>_med20 is the median, over those days, of window x's share of the day's volume.
    p = p.sort_values(["ticker", "date"]).reset_index(drop=True)
    p["mdv20"] = trailing_median(p, "v_day")
    for share, num in [("s_after", "v_after"), ("s_pre", "v_pre"), ("s_5", "v_5"), ("s_10", "v_10"),
                       ("s_30", "v_30"), ("s_60", "v_60"), ("s_120", "v_120"),
                       ("s_open", "v_open_auc"), ("s_close_auc", "v_close_auc")]:
        p[f"_{share}"] = p[num] / p["v_day"]
        mp = OPEN_MIN_DAYS if share == "s_open" else TRAIL
        p[f"{share}_med20"] = trailing_median(p, f"_{share}", min_periods=mp)
        p = p.drop(columns=f"_{share}")

    config.PROCESSED.mkdir(parents=True, exist_ok=True)
    p.to_parquet(config.PROCESSED / "panel.parquet", index=False)
    excl.to_parquet(config.PROCESSED / "exclusions.parquet", index=False)
    print(f"panel: {len(p):,} stock-days, {p['ticker'].nunique()} tickers, "
          f"{p['date'].min().date()} to {p['date'].max().date()}")
    print("excluded:", excl["exclude_reason"].value_counts().to_dict())
    print(f"opening cross missing: {int(p['v_open_auc'].isna().sum())} stock-days "
          f"(of which printed at or after 15:30: {int(p['open_after_1530'].sum())})")


if __name__ == "__main__":
    main()
