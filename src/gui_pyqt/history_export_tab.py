"""TEMPORARY: Price History tab - export daily and/or intra-day candles to CSV files.

Remove together with src/price_history_export.py (see the note at the top of that file).
"""
from pathlib import Path

import qtawesome as qta
from loguru import logger
from PyQt6.QtCore import QDate, QSize, QStandardPaths, Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QApplication, QDateEdit, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea,
    QVBoxLayout, QWidget,
)

from src.gui_pyqt.components import (
    ChipButton, InfoLabel, OutlinedButton, StatusLabel, TabTitle,
)
from src.gui_pyqt.spacing import add_vertical_spacer
from src.price_history_export import (
    DAILY, MIN_1, MIN_5, candles_to_rows, date_range_error, default_filename, fetch_candles,
    parse_symbols,
    request_budget_text, request_limit_error, timeframes_for, write_csv,
)
from src.schwab_client import Schwab401Error

TIMEFRAME_LABEL = {DAILY: "daily", MIN_1: "1-minute", MIN_5: "5-minute"}

_TEXT_FIELD_STYLE = """
    QPlainTextEdit {
        background-color: #252525;
        color: #e0e0e0;
        border: 1px solid #3a3a3a;
        border-radius: 6px;
        padding: 8px 12px;
    }
    QPlainTextEdit:hover { border-color: #4a4a4a; }
    QPlainTextEdit:focus { border-color: #14b8a6; background-color: #2a2a2a; }
"""

_DATE_STYLE = """
    QDateEdit {
        background-color: #252525;
        color: #e0e0e0;
        border: 1px solid #3a3a3a;
        border-radius: 6px;
        padding: 6px 10px;
        min-width: 120px;
    }
    QDateEdit:hover { border-color: #4a4a4a; }
    QDateEdit:focus { border-color: #14b8a6; }
    QDateEdit:disabled { color: #6c757d; background-color: #1e1e1e; }
"""

_CHECKBOX_STYLE = """
    QPushButton#iconCheck {
        background: transparent;
        border: none;
        color: #e0e0e0;
        padding: 4px 8px 4px 0px;
        min-height: 32px;
        font-size: 11pt;
        text-align: left;
    }
    QPushButton#iconCheck:hover { background: transparent; color: #ffffff; }
    QPushButton#iconCheck:pressed { background: transparent; }
"""


def downloads_dir() -> Path:
    """The current Windows user's Downloads folder.

    Asks the OS (Qt wraps the Windows "known folder" lookup), so it follows a relocated
    Downloads folder; falls back to ~/Downloads, then ~.
    """
    path = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    if path and Path(path).is_dir():
        return Path(path)
    fallback = Path.home() / "Downloads"
    return fallback if fallback.is_dir() else Path.home()


