"""Download 1-minute SIP bars, 09:30 to 16:00 New York time, for the 50-stock universe.
Saved one file per month, so an interrupted run resumes where it stopped.
"""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.alpaca_client import Alpaca
from src.common import last_finished_session, ny_to_utc, sessions, utc_to_ny_naive

OUT = config.RAW / "bars_1min"
COLS = {"t": "ts", "o": "open", "h": "high", "l": "low", "c": "close",
        "v": "volume", "n": "trades", "vw": "vwap"}


def fetch_day(client, tickers, day):
    """One session's 1-minute bars for all tickers, 09:30 to 16:00 New York time."""
    got = client.bars(tickers, "1Min", ny_to_utc(day, "09:30"), ny_to_utc(day, "16:00"))
    frames = []
    for sym, rows in got.items():
        df = pd.DataFrame(rows).rename(columns=COLS)
        df["ticker"] = sym
        frames.append(df)
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main():
    tickers = pd.read_csv(config.REPO / "universe.csv")["ticker"].tolist()
    days = sessions(config.SAMPLE_START, config.SAMPLE_END)
    days = days[days <= last_finished_session()]
    OUT.mkdir(parents=True, exist_ok=True)
    client = Alpaca()
    t0 = time.monotonic()

    months = days.to_period("M").unique()
    for m in months:
        path = OUT / f"{m}.parquet"
        m_days = days[days.to_period("M") == m]
        old = pd.read_parquet(path) if path.exists() else None
        if old is not None:
            # a month saved before it ended gets only its missing days
            have = pd.DatetimeIndex(old["ts"].dt.normalize().unique())
            m_days = m_days[~m_days.isin(have)]
            if len(m_days) == 0:
                continue
        frames = [f for f in (fetch_day(client, tickers, d) for d in m_days) if not f.empty]
        if not frames:
            print(f"{m}: no bars returned, skipped")
            continue
        df = pd.concat(frames, ignore_index=True)
        df["ts"] = utc_to_ny_naive(df["ts"])
        df = df[["ticker", "ts", "open", "high", "low", "close", "volume", "trades", "vwap"]]
        if old is not None:
            df = pd.concat([old, df], ignore_index=True)
        df = df.sort_values(["ts", "ticker"]).reset_index(drop=True)
        df.to_parquet(path, index=False)
        mins = (time.monotonic() - t0) / 60
        print(f"{m}: {len(m_days)} days, {len(df):,} bars, "
              f"{df['ticker'].nunique()} tickers, {client.n_calls} calls, {mins:.1f} min")

    files = sorted(OUT.glob("*.parquet"))
    print(f"done: {len(files)} month files in {OUT}")


if __name__ == "__main__":
    main()
