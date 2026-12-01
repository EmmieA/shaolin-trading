"""
Tests for account exclusion (column-header checkboxes on the Buy/Sell tabs).
"""
import os
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtWidgets import QApplication, QTableWidget

from src.gui_pyqt.orders_common import OrderTableManager, filter_orders


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def make_order(symbol, account, qty=10, action="BUY"):
    return SimpleNamespace(symbol=symbol, account=account, quantity=qty,
                           action=action, current_price=10.0)


ORDERS = [
    make_order("AMD", "IRA"), make_order("AMD", "MIRA"),
    make_order("AAPL", "IRA"), make_order("AAPL", "MIRA"),
]


def test_filter_no_exclusions_keeps_checked_symbols():
    result = filter_orders(ORDERS, {"AMD"})
    assert [(o.symbol, o.account) for o in result] == [("AMD", "IRA"), ("AMD", "MIRA")]


def test_filter_excludes_account_for_every_symbol():
    result = filter_orders(ORDERS, {"AMD", "AAPL"}, {"MIRA"})
    assert {(o.symbol, o.account) for o in result} == {("AMD", "IRA"), ("AAPL", "IRA")}


def test_filter_unchecked_symbol_stays_out_even_if_account_included():
    assert filter_orders(ORDERS, set(), set()) == []


def test_filter_all_accounts_excluded_gives_nothing():
    assert filter_orders(ORDERS, {"AMD"}, {"IRA", "MIRA"}) == []


def test_filter_unknown_excluded_account_is_harmless():
    assert len(filter_orders(ORDERS, {"AMD"}, {"NOPE"})) == 2


@pytest.fixture
def manager(qapp):
    table = QTableWidget()
    mgr = OrderTableManager(table)
    mgr.organize_by_symbol(ORDERS)
    mgr.display_orders()
    return mgr


def test_header_click_toggles_account(manager):
    # Columns: 0 Include, 1 Symbol, 2 Buy At, 3 Limit, 4 IRA, 5 MIRA
    assert manager.get_excluded_accounts() == set()
    manager.table.horizontalHeader().sectionClicked.emit(5)
    assert manager.get_excluded_accounts() == {"MIRA"}
    manager.table.horizontalHeader().sectionClicked.emit(5)
    assert manager.get_excluded_accounts() == set()


def test_non_account_header_click_is_ignored(manager):
    for col in (0, 1, 2, 3, 6, 7):  # Include, Symbol, Buy At, Limit, Action, Total
        manager.toggle_account_column(col)
    assert manager.get_excluded_accounts() == set()


def test_exclusions_survive_redisplay_but_reset_clears_them(manager):
    manager.toggle_account_column(5)
    manager.organize_by_symbol(ORDERS)  # what Reload does
    manager.display_orders()
    assert manager.get_excluded_accounts() == {"MIRA"}
    manager.reset_account_exclusions()  # what a fresh Load does
    assert manager.get_excluded_accounts() == set()


def test_exclusion_for_account_missing_after_reload_is_ignored(manager):
    manager.toggle_account_column(5)
    manager.organize_by_symbol([o for o in ORDERS if o.account == "IRA"])
    manager.display_orders()
    assert manager.get_excluded_accounts() == set()


def test_excluded_header_tooltip_and_quantities_untouched(manager):
    manager.toggle_account_column(5)
    assert "EXCLUDED" in manager.table.horizontalHeaderItem(5).toolTip()
    assert "EXCLUDED" not in manager.table.horizontalHeaderItem(4).toolTip()
    assert manager.table.item(0, 5).text() == "10"


def test_header_checkbox_state_is_stored_for_painting(manager):
    from src.gui_pyqt.orders_common import ACCOUNT_CHECK_ROLE
    hdr = manager.table.horizontalHeader()
    model = hdr.model()
    from PyQt6.QtCore import Qt
    state = lambda c: model.headerData(c, Qt.Orientation.Horizontal, ACCOUNT_CHECK_ROLE)
    assert state(4) is True and state(5) is True      # accounts included
    assert state(1) is None and state(6) is None      # Symbol / Action: no checkbox
    manager.toggle_account_column(5)
    assert state(5) is False and state(4) is True


def test_account_header_paints_and_reserves_room_for_icon(manager):
    from src.gui_pyqt.orders_common import AccountHeaderView
    hdr = manager.table.horizontalHeader()
    assert isinstance(hdr, AccountHeaderView)
    manager.table.show()
    hdr.grab()  # exercises paintSection without error
    plain = hdr.sectionSizeHint(1)
    account = hdr.sectionSizeHint(5)
    assert account >= AccountHeaderView.ICON_SIZE + AccountHeaderView.ICON_GAP
    assert plain > 0


def test_include_column_never_draws_focus_indicator(manager):
    from PyQt6.QtWidgets import QStyleOptionViewItem, QStyle
    delegate = manager.table.itemDelegateForColumn(0)
    option = QStyleOptionViewItem()
    option.state |= QStyle.StateFlag.State_HasFocus
    delegate.initStyleOption(option, manager.table.model().index(0, 0))
    assert not (option.state & QStyle.StateFlag.State_HasFocus)
    # other columns keep the default delegate
    assert manager.table.itemDelegateForColumn(1) is not delegate
