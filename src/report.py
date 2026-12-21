"""Print all results in a fixed order and save them to reports/results.txt.
Run baselines, model and run_test first (make results does this).
`python -m src.report dev` (make dev) prints only the development check; no test-period result
is used or shown, so it can be run before the test run.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.prior_day import build_b3, coefficient_table
from src.fallback import apply_fallback
from src.metrics import MIN_EVENT_DAYS, results_table
from src.model import INDEX_DAYS, TRAIN_END, VALID_START

DAY_NAMES = {"normal": "normal", "monthly_opex": "monthly option expiry",
             "quarterly": "quarterly expiry", "russell": "Russell reconstitution", "msci": "MSCI review"}

DEFINITIONS = f"""\
Target       volume from 15:30 to the close (continuous trading + closing auction), forecast at 15:30
B2           20-day median daily volume (mdv20) x 20-day median share after 15:30 (headline baseline)
B3           B2 adjusted by the surprises of the last 1, 2 and 5 days (nothing from today)
B1           today's volume to 15:30, scaled to the close at the usual pace
Model        B3 updated with today's volume (last 5 to 120 minutes and the opening auction)
RMSE         RMSE of log(forecast / actual), weighted by USDMDV (mdv20 x previous close), lower is better
Model vs X   1 - RMSE(Model) / RMSE(X)
[B3]         index days (quarterly, Russell, MSCI): the forecast is B3, not the model
*            fewer than {MIN_EVENT_DAYS} days"""


def span(df):
    return (f"{df['date'].min().date()} to {df['date'].max().date()} "
            f"({df['date'].nunique()} days, {len(df):,} stock-days)")


def pct(x):
    return f"{100 * x:.1f}%"


def group_rows(t, df):
    """(heading, [(label, row key)]) for each block of the results table."""
    n = df.groupby("bucket")["ticker"].nunique()
    blocks = [("", [("All stock-days", "all")])]
    blocks.append(("Size bucket", [(f"{b} ({n[b]} stocks)", f"bucket: {b}")
                                   for b in ("mega", "large", "mid") if f"bucket: {b}" in t.index]))
    blocks.append(("Day type", [(DAY_NAMES[k] + (" [B3]" if k in INDEX_DAYS else ""), f"day type: {k}")
                                for k in DAY_NAMES if f"day type: {k}" in t.index]))
    blocks.append(("Part of the volume after 15:30", [(k.split(": ", 1)[1], k) for k in t.index if k.startswith("part: ")]))
    return blocks


def results_block(df, title):
    """Summary, then RMSE and improvements by group, for one scored period (model as F)."""
    t = results_table(df, "F", bases=("B2", "B3", "B1"), fallback_days=INDEX_DAYS)
    a = t.loc["all"]
    out = [title, "-" * len(title),
           f"Model RMSE {a['RMSE F']:.3f}: {pct(a['better than B2'])} better than B2, "
           f"{pct(a['better than B3'])} better than B3, {pct(a['better than B1'])} better than B1",
           "",
           f"{'':39}{' RMSE ':-^27}   {' Model vs ':-^26}",
           f"{'':31}{'Days':>6}  {'B2':>6} {'B3':>6} {'B1':>6} {'Model':>6}   "
           f"{'B2':>8} {'B3':>8} {'B1':>8}"]
    for heading, rows in group_rows(t, df):
        if heading:
            out.append(heading)
        for label, key in rows:
            r = t.loc[key]
            days = f"{int(r['days'])}{'*' if r['days'] < MIN_EVENT_DAYS else ' '}"
            fb = key.startswith("day type: ") and key.split(": ")[1] in INDEX_DAYS
            vs_b3 = "-" if fb else pct(r["better than B3"])
            out.append(f"  {label:<29}{days:>6}  {r['RMSE B2']:>6.3f} {r['RMSE B3']:>6.3f} {r['RMSE B1']:>6.3f} "
                       f"{r['RMSE F']:>6.3f}   {pct(r['better than B2']):>8} {vs_b3:>8} {pct(r['better than B1']):>8}")
    reasons = df["fallback_reason"].value_counts()
    out.append(f"B3 used instead of the model on {reasons.sum():,} of {len(df):,} stock-days: "
               f"{reasons.get('F1 index day', 0):,} index days, {reasons.get('F2 missing input', 0):,} with a missing opening-auction input.")
    return out


LAG_NAMES = {"const": "constant", "open": "opening auction", "n (dev rows)": "stock-days in the fit",
             "R2 out of sample": "R2 out of sample"}


def model_coef_block(coef, title):
    c = coef.copy()
    c.index = [LAG_NAMES[k] if k in LAG_NAMES else f"last {k.split('_')[1]} min ({k})" for k in c.index]
    return [title, "-" * len(title),
            "Target log(B3 / actual volume after 15:30). One OLS per size bucket. Features are",
            "surprises against B3's day forecast x the usual share of the day in that window, clipped",
            "to +/-3. Roughly, a positive coefficient means a busier window raises the forecast (the windows",
            "are nested, so the coefficients are not separate effects). R2 is out of",
            "sample, of log(B3 / actual) on test days where the model was used; \"all\" pools the buckets.",
            "",
            c.to_string()]


B3_NAMES = {"const": "constant", "day_1": "last day (day_1)", "day_2": "last 2 days (day_2)",
            "day_5": "last 5 days (day_5)", "mkt_1": "all stocks, last day (mkt_1)",
            "share_1": "last day (share_1)", "share_2": "last 2 days (share_2)",
            "share_5": "last 5 days (share_5)", "n": "stock-days in the fit", "R2": "R2 in sample"}


def b3_coef_block(b3coef, title):
    """B3's two regressions as two small tables."""
    out = [title, "-" * len(title),
           "One OLS per size bucket on non-index days. Each lag is a surprise against today's mdv20",
           "(day part) or 20-day median share after 15:30 (share part). A positive coefficient means",
           "busier recent days raise the forecast.", ""]
    for part, head in (("day", "Day forecast: target log(mdv20 / today's daily volume)"),
                       ("share", "Late share forecast: target log(median share / today's share after 15:30)")):
        rows = b3coef[[k.split(" ", 1)[0] == part for k in b3coef.index]].copy()
        rows.index = [B3_NAMES.get(k.split(" ", 1)[1], k.split(" ", 1)[1]) for k in rows.index]
        out += [head, rows.to_string(), ""]
    return out[:-1]


