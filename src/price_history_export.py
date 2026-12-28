"""TEMPORARY: price-history CSV export. Backs the "Price History" tab.

To remove the feature: delete this file, src/gui_pyqt/history_export_tab.py and
tests/test_price_history_export.py, then remove the HistoryExportTab lines in
src/gui_pyqt/main_window.py.

Read-only (market data only, no orders). Uses the shared, already-authenticated SchwabClient.

Three timeframes, each fetched at the maximum depth Schwab serves (a rolling retention limit,
so chunked requests can't reach further back; probed 2026-12-28):
  daily - about 20 years of daily candles
  1min  - about 47 days (roughly 33 trading days)
  5min  - about 259 days (roughly 8.5 months)
The tab's "Intra-day" checkbox means 1min and 5min together (see timeframes_for).
Regular market hours only. Daily candles are split-adjusted.
"""
import csv
import json
import re
from datetime import datetime, timedelta, timezone

import pytz

from src.schwab_client import Schwab401Error

CSV_HEADER = ["Date", "Open", "High", "Low", "Close", "Volume"]
DAILY = "daily"
MIN_1 = "1min"
MIN_5 = "5min"
BAR_MINUTES = {MIN_1: 1, MIN_5: 5}
MAX_SYMBOLS = 40     # up to 3 requests per symbol = 120; run one at a time (~0.6s each, ~100/min), under Schwab's ~120/min

_SYMBOL_RE = re.compile(r"^[A-Z0-9.\-]{1,10}$")
_SPLIT_RE = re.compile(r"[\s,;]+")
_EASTERN = pytz.timezone("America/New_York")


def parse_symbols(text: str):
    """Split free text on spaces, commas, semicolons and newlines.

    Returns (symbols, invalid): upper-cased, de-duplicated (order kept) valid tickers,
    and the entries that can't be tickers.
    """
    symbols, invalid = [], []
    for token in _SPLIT_RE.split(text or ""):
        token = token.strip().upper()
        if not token:
            continue
        if not _SYMBOL_RE.match(token):
            if token not in invalid:
                invalid.append(token)
        elif token not in symbols:
            symbols.append(token)
    return symbols, invalid


def timeframes_for(daily: bool, intraday: bool) -> list:
    """Timeframes to fetch for the tab's two checkboxes; Intra-day means both 1 and 5 minute."""
    return ([DAILY] if daily else []) + ([MIN_1, MIN_5] if intraday else [])


def default_filename(symbol: str, timeframe: str, today=None) -> str:
    label = "daily" if timeframe == DAILY else f"intraday_{timeframe}"
    stamp = (today or datetime.now()).strftime("%Y-%m-%d")
    return f"{symbol}_{label}_{stamp}.csv"


def fetch_candles(schwab_client, symbol: str, timeframe: str) -> list:
    """Fetch the maximum available history for one symbol as raw candles.

    Raises Schwab401Error if not authenticated / token rejected, ValueError if no data,
    RuntimeError for any other HTTP failure.
    """
    client = getattr(schwab_client, "client", None)
    if client is None:
        raise Schwab401Error("Not authenticated with Schwab")

    ph = client.PriceHistory
    now = datetime.now(timezone.utc)
    if timeframe == DAILY:
        kwargs = dict(
            period_type=ph.PeriodType.YEAR,
            frequency_type=ph.FrequencyType.DAILY,
            frequency=ph.Frequency.DAILY,
            start_datetime=now - timedelta(days=20 * 365),
        )
    elif timeframe in BAR_MINUTES:
        # Ask for a year; Schwab silently returns only what it keeps (1min ~47 days, 5min ~259 days).
        kwargs = dict(
            frequency_type=ph.FrequencyType.MINUTE,
            frequency=(ph.Frequency.EVERY_MINUTE if timeframe == MIN_1
                       else ph.Frequency.EVERY_FIVE_MINUTES),
            start_datetime=now - timedelta(days=365),
        )
    else:
        raise ValueError(f"Unknown timeframe '{timeframe}'")

    resp = client.get_price_history(
        symbol, end_datetime=now, need_extended_hours_data=False, **kwargs
    )
    if resp.status_code == 401:
        raise Schwab401Error("Schwab rejected the token (HTTP 401)")
    if resp.status_code != 200:
        raise RuntimeError(f"Schwab returned HTTP {resp.status_code}: {resp.text[:120]}")

    # parse_float=str keeps every price exactly as Schwab wrote it (no float re-formatting).
    candles = json.loads(resp.text, parse_float=str).get("candles") or []
    if not candles:
        raise ValueError("No data returned (check the symbol)")
    return candles


def candles_to_rows(candles: list, timeframe: str = DAILY, now_utc: datetime = None):
    """Convert raw candles to CSV rows [Date, Open, High, Low, Close, Volume], oldest first.

    Daily: Date is the trading day; today's candle is dropped while the US market is still
    open (before 4pm Eastern) since it is still forming.
    1min / 5min: Date is "YYYY-MM-DD HH:MM" in US Eastern time (the bar's start); a bar that
    hasn't finished yet is dropped.
    Returns (rows, dropped_partial).
    """
    now_utc = now_utc or datetime.now(timezone.utc)
    parsed = []
    for c in candles:
        ts = datetime.fromtimestamp(int(c["datetime"]) / 1000, timezone.utc)
        parsed.append((ts, c))
    parsed.sort(key=lambda p: p[0])

    dropped = False
    if timeframe == DAILY:
        # Daily candles are stamped at US Central midnight: 05:00 or 06:00 UTC on the trading date.
        keyed = [(ts.date(), c) for ts, c in parsed]
        now_et = now_utc.astimezone(_EASTERN)
        if (keyed and keyed[-1][0] == now_et.date()
                and now_et.weekday() < 5 and now_et.hour < 16):
            keyed.pop()
            dropped = True
        labels = [(d.isoformat(), c) for d, c in keyed]
    else:
        bar = timedelta(minutes=BAR_MINUTES[timeframe])
        if parsed and parsed[-1][0] + bar > now_utc:
            parsed.pop()
            dropped = True
        labels = [(ts.astimezone(_EASTERN).strftime("%Y-%m-%d %H:%M"), c) for ts, c in parsed]

    rows = [
        [label, str(c["open"]), str(c["high"]), str(c["low"]), str(c["close"]),
         int(float(c["volume"]))]
        for label, c in labels
    ]
    return rows, dropped


def write_csv(path, rows: list) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_HEADER)
        w.writerows(rows)