class IconCheckBox(QPushButton):
    """Checkbox drawn like the Buy tab's table checkboxes: a green filled box when checked,
    a gray outline when not. It never takes keyboard focus, so no focus/selection rectangle
    can show up next to it.
    """

    def __init__(self, text: str, checked: bool = False, icon_size: int = 28, parent=None):
        super().__init__(f" {text}", parent)
        self.setObjectName("iconCheck")
        self.setCheckable(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setIconSize(QSize(icon_size, icon_size))
        self.setStyleSheet(_CHECKBOX_STYLE)
        self.toggled.connect(self._update_icon)
        self.setChecked(checked)
        self._update_icon(checked)

    def _update_icon(self, checked: bool):
        if checked:
            self.setIcon(qta.icon('mdi6.checkbox-marked', color='#28a745'))
        else:
            self.setIcon(qta.icon('mdi6.checkbox-blank-outline', color='#6c757d'))


class HistoryExportTab(QWidget):
    """Enter symbols, tick Daily and/or Intra-day, get one CSV per symbol and timeframe."""

    def __init__(self, schwab_client=None, main_window=None):
        super().__init__()
        self.schwab_client = schwab_client
        self.main_window = main_window
        self._out_dir = None
        self.init_ui()

    @staticmethod
    def _helper(text: str) -> InfoLabel:
        """Small grey help text, lined up with the field above it (InfoLabel's default has side padding)."""
        label = InfoLabel(text)
        label.setStyleSheet(label.styleSheet().replace("padding: 4px;", "padding: 0px;"))
        label.setWordWrap(True)
        return label

    @staticmethod
    def _field_label(text: str) -> QLabel:
        label = QLabel(text)
        label.setStyleSheet("font-weight: bold;")
        return label

    def init_ui(self):
        # Scrollable like the Settings tab: the page is taller than the default window once the
        # results list shows, and a scroll bar beats controls squeezing into each other.
        main_layout = QVBoxLayout()
        self.setLayout(main_layout)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        main_layout.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout()
        content.setLayout(layout)

        layout.addWidget(TabTitle("Price History Export"))

        layout.addWidget(self._helper(
            "Downloads the history Schwab provides (all of it, or a date range you pick), one CSV file per symbol and timeframe "
            "(Date, Open, High, Low, Close, Volume), regular market hours only. "
            "Files are saved to your Downloads folder."
        ))
        add_vertical_spacer(layout, "lg")

        # ---- Symbols (left column) and Timeframe (right column), side by side ----
        columns = QHBoxLayout()
        columns.setSpacing(48)
        columns.setAlignment(Qt.AlignmentFlag.AlignTop)

        symbols_col = QVBoxLayout()
        symbols_col.setSpacing(0)
        symbols_col.addWidget(self._field_label("Symbols"))
        add_vertical_spacer(symbols_col, "sm")
        self.symbols_edit = QPlainTextEdit()
        self.symbols_edit.setPlaceholderText("e.g.  NVDA, AMD TSLA JPM")
        self.symbols_edit.setFixedHeight(160)
        self.symbols_edit.setStyleSheet(_TEXT_FIELD_STYLE)
        symbols_col.addWidget(self.symbols_edit)
        add_vertical_spacer(symbols_col, "xs")
        helper = self._helper("Separate symbols with spaces or commas.")
        symbols_col.addWidget(helper)
        symbols_col.addStretch()
        columns.addLayout(symbols_col, 1)

        timeframe_col = QVBoxLayout()
        timeframe_col.setSpacing(0)
        timeframe_col.addWidget(self._field_label("Timeframe"))
        add_vertical_spacer(timeframe_col, "sm")
        self.daily_check = IconCheckBox("Daily", checked=True)
        self.intraday_check = IconCheckBox("Intra-day (1 and 5-minute)")
        timeframe_col.addWidget(self.daily_check, 0, Qt.AlignmentFlag.AlignLeft)
        timeframe_col.addWidget(self.intraday_check, 0, Qt.AlignmentFlag.AlignLeft)
        add_vertical_spacer(timeframe_col, "xs")
        timeframe_col.addWidget(self._helper(
            "Daily: up to 20 years, adjusted for stock splits.   "
            "Intra-day: two files per symbol, 1-minute (about 6 weeks) and 5-minute "
            "(about 8 months); times are US Eastern."
        ))
        add_vertical_spacer(timeframe_col, "sm")
        self.budget_label = QLabel("")        # live "symbols x files = requests" counter
        self.budget_label.setWordWrap(True)
        timeframe_col.addWidget(self.budget_label)
        timeframe_col.addStretch()
        columns.addLayout(timeframe_col, 1)

        layout.addLayout(columns)
        add_vertical_spacer(layout, "md")

        # ---- Date range ----
        layout.addWidget(self._field_label("Date range"))
        add_vertical_spacer(layout, "sm")
        self.all_time_check = IconCheckBox("All time (longest history available)", checked=True)
        layout.addWidget(self.all_time_check)
        date_row = QHBoxLayout()
        today = QDate.currentDate()
        self.start_date = self._make_date_edit(today.addYears(-1), today)
        self.end_date = self._make_date_edit(today, today)
        date_row.addWidget(QLabel("From"))
        date_row.addWidget(self.start_date)
        date_row.addSpacing(16)
        date_row.addWidget(QLabel("To"))
        date_row.addWidget(self.end_date)
        date_row.addStretch()
        layout.addLayout(date_row)
        add_vertical_spacer(layout, "xs")
        layout.addWidget(self._helper(
            "Untick All time to choose start and end dates (inclusive, US Eastern). Schwab only keeps "
            "so much history, so a start date earlier than that returns what exists."
        ))
        self.all_time_check.toggled.connect(self._update_date_enabled)
        self._update_date_enabled(True)
        add_vertical_spacer(layout, "lg")

        # ---- Actions ----
        btn_row = QHBoxLayout()
        self.export_btn = ChipButton(
            text="Download CSVs", icon="mdi6.download", color="#4FC3F7", icon_size=24)
        self.export_btn.clicked.connect(self.export_csv)
        btn_row.addWidget(self.export_btn)
        btn_row.addSpacing(16)
        self.open_folder_btn = OutlinedButton(
            text="Open Downloads folder", icon="mdi6.folder-open-outline", color="#2196F3")
        self.open_folder_btn.setVisible(False)
        self.open_folder_btn.clicked.connect(self.open_folder)
        btn_row.addWidget(self.open_folder_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)
        add_vertical_spacer(layout, "md")

        # ---- Results ----
        self.status_label = StatusLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)
        add_vertical_spacer(layout, "sm")

        self.results_box = QPlainTextEdit()
        self.results_box.setReadOnly(True)
        # Monospace so file names and dates read exactly. Must be a single family here: the app's
        # global stylesheet sets the font, which beats setFont() but not the widget's own stylesheet.
        self.results_box.setStyleSheet(
            _TEXT_FIELD_STYLE + "QPlainTextEdit { font-family: Consolas; font-size: 10pt; }")
        self.results_box.setMinimumHeight(200)
        self.results_box.setVisible(False)
        layout.addWidget(self.results_box, 1)
        layout.addStretch(0)

        self.symbols_edit.textChanged.connect(self._update_budget)
        self.daily_check.toggled.connect(self._update_budget)
        self.intraday_check.toggled.connect(self._update_budget)
        self._update_budget()

    @staticmethod
    def _make_date_edit(value: QDate, maximum: QDate) -> QDateEdit:
        edit = QDateEdit(value)
        edit.setCalendarPopup(True)
        edit.setDisplayFormat("yyyy-MM-dd")
        edit.setMaximumDate(maximum)
        edit.setStyleSheet(_DATE_STYLE)
        return edit

    def _update_date_enabled(self, all_time: bool):
        self.start_date.setEnabled(not all_time)
        self.end_date.setEnabled(not all_time)

    def _update_budget(self, *_):
        """Show how many requests this run will make against the per-run limit."""
        symbols, invalid = parse_symbols(self.symbols_edit.toPlainText())
        text, over = request_budget_text(len(symbols), len(invalid), self._selected_timeframes())
        color = "#dc3545" if over else "rgba(255, 255, 255, 0.7)"
        self.budget_label.setStyleSheet(f"color: {color}; font-weight: 600;")
        self.budget_label.setText(text)

    def _selected_timeframes(self) -> list:
        return timeframes_for(self.daily_check.isChecked(), self.intraday_check.isChecked())

    def _set_progress(self, text: str):
        self.status_label.set_status(text, "info")
        QApplication.processEvents()

    def export_csv(self):
        self.open_folder_btn.setVisible(False)
        self.results_box.clear()
        self.results_box.setVisible(False)

        symbols, invalid = parse_symbols(self.symbols_edit.toPlainText())
        if invalid:
            self.status_label.set_status(
                "❌ These don't look like ticker symbols: " + ", ".join(invalid), "error")
            return
        if not symbols:
            self.status_label.set_status("❌ Enter at least one symbol.", "error")
            return
        timeframes = self._selected_timeframes()
        if not timeframes:
            self.status_label.set_status("❌ Tick Daily, Intra-day, or both.", "error")
            return
        start = end = None
        if not self.all_time_check.isChecked():
            start, end = self.start_date.date().toPyDate(), self.end_date.date().toPyDate()
            range_error = date_range_error(start, end)
            if range_error:
                self.status_label.set_status(f"❌ {range_error}", "error")
                return
        limit_error = request_limit_error(len(symbols), timeframes)
        if limit_error:
            self.status_label.set_status(f"❌ {limit_error}", "error")
            return

        out_dir = downloads_dir()
        self._out_dir = out_dir
        jobs = [(s, tf) for s in symbols for tf in timeframes]
        lines, saved, failed = [], 0, 0
        auth_expired = False

        self.export_btn.setEnabled(False)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            for i, (symbol, tf) in enumerate(jobs, 1):
                name = f"{symbol} {TIMEFRAME_LABEL[tf]}"
                self._set_progress(f"Fetching {name} ({i} of {len(jobs)})...")
                try:
                    candles = fetch_candles(self.schwab_client, symbol, tf, start, end)
                    rows, _dropped = candles_to_rows(candles, tf)
                    if not rows:
                        raise ValueError("No data in that date range" if start else "No completed data yet")
                    path = out_dir / default_filename(symbol, tf, start=start, end=end)
                    write_csv(path, rows)
                except Schwab401Error:
                    auth_expired = True
                    break
                except PermissionError:
                    failed += 1
                    lines.append(f"✗ {name}: can't write the file (is it open in Excel?)")
                    continue
                except Exception as e:
                    logger.error(f"Price history export failed for {name}: {e}")
                    failed += 1
                    lines.append(f"✗ {name}: {e}")
                    continue
                saved += 1
                lines.append(f"✓ {name}: {len(rows)} rows ({rows[0][0]} to {rows[-1][0]}) -> {path.name}")
                logger.info(f"Exported {len(rows)} {tf} rows for {symbol} to {path}")
        finally:
            QApplication.restoreOverrideCursor()
            self.export_btn.setEnabled(True)

        if lines:
            self.results_box.setPlainText("\n".join(lines))
            self.results_box.setVisible(True)

        if auth_expired:
            self.status_label.set_status(
                f"❌ Authentication expired ({saved} saved before it stopped)", "error")
            if self.main_window and hasattr(self.main_window, 'handle_401_error'):
                self.main_window.handle_401_error()
            else:
                QMessageBox.critical(
                    self, "Authentication Expired",
                    "Please go to Settings and click 'Re-authenticate with Schwab'."
                )
            return

        if saved:
            self.open_folder_btn.setVisible(True)
        summary = f"{saved} file(s) saved to {out_dir}"
        if failed:
            summary += f"; {failed} failed"
        if not saved:
            self.status_label.set_status("❌ Nothing was saved", "error")
        else:
            self.status_label.set_status(
                ("⚠️ " if failed else "✓ ") + summary, "warning" if failed else "success")

    def open_folder(self):
        if self._out_dir:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._out_dir)))
