"""Tests for the temporary price-history CSV export."""
import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from src.price_history_export import (
    candles_to_rows, default_filename, fetch_daily_candles, normalize_symbol, write_csv,
)
from src.schwab_client import Schwab401Error


def ms(y, m, d, hour=6):
    """Schwab stamps daily candles at US Central midnight: 06:00 UTC in winter, 05:00 in summer."""
    return int(datetime(y, m, d, hour, tzinfo=timezone.utc).timestamp() * 1000)


def candle(day_ms, o="1.5", h="2.0", l="1.25", c="1.75", v=1000):
    return {"open": o, "high": h, "low": l, "close": c, "volume": v, "datetime": day_ms}


def test_normalize_symbol():
    assert normalize_symbol("  nvda ") == "NVDA"
    assert normalize_symbol("brk.b") == "BRK.B"
    for bad in ["", "   ", "AB CD", "TOOLONGSYMBOL1", "A$B"]:
        with pytest.raises(ValueError):
            normalize_symbol(bad)


def test_default_filename():
    assert default_filename("MU", 2023) == "MU_daily_from_2023.csv"


def test_rows_sorted_and_dated_by_trading_day():
    # summer candle is stamped 05:00 UTC, winter 06:00 UTC; both are the same calendar date in UTC
    candles = [candle(ms(2026, 7, 2, 5)), candle(ms(2026, 1, 5, 6))]
    now = datetime(2026, 12, 28, 20, tzinfo=timezone.utc)
    rows, dropped = candles_to_rows(candles, now)
    assert [r[0] for r in rows] == ["2026-01-05", "2026-07-02"]
    assert not dropped


def test_prices_keep_exact_digits_and_volume_is_int():
    rows, _ = candles_to_rows([candle(ms(2026, 1, 5), "17.3299", "800.0", "0.5", "85.34", 11203897.0)],
                              datetime(2026, 12, 28, 20, tzinfo=timezone.utc))
    assert rows[0] == ["2026-01-05", "17.3299", "800.0", "0.5", "85.34", 11203897]


def test_todays_partial_candle_dropped_before_close():
    candles = [candle(ms(2026, 12, 23)), candle(ms(2026, 12, 24))]
    # 15:00 UTC on Thu Dec 24 = 10:00 ET: market open, 12-24 candle still forming
    rows, dropped = candles_to_rows(candles, datetime(2026, 12, 24, 15, tzinfo=timezone.utc))
    assert dropped and [r[0] for r in rows] == ["2026-12-23"]


def test_todays_candle_kept_after_close():
    candles = [candle(ms(2026, 12, 23)), candle(ms(2026, 12, 24))]
    # 22:00 UTC = 17:00 ET: closed
    rows, dropped = candles_to_rows(candles, datetime(2026, 12, 24, 22, tzinfo=timezone.utc))
    assert not dropped and rows[-1][0] == "2026-12-24"


def test_weekend_keeps_fridays_candle():
    candles = [candle(ms(2026, 12, 18))]   # Friday
    rows, dropped = candles_to_rows(candles, datetime(2026, 12, 19, 15, tzinfo=timezone.utc))  # Saturday
    assert not dropped and len(rows) == 1


def test_write_csv(tmp_path):
    p = tmp_path / "x.csv"
    write_csv(p, [["2026-01-05", "1.5", "2.0", "1.25", "1.75", 1000]])
    text = p.read_text().splitlines()
    assert text == ["Date,Open,High,Low,Close,Volume", "2026-01-05,1.5,2.0,1.25,1.75,1000"]


class FakeClient:
    PriceHistory = SimpleNamespace(
        PeriodType=SimpleNamespace(YEAR="y"),
        FrequencyType=SimpleNamespace(DAILY="d"),
        Frequency=SimpleNamespace(DAILY="1"),
    )

    def __init__(self, status=200, body=None):
        self.status, self.body, self.kwargs = status, body, None

    def get_price_history(self, symbol, **kwargs):
        self.kwargs = kwargs
        return SimpleNamespace(status_code=self.status, text=self.body or "")


def wrap(client):
    return SimpleNamespace(client=client)


def test_fetch_requests_regular_hours_daily():
    body = '{"candles":[{"open":17.3299,"high":18.0,"low":17.0,"close":17.5,"volume":10,"datetime":1}]}'
    client = FakeClient(200, body)
    candles = fetch_daily_candles(wrap(client), "PLTR", 2023)
    assert client.kwargs["need_extended_hours_data"] is False
    assert client.kwargs["start_datetime"].year == 2023 and client.kwargs["start_datetime"].month == 1
    assert candles[0]["open"] == "17.3299"      # exact digits preserved
    assert candles[0]["high"] == "18.0"


def test_fetch_not_authenticated_raises_401():
    with pytest.raises(Schwab401Error):
        fetch_daily_candles(SimpleNamespace(client=None), "MU", 2023)
    with pytest.raises(Schwab401Error):
        fetch_daily_candles(None, "MU", 2023)


def test_fetch_http_401_raises_401():
    with pytest.raises(Schwab401Error):
        fetch_daily_candles(wrap(FakeClient(401)), "MU", 2023)


def test_fetch_other_errors():
    with pytest.raises(RuntimeError):
        fetch_daily_candles(wrap(FakeClient(500, "boom")), "MU", 2023)
    with pytest.raises(ValueError):
        fetch_daily_candles(wrap(FakeClient(200, json.dumps({"candles": [], "empty": True}))), "ZZZZ", 2023)
