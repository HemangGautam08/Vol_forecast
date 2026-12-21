# Reference files

`sp500_members_2021-12-31.csv`: S&P 500 members on 31 Dec 2021 (505 tickers, the list in force after the 20 Dec 2021 change; the next change was 10 Jan 2022).

Source: `S&P 500 Historical Components & Changes (Updated).csv` from github.com/fja05680/sp500 (MIT licence), repo state of 7 Sep 2026. We read the list directly from this file: it holds one row per date with the full membership, and we took the last row dated on or before 31 Dec 2021 (20 Dec 2021). We did not rebuild it from changes. (The repo's own author compiled the file from Wikipedia, so its accuracy depends on that source.)

Tickers are as they were in Dec 2021 (for example FB, not META). The fetch code passes `asof=2021-12-31` to Alpaca so each ticker is followed through later renames.

## Index event dates

The Russell and MSCI dates hard-coded in `src/daytypes.py` come from the index providers' announcements. Every MSCI date and both 2026 Russell dates were checked against the linked source.

**MSCI.** Each review's results announcement (MSCI press release via Business Wire) states "All changes will be implemented as of the close of" the date listed.

| Review | Effective at close | Source |
| --- | --- | --- |
| Feb 2022 | 2022-02-28 | [MSCI Equity Indexes February 2022 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2022-2-9-msci-equity-indexes-february-2022-index-review) |
| May 2022 | 2022-05-31 | [MSCI Equity Indexes May 2022 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2022-5-12-msci-equity-indexes-may-2022-index-review) |
| Aug 2022 | 2022-08-31 | [MSCI Equity Indexes August 2022 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2022-8-11-msci-equity-indexes-august-2022-index-review) |
| Nov 2022 | 2022-11-30 | [MSCI Equity Indexes November 2022 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2022-11-10-msci-equity-indexes-november-2022-index-review) |
| Feb 2023 | 2023-02-28 | [MSCI Equity Indexes February 2023 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2023-2-9-msci-equity-indexes-february-2023-index-review) |
| May 2023 | 2023-05-31 | [MSCI Equity Indexes May 2023 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2023-5-11-msci-equity-indexes-may-2023-index-review) |
| Aug 2023 | 2023-08-31 | [MSCI Equity Indexes August 2023 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2023-8-10-msci-equity-indexes-august-2023-index-review) |
| Nov 2023 | 2023-11-30 | [MSCI Equity Indexes November 2023 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2023-11-14-msci-equity-indexes-november-2023-index-review) |
| Feb 2024 | 2024-02-29 | [MSCI Equity Indexes February 2024 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2024-2-12-msci-equity-indexes-february-2024-index-review) |
| May 2024 | 2024-05-31 | [MSCI Equity Indexes May 2024 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2024-5-14-msci-equity-indexes-may-2024-index-review) |
| Aug 2024 | 2024-08-30 | [MSCI Equity Indexes August 2024 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2024-8-12-msci-equity-indexes-august-2024-index-review) |
| Nov 2024 | 2024-11-25 | [MSCI Equity Indexes November 2024 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2024-11-6-msci-equity-indexes-november-2024-index-review) |
| Feb 2025 | 2025-02-28 | [MSCI Equity Indexes February 2025 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2025-2-11-msci-equity-indexes-february-2025-index-review) |
| May 2025 | 2025-05-30 | [MSCI Equity Indexes May 2025 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2025-5-13-msci-equity-indexes-may-2025-index-review) |
| Aug 2025 | 2025-08-26 | [MSCI Equity Indexes August 2025 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2025-8-7-msci-equity-indexes-august-2025-index-review) |
| Nov 2025 | 2025-11-24 | [MSCI Equity Indexes November 2025 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2025-11-6-msci-equity-indexes-november-2025-index-review) |
| Feb 2026 | 2026-02-27 | [MSCI Equity Indexes February 2026 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2026-2-11-msci-equity-indexes-february-2026-index-review) |
| May 2026 | 2026-05-29 | [MSCI Equity Indexes May 2026 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2026-5-12-msci-equity-indexes-may-2026-index-review) |
| Aug 2026 | 2026-08-31 | [MSCI Equity Indexes August 2026 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2026-8-12-msci-equity-indexes-august-2026-index-review) |
| Nov 2026 | 2026-11-30 | [MSCI Equity Indexes November 2026 Index Review](https://markets.financialcontent.com/ms.intelvalue/article/bizwire-2026-11-11-msci-equity-indexes-november-2026-index-review) |

**Russell.** June reconstitutions take effect after the close on the fourth Friday of June: 2022-06-24, 2023-06-23, 2024-06-28, 2025-06-27 ([Russell reconstitution calendar](https://www.lseg.com/en/ftse-russell/russell-reconstitution)). 2026 dates:

| Reconstitution | Effective after close | Source |
| --- | --- | --- |
| June 2026 | 2026-06-26 | [FTSE Russell 2026 schedule](https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2026/russell-reconstitution-2026-schedule) |
| December 2026 (first semi-annual) | 2026-12-11 | [FTSE Russell December 2026 schedule](https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2026/ftse-russell-announces-december-2026-russell-us-indexes-reconstitution-schedule) |
