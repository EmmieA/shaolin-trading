"""Tests for the SELL control-account logic (SellTab and Cancel & Replace copies)."""
import os
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtWidgets import QApplication, QMessageBox

import src.user_settings as us
from src.gui_pyqt.sell_tab import SellTab
from src.gui_pyqt.active_orders_tab import ActiveOrdersTab


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch, qapp):
    monkeypatch.setattr(us, "SETTINGS_PATH", tmp_path / "s.json")
    for name in ("critical", "warning", "information"):
        monkeypatch.setattr(QMessageBox, name, lambda *a, **k: None)


def make_data(rows):
    """rows: (account, symbol, qty)"""
    n = len(rows)
    return {
        "accounts": [r[0] for r in rows], "symbols": [r[1] for r in rows],
        "quantities": [r[2] for r in rows], "actions": ["SELL"] * n,
        "order_types": ["MARKET"] * n, "limit_prices": [None] * n, "stop_prices": [None] * n,
        "durations": ["DAY"] * n, "current_prices": [10.0] * n, "brokers": ["SCHWAB"] * n,
        "sell_markers": {"AMD": True},
    }


class FakeSchwab:
    client = object()

    def __init__(self, positions):
        self.positions = positions

    def get_positions_for_symbol(self, symbol, accounts):
        return {a: self.positions.get(a, 0) for a in accounts}


def run_sell(data, positions, symbols=("AMD",)):
    fake = SimpleNamespace(schwab_client=FakeSchwab(positions),
                           status_label=SimpleNamespace(setText=lambda *_: None))
    return SellTab._apply_oro_logic(fake, data, list(symbols))


def run_replace(data, positions, symbol="AMD"):
    fake = SimpleNamespace(schwab_client=FakeSchwab(positions))
    return ActiveOrdersTab._apply_oro_logic_for_symbol(fake, data, symbol)


def qty(data, account, symbol="AMD"):
    for a, s, q in zip(data["accounts"], data["symbols"], data["quantities"]):
        if a == account and s == symbol:
            return q
    return None


@pytest.mark.parametrize("runner", [run_sell, run_replace])
class TestBothImplementations:
    def test_equal_sells_all(self, runner):
        us.set_control_account("MAIN")
        d = runner(make_data([("MAIN", "AMD", 100), ("IRA", "AMD", 25)]), {"MAIN": 100, "IRA": 40})
        assert qty(d, "MAIN") == 100 and qty(d, "IRA") == 40

    def test_equal_ignores_account_not_in_symbols_excel_rows(self, runner):
        us.set_control_account("MAIN")
        d = runner(make_data([("MAIN", "AMD", 100)]), {"MAIN": 100, "JOINT": 7})
        # JOINT isn't in this symbol's Excel rows, so it is not in the account list either
        assert qty(d, "JOINT") is None

    def test_less_keeps_excel(self, runner):
        us.set_control_account("MAIN")
        d = runner(make_data([("MAIN", "AMD", 60), ("IRA", "AMD", 25)]), {"MAIN": 100, "IRA": 40})
        assert qty(d, "MAIN") == 60 and qty(d, "IRA") == 25

    def test_greater_raises(self, runner):
        us.set_control_account("MAIN")
        with pytest.raises(ValueError):
            runner(make_data([("MAIN", "AMD", 150), ("IRA", "AMD", 25)]), {"MAIN": 100, "IRA": 40})

    def test_control_account_follows_setting(self, runner):
        us.set_control_account("IRA")  # IRA equal -> sell all; MAIN would have been "less"
        d = runner(make_data([("MAIN", "AMD", 10), ("IRA", "AMD", 40)]), {"MAIN": 100, "IRA": 40})
        assert qty(d, "MAIN") == 100 and qty(d, "IRA") == 40

    def test_default_is_oro(self, runner):
        d = runner(make_data([("ORO", "AMD", 5), ("IRA", "AMD", 25)]), {"ORO": 5, "IRA": 40})
        assert qty(d, "IRA") == 40

    def test_case_insensitive_account_match(self, runner):
        us.set_control_account("MAIN")
        d = runner(make_data([("Main", "AMD", 100), ("IRA", "AMD", 25)]), {"Main": 100, "IRA": 40})
        assert qty(d, "IRA") == 40

    def test_no_control_quantity_drops_symbol_for_all_accounts(self, runner):
        us.set_control_account("MAIN")  # MAIN has no AMD row (blank/zero is dropped by the reader)
        d = runner(make_data([("IRA", "AMD", 25), ("JOINT", "AMD", 30)]), {"IRA": 40})
        assert "AMD" not in d["symbols"]
        assert all(len(v) == 0 for v in d.values() if isinstance(v, list))


def test_sell_drops_only_the_unusable_symbol():
    us.set_control_account("MAIN")
    data = make_data([("MAIN", "MSFT", 10), ("IRA", "MSFT", 5), ("IRA", "AMD", 25)])
    data["sell_markers"] = {"AMD": True, "MSFT": True}
    d = run_sell(data, {"MAIN": 10, "IRA": 9}, symbols=("AMD", "MSFT"))
    assert "AMD" not in d["symbols"]
    assert qty(d, "IRA", "MSFT") == 9  # MSFT still processed correctly after AMD removed
    assert len({len(v) for v in d.values() if isinstance(v, list)}) == 1  # lists stay aligned


