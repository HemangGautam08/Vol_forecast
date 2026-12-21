# Volume from 15:30 to the close

Forecast of each stock's volume from 15:30 to the close (continuous trading plus the closing auction) for 50 US stocks, using only data available at 15:30.

## Data and periods

- Source: Alpaca historical market data API, SIP feed, split-adjusted. Minute bars, daily bars and the auctions endpoint.
- Universe: 50 S&P 500 members as of 31 Dec 2021, drawn with a fixed seed from three liquidity bands (25 mega, 15 large, 10 mid). See `universe.csv` and `universe_report.txt`.
- Sample: 3 Jan 2022 to 17 Dec 2026. Half days and stock-days with no closing auction print are excluded.
- Development: 1 Mar 2022 to 28 Jun 2024. Test: 1 Jul 2024 to 17 Dec 2026.

## Method

- Baselines. `s` is the stock's median share of daily volume after 15:30 over the previous 20 days.
  - B2 = s x 20-day median daily volume. Uses nothing from today.
  - B1 = volume to 15:30 x s / (1 - s). Scales today's volume at the usual pace.
- Model. OLS per size bucket of log(B2 / actual) on the surprise, log(expected / actual), over the last 5, 10, 30, 60 and 120 minutes before 15:30 and at the opening auction. Surprises are clipped to +/-3. Forecast = B2 x exp(-prediction).
- Fallback. B2 is used on quarterly expiry, Russell and MSCI days, and when no opening auction printed before 15:30.
- Metric. RMSE of log(forecast / actual), each stock-day weighted by its 20-day median dollar volume. Reported overall, by size bucket, by day type, and for the continuous and auction parts (the forecast total split in B2's proportions).

Results are in `reports/results.txt`; data checks are in `reports/data_checks.txt`.

## Running it

Developed on Python 3.13. Data is written to `~/vol_data`, outside the repo.

```
pip install -r requirements.txt
cp .env.example .env                    # add your Alpaca API key and secret

python -m src.fetch_universe            # daily bars for candidates, writes universe.csv
python -m src.fetch_bars                # 1-minute bars, one file per month
python -m src.fetch_auctions auctions   # opening and closing auction prints
python -m src.fetch_auctions splits     # split factors for the auction sizes

make panel                              # stock-day panel
make checks                             # reports/data_checks.txt
make results                            # baselines, model, test run, reports/results.txt
```

The downloads stay under the free plan's rate limit. `fetch_bars` resumes where it stopped if interrupted.

## Layout

```
config.py              dates, universe bands, seed, API settings
src/fetch_*.py         downloads from Alpaca
src/build_panel.py     one row per stock-day, trailing 20-day statistics
src/daytypes.py        option expiry, quarterly, Russell and MSCI days
src/baselines.py       B1 and B2
src/model.py           features, fit, development check
src/fallback.py        when B2 replaces the model
src/run_test.py        test period
src/metrics.py         weighted log RMSE and results tables
src/report.py          prints and saves reports/results.txt
src/checks.py          data checks
```
