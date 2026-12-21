"""Data checks on the panel, printed and saved to reports/data_checks.txt. Run after build_panel."""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config


def pct(x):
    return f"{100 * x:.1f}%"


def main():
    p = pd.read_parquet(config.PROCESSED / "panel.parquet")
    excl = pd.read_parquet(config.PROCESSED / "exclusions.parquet")
    p["period"] = "warmup"
    p.loc[p["date"] >= config.DEV_START, "period"] = "dev"
    p.loc[p["date"] >= config.TEST_START, "period"] = "test"
    out = []

    def section(title, body):
        out.append(f"\n== {title} ==\n{body}")

    n_sessions = p["date"].nunique()
    cov = p.groupby("ticker").size().sort_values()
    section("1 stock-days per ticker (fewest first)",
            f"sessions in panel: {n_sessions}\n{cov.head(10).to_string()}")

    dup = p["v_close_prints_sum"] / p["v_close_auc"]
    by_year = pd.DataFrame({"prints per stock-day": p["n_close_prints"], "sum / largest": dup}) \
        .groupby(p["date"].dt.year).agg(["median", "mean"])
    section("2 closing prints flagged '6' per stock-day and sum of prints / largest print, by year",
            by_year.round(3).to_string()
            + "\n(the panel uses the largest print; anything above 1 is other venues' small matches)")

    r16 = (p["v_bar16"] / p["v_close_auc"]).describe(percentiles=[0.01, 0.25, 0.5, 0.75, 0.99])
    out.append("\n== 3 16:00 bar volume / closing cross (>= 2 means Alpaca's bars count the cross twice) ==\n"
               + r16.round(2).to_string())
    over = p[p["v_close_auc"] > p["v_bar16"] * 1.001]
    section("4 closing auction volume above the 16:00 bar volume",
            f"{len(over)} of {len(p)} stock-days ({pct(len(over) / len(p))}); "
            "nonzero means some prints land after 16:00:59\n"
            + over.groupby("ticker").size().sort_values(ascending=False).head(10).to_string())

    r = p["v_day"] / p["v_daily_alpaca"]
    q = r.groupby(p["bucket"]).describe(percentiles=[0.01, 0.5, 0.99])[["1%", "50%", "99%", "max"]]
    worst = p.assign(ratio=r).nsmallest(10, "ratio")[["ticker", "date", "day_type", "v_day",
                                                       "v_daily_alpaca", "ratio"]]
    section("5 regular-session volume / Alpaca daily volume", q.round(3).to_string()
            + "\nlowest ratios:\n" + worst.to_string(index=False)
            + "\nAlpaca's daily bar also counts trades outside 09:30-16:00 (pre-market and after-hours);"
            " the panel's volume does not. The ratio is lowest on days with heavy trading outside regular"
            " hours, such as news or earnings released before the open or after the close.")

    ca = (p["v_close_auc"] / p["v_day"]).groupby([p["bucket"], p["day_type"]]).median().unstack()
    section("6 median closing auction share of the day", ca.map(pct).to_string())

    sa = (p["v_after"] / p["v_day"]).groupby([p["bucket"], p["day_type"]]).median().unstack()
    section("7 median share of the day after 15:30 (continuous + auction)", sa.map(pct).to_string())

    cov = p.groupby("ticker").agg(minutes_before_1530=("n_pre_minutes", "median"),
                                  price=("px_1529", "median")).sort_values("minutes_before_1530")
    section("8 median minutes with a bar before 15:30 (of 360) and median price, fewest first",
            cov.head(12).round(0).to_string()
            + f"\ncorrelation of minutes with price across tickers: "
            f"{cov['minutes_before_1530'].corr(cov['price']):.2f}")
    has_open = p["v_open_auc"].notna()
    share_open = has_open.mean()
    found = "almost 100%" if 0.9995 <= share_open < 1 else pct(share_open)  # pct would show 100.0%
    secs = (p["t_open_auc"] - p["date"]).dt.total_seconds() - (9 * 3600 + 30 * 60)
    op = pd.DataFrame({"has_cross": has_open,
                       "after_09:31": secs >= 60, "after_09:35": secs >= 300}).groupby(p["ticker"]).mean()
    section("9 opening cross: share of stock-days with one before 15:30, and share printed late",
            f"all: cross found {found}; after 09:31:00 {pct((secs >= 60).mean())}; "
            f"after 09:35:00 {pct((secs >= 300).mean())}; printed at or after 15:30 (set missing): "
            f"{int(p['open_after_1530'].sum())}\n"
            f"seconds after 09:30, quantiles: {secs.quantile([0.5, 0.9, 0.99, 1]).round(1).to_dict()}\n"
            "by ticker, latest opens first:\n"
            + op.sort_values("after_09:31", ascending=False).head(12).map(pct).to_string()
            + "\nfewest crosses:\n" + op.sort_values("has_cross").head(5).map(pct).to_string())
    section("10 excluded stock-days by reason", excl["exclude_reason"].value_counts().to_string()
            + "\nby ticker (top 10):\n"
            + excl.groupby("ticker").size().sort_values(ascending=False).head(10).to_string())

    days = p.drop_duplicates("date")
    section("11 sessions by day type and period",
            days.pivot_table(index="day_type", columns="period", values="date",
                             aggfunc="count", fill_value=0).to_string())

    text = "\n".join(out)
    rep = config.REPO / "reports"
    rep.mkdir(exist_ok=True)
    (rep / "data_checks.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