def test_drop_symbol_rows_keeps_lists_aligned():
    d = make_data([("A", "X", 1), ("B", "Y", 2), ("C", "X", 3)])
    us.drop_symbol_rows(d, "X")
    assert d["accounts"] == ["B"] and d["quantities"] == [2] and d["brokers"] == ["SCHWAB"]


def test_sell_records_skipped_symbols():
    us.set_control_account("MAIN")
    fake = SimpleNamespace(schwab_client=FakeSchwab({"IRA": 40}),
                           status_label=SimpleNamespace(setText=lambda *_: None))
    SellTab._apply_oro_logic(fake, make_data([("IRA", "AMD", 25)]), ["AMD"])
    assert fake.skipped_symbols == ["AMD"]


def test_only_marked_symbol_skipped_shows_one_dialog(tmp_path, monkeypatch):
    """Screenshot scenario: MAIN control account has 0 for the only marked symbol (ANT)."""
    from src.database.db import OrderDatabase
    import src.gui_pyqt.sell_tab as st

    us.set_control_account("MAIN")
    shown = []
    for name in ("critical", "warning", "information"):
        monkeypatch.setattr(QMessageBox, name, lambda *a, _n=name, **k: shown.append((_n, a[1])))

    rows = [("ORO", "ANT", 1), ("MIRA", "ANT", 1), ("Joint", "ANT", 1),  # MAIN/ANT is 0 -> no row
            ("ORO", "AMD", 5), ("MAIN", "AMD", 1)]
    data = make_data(rows)
    data["sell_markers"] = {"ANT": True, "AMD": False}
    monkeypatch.setattr(st, "ExcelMatrixReader", lambda: SimpleNamespace(read_order_data=lambda **k: data))

    class Schwab(FakeSchwab):
        pass

    tab = st.SellTab(OrderDatabase(str(tmp_path / "o.db")), Schwab({}), None)
    tab.load_from_excel()

    assert shown == [("warning", "Symbols Skipped")]
    assert tab.all_orders == []


# --- Screenshot scenario 2: MAIN is the control account; MUU and ANT are both marked ---------
# MUU: ORO 1, MAIN 1, MIRA 1, Joint 1.   ANT: ORO 1, MAIN 0 (no row), MIRA 1, Joint 1.
def _two_symbol_sheet():
    rows = [("ORO", "MUU", 1), ("MAIN", "MUU", 1), ("MIRA", "MUU", 1), ("Joint", "MUU", 1),
            ("ORO", "ANT", 1), ("MIRA", "ANT", 1), ("Joint", "ANT", 1),
            ("ORO", "AMD", 5), ("MAIN", "AMD", 1)]  # AMD not marked
    data = make_data(rows)
    data["sell_markers"] = {"MUU": True, "ANT": True, "AMD": False}
    return data


def _load_tab(tmp_path, monkeypatch, positions, data):
    from src.database.db import OrderDatabase
    import src.gui_pyqt.sell_tab as st

    us.set_control_account("MAIN")
    shown = []
    for name in ("critical", "warning", "information"):
        monkeypatch.setattr(QMessageBox, name, lambda *a, _n=name, **k: shown.append((_n, a[1], a[2])))
    monkeypatch.setattr(st, "ExcelMatrixReader",
                        lambda: SimpleNamespace(read_order_data=lambda **k: {
                            key: (list(v) if isinstance(v, list) else dict(v)) for key, v in data.items()}))
    tab = st.SellTab(OrderDatabase(str(tmp_path / "o.db")), FakeSchwab(positions), None)
    return tab, shown


def _by_symbol(tab):
    out = {}
    for o in tab.all_orders:
        out.setdefault(o.symbol, {})[o.account] = o.quantity
    return out


@pytest.mark.parametrize("method", ["load_from_excel", "refresh_from_excel"])
def test_one_symbol_skipped_other_still_loads_partial(tmp_path, monkeypatch, method):
    # MAIN holds 5 MUU in Schwab, Excel says 1 -> SELL PARTIAL (Excel quantities)
    tab, shown = _load_tab(tmp_path, monkeypatch,
                           {"MAIN": 5, "ORO": 9, "MIRA": 9, "Joint": 9}, _two_symbol_sheet())
    getattr(tab, method)()

    orders = _by_symbol(tab)
    assert "ANT" not in orders                                  # no order for ANT in ANY account
    assert orders["MUU"] == {"ORO": 1, "MAIN": 1, "MIRA": 1, "Joint": 1}
    assert "AMD" not in orders                                  # unmarked symbol never sells
    # exactly one dialog, and it names ANT but not MUU
    assert len(shown) == 1
    kind, title, text = shown[0]
    assert (kind, title) == ("warning", "Symbols Skipped")
    assert "ANT" in text and "MUU" not in text
    assert tab.skipped_symbols == ["ANT"]


