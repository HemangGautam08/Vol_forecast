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

On quarterly expiry days B1 scores better than B3 (test RMSE 0.976 against 1.070; development 0.825 against 0.932), because the closing auction on those days is far larger than usual and only today's volume reflects it. A separate fallback for each day type was not adopted: the development period has only ten quarterly expiry days, so choosing a baseline per day type would be fitted to very few observations and adds rules for little evidence. Using B1, or a dedicated quarterly-expiry adjustment, is a possible extension once more of these days are available.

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

The error metric is the weighted root mean squared error of `log(forecast / actual)`. Each stock-day is weighted by USDMDV, its 20-day median daily volume multiplied by the previous close, so stocks with more dollar volume count more. Lower values are better. The percentage improvement over a baseline is:

`1 − RMSE(final forecast) / RMSE(baseline)`

Rows marked with `*` have fewer than 10 days, so those breakdowns should be treated cautiously. Rows marked `[B3]` use the B3 fallback rather than the intraday model.

Other reports:

- `reports/dev_check.txt` — the development check without the final test results.
- `reports/data_checks.txt` — checks on coverage, auction prints, volume totals, exclusions and day types.
- `reports/costs.txt` — what each forecast's error costs a trader who sizes an order from it (see below).

## Transaction costs

This project doesn't trade, so costs don't change the forecast error. They matter to someone who uses the forecast. `src/costs.py` takes a trader who wants a fixed share of the volume after 15:30 and sets the order at 15:30 to that share of the forecast. If the forecast is too high, the order is too big for the market and moves the price more. If it is too low, some of the order never gets traded.

### Order size

Order divided by target is the same as forecast divided by actual volume, so this table holds for any target share.

| Forecast | Order above 1.5× target | Order above 2× target | Shortfall | Excess | Ordered / target |
| --- | ---: | ---: | ---: | ---: | ---: |
| B2 | 8.7% | 0.9% | 19.7% | 9.2% | 89.5% |
| B3 | 6.9% | 0.5% | 17.4% | 9.3% | 91.9% |
| B1 | 8.5% | 1.7% | 14.9% | 12.5% | 97.6% |
| Final forecast | 3.0% | 0.1% | 13.8% | 7.7% | 93.9% |
| Perfect forecast | 0.0% | 0.0% | 0.0% | 0.0% | 100.0% |

The first two columns count stock-days. The other three are shares of the target in dollars. Shortfall is the part left untraded because the forecast was too low, and excess is the part ordered above the target because it was too high, so ordered / target = 100% − shortfall + excess. B1 gets closest to 100% only because its misses in the two directions cancel. The final forecast has the smallest shortfall and the smallest excess.

These three columns are weighted by the actual dollar volume after 15:30 (shares × previous close), because costs are paid on the dollars traded. The forecast error uses USDMDV instead, which is known before the day. The choice matters: actual volume gives more weight to days that turned out busy, when forecasts are usually too low. With USDMDV weights the shortfall would be 8.6% for the final forecast and 11.7% for B2.

Results differ by day type (full table in `reports/costs.txt`). On normal days the final forecast has a shortfall of 9.4%, against 15.3% for B2. On monthly expiry days it is 12.6% against 24.0%, but orders above 1.5× the target are about as common as with B2 (6.4% and 6.2% of stock-days). All the forecasts are far too low on quarterly expiry, Russell and MSCI days. The final forecast misses 50% to 67% of the target on those days, and B1 beats it on quarterly expiry (61.9% against 67.4%).

### Market impact

Impact per share is estimated as `0.142 × daily volatility × participation^0.6`, the temporary impact formula from Almgren et al. (2005). Daily volatility is the standard deviation of the previous 20 daily log returns. These are the costs at a 10% target, in bps of dollars traded:

| Forecast | As ordered | Same total dollars |
| --- | ---: | ---: |
| B2 | 8.94 | 9.55 |
| B3 | 9.08 | 9.55 |
| B1 | 9.40 | 9.54 |
| Final forecast | 8.93 | 9.28 |
| Perfect forecast | 8.80 | 8.80 |

B2 looks as cheap as the final forecast in the first column because it orders 10.5% less than the target, and smaller orders cost less per share. The second column scales each forecast by one constant so they all trade the same total. The final forecast is then about 0.27 bps cheaper than B2, which is a small saving. The scaling needs the actual volumes, so a trader could not do it at 15:30. It is only used to compare the forecasts.

### Fees

A sell order pays on average 0.15 bps to the SEC and 0.01 bps to FINRA over the test period, plus 0.04 to 0.37 bps in commission. SEC and FINRA fees use the rate in force on each day. In bps, fees depend on the date and the share price, so they are the same for every forecast.

### Limitations

- The impact formula was fitted to Citigroup's US equity orders from 2001 to 2003, and market-on-close orders were left out. The volume forecast here includes the closing auction, so the bps figures are only a rough guide.

Sources for the formula, fee rates and commissions are in [`ref/README.md`](ref/README.md).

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

Run `make panel` after the downloads and before the checks or model runs. `make results` builds the baselines, fits the model, scores the test period and writes `reports/results.txt` and `reports/costs.txt`.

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
| `src/costs.py` | Order size, market impact and fees for an order sized from each forecast |