def save(text, name):
    (config.REPO / "reports").mkdir(exist_ok=True)
    (config.REPO / "reports" / name).write_text(text + "\n")
    print(text)


def dev_report(base, d):
    """Development check only, printed and saved to reports/dev_check.txt."""
    _, fits = build_b3(base, config.DEV_START, TRAIN_END, INDEX_DAYS)
    out = ["DEVELOPMENT CHECK: forecast of volume after 15:30", "",
           DEFINITIONS, "",
           f"Dev check    fit {config.DEV_START} to {TRAIN_END}, scored {span(d)}", "",
           *results_block(d, "1. Development check"), "",
           *b3_coef_block(coefficient_table(fits), f"2. B3 coefficients, fit {config.DEV_START} to {TRAIN_END}")]
    save("\n".join(out), "dev_check.txt")


def main():
    pd.set_option("display.width", 200)
    base = pd.read_parquet(config.PROCESSED / "baselines.parquet")
    d = pd.read_parquet(config.PROCESSED / "model_dev_predictions.parquet")
    d = apply_fallback(d[d["date"] >= VALID_START])
    if "dev" in sys.argv[1:]:
        return dev_report(base, d)
    t = pd.read_parquet(config.PROCESSED / "test_predictions.parquet")
    coef = pd.read_csv(config.PROCESSED / "test_coefficients.csv", index_col=0, dtype=str, keep_default_na=False)
    b3coef = pd.read_csv(config.PROCESSED / "test_b3_coefficients.csv", index_col=0, dtype=str, keep_default_na=False)

    out = ["RESULTS: forecast of volume after 15:30", "",
           DEFINITIONS, "",
           f"Dev check    fit {config.DEV_START} to {TRAIN_END}, scored {span(d)}",
           f"Test         fit {config.DEV_START} to {config.DEV_END}, scored {span(t)}", "",
           *results_block(t, "1. Test period"), "",
           *results_block(d, "2. Development check"), "",
           *model_coef_block(coef, "3. Model coefficients, fit on the whole development period"), "",
           *b3_coef_block(b3coef, "4. B3 coefficients, fit on the whole development period")]
    save("\n".join(out), "results.txt")


if __name__ == "__main__":
    main()
