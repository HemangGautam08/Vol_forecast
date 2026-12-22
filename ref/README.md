# Reference files

`sp500_members_2021-12-31.csv`: S&P 500 members on 31 Dec 2021 (505 tickers, the list in force after the 20 Dec 2021 change; the next change was 10 Jan 2022).

Source: [`S&P 500 Historical Components & Changes (Updated).csv`](https://github.com/fja05680/sp500/blob/a2430f2af0c79ddf0748e91de11bdeb1616ab5a7/S%26P%20500%20Historical%20Components%20%26%20Changes%20%28Updated%29.csv) from the fja05680/sp500 repository on GitHub (MIT licence), in the version of 7 Sep 2026. The file has one row per date with the full membership. We took the last row dated on or before 31 Dec 2021, which is 20 Dec 2021, and changed nothing in it. The repository renamed its files in December 2026, so the link points to the version we used. The 20 Dec 2021 row in the current file (`S&P 500 Historical Components.csv`) has the same 505 tickers.

Tickers are as they were in Dec 2021 (for example FB, not META). The fetch code passes `asof=2021-12-31` to Alpaca so each ticker is followed through later renames.

## Index event dates

The Russell and MSCI dates hard-coded in `src/daytypes.py` come from the index providers' announcements.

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

**Russell.** FTSE Russell publishes a schedule for each reconstitution. The changes take effect after the US close on the date listed.

| Reconstitution | Effective after close | Source |
| --- | --- | --- |
| June 2022 | 2022-06-24 | [FTSE Russell 2022 schedule](https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2022/ftse-russell-announces-2022-russell-us-indexes-reconstitution-schedule) |
| June 2023 | 2023-06-23 | [FTSE Russell 2023 schedule](https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2023/ftse-russell-announces-2023-russell-us-indexes-reconstitution-schedule) |
| June 2024 | 2024-06-28 | [FTSE Russell 2024 schedule](https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2024/russell-reconstitution-2024-schedule) |
| June 2025 | 2025-06-27 | [FTSE Russell 2025 schedule](https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2025/ftse-russell-announces-2025-us-indexes-reconstitution-schedule) |
| June 2026 | 2026-06-26 | [FTSE Russell 2026 schedule](https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2026/russell-reconstitution-2026-schedule) |
| December 2026 | 2026-12-11 | [FTSE Russell December 2026 schedule](https://www.lseg.com/en/media-centre/press-releases/ftse-russell/2026/ftse-russell-announces-december-2026-russell-us-indexes-reconstitution-schedule) |

## Transaction costs

These are the sources for the constants in `src/costs.py`.

**Market impact.** R. Almgren, C. Thum, E. Hauptmann and H. Li, [Direct Estimation of Equity Market Impact](https://www.cis.upenn.edu/~mkearns/finread/costestim.pdf), 10 May 2005. The temporary impact fit is in section 4.3, with coefficient η = 0.142 ± 0.0062 and exponent β = 0.600 ± 0.038. The data are Citigroup US equity orders from December 2001 to June 2003. Market-on-close, market-on-open and VWAP orders were excluded.

**SEC Section 31 fee**, charged on the value of sales:

| From | Rate per $1 million | Source |
| --- | ---: | --- |
| 2024-05-22 | $27.80 | [SEC Fee Rate Advisory #2 for fiscal year 2024](https://www.sec.gov/rules-regulations/fee-rate-advisories/2024-2) |
| 2025-05-14 | $0.00 | [SEC fee rate advisory for fiscal year 2025](https://www.sec.gov/rules-regulations/fee-rate-advisories/2025-2) |
| 2026-04-04 | $20.60 | [SEC fee rate advisory for fiscal year 2026](https://www.sec.gov/rules-regulations/fee-rate-advisories/2026-2) |

**FINRA Trading Activity Fee**, charged per share sold:

| Period | Rate per share | Maximum per trade | Source |
| --- | ---: | ---: | --- |
| 2024 and 2025 | $0.000166 | $8.30 | [Federal Register, 89 FR 93709](https://www.federalregister.gov/documents/2024/11/27/2024-27764/self-regulatory-organizations-financial-industry-regulatory-authority-inc-notice-of-filing-and), Trading Activity Fee table |
| January to September 2026 | $0.000195 | $9.79 | [FINRA fee adjustment schedule](https://www.finra.org/rules-guidance/rule-filings/sr-finra-2024-019/fee-adjustment-schedule) |
| October to December 2026 | $0.00 | | [FINRA filing SR-FINRA-2026-021](https://www.finra.org/rules-guidance/rule-filings/sr-finra-2026-021), a three-month pause |

**Commission.** [Interactive Brokers, US stock commissions](https://www.interactivebrokers.com/en/pricing/commissions-stocks.php). IBKR Pro Fixed is $0.005 per share. IBKR Pro Tiered runs from $0.0035 down to $0.0005 per share above 100 million shares a month, with exchange and clearing fees on top. These are published prices from one broker, used as an example.
