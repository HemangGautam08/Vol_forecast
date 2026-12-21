"""Pick the 50-stock universe: rank S&P 500 members (31 Dec 2021) by Q4 2021 median dollar
volume, keep names that trade through the sample, and draw 25 / 15 / 10 names from the
mega / large / mid rank bands with a fixed seed.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.alpaca_client import Alpaca
from src.common import safe_end, sessions

DAILY_FILE = config.RAW / "daily_candidates.parquet"


def fetch_daily(tickers):
    """Daily bars for all candidates, Oct 2021 to the last finished session. Read from the saved
    file if it exists; delete it to download again."""
    if DAILY_FILE.exists():
        print(f"using cached {DAILY_FILE}")
        return pd.read_parquet(DAILY_FILE)
    client = Alpaca()
    end = safe_end()
    frames = []
    for i in range(0, len(tickers), 50):
        chunk = tickers[i:i + 50]
        got = client.bars(chunk, "1Day", config.UNIVERSE_RANK_START, end)
        for sym, rows in got.items():
            df = pd.DataFrame(rows)
            df["ticker"] = sym
            frames.append(df)
        print(f"  {i + len(chunk)}/{len(tickers)} tickers, {client.n_calls} calls")
    df = pd.concat(frames, ignore_index=True)
    df = df.rename(columns={"t": "ts", "o": "open", "h": "high", "l": "low",
                            "c": "close", "v": "volume", "n": "trades", "vw": "vwap"})
    # daily bars are stamped at midnight New York time; keep the calendar date
    df["date"] = pd.to_datetime(df["ts"], utc=True).dt.tz_convert(config.TZ).dt.tz_localize(None).dt.normalize()
    df = df[["ticker", "date", "open", "high", "low", "close", "volume", "trades", "vwap"]]
    config.RAW.mkdir(parents=True, exist_ok=True)
    df.to_parquet(DAILY_FILE, index=False)
    return df


def main():
    members = pd.read_csv(config.REF / "sp500_members_2021-12-31.csv")["ticker"].tolist()
    daily = fetch_daily(members)
    missing = sorted(set(members) - set(daily["ticker"]))

    # rank on Q4 2021 median dollar volume, i.e. with data from before the sample
    q4 = daily[(daily["date"] >= config.UNIVERSE_RANK_START) & (daily["date"] <= config.UNIVERSE_RANK_END)]
    liq = (q4.assign(dollar_vol=q4["close"] * q4["volume"])
             .groupby("ticker")["dollar_vol"].median()
             .rename("median_dollar_vol_q4_2021"))

    # dual-class companies: keep only the more liquid share class
    dropped_dual = []
    for a, b in config.DUAL_CLASS:
        if a in liq.index and b in liq.index:
            loser = a if liq[a] < liq[b] else b
            dropped_dual.append(loser)
    liq = liq.drop(dropped_dual)

    rank = liq.sort_values(ascending=False).to_frame()
    rank["rank"] = np.arange(1, len(rank) + 1)

    # survival: bars on at least MIN_SESSION_COVERAGE of sessions, including the last one
    sample_days = sessions(config.SAMPLE_START, config.SAMPLE_END)
    sample_days = sample_days[sample_days <= daily["date"].max()]
    in_sample = daily[daily["date"].isin(sample_days)]
    cover = in_sample.groupby("ticker")["date"].nunique() / len(sample_days)
    last = in_sample.groupby("ticker")["date"].max()
    rank["coverage"] = cover.reindex(rank.index).fillna(0)
    rank["last_date"] = last.reindex(rank.index)
    rank["survives"] = (rank["coverage"] >= config.MIN_SESSION_COVERAGE) & (rank["last_date"] == sample_days[-1])

    # random draw within each band, so the names are not hand-picked; seeded so the draw can be rebuilt
    rng = np.random.default_rng(config.SEED)
    picks, report = [], []
    for bucket, ((lo, hi), n) in config.BANDS.items():
        band = rank[(rank["rank"] >= lo) & (rank["rank"] <= hi)]
        ok = band[band["survives"]]
        gone = band[~band["survives"]]
        chosen = rng.choice(ok.index.to_numpy(), size=n, replace=False)
        sel = ok.loc[sorted(chosen, key=lambda t: ok.loc[t, "rank"])].copy()
        sel["bucket"] = bucket
        picks.append(sel)
        report.append(f"{bucket}: ranks {lo}-{hi}, {len(band)} names, {len(gone)} fail survival "
                      f"({', '.join(gone.index) or 'none'}), drew {n}")

    uni = pd.concat(picks).reset_index().rename(columns={"index": "ticker"})
    uni = uni[["ticker", "bucket", "rank", "median_dollar_vol_q4_2021", "coverage", "last_date"]]
    uni.to_csv(config.REPO / "universe.csv", index=False)

    lines = [
        f"Candidates: {len(members)} S&P 500 members on 2021-12-31",
        f"No Alpaca data: {len(missing)} ({', '.join(missing) or 'none'})",
        f"Dual-class dropped: {', '.join(dropped_dual) or 'none'}",
        f"Ranked: {len(rank)}",
        f"Sample sessions checked: {len(sample_days)} ({sample_days[0].date()} to {sample_days[-1].date()})",
        *report,
        "",
        uni.to_string(index=False),
    ]
    (config.REPO / "universe_report.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
