"""Tests for the temporary price-history CSV export."""
import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from src.price_history_export import (
    DAILY, MAX_REQUESTS, MIN_1, MIN_5, candles_to_rows, default_filename, fetch_candles,
    parse_symbols, request_budget_text, request_limit_error, timeframes_for, write_csv,
)
from src.schwab_client import Schwab401Error


def utc(y, m, d, hh=6, mm=0):
    return datetime(y, m, d, hh, mm, tzinfo=timezone.utc)


def ms(dt):
    return int(dt.timestamp() * 1000)


def candle(dt, o="1.5", h="2.0", l="1.25", c="1.75", v=1000):
    return {"open": o, "high": h, "low": l, "close": c, "volume": v, "datetime": ms(dt)}


# ---- symbol parsing ----

def test_parse_symbols_mixed_delimiters():
    symbols, invalid = parse_symbols("nvda, amd  tsla,jpm\nmu;pltr")
    assert symbols == ["NVDA", "AMD", "TSLA", "JPM", "MU", "PLTR"]
    assert invalid == []


def test_parse_symbols_dedupes_keeps_order_and_class_shares():
    symbols, _ = parse_symbols("MU mu, BRK.B, MU, brk.b")
    assert symbols == ["MU", "BRK.B"]


def test_parse_symbols_reports_invalid_and_ignores_blanks():
    symbols, invalid = parse_symbols("  , NVDA,,  A$B TOOLONGSYMBOL1 ")
    assert symbols == ["NVDA"]
    assert invalid == ["A$B", "TOOLONGSYMBOL1"]
    assert parse_symbols("") == ([], [])
    assert parse_symbols(None) == ([], [])


def test_default_filename():
    d = datetime(2026, 12, 28)
    assert default_filename("MU", DAILY, d) == "MU_daily_2026-12-28.csv"
    assert default_filename("MU", MIN_1, d) == "MU_intraday_1min_2026-12-28.csv"
    assert default_filename("MU", MIN_5, d) == "MU_intraday_5min_2026-12-28.csv"


def test_timeframes_for_checkboxes():
    assert timeframes_for(True, False) == [DAILY]
    assert timeframes_for(False, True) == [MIN_1, MIN_5]       # Intra-day means both bar sizes
    assert timeframes_for(True, True) == [DAILY, MIN_1, MIN_5]
    assert timeframes_for(False, False) == []


def test_request_limit_depends_on_ticked_timeframes():
    assert MAX_REQUESTS == 120
    daily, intraday, both = [DAILY], [MIN_1, MIN_5], [DAILY, MIN_1, MIN_5]
    # exactly at the limit is fine: 120 daily-only, 60 intra-day-only, 40 with both
    assert request_limit_error(120, daily) is None
    assert request_limit_error(60, intraday) is None
    assert request_limit_error(40, both) is None
    # one over is refused, and the message says how many symbols this selection allows
    assert "up to 120 symbols" in request_limit_error(121, daily)
    assert "up to 60 symbols" in request_limit_error(61, intraday)
    msg = request_limit_error(45, both)
    assert "45 symbols x 3 files each = 135 requests" in msg
    assert "up to 40 symbols (5 too many)" in msg
    assert request_limit_error(10, []) is None      # no timeframe is reported separately


def test_request_budget_text():
    both = [DAILY, MIN_1, MIN_5]
    assert request_budget_text(12, 0, both) == ("12 symbols × 3 files = 36 of 120 requests", False)
    assert request_budget_text(1, 0, [DAILY]) == ("1 symbol × 1 file = 1 of 120 requests", False)
    assert request_budget_text(40, 0, both)[1] is False                 # exactly at the limit
    text, over = request_budget_text(45, 0, both)
    assert over and "135 of 120 requests" in text and "remove 5 symbols" in text
    assert "remove 1 symbol" in request_budget_text(41, 0, both)[0]
    assert "remove 1 symbol" in request_budget_text(121, 0, [DAILY])[0]
    text, _ = request_budget_text(3, 2, [DAILY])
    assert "2 entries aren't a valid ticker" in text
    assert "1 entry isn't a valid ticker" in request_budget_text(3, 1, [DAILY])[0]
    assert request_budget_text(5, 0, []) == ("Tick Daily and/or Intra-day to see the request count.", False)


