"""
Manual orders tab - type in a symbol, prices and per-account quantities and
submit to Schwab. Not connected to Excel (fallback when ThinkOrSwim is down).
"""
import uuid

import qtawesome as qta

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
    QLabel, QMessageBox, QHeaderView, QComboBox, QDialog, QLineEdit, QSpinBox,
    QGridLayout,
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from loguru import logger

from config import Config
from src.schwab_client import Schwab401Error, get_account_hash_mapping
from src.database.db import OrderDatabase
from src.database.models import TrackedOrder, OrderStatus
from src.gui_pyqt.components import TabTitle, StyledCheckboxItem, StyledConfirmationDialog
from src.manual_order_builder import (
    build_manual_orders, extract_quote_price, LIMIT_TYPES, STOP_TYPES,
)

ORDER_TYPES = ['MARKET', 'LIMIT', 'STOP', 'STOP_LIMIT']
DURATIONS = ['DAY', 'GTC', 'GTC_EXT', 'EXT', 'EXTO', 'GTC_EXTO', 'AM', 'PM']


class ManualOrderTab(QWidget):
    """Tab for typing in a single-symbol order across accounts."""

    orders_submitted = pyqtSignal(list)

    def __init__(self, db: OrderDatabase, schwab_client=None, main_window=None):
        super().__init__()
        self.db = db
        self.schwab_client = schwab_client
        self.main_window = main_window
        self.init_ui()
        self.update_price_fields()

    def init_ui(self):
        layout = QVBoxLayout()
        self.setLayout(layout)
        layout.addWidget(TabTitle("Manual Order (no Excel)"))

        form = QGridLayout()
        form.setHorizontalSpacing(16)
        layout.addLayout(form)

        self.action_combo = QComboBox()
        self.action_combo.addItems(['BUY', 'SELL'])

        self.symbol_edit = QLineEdit()
        self.symbol_edit.setPlaceholderText("e.g. AAPL")
        self.symbol_edit.setMaxLength(10)
        self.symbol_edit.editingFinished.connect(self.refresh_quote)

        self.order_type_combo = QComboBox()
        self.order_type_combo.addItems(ORDER_TYPES)
        default_type = Config.DEFAULT_ORDER_TYPE
        self.order_type_combo.setCurrentText(default_type if default_type in ORDER_TYPES else 'LIMIT')
        self.order_type_combo.currentTextChanged.connect(self.update_price_fields)

        self.duration_combo = QComboBox()
        self.duration_combo.addItems(DURATIONS)
        self.duration_combo.setCurrentText(Config.DEFAULT_ORDER_DURATION)

        self.stop_edit = QLineEdit()
        self.stop_edit.setPlaceholderText("trigger price")

        self.limit_edit = QLineEdit()
        self.limit_edit.setPlaceholderText("limit price")

        self.quote_btn = QPushButton("Refresh quote")
        self.quote_btn.clicked.connect(lambda: self.refresh_quote(force=True))
        self.quote_label = QLabel("")

        form.addWidget(QLabel("Action:"), 0, 0)
        form.addWidget(self.action_combo, 0, 1)
        form.addWidget(QLabel("Symbol:"), 0, 2)
        form.addWidget(self.symbol_edit, 0, 3)
        form.addWidget(QLabel("Order Type:"), 1, 0)
        form.addWidget(self.order_type_combo, 1, 1)
        form.addWidget(QLabel("Duration:"), 1, 2)
        form.addWidget(self.duration_combo, 1, 3)
        form.addWidget(QLabel("Execution price (stop):"), 2, 0)
        form.addWidget(self.stop_edit, 2, 1)
        form.addWidget(QLabel("Limit price:"), 2, 2)
        form.addWidget(self.limit_edit, 2, 3)
        form.addWidget(self.quote_btn, 2, 4)
        form.addWidget(self.quote_label, 2, 5)
        form.setColumnStretch(6, 1)

        # Accounts table
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Include", "Account", "Quantity"])
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setDefaultAlignment(Qt.AlignmentFlag.AlignCenter)
        self.table.setIconSize(QSize(28, 28))
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.cellClicked.connect(self._handle_cell_click)
        self.table.itemChanged.connect(self._on_quantity_changed)
        layout.addWidget(self.table)
        self.load_accounts()

        bottom = QHBoxLayout()
        self.status_label = QLabel("")
        bottom.addWidget(self.status_label, 1)
        self.submit_btn = QPushButton(" Submit Orders")
        self.submit_btn.setIcon(qta.icon('mdi6.send', color='white'))
        self.submit_btn.setIconSize(QSize(28, 28))
        self.submit_btn.setStyleSheet(
            "QPushButton { background-color: #4CAF50; color: white; padding: 10px;"
            " font-weight: bold; border-radius: 8px; border: none; }"
            "QPushButton:hover { background-color: #45a049; }"
            "QPushButton:pressed { background-color: #3d8b40; }"
            "QPushButton:disabled { background-color: rgba(128, 128, 128, 0.3);"
            " color: rgba(255, 255, 255, 0.5); }"
        )
        self.submit_btn.clicked.connect(self.submit_orders)
        bottom.addWidget(self.submit_btn)
        layout.addLayout(bottom)

    def load_accounts(self):
        """List every ACCOUNT_HASH_* account from the environment."""
        names = sorted(n.upper() for n in get_account_hash_mapping())
        self.table.setRowCount(len(names))
        self.table.blockSignals(True)
        for row, name in enumerate(names):
            check = StyledCheckboxItem(icon_size=28)
            check.setCheckState(Qt.CheckState.Checked)
            self.table.setItem(row, 0, check)

            item = QTableWidgetItem(name)
            item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
            font = item.font()
            font.setBold(True)
            item.setFont(font)
            self.table.setItem(row, 1, item)

            self.table.setItem(row, 2, self._quantity_item(0))
        self.table.blockSignals(False)
        if not names:
            self.status_label.setText("No ACCOUNT_HASH_* accounts found in .env")

    @staticmethod
    def _quantity_item(value):
        item = QTableWidgetItem(str(value))
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEditable)
        return item

    def _handle_cell_click(self, row, col):
        """Toggle the Include checkbox when its cell is clicked."""
        if col == 0:
            item = self.table.item(row, col)
            if isinstance(item, StyledCheckboxItem):
                item.toggle()

    def _on_quantity_changed(self, item):
        """Reject anything that isn't a whole number between 0 and the max."""
        if item.column() != 2:
            return
        try:
            qty = int(item.text().strip())
            if qty < 0 or qty > Config.MAX_SHARES_PER_ORDER:
                raise ValueError
        except ValueError:
            self.table.blockSignals(True)
            item.setText("0")
            self.table.blockSignals(False)
            QMessageBox.warning(
                self, "Invalid Quantity",
                f"Quantity must be a whole number from 0 to {Config.MAX_SHARES_PER_ORDER}."
            )

    def _quantities(self):
        """Account -> quantity for every checked account."""
        quantities = {}
        for row in range(self.table.rowCount()):
            check = self.table.item(row, 0)
            if check.checkState() != Qt.CheckState.Checked:
                continue
            quantities[self.table.item(row, 1).text()] = int(self.table.item(row, 2).text() or 0)
        return quantities

    def set_submit_button_enabled(self, enabled: bool):
        """Enable or disable submit button with matching icon color (same as Buy tab)."""
        self.submit_btn.setEnabled(enabled)
        self.submit_btn.setIcon(qta.icon('mdi6.send', color='white' if enabled else 'gray'))

    def update_price_fields(self):
        order_type = self.order_type_combo.currentText()
        self.stop_edit.setEnabled(order_type in STOP_TYPES)
        self.limit_edit.setEnabled(order_type in LIMIT_TYPES)

    def refresh_quote(self, force=False):
        """Fill the limit price from the current quote (user can still edit it)."""
        symbol = self.symbol_edit.text().strip().upper()
        if not symbol or not self.schwab_client:
            return
        price = extract_quote_price(self.schwab_client.get_quote(symbol), symbol)
        if price is None:
            self.quote_label.setText("No quote available")
            return
        self.quote_label.setText(f"Last: ${price:.2f}")
        if force or not self.limit_edit.text().strip():
            self.limit_edit.setText(f"{price:.2f}")

    @staticmethod
    def _parse_price(text):
        text = text.replace('$', '').strip()
        if not text:
            return None
        return float(text)

    def submit_orders(self):
        try:
            stop_price = self._parse_price(self.stop_edit.text()) if self.stop_edit.isEnabled() else None
            limit_price = self._parse_price(self.limit_edit.text()) if self.limit_edit.isEnabled() else None
        except ValueError:
            QMessageBox.warning(self, "Invalid Price", "Prices must be numbers.")
            return

        quantities = self._quantities()
        action = self.action_combo.currentText()
        order_type = self.order_type_combo.currentText()
        duration = self.duration_combo.currentText()

        orders, errors = build_manual_orders(
            self.symbol_edit.text(), action, order_type, duration,
            stop_price, limit_price, quantities,
        )
        if errors:
            QMessageBox.critical(self, "Cannot Submit", "\n".join(errors))
            return

        if not self.schwab_client:
            QMessageBox.critical(
                self, "Schwab Client Not Available",
                "Schwab client not available. Please restart the application or re-authenticate in Settings."
            )
            return

        symbol = orders[0].symbol
        lines = [f"  {o.account}: {o.quantity}" for o in orders]
        prices = []
        if stop_price and order_type in STOP_TYPES:
            prices.append(f"stop ${stop_price:.2f}")
        if limit_price and order_type in LIMIT_TYPES:
            prices.append(f"limit ${limit_price:.2f}")
        message = (
            f"{action} {symbol} - {order_type} ({duration})"
            f"{' - ' + ', '.join(prices) if prices else ''}\n\n"
            + "\n".join(lines) + "\n\n"
            + ('⚠️ PAPER TRADING MODE - Orders will be simulated' if Config.PAPER_TRADING
               else '⚠️ LIVE TRADING - Orders will be executed for real!')
        )
        dialog = StyledConfirmationDialog(
            parent=self, message=message, submit_text="Send It!",
            is_paper_trading=Config.PAPER_TRADING,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        self.set_submit_button_enabled(False)
        self.status_label.setText("Submitting orders...")
        try:
            result = self.schwab_client.submit_orders(orders)
            results = result.get('results', [])
            ok = [r for r in results if r.get('status') in ('SUBMITTED', 'SIMULATED')]
            failed = [r for r in results if r.get('status') not in ('SUBMITTED', 'SIMULATED')]

            # Record everything Schwab accepted, even on a partial result
            batch_id = str(uuid.uuid4())
            for r in ok:
                o = r['order']
                self.db.add_order(TrackedOrder(
                    account=o.account, symbol=o.symbol, quantity=o.quantity,
                    action=o.action, order_type=o.order_type,
                    limit_price=o.limit_price, stop_price=o.stop_price,
                    duration=o.duration,
                    status=OrderStatus.SIMULATED if Config.PAPER_TRADING else OrderStatus.SUBMITTED,
                    schwab_order_id=r.get('order_id'), batch_id=batch_id,
                ))
            verb = 'simulated' if Config.PAPER_TRADING else 'submitted'
            if failed:
                detail = "\n".join(f"{r['order'].account}: {r.get('error', 'failed')}" for r in failed)
                self.status_label.setText(f"⚠️ {len(ok)} {verb}, {len(failed)} failed")
                QMessageBox.warning(
                    self, "Partial Success",
                    f"{len(ok)} orders {verb}. {len(failed)} failed:\n\n{detail}"
                )
            else:
                self.status_label.setText(f"✓ {len(ok)} orders {verb}")
                QMessageBox.information(self, "Success", f"Successfully {verb} {len(ok)} orders.")
            if ok:
                self.orders_submitted.emit([r['order'] for r in ok])
                self.table.blockSignals(True)
                for row in range(self.table.rowCount()):
                    self.table.item(row, 2).setText("0")
                self.table.blockSignals(False)
        except Schwab401Error:
            self.status_label.setText("❌ Authentication expired")
            if self.main_window and hasattr(self.main_window, 'handle_401_error'):
                self.main_window.handle_401_error()
            else:
                QMessageBox.critical(
                    self, "Authentication Expired",
                    "Please go to Settings and click 'Re-authenticate with Schwab'."
                )
        except Exception as e:
            logger.error(f"Manual order submission failed: {e}")
            self.status_label.setText(f"❌ Submission failed: {e}")
            QMessageBox.critical(self, "Submission Failed", f"Failed to submit orders:\n\n{e}")
        finally:
            self.set_submit_button_enabled(True)
