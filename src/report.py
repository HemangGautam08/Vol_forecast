"""Print all results in a fixed order and save them to reports/results.txt.
Run baselines, model and run_test first (make results does this).
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config
from src.fallback import apply_fallback
from src.metrics import definitions, format_table, results_table
from src.model import INDEX_DAYS, TRAIN_END, VALID_START


def span(df):
    return (f"{df['date'].min().date()} to {df['date'].max().date()}, "
            f"{df['date'].nunique()} days, {len(df):,} stock-days")


def fallback_line(df):
    n = df["fallback_reason"].value_counts()
    return (f"B2 used instead of the model on {n.sum():,} of {len(df):,} stock-days: "
            f"{n.get('F1 index day', 0):,} index days, {n.get('F2 missing input', 0):,} missing input")


def main():
    pd.set_option("display.width", 200)
    base = pd.read_parquet(config.PROCESSED / "baselines.parquet")
    dev = base[(base["date"] >= config.DEV_START) & (base["date"] <= config.DEV_END)]
    d = pd.read_parquet(config.PROCESSED / "model_dev_predictions.parquet")
    d = apply_fallback(d[d["date"] >= VALID_START])
    t = pd.read_parquet(config.PROCESSED / "test_predictions.parquet")
    coef = pd.read_csv(config.PROCESSED / "test_coefficients.csv", index_col=0, dtype=str, keep_default_na=False)

    out = [
        "Forecast of volume from 15:30 to the close (continuous trading plus closing auction)",
        "",
        "Periods",
        f"  development   {span(dev)}",
        f"  dev check     model fit {config.DEV_START} to {TRAIN_END}, scored {VALID_START} to {config.DEV_END}",
        f"  test          {span(t)}; model fit once on the whole development period",
        "",
        *definitions(["model", "B2", "B1", "RMSE"]),
        "  The model is fit on normal and monthly expiry days. On index days (quarterly expiry, Russell,",
        "  MSCI) and when an input is missing (no opening auction before 15:30) the forecast is B2.",
        "",
        "1. Test results",
        format_table(results_table(t, "F", fallback_days=INDEX_DAYS), rename={"RMSE F": "RMSE model"}),
        fallback_line(t),
        "",
        "2. Development check",
        format_table(results_table(d, "F", fallback_days=INDEX_DAYS), rename={"RMSE F": "RMSE model"}),
        fallback_line(d),
        "",
        "3. Baselines on the development period",
        format_table(results_table(dev)),
        "",
        "4. Coefficients (fit on the development period), target log(B2 / actual)",
        coef.to_string(),
    ]
    text = "\n".join(out)
    (config.REPO / "reports").mkdir(exist_ok=True)
    (config.REPO / "reports" / "results.txt").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
