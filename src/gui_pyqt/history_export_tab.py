"""TEMPORARY: Price History tab - export daily candles for one symbol to a CSV file.

Remove together with src/price_history_export.py (see the note at the top of that file).
"""
from datetime import date
from pathlib import Path

import qtawesome as qta
from loguru import logger
from PyQt6.QtCore import QSize, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QMessageBox,
    QPushButton, QSpinBox, QVBoxLayout, QWidget,
)
from PyQt6.QtCore import Qt

from src.gui_pyqt.components import InfoLabel, StatusLabel, TabTitle
from src.price_history_export import (
    MIN_YEAR, candles_to_rows, default_filename, fetch_daily_candles,
    normalize_symbol, write_csv,
)
from src.schwab_client import Schwab401Error


class HistoryExportTab(QWidget):
    """Pick a symbol and a start year, get a CSV of daily Date/Open/High/Low/Close/Volume."""

    def __init__(self, schwab_client=None, main_window=None):
        super().__init__()
        self.schwab_client = schwab_client
        self.main_window = main_window
        self._last_dir = None
        self._saved_path = None
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()
        self.setLayout(layout)
        layout.addWidget(TabTitle("Price History Export"))
        layout.addWidget(InfoLabel(
            "Downloads daily prices for one symbol as a CSV file (Date, Open, High, Low, Close, "
            "Volume): regular market hours, adjusted for stock splits, from January 1 of the "
            "start year to today."
        ))

        row = QHBoxLayout()
        row.setSpacing(12)
        layout.addLayout(row)

        row.addWidget(QLabel("Symbol:"))
        self.symbol_edit = QLineEdit()
        self.symbol_edit.setPlaceholderText("e.g. NVDA")
        self.symbol_edit.setMaxLength(10)
        self.symbol_edit.setFixedWidth(120)
        self.symbol_edit.returnPressed.connect(self.export_csv)
        row.addWidget(self.symbol_edit)

        row.addWidget(QLabel("Start year:"))
        self.year_spin = QSpinBox()
        this_year = date.today().year
        self.year_spin.setRange(MIN_YEAR, this_year)
        self.year_spin.setValue(max(MIN_YEAR, this_year - 3))
        self.year_spin.setFixedWidth(90)
        row.addWidget(self.year_spin)

        self.export_btn = QPushButton(" Export CSV")
        self.export_btn.setIcon(qta.icon('mdi6.download', color='white'))
        self.export_btn.setIconSize(QSize(24, 24))
        self.export_btn.clicked.connect(self.export_csv)
        row.addWidget(self.export_btn)
        row.addStretch()

        status_row = QHBoxLayout()
        self.status_label = StatusLabel("")
        status_row.addWidget(self.status_label, 1)
        self.open_folder_btn = QPushButton("Open folder")
        self.open_folder_btn.setVisible(False)
        self.open_folder_btn.clicked.connect(self.open_folder)
        status_row.addWidget(self.open_folder_btn)
        layout.addLayout(status_row)

        layout.addStretch()

    def export_csv(self):
        self.open_folder_btn.setVisible(False)
        try:
            symbol = normalize_symbol(self.symbol_edit.text())
        except ValueError as e:
            self.status_label.set_status(f"❌ {e}", "error")
            return
        self.symbol_edit.setText(symbol)
        year = self.year_spin.value()

        self.export_btn.setEnabled(False)
        self.status_label.set_status(f"Fetching {symbol}...", "info")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            candles = fetch_daily_candles(self.schwab_client, symbol, year)
            rows, dropped_today = candles_to_rows(candles)
        except Schwab401Error:
            self.status_label.set_status("❌ Authentication expired", "error")
            if self.main_window and hasattr(self.main_window, 'handle_401_error'):
                self.main_window.handle_401_error()
            else:
                QMessageBox.critical(
                    self, "Authentication Expired",
                    "Please go to Settings and click 'Re-authenticate with Schwab'."
                )
            return
        except Exception as e:
            logger.error(f"Price history fetch failed for {symbol}: {e}")
            self.status_label.set_status(f"❌ {e}", "error")
            return
        finally:
            QApplication.restoreOverrideCursor()
            self.export_btn.setEnabled(True)

        start_dir = self._last_dir or self._default_dir()
        path, _ = QFileDialog.getSaveFileName(
            self, "Save price history",
            str(Path(start_dir) / default_filename(symbol, year)),
            "CSV files (*.csv)",
        )
        if not path:
            self.status_label.set_status("Export cancelled (nothing saved)", "warning")
            return

        try:
            write_csv(path, rows)
        except OSError as e:
            logger.error(f"Could not write {path}: {e}")
            self.status_label.set_status("❌ Could not save the file", "error")
            QMessageBox.critical(
                self, "Could Not Save",
                f"Couldn't write the file:\n{path}\n\n{e}\n\nIf it is open in Excel, close it and try again."
            )
            return

        self._saved_path = path
        self._last_dir = str(Path(path).parent)
        msg = f"✓ Saved {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) to {path}"
        if rows[0][0][:4] > str(year):
            msg += f"  -  Schwab has no {symbol} data before {rows[0][0]}"
        if dropped_today:
            msg += "  -  today's session isn't over, so today was left out"
        self.status_label.set_status(msg, "success")
        self.open_folder_btn.setVisible(True)
        logger.info(f"Exported {len(rows)} daily rows for {symbol} from {year} to {path}")

    def open_folder(self):
        if self._saved_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(self._saved_path).parent)))

    @staticmethod
    def _default_dir() -> str:
        docs = Path.home() / "Documents"
        return str(docs if docs.is_dir() else Path.home())