def test_budget_text_and_limit_error_always_agree():
    for tfs in ([DAILY], [MIN_1, MIN_5], [DAILY, MIN_1, MIN_5]):
        for n in range(0, 140):
            assert request_budget_text(n, 0, tfs)[1] == (request_limit_error(n, tfs) is not None), (n, tfs)


# ---- daily rows ----

def test_daily_rows_sorted_and_dated_by_trading_day():
    # summer candle is stamped 05:00 UTC, winter 06:00 UTC; both are the trading date in UTC
    candles = [candle(utc(2026, 7, 2, 5)), candle(utc(2026, 1, 5, 6))]
    rows, dropped = candles_to_rows(candles, DAILY, utc(2026, 12, 28, 20))
    assert [r[0] for r in rows] == ["2026-01-05", "2026-07-02"]
    assert not dropped


def test_prices_keep_exact_digits_and_volume_is_int():
    rows, _ = candles_to_rows(
        [candle(utc(2026, 1, 5), "17.3299", "800.0", "0.5", "85.34", 11203897.0)],
        DAILY, utc(2026, 12, 28, 20))
    assert rows[0] == ["2026-01-05", "17.3299", "800.0", "0.5", "85.34", 11203897]


def test_daily_todays_partial_candle_dropped_before_close():
    candles = [candle(utc(2026, 12, 23)), candle(utc(2026, 12, 24))]
    rows, dropped = candles_to_rows(candles, DAILY, utc(2026, 12, 24, 15))  # 10:00 ET
    assert dropped and [r[0] for r in rows] == ["2026-12-23"]


def test_daily_todays_candle_kept_after_close():
    candles = [candle(utc(2026, 12, 23)), candle(utc(2026, 12, 24))]
    rows, dropped = candles_to_rows(candles, DAILY, utc(2026, 12, 24, 22))  # 17:00 ET
    assert not dropped and rows[-1][0] == "2026-12-24"


def test_daily_weekend_keeps_fridays_candle():
    rows, dropped = candles_to_rows([candle(utc(2026, 12, 18))], DAILY, utc(2026, 12, 19, 15))
    assert not dropped and len(rows) == 1


# ---- intraday rows ----

def test_intraday_timestamps_are_eastern_winter_and_summer():
    candles = [
        candle(utc(2026, 7, 1, 13, 30)),    # EDT: 09:30
        candle(utc(2026, 12, 14, 14, 30)),  # EST: 09:30
        candle(utc(2026, 12, 14, 20, 55)),  # EST: 15:55
    ]
    for tf in (MIN_1, MIN_5):
        rows, dropped = candles_to_rows(candles, tf, utc(2026, 12, 28, 21))
        assert [r[0] for r in rows] == ["2026-07-01 09:30", "2026-12-14 09:30", "2026-12-14 15:55"]
        assert not dropped


def test_5min_unfinished_bar_dropped():
    bars = [candle(utc(2026, 12, 28, 15, 0)), candle(utc(2026, 12, 28, 15, 5))]
    # 15:07 UTC: the 15:05 bar (ends 15:10) is still forming; the 15:00 bar is done
    rows, dropped = candles_to_rows(bars, MIN_5, utc(2026, 12, 28, 15, 7))
    assert dropped and [r[0] for r in rows] == ["2026-12-28 10:00"]
    # 15:10 exactly: both complete
    rows, dropped = candles_to_rows(bars, MIN_5, utc(2026, 12, 28, 15, 10))
    assert not dropped and len(rows) == 2


def test_1min_unfinished_bar_dropped():
    bars = [candle(utc(2026, 12, 28, 15, 0)), candle(utc(2026, 12, 28, 15, 1))]
    # 15:01:30: the 15:01 bar (ends 15:02) is still forming, but a 5-minute rule would have kept it
    rows, dropped = candles_to_rows(bars, MIN_1, utc(2026, 12, 28, 15, 1) + timedelta(seconds=30))
    assert dropped and [r[0] for r in rows] == ["2026-12-28 10:00"]
    rows, dropped = candles_to_rows(bars, MIN_1, utc(2026, 12, 28, 15, 2))
    assert not dropped and len(rows) == 2


