# Excel Format

How the app reads orders from the workbook. Code: `src/excel_reader_matrix.py::ExcelMatrixReader` (`read_order_data`, `_matrix_to_orders`). Settings are `.env` values documented in `env.template`.

## Layout

One matrix on one sheet (`EXCEL_SHEET_NAME`, default `TradingInterface`); accounts are columns, symbols are rows.

```
        B      C      D     ...    O      ...   AA
1       IRA    Joint  Roth         SELL         Price
2  AAPL 10     15     20
3  MSFT 25     30     0            X            187.20
```

| Setting | Default in template | Meaning |
|---|---|---|
| `CELL_ACCOUNTS` | `B1:Z1` | Account names (header row) |
| `CELL_SYMBOLS` | `A2:A50` | Ticker per row |
| `CELL_QUANTITIES` | `B2:Z50` | Share quantities |
| `CELL_CURRENT_PRICE` | `AA2:AA50` | Optional price per symbol row |
| `CELL_SELL_MARKER` | `O2:O50` | Optional; `X`/`x` marks a symbol for the SELL tab (`SELL_FEATURE.md`) |

`EXCEL_SHEET_NAME_BUY` / `EXCEL_SHEET_NAME_SELL` optionally override the sheet per tab; both default to `EXCEL_SHEET_NAME`. Sheet name, file path, and all ranges are read when the app starts, so restart after changing `.env`.

## How cells become orders (`_matrix_to_orders`)

- Rows with a blank symbol and columns with a blank account name are skipped.
- A cell becomes an order only if it holds a number above 0. Skipped silently: empty cells, text, zero or negative numbers, and any Excel error (`#DIV/0!`, `#N/A`, `#NAME?`, `#NULL!`, `#NUM!`, `#REF!`, `#VALUE!`, `#ERROR`). So formulas can return an error to mean "no trade".
- Quantities are rounded with Python's `round()` (banker's rounding: 2.5 -> 2, 3.5 -> 4).
- **A fractional quantity that rounds to 0 (below 0.5) is not skipped.** It becomes an order with quantity 0, and `OrderValidator.validate_excel_data` then fails the whole read with "Quantity must be positive", so nothing loads. (Derived from reading the code, not run.) Make formulas return 0 or an error, not small fractions.
- Order **type and duration come from the tab's dropdowns** (defaults `DEFAULT_ORDER_TYPE`, `DEFAULT_ORDER_DURATION`), not from Excel. Each order in a read gets the same type and duration. There is no per-order list format (older notes described `CELL_ACTION` etc.; no such settings exist).
- **Prices:** the price column value becomes `current_price` and is used as the initial limit price for `LIMIT`/`STOP_LIMIT` and the stop price for `STOP`/`STOP_LIMIT` orders. It is not just informational. The tabs can then apply prices entered in their table (`orders_common.py::apply_order_parameters`).
- **Broker:** an order gets broker `SCHWAB` only if `ACCOUNT_HASH_<HEADER, uppercased>` is set; the lookup lowercases both sides but does not convert spaces, so a header of `M IRA` does not match `ACCOUNT_HASH_M_IRA`. Name the Excel header `M_IRA`. The Buy/Sell tabs report a missing `ACCOUNT_HASH_` variable.
- The range sizes are not checked against each other. If `CELL_QUANTITIES` has fewer rows or columns than the symbol and account ranges, the extra symbols/accounts are dropped without any error. Keep the three ranges aligned.
- Validation (`validator.py`): non-empty account and symbol (symbol at most 10 characters, uppercased), quantity a positive integer at most `MAX_SHARES_PER_ORDER`, valid action, required limit/stop prices for the order type.

## Which tab sees what

- **Buy:** every symbol with quantities, except symbols marked `X`.
- **Sell:** only marked symbols, with quantities adjusted by the ORO logic.
- Both tabs let you uncheck an account's column header to leave that account out of the submission (all symbols). This is applied at submit time; nothing in Excel changes.

## How Excel is opened

Each `read_order_data` call starts a new hidden Excel instance (`xw.App(visible=False)`), opens the workbook, reads, then closes the workbook and quits that instance, even on error. Started Excel process ids are tracked and `ExcelMatrixReader.cleanup_excel_instances()` runs when the main window closes. `get_account_order` / `get_symbol_order` (used by Active Orders for display order) reuse an already-running Excel instance when the workbook is open. **The workbook is meant to stay open in your own Excel session**, and this works: the built `.exe` was tested reading it while open, and editing a value then using the Buy tab's reload picked up the change. Don't close the workbook before loading. (Whether unsaved edits are visible to the read was not checked.)

`read_order_data_static` (openpyxl, no Excel needed) exists but nothing calls it, and it does not read the SELL marker column.

Earlier notes warned against keeping the workbook in OneDrive because sync locks the file during RTD updates. That was a field observation, not checked here; keep it on a local drive. RTD formulas (e.g. `=RTD("TOS.RTD", , "LAST", "AAPL")`) work as the price source because values are read after calculation.

## Troubleshooting

| Symptom | Check |
|---|---|
| "Configuration incomplete" at startup | `EXCEL_FILE_PATH` must exist and use forward slashes |
| "Excel data validation failed ... Quantity must be positive" | A fractional quantity under 0.5 (see above); also non-numeric symbol/account issues named in the message |
| No orders / empty tab | Wrong sheet name; ranges don't point at the data; all quantities are 0 or errors; on the Sell tab, no `X` markers |
| Some symbols or accounts missing | Range sizes don't match, blank header or symbol cells, or the account header doesn't match its `ACCOUNT_HASH_` name |
| Failed to open Excel | Something other than your own Excel session is locking the file (sync client, another program); the workbook being open in Excel is normal. Check `logs/` |
