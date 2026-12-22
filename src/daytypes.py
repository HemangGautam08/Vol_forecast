"""Label each session with one day type: normal, monthly option expiry, quarterly expiry,
Russell reconstitution or MSCI review. Priority when dates collide:
quarterly > russell > msci > monthly_opex. Half days are labelled separately and dropped later.
"""
import sys
from pathlib import Path

import pandas as pd
import pandas_market_calendars as mcal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config

# Russell reconstitution: effective after the close on these days.
# June: the fourth Friday of June in every sample year, plus the December 2026 reconstitution.
RUSSELL = ["2022-06-24", "2023-06-23", "2024-06-28", "2025-06-27", "2026-06-26", "2026-12-11"]

# MSCI index reviews: the day at whose close the changes are implemented, as announced by MSCI
# for each review.
MSCI = ["2022-02-28", "2022-05-31", "2022-08-31", "2022-11-30",
        "2023-02-28", "2023-05-31", "2023-08-31", "2023-11-30",
        "2024-02-29", "2024-05-31", "2024-08-30", "2024-11-25",
        "2025-02-28", "2025-05-30", "2025-08-26", "2025-11-24",
        "2026-02-27", "2026-05-29", "2026-08-31", "2026-11-30"]


def day_types(start=config.SAMPLE_START, end=config.SAMPLE_END):
    """One row per NYSE session with its day_type and a half_day flag. Option expiry and
    quarterly dates follow fixed calendar rules; Russell and MSCI dates come from the lists above.
    All of these dates are published in advance, so using them at 15:30 is not look-ahead."""
    cal = mcal.get_calendar("XNYS")
    sched = cal.schedule(start, end)
    close_ny = sched["market_close"].dt.tz_convert(config.TZ)
    days = pd.DatetimeIndex(sched.index).normalize()
    out = pd.DataFrame({"date": days, "half_day": (close_ny.dt.hour < 16).to_numpy()})
    out["day_type"] = "normal"

    # monthly option expiry: third Friday, or the session before it if that Friday is a holiday
    opex = []
    for m in pd.period_range(start, end, freq="M"):
        fridays = pd.date_range(m.start_time, m.end_time, freq="W-FRI")
        third = fridays[2]
        on_or_before = days[days <= third]
        if len(on_or_before):
            opex.append(on_or_before[-1])
    opex = pd.DatetimeIndex(opex)
    quarterly = opex[opex.month.isin([3, 6, 9, 12])]

    msci = pd.to_datetime(MSCI)
    russell = pd.to_datetime(RUSSELL)
    for label, dates in [("monthly_opex", opex), ("msci", msci),
                         ("russell", russell), ("quarterly", quarterly)]:  # later labels overwrite earlier ones
        out.loc[out["date"].isin(dates), "day_type"] = label
    out.loc[out["half_day"], "day_type"] = "half_day"

    # Russell and MSCI dates are hard-coded: raise an error if one is not a trading day
    for name, dates in [("russell", russell), ("msci", msci)]:
        missing = dates[(dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end)) & ~dates.isin(days)]
        if len(missing):
            raise ValueError(f"{name} dates that are not sessions: {list(missing.date)}")
    return out


if __name__ == "__main__":
    dt = day_types()
    dt["period"] = "dev"
    dt.loc[dt["date"] < config.DEV_START, "period"] = "warmup"
    dt.loc[dt["date"] >= config.TEST_START, "period"] = "test"
    print(dt[dt["day_type"] != "normal"].to_string(index=False))
    print()
    print(dt.pivot_table(index="day_type", columns="period", values="date", aggfunc="count", fill_value=0))
