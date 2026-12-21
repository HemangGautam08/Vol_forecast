"""Project settings: paths, data source, sample dates and universe."""
from pathlib import Path

# Paths. Downloaded and processed data live in ~/vol_data, outside the repo.
REPO = Path(__file__).resolve().parent
DATA = Path.home() / "vol_data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
REF = REPO / "ref"

# Alpaca market data API
ALPACA_DATA_URL = "https://data.alpaca.markets/v2"
FEED = "sip"                 # full consolidated tape
ADJUSTMENT = "split"         # split-adjusted prices and volumes
ASOF = "2021-12-31"          # symbols are read as of this date, so a renamed company keeps its ticker from that date
MAX_CALLS_PER_MIN = 180      # free plan allows 200; keep a margin

# Sample and the development / test split (all dates inclusive)
SAMPLE_START = "2022-01-03"
SAMPLE_END = "2026-12-18"
DEV_START, DEV_END = "2022-03-01", "2024-06-28"
TEST_START, TEST_END = "2024-07-01", "2026-12-18"

# Universe
UNIVERSE_RANK_START = "2021-10-01"   # ranking window, before the sample
UNIVERSE_RANK_END = "2021-12-31"
BANDS = {                            # rank range (inclusive) by median dollar volume -> names drawn
    "mega": ((1, 50), 25),
    "large": ((101, 250), 15),
    "mid": ((351, 500), 10),
}
SEED = 20261218                      # seed for the draw within each band, so the universe can be rebuilt
# Share classes of the same company: when both are members, only the more liquid class is kept.
DUAL_CLASS = [("GOOG", "GOOGL"), ("FOX", "FOXA"), ("NWS", "NWSA"),
              ("DISCA", "DISCK"), ("UA", "UAA")]
# A name must have bars on at least this share of sessions in the sample to count as surviving.
MIN_SESSION_COVERAGE = 0.98

# Session
TZ = "America/New_York"
