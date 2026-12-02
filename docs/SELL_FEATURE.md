# SELL Feature

Reference for how BUY and SELL tabs share one Excel sheet and how the SELL tab decides what to sell. Code is the source of truth; anchors below are `file::symbol`.

## Data model

One sheet (`EXCEL_SHEET_NAME`, default `TradingInterface`) feeds both tabs. Layout and ranges: `EXCEL_FORMAT.md`.

| Tab | Shows | Code |
|---|---|---|
| Buy | Symbols with non-zero quantities, **excluding** symbols marked `X` in the SELL marker column | `buy_tab.py::load_from_excel` (filters via `excel_data['sell_markers']`) |
| Sell | **Only** symbols marked `X`/`x`, with quantities adjusted by the ORO logic below | `sell_tab.py::load_from_excel`, `refresh_from_excel` |

- Marker column is read from `CELL_SELL_MARKER` (e.g. `O2:O50`) by `excel_reader_matrix.py` and returned as `sell_markers: {symbol: bool}`.
- `EXCEL_SHEET_NAME_BUY` / `EXCEL_SHEET_NAME_SELL` are optional overrides in `config.py`; both default to `EXCEL_SHEET_NAME`.
- To move a symbol from Buy to Sell: add `X` in the marker column. Remove it to move back.
- No marked symbols: the SELL tab shows an info dialog and disables submit.

## ORO logic

`sell_tab.py::_apply_oro_logic` runs for every marked symbol, on both load and refresh. The **control account** (default `ORO`, changeable in Settings > Trading Configuration > SELL Control Account; saved in `data/user_settings.json`, read via `src/user_settings.py`) is a control signal comparing the Excel quantity with the live Schwab position:

| Comparison (ORO Excel vs ORO Schwab) | Mode | Result |
|---|---|---|
| equal | SELL ALL | Every account's quantity is replaced with its Schwab position. Accounts with a 0 Schwab position are skipped. Accounts held at Schwab but absent from Excel are **added** as new SELL orders (order type and duration copied from the first Excel row, broker `SCHWAB`). |
| Excel less | SELL PARTIAL | Excel quantities are used unchanged. |
| Excel greater | Error | Critical dialog, then `ValueError`; the whole load stops. |

Edge cases:
- Control account has a blank or zero Excel quantity for a marked symbol (the reader drops those rows): **no orders are created for that symbol for any account**; other symbols continue. The Sell tab shows a "Symbols Skipped" dialog; Cancel & Replace shows a warning and does not cancel the existing orders. Most likely cause: wrong control account in Settings, or the account should have been excluded with the column-header checkbox. Rows are removed by `user_settings.drop_symbol_rows`.
- Account in Excel but not at Schwab: left alone, no error.
- No authenticated Schwab client: critical dialog, then exception (load stops).

Example (MSFT marked, Excel ORO=100, IRA=25; Schwab ORO=100, IRA=40): ORO equal, so orders become ORO=100, IRA=40. If Excel ORO were 60 (less), orders stay ORO=60, IRA=25.

## Excluding an account

Unchecking an account's column header on the Sell tab drops that account's orders at submit time, for every symbol. It is a filter only: the ORO logic already ran at load/refresh and is **not** recomputed. Excluding `ORO` (a real account that is also the control signal) removes only ORO's own order; the other accounts still sell in whatever mode (SELL ALL / SELL PARTIAL) ORO's numbers selected. Cancel & Replace only replaces for accounts in the original group (`active_orders_tab.py::cancel_and_replace_group`).

## Position lookup

`schwab_client.py::get_positions_for_symbol(symbol, account_names) -> {account_name: qty}`
- Uses `get_account(..., fields=POSITIONS)` per account and reads `longQuantity` only: **short positions are not handled**.
- Symbol comparison is case-insensitive.
- `PAPER_TRADING=True` returns 0 for every account without calling Schwab.

## Gotchas

- **SELL tab effectively errors in paper trading.** Positions are all 0, so any marked symbol whose ORO Excel quantity is above 0 triggers the "greater" error. Test the SELL path with live authentication and small quantities, or temporarily accept this limitation. (Derived from reading the code, not run.)
- **Lookup failures look like zero positions.** A missing account hash, a non-200 response, or an exception for an account is recorded as 0 (logged, not raised). If the ORO lookup fails, the user sees the misleading "cannot sell more than you own" error. Check `logs/` for the real cause.
- The control account is chosen in Settings (dropdown of `ACCOUNT_HASH_*` names, never empty, default `ORO`). The name must match an Excel column header (case-insensitive); if it doesn't, every marked symbol is dropped (no orders) and the "Symbols Skipped" dialog lists them. The change applies to the next load/refresh/Cancel & Replace, not to orders already loaded. The rest of this doc still says "ORO" as shorthand for the control account.
- **The ORO rules are implemented twice:** `sell_tab.py::_apply_oro_logic` (load/refresh) and `active_orders_tab.py::_apply_oro_logic_for_symbol` (Cancel & Replace on a SELL group). Replacement orders must match the original load, so change both together. Cancel & Replace also aborts if the symbol is no longer marked `X`.
- The marker column is optional. If `CELL_SELL_MARKER` is unset, no symbol is ever marked, so the SELL tab always reports nothing to sell and the BUY tab excludes nothing.

## Manual test checklist (live auth; use small quantities)

- [ ] Only `X`-marked symbols appear on the SELL tab; they are absent from the BUY tab
- [ ] ORO equal: quantities replaced by Schwab positions; zero-position accounts skipped
- [ ] ORO less: Excel quantities kept
- [ ] ORO greater: error dialog, load stops
- [ ] Control account blank/zero for a symbol: no orders for that symbol for any account, dialog shown, other symbols still load
- [ ] Account held at Schwab but not in Excel is added in SELL ALL mode
- [ ] Refresh applies the same logic as load
- [ ] Cancel & Replace on a SELL ALL group keeps the Schwab-derived quantities (not Excel's)
- [ ] Cancel & Replace on a SELL PARTIAL group keeps the Excel quantities
- [ ] Cancel & Replace with ORO Excel above Schwab shows the error and aborts
- [ ] Expired token / unauthenticated client shows the authentication dialog
- [ ] Unchecking an account header removes that account from the submit confirmation and from the orders sent; Reload keeps it unchecked
- [ ] Cancel & Replace does not create an order for an account that was excluded at submit time

## Not implemented

- Showing current Schwab positions in the SELL table (only `_apply_oro_logic` calls `get_positions_for_symbol`)
- Batched position retrieval (one `get_account` call per account per symbol today)
- Audit logging of the ORO decision beyond the application log
