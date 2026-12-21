"""Download opening and closing auction prints, and per-day split factors, from Alpaca.
Minute bars can't separate the auctions from the trading around them, so they come from here.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.alpaca_client import Alpaca
from src.common import has_condition, safe_end, utc_to_ny_naive

OUT = config.RAW / "auctions.parquet"
KINDS = {"o": "open", "c": "close"}


def flatten(got):
    """{symbol: [{d, o: [...], c: [...]}, ...]} -> one row per print. A print's condition list is
    joined with commas; common.has_condition splits it again."""
    rows = []
    for sym, days in got.items():
        for d in days:
            for key, kind in KINDS.items():
                for e in d.get(key) or []:
                    c = e.get("c")
                    rows.append({"ticker": sym, "date": d["d"], "kind": kind,
                                 "condition": ",".join(c) if isinstance(c, list) else c,
                                 "exchange": e.get("x"), "price": e.get("p"), "size": e.get("s"),
                                 "ts": e.get("t")})
    df = pd.DataFrame(rows, columns=["ticker", "date", "kind", "condition", "exchange", "price", "size", "ts"])
    df["date"] = pd.to_datetime(df["date"])
    df["ts"] = utc_to_ny_naive(df["ts"])
    return df


def fetch_auctions():
    """All opening and closing auction prints for the universe over the sample, saved to
    auctions.parquet. The cross itself is selected later, in build_panel."""
    tickers = pd.read_csv(config.REPO / "universe.csv")["ticker"].tolist()
    end = safe_end()
    client = Alpaca()
    parts = []
    # one page chain per calendar year keeps each chain short and the progress visible
    for y in range(int(config.SAMPLE_START[:4]), int(end[:4]) + 1):
        start = max(config.SAMPLE_START, f"{y}-01-01")
        stop = min(end, f"{y + 1}-01-01T00:00:00Z")
        params = {"symbols": ",".join(tickers), "start": start, "end": stop, "feed": config.FEED,
                  "asof": config.ASOF, "limit": 10000, "sort": "asc"}
        df = flatten(client.get_all("/stocks/auctions", params, "auctions"))
        print(f"{y}: {len(df):,} prints, {df['ticker'].nunique()} tickers, "
              f"{df[['ticker', 'date']].drop_duplicates().shape[0]:,} stock-days, {client.n_calls} calls")
        parts.append(df)
    a = pd.concat(parts, ignore_index=True).drop_duplicates()
    a = a.sort_values(["date", "ticker", "kind", "ts"]).reset_index(drop=True)
    a.to_parquet(OUT, index=False)

    missing = set(tickers) - set(a["ticker"])
    print(f"saved {len(a):,} prints to {OUT}" + (f"; no data for {sorted(missing)}" if missing else ""))
    # print which exchange supplied the largest print (normally the listing exchange)
    for kind, cond in (("open", "O"), ("close", "6")):
        k = a[(a["kind"] == kind) & has_condition(a["condition"], cond)]
        top = k.loc[k.groupby(["ticker", "date"])["size"].idxmax()]
        print(f"{kind}: {len(top):,} stock-days with a '{cond}' print; "
              f"largest print by exchange: {top['exchange'].value_counts().to_dict()}")


def fetch_splits():
    """Split factor per stock-day = split-adjusted daily volume / raw daily volume. Auction sizes
    are raw shares; build_panel multiplies them by this factor to match the minute bars."""
    tickers = pd.read_csv(config.REPO / "universe.csv")["ticker"].tolist()
    end = safe_end()
    client = Alpaca()
    out = {}
    for adj in ("split", "raw"):
        got = client.bars(tickers, "1Day", config.SAMPLE_START, end, adjustment=adj)
        rows = [{"ticker": s, "ts": r["t"], "v": r["v"]} for s, rs in got.items() for r in rs]
        df = pd.DataFrame(rows)
        df["day"] = utc_to_ny_naive(df["ts"]).dt.normalize()
        out[adj] = df.set_index(["ticker", "day"])["v"]
    f = (out["split"] / out["raw"]).rename("split_factor").reset_index()
    f.to_parquet(config.RAW / "split_factors.parquet", index=False)
    changed = f[(f["split_factor"] - 1).abs() > 0.01].groupby("ticker")["split_factor"].agg(["min", "max"])
    print(f"saved {len(f):,} stock-days; tickers with a split in the sample:")
    print(changed.to_string() if len(changed) else "none")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "auctions":
        fetch_auctions()
    elif what == "splits":
        fetch_splits()
    else:
        raise SystemExit("usage: python -m src.fetch_auctions auctions|splits")
