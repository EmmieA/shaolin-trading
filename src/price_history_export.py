"""TEMPORARY: daily price-history CSV export. Backs the "Price History" tab.

To remove the feature: delete this file, src/gui_pyqt/history_export_tab.py and
tests/test_price_history_export.py, then remove the HistoryExportTab lines in
src/gui_pyqt/main_window.py.

Read-only (market data only, no orders). Uses the shared, already-authenticated SchwabClient.
"""
import csv
import json
import re
from datetime import datetime, timezone

import pytz

from src.schwab_client import Schwab401Error

CSV_HEADER = ["Date", "Open", "High", "Low", "Close", "Volume"]
MIN_YEAR = 1990
_SYMBOL_RE = re.compile(r"^[A-Z0-9.\-]{1,10}$")
_EASTERN = pytz.timezone("America/New_York")


def normalize_symbol(text: str) -> str:
    """Upper-case and validate a ticker symbol; raises ValueError if it can't be one."""
    symbol = (text or "").strip().upper()
    if not _SYMBOL_RE.match(symbol):
        raise ValueError(f"'{(text or '').strip()}' doesn't look like a ticker symbol.")
    return symbol


def default_filename(symbol: str, start_year: int) -> str:
    return f"{symbol}_daily_from_{start_year}.csv"


def fetch_daily_candles(schwab_client, symbol: str, start_year: int) -> list:
    """Fetch raw daily candles from Jan 1 of start_year to now.

    Regular market hours only. Schwab daily candles are split-adjusted.
    Raises Schwab401Error if not authenticated / token rejected, ValueError if no data,
    RuntimeError for any other HTTP failure.
    """
    client = getattr(schwab_client, "client", None)
    if client is None:
        raise Schwab401Error("Not authenticated with Schwab")

    ph = client.PriceHistory
    resp = client.get_price_history(
        symbol,
        period_type=ph.PeriodType.YEAR,
        frequency_type=ph.FrequencyType.DAILY,
        frequency=ph.Frequency.DAILY,
        start_datetime=datetime(start_year, 1, 1, tzinfo=timezone.utc),
        end_datetime=datetime.now(timezone.utc),
        need_extended_hours_data=False,
    )
    if resp.status_code == 401:
        raise Schwab401Error("Schwab rejected the token (HTTP 401)")
    if resp.status_code != 200:
        raise RuntimeError(f"Schwab returned HTTP {resp.status_code} for {symbol}: {resp.text[:200]}")

    # parse_float=str keeps every price exactly as Schwab wrote it (no float re-formatting).
    candles = json.loads(resp.text, parse_float=str).get("candles") or []
    if not candles:
        raise ValueError(f"No data returned for {symbol}. Check the symbol and start year.")
    return candles


def candles_to_rows(candles: list, now_utc: datetime = None):
    """Convert raw candles to CSV rows [Date, Open, High, Low, Close, Volume], oldest first.

    Today's candle is dropped while the US market is still open (before 4pm Eastern),
    since it is still forming. Returns (rows, dropped_today).
    """
    parsed = []
    for c in candles:
        # Daily candles are stamped at US Central midnight: 05:00 or 06:00 UTC on the trading date.
        day = datetime.fromtimestamp(int(c["datetime"]) / 1000, timezone.utc).date()
        parsed.append((day, c))
    parsed.sort(key=lambda p: p[0])

    now_et = (now_utc or datetime.now(timezone.utc)).astimezone(_EASTERN)
    dropped_today = False
    if (parsed and parsed[-1][0] == now_et.date()
            and now_et.weekday() < 5 and now_et.hour < 16):
        parsed.pop()
        dropped_today = True

    rows = [
        [day.isoformat(), str(c["open"]), str(c["high"]), str(c["low"]), str(c["close"]),
         int(float(c["volume"]))]
        for day, c in parsed
    ]
    return rows, dropped_today


def write_csv(path, rows: list) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_HEADER)
        w.writerows(rows)
