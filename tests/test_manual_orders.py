"""Tests for the manual order builder."""
from src.manual_order_builder import build_manual_orders, extract_quote_price


def build(order_type="LIMIT", stop=None, limit=10.5, qty=None, symbol="aapl"):
    return build_manual_orders(
        symbol, "BUY", order_type, "DAY", stop, limit,
        qty if qty is not None else {"A": 5, "B": 0, "C": 3},
    )


def test_skips_zero_quantity_accounts():
    orders, errors = build()
    assert not errors
    assert [(o.account, o.quantity) for o in orders] == [("A", 5), ("C", 3)]
    assert orders[0].symbol == "AAPL"


def test_limit_clears_stop_price():
    orders, _ = build("LIMIT", stop=9.0)
    assert orders[0].limit_price == 10.5 and orders[0].stop_price is None


def test_stop_limit_needs_both_prices():
    _, errors = build("STOP_LIMIT", stop=None)
    assert errors
    orders, errors = build("STOP_LIMIT", stop=9.0)
    assert not errors and orders[0].stop_price == 9.0 and orders[0].limit_price == 10.5


def test_market_ignores_prices():
    orders, errors = build("MARKET", stop=9.0)
    assert not errors and orders[0].limit_price is None and orders[0].stop_price is None


def test_requires_symbol_and_quantity():
    assert build(symbol=" ")[1]
    assert build(qty={"A": 0})[1]


def test_quantity_over_limit_rejected():
    assert build(qty={"A": 10**9})[1]


def test_extract_quote_price():
    assert extract_quote_price({"AAPL": {"quote": {"lastPrice": 190.12}}}, "AAPL") == 190.12
    assert extract_quote_price({}, "AAPL") is None
    assert extract_quote_price({"symbol": "AAPL", "price": 0.0, "status": "SIMULATED"}, "AAPL") is None
