# Volume after 15:30

This project forecasts how many shares of a stock will trade between **15:30 ET and the market close**. The estimate includes regular trading from 15:30 to 15:59 and the closing auction.

The forecast is made at 15:30, using information available no later than **15:29:59**. In the minute-bar data, the 15:29 bar is the last completed bar at that point.

The project is a historical backtest, not a live trading or order-execution system.

## Test result

The final forecast was tested on data from **1 July 2024 to 17 December 2026**. It was more accurate than each of the three reference forecasts:

| Forecast | Weighted log RMSE |
| --- | ---: |
| B2 — 20-day historical baseline | 0.365 |
| B3 — baseline adjusted for recent days | 0.335 |
| B1 — today's volume scaled up | 0.321 |
| **Final forecast** | **0.275** |

That is a 24.6% lower error than B2, 18.0% lower than B3 and 14.5% lower than B1. The test covers 613 trading days and 30,624 stock-days (one observation for one stock on one trading day). Lower RMSE is better; the metric is explained below.

The final forecast uses the intraday model on ordinary days. On a small set of event days, or when the opening auction is missing at the forecast time, it falls back to B3. The figures above include those fallback days.

## How the forecast works

The quantity being forecast is:

`volume after 15:30 = continuous volume from 15:30–15:59 + closing-auction volume`

The project compares four forecasts:

- **B2: historical baseline.** Let `M` be the median daily volume over the previous 20 valid sessions, and `s` the median fraction of daily volume that traded after 15:30 over those same sessions. Then `B2 = M × s`. It uses no data from the current day.
- **B1: today's pace.** `B1 = volume before 15:30 × s / (1 − s)`. It scales today's volume up using the stock's usual ratio of late-day volume to earlier volume. It is a simple benchmark that does use today's data.
- **B3: recent-day adjustment.** This starts with B2 and adjusts both the expected daily volume and the expected after-15:30 share using patterns from the previous 1, 2 and 5 sessions. The daily-volume adjustment also includes the market-wide move on the previous session. B3 still uses no data from the current day.
- **Final forecast: intraday update.** This starts with B3, then uses today's activity in the last 5, 10, 30, 60 and 120 minutes before 15:30, along with the opening auction. A separate linear regression is fitted for each size group: mega, large and mid. The regressions are fitted on non-index days.

For each intraday window, the model compares observed volume with what would normally be expected in that window. The comparison is a *surprise*, calculated as `log(expected volume / observed volume)`. A negative value means the stock traded more than expected.

The model predicts how far B3 is likely to be from the actual volume after 15:30, then applies that adjustment:

`final forecast = B3 × exp(−predicted log error)`

The model does not try to fit separate regressions for quarterly option expiry, Russell reconstitution or MSCI review days. On those days it uses B3 instead. It also uses B3 when an intraday input is missing: no opening-auction print by 15:30, or too few opening prints in the previous 20 sessions to set its usual share. Monthly option-expiry days are tracked separately in the reports, but are not part of this fallback rule.

On quarterly expiry days B1 scores better than B3 (test RMSE 0.976 against 1.070; development 0.825 against 0.932), because the closing auction on those days is far larger than usual and only today's volume reflects it. A separate fallback for each day type was not adopted: the development period has only six quarterly expiry days, so choosing a baseline per day type would be fitted to very few observations and adds rules for little evidence. Using B1, or a dedicated quarterly-expiry adjustment, is a possible extension once more of these days are available.

## Data and sample

The market data comes from the **Alpaca historical market data API**, using the SIP feed. The project downloads split-adjusted one-minute bars and daily bars. It also downloads opening and closing auction prints separately, because minute bars do not isolate the auction volume.

Auction sizes are adjusted for stock splits to match the minute bars. When several venues report a print for the same auction, the project keeps the largest qualifying print for that stock and day rather than adding the prints together; adding them can count the same cross more than once.

The universe contains 50 companies that were S&P 500 members on **31 December 2021**. The project ranks the members by median dollar volume in Q4 2021, then draws a fixed-seed sample from three bands:

- 25 mega-cap stocks, drawn from ranks 1–50
- 15 large-cap stocks, drawn from ranks 101–250
- 10 mid-cap stocks, drawn from ranks 351–500

A company had to have daily bars for at least 98% of sample sessions and still have a bar on the final session to qualify. This keeps the panel usable, but introduces survivorship bias. The selected stocks are listed in `universe.csv`; `universe_report.txt` records the selection.

The sample starts on **3 January 2022**. The included reports run through **17 December 2026**. Half-days, stock-days without a closing-auction print, and rows without a daily bar are excluded.

The development and test periods are kept separate:

| Check | Model fit period | Scoring period |
| --- | --- | --- |
| Development check | 1 Mar 2022 – 31 Dec 2022 | 3 Jan 2023 – 28 Jun 2024 |
| Test | 1 Mar 2022 – 28 Jun 2024 | 1 Jul 2024 – 17 Dec 2026 |

The test period comes after the full development period. Its results are reported separately so they can be read as an out-of-sample check.

## Reading the results

`reports/results.txt` contains the test results, the development check and the fitted coefficients. It breaks the scores down by:

- liquidity group (mega, large and mid)
- day type (normal, monthly option expiry, quarterly expiry, Russell reconstitution and MSCI review)
- the two parts of the target: continuous trading and the closing auction

The error metric is the weighted root mean squared error of `log(forecast / actual)`. Each stock-day is weighted by its 20-day median daily volume multiplied by the previous close, so stocks with more dollar volume count more. Lower values are better. The percentage improvement over a baseline is:

`1 − RMSE(final forecast) / RMSE(baseline)`

Rows marked with `*` have fewer than 10 days, so those breakdowns should be treated cautiously. Rows marked `[B3]` use the B3 fallback rather than the intraday model.

Other reports:

- `reports/dev_check.txt` — the development check without the final test results.
- `reports/data_checks.txt` — checks on coverage, auction prints, volume totals, exclusions and day types.

## Running the project

The project was tested on Python 3.13. You need Alpaca API credentials with access to the SIP feed. Raw and processed market data is stored in `~/vol_data`, outside the repository.

Install the dependencies and add your credentials to `.env`:

```bash
pip install -r requirements.txt
cp .env.example .env
# Add APCA_API_KEY_ID and APCA_API_SECRET_KEY to .env
```

Download the data:

```bash
python -m src.fetch_universe
python -m src.fetch_bars
python -m src.fetch_auctions auctions
python -m src.fetch_auctions splits
```

Build the stock-day panel, run the data checks and generate the results:

```bash
make panel
make checks
make results
```

Run `make panel` after the downloads and before the checks or model runs. `make results` builds the baselines, fits the model, scores the test period and writes `reports/results.txt`.

For the development check only, run:

```bash
make dev
```

This writes `reports/dev_check.txt` and does not score the final test period. To print the saved full report again without refitting, run `make report`.

## Project layout

| File | Purpose |
| --- | --- |
| `config.py` | Dates, universe bands, API settings and data paths |
| `src/alpaca_client.py` | Alpaca API client: keys, rate limit, retries and pagination |
| `src/common.py` | Trading calendar, time-zone and trade-condition helpers |
| `src/fetch_universe.py` | Selects the 50 stocks and writes `universe.csv` |
| `src/fetch_bars.py` | Downloads one-minute SIP bars |
| `src/fetch_auctions.py` | Downloads auction prints and split factors |
| `src/build_panel.py` | Builds one row per stock-day and calculates trailing statistics |
| `src/daytypes.py` | Labels option-expiry and index-event days |
| `src/baselines.py` | Calculates B1 and B2 |
| `src/prior_day.py` | Builds B3 from earlier sessions |
| `src/model.py` | Fits and applies the intraday model |
| `src/fallback.py` | Applies the B3 fallback rule |
| `src/run_test.py` | Scores the held-out test period |
| `src/metrics.py`, `src/report.py` | Calculates scores and writes the reports |
| `src/checks.py` | Runs the data checks |
