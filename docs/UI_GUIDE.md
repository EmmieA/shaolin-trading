# UI Guide

PyQt6 UI conventions. Code is the source of truth; anchors are `file::symbol`. Icons come from QtAwesome.

## Theme

There is no Material/`qt-material` layer (it is not installed or imported). The whole theme is one hand-written QSS string in `main.py::apply_custom_styles`, applied once in `main()` before `MainWindow` is created, plus `QFont("Segoe UI", 12)` as a fallback.

Palette (from the `apply_custom_styles` docstring): accent teal `#14b8a6`, background `#1e1e1e`, surface `#252525`, border `#3a3a3a`, text `#e0e0e0`, success `#22c55e`, danger `#ef4444`.

To restyle globally, edit the QSS in `apply_custom_styles` and restart (`scripts/run_windows.sh`). Per-widget styling lives in `components.py` and inline `setStyleSheet` calls in the tabs.

Gotchas:
- Component colors are **not** taken from the palette. `StatusLabel` uses `#28a745` / `#dc3545` / `#ffc107`, `ChipButton`/`OutlinedButton` take any hex (Material colors by convention), and `StyledCheckboxItem` uses `#28a745` / `#6c757d`. Expect small color mismatches if you reuse the palette.
- `main.py` styles `QPushButton#submit_button`, but no widget sets that object name, so the rule is dead. The Buy/Sell submit buttons are styled inline (`submit_btn.setStyleSheet`), and `StyledConfirmationDialog` uses `#submitButton` / `#cancelButton` in its own stylesheet.
- QSS is not full CSS: `box-shadow` and `text-transform` are not supported by Qt. (`ChipButton` sets `text-transform: none`, which Qt ignores.)
- Selecting buttons by text (`QPushButton[text*="Cancel"]`) is fragile; prefer `setObjectName` plus an `#id` selector.

## Components (`src/gui_pyqt/components.py`)

Usage counts are references in `src/` outside `components.py`.

| Component | Purpose | Used |
|---|---|---|
| `TabTitle(text)` | 18pt tab header (object name `tabTitle`, rich text) | yes |
| `ChipButton(text, icon, color, icon_size)` | Tinted pill button: translucent fill from `color`, colored text/icon | yes |
| `OutlinedButton(text, icon, color, icon_size=24)` | Transparent button with colored border, for secondary/destructive actions | yes |
| `ScrollResistantComboBox` | Ignores mouse wheel unless focused, so scrolling a page can't change a combo | yes (Active Orders) |
| `IconLabel(text, icon, icon_color)` | Icon + text; `setText`, `setIcon`, `setIconColor` | yes (Settings) |
| `StyledCheckboxItem(icon_size=24)` | Table checkbox drawn with icons, immune to the Windows theme | yes |
| `StyledConfirmationDialog(parent, message, submit_text, is_paper_trading)` | Submit confirmation; purple border in paper mode, green when live; submit is deliberately not the default button | yes |
| `SectionTitle`, `StatusLabel`, `InfoLabel`, `Card`, `create_tab_title`, `create_section_title` | Unused today (no references outside `components.py`) | no |

Rules and gotchas:
- A `&` in Qt button text is a mnemonic. Write `"Cancel && Replace"` to show one `&`.
- `ChipButton` / `OutlinedButton` colors must be 6-digit hex (`_hex_to_rgb` slices `#rrggbb`); names and 3-digit hex fail.
- Both buttons prepend a space to the text when an icon is given.
- `StyledCheckboxItem` is a `QTableWidgetItem` that does **not** toggle itself: its flags are enabled-only, so the table's click handler must call `toggle()`. Its icon size is controlled by the table's `setIconSize`, not the constructor argument.
- For submission dialogs, keep the confirm button non-default (existing safety choice).

To add a component: subclass the Qt widget, call `setObjectName`, scope the QSS to `Widget#name`, and put it in `components.py`. Duplicated inline styles in tabs are what the components replaced.

## Order tables (Buy and Sell)