@pytest.mark.parametrize("method", ["load_from_excel", "refresh_from_excel"])
def test_one_symbol_skipped_other_sells_all(tmp_path, monkeypatch, method):
    # MAIN holds exactly 1 MUU in Schwab, equal to Excel -> SELL ALL for the other accounts
    tab, shown = _load_tab(tmp_path, monkeypatch,
                           {"MAIN": 1, "ORO": 40, "MIRA": 7, "Joint": 3}, _two_symbol_sheet())
    getattr(tab, method)()

    orders = _by_symbol(tab)
    assert "ANT" not in orders
    assert orders["MUU"] == {"ORO": 40, "MAIN": 1, "MIRA": 7, "Joint": 3}
    assert [(k, t) for k, t, _ in shown] == [("warning", "Symbols Skipped")]


def test_skipped_symbol_does_not_stop_greater_check_on_other(tmp_path, monkeypatch):
    # MAIN Excel 1 > MAIN Schwab 0 for MUU -> the normal error still fires for MUU
    tab, shown = _load_tab(tmp_path, monkeypatch, {"MAIN": 0}, _two_symbol_sheet())
    tab.load_from_excel()
    assert tab.all_orders == []
    assert any(k == "critical" and t == "Invalid SELL Quantity" for k, t, _ in shown)


# --- LIMIT order type: prices from the reader must survive the Sell tab's filtering -----------
def _limit_sheet(order_type="LIMIT"):
    """Like the reader's output: LIMIT rows carry limit_price = the sheet's price column."""
    prices = {"MUU": 11.6, "ANT": 105.0, "AMD": 440.0}
    rows = [("ORO", "MUU", 1), ("MAIN", "MUU", 1), ("MIRA", "MUU", 1), ("Joint", "MUU", 1),
            ("ORO", "ANT", 1), ("MIRA", "ANT", 1), ("Joint", "ANT", 1),   # MAIN/ANT is 0 -> no row
            ("ORO", "AMD", 5), ("MAIN", "AMD", 1)]                       # AMD not marked
    data = make_data(rows)
    data["order_types"] = [order_type] * len(rows)
    data["current_prices"] = [prices[r[1]] for r in rows]
    data["limit_prices"] = [prices[r[1]] if order_type in ("LIMIT", "STOP_LIMIT") else None for r in rows]
    data["stop_prices"] = [prices[r[1]] if order_type in ("STOP", "STOP_LIMIT") else None for r in rows]
    data["sell_markers"] = {"MUU": True, "ANT": True, "AMD": False}
    return data


@pytest.mark.parametrize("method", ["load_from_excel", "refresh_from_excel"])
def test_limit_order_type_loads_with_limit_prices(tmp_path, monkeypatch, method):
    tab, shown = _load_tab(tmp_path, monkeypatch, {"MAIN": 5, "ORO": 9, "MIRA": 9, "Joint": 9}, _limit_sheet())
    tab.order_type_combo.setCurrentText("LIMIT")
    getattr(tab, method)()

    assert [(k, t) for k, t, _ in shown] == [("warning", "Symbols Skipped")]  # no validation error
    assert {o.symbol for o in tab.all_orders} == {"MUU"}
    assert len(tab.all_orders) == 4
    assert all(o.order_type == "LIMIT" and o.limit_price == 11.6 for o in tab.all_orders)


def test_stop_limit_carries_both_prices(tmp_path, monkeypatch):
    tab, _ = _load_tab(tmp_path, monkeypatch, {"MAIN": 5}, _limit_sheet("STOP_LIMIT"))
    tab.order_type_combo.setCurrentText("STOP_LIMIT")
    tab.load_from_excel()
    assert tab.all_orders and all(o.limit_price == 11.6 and o.stop_price == 11.6 for o in tab.all_orders)


def test_market_order_type_still_has_no_prices(tmp_path, monkeypatch):
    tab, _ = _load_tab(tmp_path, monkeypatch, {"MAIN": 5}, _limit_sheet("MARKET"))
    tab.order_type_combo.setCurrentText("MARKET")
    tab.load_from_excel()
    assert tab.all_orders and all(o.limit_price is None and o.stop_price is None for o in tab.all_orders)


def test_sell_all_added_account_gets_the_symbols_limit_price(tmp_path, monkeypatch):
    # JOINT has no MUU row in Excel but appears for another symbol, and holds MUU in Schwab.
    # SELL ALL adds an order for it; with LIMIT it must carry MUU's limit price or validation fails.
    us.set_control_account("MAIN")
    data = make_data([("MAIN", "MUU", 1), ("ORO", "MUU", 1), ("Joint", "AMD", 3)])
    data["order_types"] = ["LIMIT"] * 3
    data["current_prices"] = [11.6, 11.6, 440.0]
    data["limit_prices"] = [11.6, 11.6, 440.0]
    data["sell_markers"] = {"MUU": True, "AMD": False}
    out = run_sell(data, {"MAIN": 1, "ORO": 2, "Joint": 7}, symbols=("MUU",))
    i = next(i for i, (a, s) in enumerate(zip(out["accounts"], out["symbols"])) if a == "Joint" and s == "MUU")
    assert out["quantities"][i] == 7 and out["limit_prices"][i] == 11.6