def test_write_csv(tmp_path):
    p = tmp_path / "x.csv"
    write_csv(p, [["2026-01-05", "1.5", "2.0", "1.25", "1.75", 1000]])
    assert p.read_text().splitlines() == [
        "Date,Open,High,Low,Close,Volume", "2026-01-05,1.5,2.0,1.25,1.75,1000"]


# ---- fetching ----

class FakeClient:
    PriceHistory = SimpleNamespace(
        PeriodType=SimpleNamespace(YEAR="year"),
        FrequencyType=SimpleNamespace(DAILY="daily", MINUTE="minute"),
        Frequency=SimpleNamespace(DAILY="1", EVERY_MINUTE="1m", EVERY_FIVE_MINUTES="5m"),
    )

    def __init__(self, status=200, body=None):
        self.status, self.body, self.kwargs = status, body, None

    def get_price_history(self, symbol, **kwargs):
        self.symbol, self.kwargs = symbol, kwargs
        return SimpleNamespace(status_code=self.status, text=self.body or "")


def wrap(client):
    return SimpleNamespace(client=client)


BODY = '{"candles":[{"open":17.3299,"high":18.0,"low":17.0,"close":17.5,"volume":10,"datetime":1}]}'


def test_fetch_daily_asks_for_20_years_regular_hours():
    client = FakeClient(200, BODY)
    candles = fetch_candles(wrap(client), "PLTR", DAILY)
    k = client.kwargs
    assert k["need_extended_hours_data"] is False
    assert k["frequency_type"] == "daily"
    years = (k["end_datetime"] - k["start_datetime"]).days / 365
    assert 19.9 < years < 20.1
    assert candles[0]["open"] == "17.3299" and candles[0]["high"] == "18.0"   # exact digits


@pytest.mark.parametrize("tf,freq", [(MIN_1, "1m"), (MIN_5, "5m")])
def test_fetch_intraday_asks_for_the_right_bar_size_over_a_year(tf, freq):
    client = FakeClient(200, BODY)
    fetch_candles(wrap(client), "MU", tf)
    k = client.kwargs
    assert k["need_extended_hours_data"] is False
    assert (k["frequency_type"], k["frequency"]) == ("minute", freq)
    assert 364 <= (k["end_datetime"] - k["start_datetime"]).days <= 366


def test_fetch_not_authenticated_raises_401():
    with pytest.raises(Schwab401Error):
        fetch_candles(SimpleNamespace(client=None), "MU", DAILY)
    with pytest.raises(Schwab401Error):
        fetch_candles(None, "MU", DAILY)


def test_fetch_http_401_raises_401():
    with pytest.raises(Schwab401Error):
        fetch_candles(wrap(FakeClient(401)), "MU", DAILY)


def test_fetch_other_errors():
    with pytest.raises(RuntimeError):
        fetch_candles(wrap(FakeClient(500, "boom")), "MU", DAILY)
    with pytest.raises(ValueError):
        fetch_candles(wrap(FakeClient(200, json.dumps({"candles": [], "empty": True}))), "ZZZZ", DAILY)
    with pytest.raises(ValueError):
        fetch_candles(wrap(FakeClient(200, BODY)), "MU", "weekly")


def test_fetch_with_date_range_uses_those_days_eastern():
    from datetime import date, timezone
    from src.price_history_export import date_range_error
    client = FakeClient(200, BODY)
    fetch_candles(wrap(client), "MU", DAILY, date(2025, 1, 6), date(2025, 1, 10))
    k = client.kwargs
    assert k["start_datetime"].astimezone(timezone.utc).isoformat().startswith("2025-01-06T05:00")
    assert k["end_datetime"].date() == date(2025, 1, 11) or k["end_datetime"].date() == date(2025, 1, 10)
    assert date_range_error(date(2025, 2, 1), date(2025, 1, 1)) is not None
    assert date_range_error(date(2025, 1, 1), date(2025, 2, 1), today=date(2025, 3, 1)) is None


def test_date_range_filename():
    from datetime import date
    assert default_filename("MU", DAILY, start=date(2025, 1, 6), end=date(2025, 1, 10)) == \
        "MU_daily_2025-01-06_to_2025-01-10.csv"
