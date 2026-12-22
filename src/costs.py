"""Trading cost of sizing an order from each forecast, on the test period: how far orders miss a
target share p of the volume after 15:30 (order / target = forecast / actual for every p), the
temporary impact (Almgren et al., 2005) and sell-side fees. Averages are weighted by actual dollar
volume after 15:30. Sources for the constants are in ref/README.md.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.metrics import MIN_EVENT_DAYS
from src.model import INDEX_DAYS
from src.report import DAY_NAMES, pct, save, span

PARTICIPATION = (0.05, 0.10, 0.20)   # target shares of the market's volume after 15:30
FORECASTS = {"B2": "B2", "B3": "B3", "B1": "B1", "F": "Model", "v_after": "Perfect"}

# Almgren et al. (2005), section 4.3: temporary impact coefficient and exponent
ETA, BETA = 0.142, 0.6
VOL_DAYS = 20                        # daily volatility from the previous 20 daily returns

# Fees on sales: (first day in force, rate). Each day uses the latest rate that has started.
SEC_FEE_PER_MILLION = [("2024-05-22", 27.80), ("2025-05-14", 0.0), ("2026-04-04", 20.60)]
FINRA_TAF_PER_SHARE = [("2024-01-01", 0.000166), ("2026-01-01", 0.000195), ("2026-10-01", 0.0)]
COMMISSION_PER_SHARE = {"IBKR Pro Fixed": 0.005, "IBKR Pro Tiered, top tier": 0.0005}

DEFINITIONS = f"""\
Order         target share of the market x forecast of volume after 15:30
Target        target share x actual volume after 15:30
B2 to Model   defined in results.txt
Perfect       an order sized from the actual volume
Over 1.5x     share of stock-days where the order is more than 1.5 times the target (2x: twice)
Shortfall     dollars not ordered because the forecast was too low / target dollars
Excess        dollars ordered above the target because the forecast was too high / target dollars
Ordered       total dollars ordered / target dollars = 100% - shortfall + excess
Weights       dollars traded after 15:30 (shares x previous close), not USDMDV; impact uses dollars ordered
Impact        {ETA} x daily volatility x (order / actual volume)^{BETA}, in bps of dollars ordered
Same dollars  orders scaled so that every forecast trades the same total (comparison only)
[B3]          index days (quarterly, Russell, MSCI): the forecast is B3, not the model
*             fewer than {MIN_EVENT_DAYS} days"""


def daily_vol():
    """Standard deviation of daily log returns over the previous VOL_DAYS sessions, so it is known
    before the day. Closes are split-adjusted daily bars."""
    d = pd.read_parquet(config.RAW / "daily_candidates.parquet", columns=["ticker", "date", "close"])
    d = d.sort_values(["ticker", "date"])
    d["ret"] = np.log(d["close"]).groupby(d["ticker"]).diff()
    d["sigma"] = d.groupby("ticker")["ret"].transform(
        lambda r: r.shift(1).rolling(VOL_DAYS, min_periods=VOL_DAYS).std())
    return d[["ticker", "date", "sigma"]]


def load_test():
    """Test predictions with daily volatility and the price actually paid on the day.

    Prices and volumes in the panel are split-adjusted. Dollar amounts are unaffected, but per-share
    fees apply to the shares really traded, so they need the unadjusted price:
    adjusted price x split factor (adjusted shares per actual share)."""
    t = pd.read_parquet(config.PROCESSED / "test_predictions.parquet")
    f = pd.read_parquet(config.RAW / "split_factors.parquet").rename(columns={"day": "date"})
    t = t.merge(daily_vol(), on=["ticker", "date"], how="left").merge(f, on=["ticker", "date"], how="left")
    t["raw_price"] = t["prev_close"] * t["split_factor"].fillna(1.0)
    return t.dropna(subset=["sigma", "prev_close"] + list(FORECASTS))


def wavg(x, w):
    return float(np.sum(x * w) / np.sum(w))


def sizing_table(t):
    """How far each forecast's order is from the target. The same for every target participation."""
    rows = {}
    target = t["v_after"] * t["prev_close"]             # dollars; p cancels, so it is left out
    for f, name in FORECASTS.items():
        ratio = t[f] / t["v_after"]                     # order / target
        rows[name] = {
            "over 1.5x": (ratio > 1.5).mean(),
            "over 2x": (ratio > 2).mean(),
            "shortfall": wavg(np.maximum(0.0, 1 - ratio), target),
            "excess": wavg(np.maximum(0.0, ratio - 1), target),
            "ordered": wavg(ratio, target),   # 1 - shortfall + excess
        }
    return pd.DataFrame(rows).T


