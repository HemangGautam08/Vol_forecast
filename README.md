# Volume from 15:30 to the close

Forecast of each stock's volume from 15:30 to the close (continuous trading plus the closing auction) for 50 US stocks, using only data available at 15:30.

## Data and periods

- Source: Alpaca historical market data API, SIP feed, split-adjusted. Minute bars, daily bars and the auctions endpoint.
- Universe: 50 S&P 500 members as of 31 Dec 2021, drawn with a fixed seed from three liquidity bands (25 mega, 15 large, 10 mid). See `universe.csv` and `universe_report.txt`. Names had to trade through the whole sample, which adds a small survivorship bias.
- Sample: 3 Jan 2022 to 17 Dec 2026. Half days and stock-days with no closing auction print are excluded.
- Development: 1 Mar 2022 to 28 Jun 2024. Test: 1 Jul 2024 to 17 Dec 2026.

## Method

- Baselines. `s` is the stock's median share of daily volume after 15:30 over the previous 20 days.
  - B2 = s x 20-day median daily volume. Uses nothing from today. This is the headline baseline.
  - B1 = volume to 15:30 x s / (1 - s). Scales today's volume at the usual pace.
- B3, the forecast before the open. B2's two medians, daily volume and the share after 15:30, are each adjusted with the surprises of the last 1, 2 and 5 days (plus the market-wide surprise of the previous day for daily volume). OLS per size bucket; uses nothing from today. Past index days enter these lags with their normal volume and share instead of the spike.
- Model. OLS per size bucket of log(B3 / actual) on the surprise, log(expected / actual), over the last 5, 10, 30, 60 and 120 minutes before 15:30 and at the opening auction, with expected volume taken from B3's daily volume estimate. Surprises are clipped to +/-3. Forecast = B3 x exp(-prediction).
- Fallback. B3 is used on quarterly expiry, Russell and MSCI days, and when no opening auction printed before 15:30.
- Metric. RMSE of log(forecast / actual), each stock-day weighted by its 20-day median daily volume times the previous close. Reported against B2, B3 and B1, overall, by size bucket, by day type, and for the continuous and auction parts (the forecast total split in B3's proportions).

Results are in `reports/results.txt`, the development check alone in `reports/dev_check.txt`, and data checks in `reports/data_checks.txt`.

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
make dev                                # development check only, reports/dev_check.txt
```

The downloads stay under the free plan's rate limit. `fetch_bars` resumes where it stopped if interrupted.

## Layout

```
config.py              dates, universe bands, seed, API settings
src/fetch_*.py         downloads from Alpaca
src/build_panel.py     one row per stock-day, trailing 20-day statistics
src/daytypes.py        option expiry, quarterly, Russell and MSCI days
src/baselines.py       B1 and B2
src/prior_day.py       B3: daily volume and share after 15:30 from earlier days
src/model.py           features, fit, development check
src/fallback.py        when B3 replaces the model
src/run_test.py        test period
src/metrics.py         weighted log RMSE and results tables
src/report.py          prints and saves reports/results.txt
src/checks.py          data checks
```
