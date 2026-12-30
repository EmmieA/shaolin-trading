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
from datetime import date, datetime, time, timedelta, timezone

import pytz

from src.schwab_client import Schwab401Error

CSV_HEADER = ["Date", "Open", "High", "Low", "Close", "Volume"]
DAILY = "daily"
MIN_1 = "1min"
MIN_5 = "5min"
BAR_MINUTES = {MIN_1: 1, MIN_5: 5}
# One request per symbol per file. Requests run one at a time (~0.6s each, ~100 a minute measured
# 2026-12-28), and Schwab allows roughly 120 a minute, so one run is capped at 120 requests.
MAX_REQUESTS = 120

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


def request_limit_error(n_symbols: int, timeframes: list):
    """Message explaining why this many symbols x files is too many for one run, or None if OK."""
    per_symbol = len(timeframes)
    requests = n_symbols * per_symbol
    if per_symbol == 0 or requests <= MAX_REQUESTS:
        return None
    allowed = MAX_REQUESTS // per_symbol
    files = f"{per_symbol} file" + ("s" if per_symbol > 1 else "")
    return (f"{n_symbols} symbols x {files} each = {requests} requests, over the limit of "
            f"{MAX_REQUESTS} per run. With this selection you can do up to {allowed} symbols "
            f"({n_symbols - allowed} too many).")


def request_budget_text(n_symbols: int, n_invalid: int, timeframes: list):
    """Live counter line for the tab: (text, over_limit). Uses the same arithmetic as the
    submit-time check (request_limit_error), so the two always agree."""
    if not timeframes:
        return "Tick Daily and/or Intra-day to see the request count.", False
    per_symbol = len(timeframes)
    requests = n_symbols * per_symbol
    symbols = f"{n_symbols} symbol" + ("" if n_symbols == 1 else "s")
    files = f"{per_symbol} file" + ("" if per_symbol == 1 else "s")
    text = f"{symbols} × {files} = {requests} of {MAX_REQUESTS} requests"
    excess = n_symbols - MAX_REQUESTS // per_symbol      # symbols beyond what this selection allows
    over = excess > 0
    if over:
        text += f"  -  too many: remove {excess} symbol" + ("" if excess == 1 else "s")
    if n_invalid:
        text += f"  -  {n_invalid} entr" + ("y isn't" if n_invalid == 1 else "ies aren't") + " a valid ticker"
    return text, over


def default_filename(symbol: str, timeframe: str, today=None, start: date = None,
                     end: date = None) -> str:
    """File name; a custom date range is spelled out, otherwise today's date is used."""
    label = "daily" if timeframe == DAILY else f"intraday_{timeframe}"
    if start and end:
        return f"{symbol}_{label}_{start.isoformat()}_to_{end.isoformat()}.csv"
    stamp = (today or datetime.now()).strftime("%Y-%m-%d")
    return f"{symbol}_{label}_{stamp}.csv"


def date_range_error(start: date, end: date, today: date = None):
    """Message if a custom range is unusable, else None."""
    today = today or datetime.now(_EASTERN).date()
    if start > end:
        return "The start date must be on or before the end date."
    if start > today:
        return "The start date can't be in the future."
    return None


def _range_bounds(start: date, end: date, now: datetime):
    """UTC datetimes for [start of start day, end of end day] in US Eastern, end capped at now."""
    start_dt = _EASTERN.localize(datetime.combine(start, time.min)).astimezone(timezone.utc)
    end_dt = _EASTERN.localize(datetime.combine(end, time.max)).astimezone(timezone.utc)
    return start_dt, min(end_dt, now)


def fetch_candles(schwab_client, symbol: str, timeframe: str, start_date: date = None,
                  end_date: date = None) -> list:
    """Fetch history for one symbol as raw candles.

    With no dates (all time) this is the maximum Schwab provides. With start_date and end_date
    (inclusive, US Eastern calendar days) only that window is requested; Schwab still can't go
    back further than its retention limit, so an older start just returns what exists.

    Raises Schwab401Error if not authenticated / token rejected, ValueError if no data,
    RuntimeError for any other HTTP failure.
    """
    client = getattr(schwab_client, "client", None)
    if client is None:
        raise Schwab401Error("Not authenticated with Schwab")

    ph = client.PriceHistory
    now = datetime.now(timezone.utc)
    custom = start_date is not None and end_date is not None
    if custom:
        range_start, range_end = _range_bounds(start_date, end_date, now)
    if timeframe == DAILY:
        kwargs = dict(
            period_type=ph.PeriodType.YEAR,
            frequency_type=ph.FrequencyType.DAILY,
            frequency=ph.Frequency.DAILY,
            start_datetime=range_start if custom else now - timedelta(days=20 * 365),
        )
    elif timeframe in BAR_MINUTES:
        # Ask for a year; Schwab silently returns only what it keeps (1min ~47 days, 5min ~259 days).
        kwargs = dict(
            frequency_type=ph.FrequencyType.MINUTE,
            frequency=(ph.Frequency.EVERY_MINUTE if timeframe == MIN_1
                       else ph.Frequency.EVERY_FIVE_MINUTES),
            start_datetime=range_start if custom else now - timedelta(days=365),
        )
    else:
        raise ValueError(f"Unknown timeframe '{timeframe}'")

    resp = client.get_price_history(
        symbol, end_datetime=range_end if custom else now, need_extended_hours_data=False, **kwargs
    )
    if resp.status_code == 401:
        raise Schwab401Error("Schwab rejected the token (HTTP 401)")
    if resp.status_code != 200:
        raise RuntimeError(f"Schwab returned HTTP {resp.status_code}: {resp.text[:120]}")

    # parse_float=str keeps every price exactly as Schwab wrote it (no float re-formatting).
    candles = json.loads(resp.text, parse_float=str).get("candles") or []
    if not candles:
        raise ValueError("No data in that date range" if custom
                         else "No data returned (check the symbol)")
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