`orders_common.py::OrderTableManager` builds both tables. Columns: Include | Symbol | Buy At | Limit Price | one column per account | Action | Total Shares.
- **Include** (per row) controls which symbols are submitted.
- **Account headers** carry a checkbox icon. Click a header to exclude that account for *every* symbol (the column dims and its tooltip says EXCLUDED); click again to include it. Exclusions persist across Reload from Excel (matched by account name) and reset on Load. The submit confirmation lists excluded accounts. The checkbox sits at the right edge of the header and is painted by `orders_common.py::AccountHeaderView` (Qt always draws a header item's own icon on the left); its size is `AccountHeaderView.ICON_SIZE` (22px). Icons are `mdi6.checkbox-marked` / `checkbox-blank-outline`.

## Spacing (`src/gui_pyqt/spacing.py`)

Scale: `SPACING_NONE`=0, `XS`=4, `SM`=8, `MD`=16, `LG`=24, `XL`=32, `XXL`=48 (8px grid).

Only `add_vertical_spacer(layout, size="md")` is used (Buy, Sell, Active Orders, History). It accepts a name (`"xs"`..`"xxl"`, `"none"`) or an int in pixels; an unknown name falls back to 16. The rest of the module has no callers in `src/`: `add_horizontal_spacer`, `add_stretch`, `create_spacer_widget`, `create_expanding_spacer`, `Section`, `HSpacer`, `VSpacer`, `configure_layout`, and the `BUTTON_ROW_SPACING` / `SECTION_SPACING` / `FORM_FIELD_SPACING` / `CARD_PADDING` constants. `examples/spacing_example.py` demonstrates them.

## Icons (QtAwesome)

```python
import qtawesome as qta
button.setIcon(qta.icon('mdi6.send', color='white'))
button.setIconSize(QSize(28, 28))
```

- Prefer the `mdi6.` family (Material Design Icons 6); nearly every icon in the app uses it. A few `fa5s.` (Font Awesome 5 solid) and one `mdi.` (MDI 5) name exist. Mixing families is fine but names differ between `mdi.` and `mdi6.`, so a wrong name raises at runtime when the widget is built.
- Always pass `color=`. The default is the application *palette's* text color, and the dark theme here is set through QSS, not the palette, so a default icon can come out dark on the dark background.
- QtAwesome has a `color_disabled` option (palette-based by default), but the app uses explicit colors instead: Buy/Sell start the submit icon gray and swap it when the button is enabled.
- Browse and copy icon names with the `qta-browser` command (a QtAwesome console script; run it from the Windows venv). `mdi6.` names are the Material Design Icons names with the `mdi6.` prefix.
- Icons used today: `mdi6.send` (submit), `close` / `close-circle`, `check-circle`, `swap-horizontal` (replace), `refresh`, `run-fast` (sell tab), `cog` (settings), `book-open-variant`, `archive-clock-outline`, `chart-areaspline`, `microsoft-excel`, `account-lock`, `alert` / `alert-circle`, `delete-sweep`, `progress-clock`, `checkbox-marked` / `checkbox-blank-outline`.
- PyInstaller: `shaolin_trading.spec` uses `collect_all('qtawesome')` so the icon fonts are bundled. Verify icons render in the built `.exe`, since a missing font shows blank icons without an error.

## Manual Orders tab

`src/gui_pyqt/manual_tab.py` is a fallback for when the Excel/ThinkOrSwim flow is unavailable. It is not connected to Excel. The user types a symbol, picks BUY/SELL, order type and duration, and enters an execution price (the stop trigger, used for STOP and STOP_LIMIT) and a limit price (LIMIT and STOP_LIMIT). The limit price is prefilled from `SchwabClient.get_quote()` and stays editable. The table lists every `ACCOUNT_HASH_*` account with an include checkbox and a share quantity. Order building and validation live in `src/manual_order_builder.py` (unit tested in `tests/test_manual_orders.py`); submission reuses `SchwabClient.submit_orders` and records results in the DB under one `batch_id`.

## Price History tab (temporary)

`src/gui_pyqt/history_export_tab.py` is the last tab, added so a teammate can export daily candles without asking for a script run. The user enters a symbol and a start year, the app fetches daily candles from Schwab through the shared `SchwabClient` (regular hours only; Schwab's daily candles are split-adjusted), then a Save dialog writes `Date,Open,High,Low,Close,Volume` as a CSV. Prices keep Schwab's exact digits, and today's candle is left out until the 4pm Eastern close. It is read-only. Fetching, row conversion and CSV writing live in `src/price_history_export.py` (unit tested in `tests/test_price_history_export.py`); an expired token goes through the usual `handle_401_error` flow. To remove it, delete those three files and the `HistoryExportTab` lines (marked `TEMPORARY`) in `main_window.py`, then drop this section.
