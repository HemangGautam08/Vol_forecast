"""Fallback rule: the final forecast is B3 (src/prior_day.py) instead of the model
  F1  on index days (quarterly expiry, Russell, MSCI): too few of them to fit a model, and their
      closing auction share is two to three times a normal day's (reports/data_checks.txt,
      section 6);
  F2  when a model input is missing: no opening auction before 15:30, or fewer than 15 opening
      prints in the previous 20 days, so the usual opening share is unknown.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.model import BASE, FEATURES, INDEX_DAYS


def apply_fallback(p):
    """Add the final forecast F, its continuous and auction parts, and fallback_reason.

    Expects M from model.apply_forecast, which already equals B3 where the model gave no
    prediction, and the FEATURES columns. Records why B3 was used and splits F into continuous
    and auction parts in B3's proportions. Used by run_test.py and report.py."""
    p = p.copy()
    reason = pd.Series(pd.NA, index=p.index, dtype="object")
    index_day = p["day_type"].isin(INDEX_DAYS)
    reason[index_day] = "F1 index day"
    reason[~index_day & p[FEATURES].isna().any(axis=1)] = "F2 missing input"
    p["fallback_reason"] = reason
    p["F"] = np.where(reason.notna(), p[BASE], p["M"])
    p["F_cont"] = p["F"] * p[f"{BASE}_cont"] / p[BASE]
    p["F_auc"] = p["F"] * p[f"{BASE}_auc"] / p[BASE]
    return p
