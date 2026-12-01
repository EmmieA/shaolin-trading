# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

Shaolin Trading is a PyQt6 desktop app (**runs on Windows only**, because xlwings needs Excel; developed from WSL, Python 3.14) that reads calculated share quantities from an Excel workbook (via `xlwings`, so it needs Excel running) and submits the orders to Charles Schwab through the unofficial `schwab-py` library. It places real orders: `PAPER_TRADING` defaults to `True` in `config.py`, so keep it that way when testing.

## Commands

The app runs with **Windows Python**, not WSL Python. Code is edited in WSL and synced by script to a native Windows folder (`C:\Users\<you>\build\shaolin-trading`, override with `WIN_BUILD_DIR`) that holds the Windows venv and the runtime files (`.env`, `tokens/`, `data/`, `logs/`). The scripts never overwrite those runtime files. Never edit code in the build folder; the sync deletes it.

```bash
scripts/build_windows.sh                # sync, create venv, pip install, pytest, PyInstaller, deployment zip
scripts/build_windows.sh --no-install   # skip pip install (also --no-package to skip the zip)
scripts/run_windows.sh                  # sync, then launch main.py from source with the Windows venv

# single test / ad-hoc commands: use the Windows venv in the build folder (run a script above first to sync)
cd /mnt/c/Users/<you>/build/shaolin-trading
./venv/Scripts/python.exe -m pytest tests/test_validator.py::test_name
./venv/Scripts/python.exe verify_excel_config.py
```

- Interactive scripts (`verify_schwab_auth.py`, `get_account_hashes.py`) need a real terminal: run them from PowerShell in the build folder with `venv\Scripts\python.exe`.
- pip must reach a package index. Public `pypi.org` is blocked on the restricted network, so the user's `%APPDATA%\pip\pip.ini` points at a private package index. Never read or print that file or `~/.npmrc` (they contain credentials). `build_windows.sh` stops early if no `index-url` is configured.
- `schwab-py` is pinned (`==1.5.1`) on purpose; upgrade deliberately and re-test auth and order placement.
- `.env` lives in the Windows build folder (copy `env.template` there), not in the WSL repo.
- Building the `.exe` needs Windows Python (PyInstaller can't cross-compile). `build.bat` still works from a native Windows shell.
- No linter is configured. `pytest.ini` limits pytest to `tests/`.

## Architecture

Flow: **Excel → `ExcelMatrixReader` → `OrderBuilder` (validates into pydantic `Order`s via `src/utils/validator.py`) → GUI tabs for review → `SchwabClient.submit_orders` → `OrderDatabase` (SQLite at `data/orders.db`)**.

- `main.py` sets up loguru (daily files in `logs/`), applies the QSS dark theme, and starts `MainWindow`.
- `config.py`: `Config` class reading everything from `.env` located next to the script/exe (`sys.frozen` aware for PyInstaller). Importing it also writes `startup_diagnostic.txt`.
- `src/gui_pyqt/main_window.py` creates **one shared `SchwabClient`, `OrderDatabase`, and `ExcelMatrixReader`** and passes them to every tab (Buy, Sell, Active Orders, History, Settings). Don't instantiate additional clients in tabs, and don't add manual token refresh at runtime; see "Design decisions" in `docs/ARCHITECTURE.md` for why.
- `src/schwab_client.py`: OAuth (token stored in `tokens/schwab_token.json`, manual refresh logic, `Schwab401Error`), order spec building, `_simulate_orders` for paper trading, cancel/status/positions/quotes. Accounts are referenced by name and mapped to Schwab account hashes.
- `src/database/`: `OrderDatabase` (sqlite3, inline migrations such as `_migrate_add_batch_id`) and `TrackedOrder`/`OrderStatus` models. Statuses mix internal values (SUBMITTED, SIMULATED) with Schwab's (WORKING, FILLED, CANCELED/CANCELLED, REPLACED...). Replaced orders are chained via `mark_replaced`.
- Active Orders groups orders by `(symbol, action, batch_id)`; each submission and each Cancel & Replace gets a new `batch_id` (see `docs/ARCHITECTURE.md`). Local DB is the audit trail; Schwab is the source of truth for status, synced on refresh.
- `src/gui_pyqt/orders_common.py`, `components.py`, `spacing.py` hold shared widgets and spacing constants used by the tabs (see `docs/UI_GUIDE.md`).
- eTrade support was tried and removed (commit `def667b`; recover the old `etrade_client.py` and notes with `git show def667b^:src/etrade_client.py`). `Order` only accepts `SCHWAB` as a broker, and `order_builder.py` still carries a `brokers` field from that design.

## Gotchas

- The workbook is designed to stay open in the user's Excel while the app runs; each read spawns a hidden Excel instance (`ExcelMatrixReader`) and never requires closing the file. Don't tell the user to close it.
- Excel layout is a matrix format described in `docs/EXCEL_FORMAT.md`; cell ranges come from `CELL_*` env vars. `EXCEL_FILE_PATH` must use forward slashes: `.env` values aren't unescaped, so backslashes (including doubled ones) fail the existence check at startup with "Configuration incomplete".
- The Schwab token path is hardcoded to `tokens/schwab_token.json` (relative to the working directory); there is no `SCHWAB_TOKEN_PATH` setting.
- Pydantic v2: field validators don't run for omitted fields, so cross-field required checks (limit/stop price) are a `model_validator` in `src/utils/validator.py`.
- Safety limits (`MAX_ORDER_VALUE`, `MAX_SHARES_PER_ORDER`, `REQUIRE_CONFIRMATION`) live in `Config`.
- Docs are in `docs/`: ARCHITECTURE.md (design decisions), SCHWAB_API.md, SELL_FEATURE.md, EXCEL_FORMAT.md, UI_GUIDE.md, DEVELOPER_SETUP.md (workflow, config, testing, building), DEPLOYMENT.md (shipping to another machine). Update the relevant one when behavior changes.
- Line endings: `.gitattributes` normalizes everything to LF (`.bat` stays CRLF), so files with CRLF on disk don't show as modified. Shell scripts must stay LF.
- `.env`, `tokens/`, `data/`, `logs/`, `venv/`, `dist/`, and deployment zips are local artifacts; don't commit them.