def sizing_block(t, title):
    """Order size against the target for each forecast, over the whole test period."""
    s = sizing_table(t)
    out = [title, "-" * len(title), f"{'':10}" + "".join(f"{c.capitalize():>11}" for c in s.columns)]
    return out + [f"{name:<10}" + "".join(f"{pct(x):>11}" for x in row) for name, row in s.iterrows()]


def day_type_block(t, title):
    """Orders over 1.5x the target, and shortfall, for each day type."""
    names = ["B2", "B3", "B1", "Model"]
    out = [title, "-" * len(title),
           f"{'':37}{' Over 1.5x ':-^27}   {' Shortfall ':-^27}",
           f"{'':29}{'Days':>6}  " + "   ".join(" ".join(f"{n:>6}" for n in names) for _ in range(2))]
    for day_type, label in DAY_NAMES.items():
        g = t[t["day_type"] == day_type]
        s = sizing_table(g).loc[names]
        n = g["date"].nunique()
        label += " [B3]" if day_type in INDEX_DAYS else ""
        days = f"{n}{'*' if n < MIN_EVENT_DAYS else ' '}"
        out.append(f"{label:<29}{days:>6}  " + "   ".join(
            " ".join(f"{pct(x):>6}" for x in s[c]) for c in ("over 1.5x", "shortfall")))
    return out


def impact_table(t, same_dollars=False):
    """Temporary impact in bps of the dollars each forecast trades, at each target participation.

    same_dollars=True first multiplies each forecast by one constant so that all of them trade the
    perfect forecast's total dollars over the test period. That removes the effect of ordering too
    little. The constant uses the actual volumes, so this is a comparison, not a tradable forecast."""
    rows = {}
    for f, name in FORECASTS.items():
        order = t[f]
        if same_dollars:
            order = order * (t["v_after"] * t["prev_close"]).sum() / (order * t["prev_close"]).sum()
        dollars = order * t["prev_close"]
        rows[name] = {f"{p:.0%}": wavg(1e4 * ETA * t["sigma"] * (p * order / t["v_after"]) ** BETA, dollars)
                      for p in PARTICIPATION}
    return pd.DataFrame(rows).T


def impact_block(t, title):
    """Impact of the orders as sized, next to the same orders scaled to equal total dollars."""
    tables = [impact_table(t), impact_table(t, same_dollars=True)]
    out = [title, "-" * len(title),
           f"{'':10}{' As ordered ':-^21}   {' Same dollars ':-^21}",
           f"{'':10}" + "   ".join("".join(f"{p:>7.0%}" for p in PARTICIPATION) for _ in tables)]
    return out + [f"{name:<10}" + "   ".join("".join(f"{x:>7.2f}" for x in tb.loc[name]) for tb in tables)
                  for name in FORECASTS.values()]


def rate_on(dates, schedule):
    """The rate in force on each date, from a list of (first day, rate) in date order."""
    starts = pd.to_datetime([d for d, _ in schedule])
    rates = np.array([r for _, r in schedule])
    return rates[starts.searchsorted(dates, side="right") - 1]


def fee_block(t, title):
    """Fees for a sell order in bps of value traded: the average over the test period, weighted by
    dollar volume after 15:30."""
    w = t["prev_close"] * t["v_after"]
    fees = {
        "SEC Section 31 fee": rate_on(t["date"], SEC_FEE_PER_MILLION) / 100,   # $ per $1M to bps
        "FINRA Trading Activity Fee": 1e4 * rate_on(t["date"], FINRA_TAF_PER_SHARE) / t["raw_price"],
    }
    for name, c in COMMISSION_PER_SHARE.items():
        fees[f"Commission, {name}"] = 1e4 * c / t["raw_price"]
    return [title, "-" * len(title),
            "Average over the test period. The same for every forecast. Buys pay only the commission.",
            *[f"{name:<38}{wavg(x, w):6.3f}" for name, x in fees.items()]]


def main():
    t = load_test()
    out = ["COSTS: sizing an order from each forecast", "",
           DEFINITIONS, "",
           f"Test          {span(t)}", "",
           *sizing_block(t, "1. Order size against the target (the same for any target share)"), "",
           *day_type_block(t, "2. Order size by day type"), "",
           *impact_block(t, "3. Market impact in bps, by target share of the market"), "",
           *fee_block(t, "4. Fees for a sell order, bps")]
    print()
    save("\n".join(out), "costs.txt")


if __name__ == "__main__":
    main()
