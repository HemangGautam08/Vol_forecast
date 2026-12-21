"""Calendar, time-zone and trade-condition helpers shared by the fetch scripts and build_panel."""
import pandas as pd
import pandas_market_calendars as mcal

import config


def sessions(start, end):
    """NYSE trading dates between start and end, inclusive, as tz-naive dates."""
    cal = mcal.get_calendar("XNYS")
    return pd.DatetimeIndex(cal.valid_days(start, end).tz_localize(None).normalize())


def last_finished_session():
    """Latest session whose bars are complete. The free plan does not serve the most recent
    15 minutes, so a session only counts once it closed at least 30 minutes ago."""
    now = pd.Timestamp.now(tz=config.TZ)
    today = now.tz_localize(None).normalize()
    days = sessions(config.UNIVERSE_RANK_START, config.SAMPLE_END)
    days = days[days <= today]
    if days[-1] == today and now.hour * 60 + now.minute < 16 * 60 + 30:
        days = days[:-1]
    return days[-1]


def safe_end():
    """End time for daily-bar and auction requests: the day after the last finished session, but
    never later than 20 minutes ago. A bare date means all of that day, which the free plan refuses
    while the day is still running."""
    end = min(last_finished_session() + pd.Timedelta(days=1),
              pd.Timestamp.now(tz="UTC").tz_localize(None) - pd.Timedelta(minutes=20))
    return end.strftime("%Y-%m-%dT%H:%M:%SZ")


def ny_to_utc(day, hhmm):
    """'2024-03-08', '09:30' in New York time -> RFC3339 UTC string for the API."""
    ts = pd.Timestamp(f"{pd.Timestamp(day).date()} {hhmm}").tz_localize(config.TZ).tz_convert("UTC")
    return ts.strftime("%Y-%m-%dT%H:%M:%SZ")


def utc_to_ny_naive(series):
    """API timestamps (UTC strings) -> New York wall-clock time without tz."""
    # ISO8601: trade times come both with and without fractional seconds
    return pd.to_datetime(series, utc=True, format="ISO8601").dt.tz_convert(config.TZ).dt.tz_localize(None)


def has_condition(conditions, cond):
    """True where the comma-separated condition string contains cond as a whole code, so '6'
    does not match a longer code that contains it."""
    return conditions.fillna("").str.split(",").apply(lambda cs: cond in cs)
