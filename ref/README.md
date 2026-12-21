# Reference files

`sp500_members_2021-12-31.csv`: S&P 500 members on 31 Dec 2021 (505 tickers, the list in force after the 20 Dec 2021 change; the next change was 10 Jan 2022).

Source: `S&P 500 Historical Components & Changes (Updated).csv` from github.com/fja05680/sp500 (MIT licence), repo state of 7 Sep 2026. We read the list directly from this file: it holds one row per date with the full membership, and we took the last row dated on or before 31 Dec 2021 (20 Dec 2021). We did not rebuild it from changes. (The repo's own author compiled the file from Wikipedia, so its accuracy depends on that source.)

Tickers are as they were in Dec 2021 (for example FB, not META). The fetch code passes `asof=2021-12-31` to Alpaca so each ticker is followed through later renames.
