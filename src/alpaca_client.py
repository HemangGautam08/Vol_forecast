"""Client for Alpaca's market data API: API keys, rate limit, retries and pagination."""
import os
import time
from collections import deque

import requests
from dotenv import load_dotenv

import config

load_dotenv(config.REPO / ".env")


class Alpaca:
    """HTTP session with the API keys set. n_calls counts answered requests for progress output."""

    def __init__(self):
        key = os.environ.get("APCA_API_KEY_ID")
        secret = os.environ.get("APCA_API_SECRET_KEY")
        if not key or not secret:
            raise SystemExit("Missing APCA_API_KEY_ID / APCA_API_SECRET_KEY in .env")
        self.s = requests.Session()
        self.s.headers.update({"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret})
        self.calls = deque()  # start times of recent calls, for the per-minute limit
        self.n_calls = 0

    def _wait_for_slot(self):
        """Sleep until fewer than MAX_CALLS_PER_MIN calls started in the last 60 seconds, then
        record this call."""
        while len(self.calls) >= config.MAX_CALLS_PER_MIN:
            age = time.monotonic() - self.calls[0]
            if age >= 60:
                self.calls.popleft()
            else:
                time.sleep(60 - age + 0.1)
        self.calls.append(time.monotonic())

    def get(self, path, params):
        """One GET, retried on rate limits (429), server errors (5xx) and network errors.

        Waits 1, 2, 4 ... seconds between tries, capped at 120, so a temporary network outage does
        not end a long download. Any other HTTP error raises at once.
        """
        for attempt in range(10):
            self._wait_for_slot()
            wait = min(2 ** attempt, 120)
            try:
                r = self.s.get(f"{config.ALPACA_DATA_URL}{path}", params=params, timeout=60)
            except requests.exceptions.RequestException as e:
                print(f"  network error ({type(e).__name__}), retrying in {wait}s")
                time.sleep(wait)
                continue
            self.n_calls += 1
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(wait)
                continue
            raise RuntimeError(f"{r.status_code} {r.text[:300]} for {path} {params}")
        raise RuntimeError(f"gave up after retries: {path} {params}")

    def get_all(self, path, params, key):
        """All pages of a multi-symbol endpoint, following next_page_token.

        key is the response field that holds the data ("bars", "auctions"). Returns
        {symbol: [records]} with the pages joined.
        """
        out = {}
        params = dict(params)
        while True:
            js = self.get(path, params)
            for sym, rows in (js.get(key) or {}).items():
                out.setdefault(sym, []).extend(rows)
            token = js.get("next_page_token")
            if not token:
                return out
            params["page_token"] = token

    def bars(self, symbols, timeframe, start, end, adjustment=config.ADJUSTMENT):
        """Bars for several symbols, all pages. Feed and as-of date come from config so every
        download uses the same settings. fetch_auctions.fetch_splits also requests
        adjustment="raw" to derive the split factors."""
        params = {
            "symbols": ",".join(symbols),
            "timeframe": timeframe,
            "start": start,
            "end": end,
            "feed": config.FEED,
            "adjustment": adjustment,
            "asof": config.ASOF,
            "limit": 10000,
            "sort": "asc",
        }
        return self.get_all("/stocks/bars", params, "bars")
