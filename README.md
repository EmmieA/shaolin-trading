# Shaolin Trading - Excel to Schwab Order Automation

## Overview
Automated trading system that reads portfolio calculations from Excel and executes allocation group orders on Charles Schwab.

## The Problem
- Multiple portfolios invested in same stocks at different ratios
- Excel calculates exact share quantities for each account in real-time
- Manual entry into ThinkOrSwim allocation groups is time-consuming and error-prone
- Trading opportunities can be missed during manual entry

## The Solution
Python middleware that:
1. Reads calculated share quantities from Excel
2. Presents a review/confirmation dialog
3. Submits allocation group orders to Schwab via API
4. Logs all transactions

## Architecture

```
Excel (Real-time calculations)
    ↓
Python Application (This project)
    ↓
Schwab API (Order execution)
```

## Schwab API

Since Schwab discontinued TD Ameritrade's official API and doesn't provide a public trading API for this use, the app uses the community library [schwab-py](https://github.com/alexgolec/schwab-py). It is pinned in `requirements.txt` (currently `1.5.1`); upgrade it deliberately and re-test authentication and order placement.

## Project Structure

```
shaolin-trading/
├── main.py                    # Entry point (logging, theme, MainWindow)
├── config.py                  # Configuration loaded from .env
├── requirements.txt
├── env.template               # Copy to .env and fill in
├── shaolin_trading.spec       # PyInstaller spec
├── scripts/
│   ├── build_windows.sh       # Build the Windows .exe from WSL
│   └── run_windows.sh         # Run from source on Windows, launched from WSL
├── src/
│   ├── excel_reader_matrix.py # Excel integration (xlwings)
│   ├── order_builder.py       # Construct orders from Excel data
│   ├── schwab_client.py       # Schwab API wrapper (OAuth, orders)
│   ├── database/              # SQLite order tracking
│   ├── gui_pyqt/              # PyQt6 tabs and dialogs
│   └── utils/                 # Logging and order validation
├── tests/
└── docs/                      # Setup, architecture, build and API notes
```

## Features

- **Buy Orders / Sell Orders tabs:** load quantities from Excel, review per symbol and account, edit order type, duration and prices, then submit
- **SELL logic:** symbols marked in a SELL column; quantities checked against live Schwab positions (`docs/SELL_FEATURE.md`)
- **Active Orders:** orders grouped per submission batch, refreshed from Schwab, with Cancel All and Cancel & Replace
- **History:** every order submitted through the app (local SQLite)
- **Safety:** confirmation dialog before every submission, data validation, configurable size limits, paper trading mode, daily log files

## Documentation

| Topic | File |
|---|---|
| Development workflow, configuration, testing, building | `docs/DEVELOPER_SETUP.md` |
| Shipping to another machine | `docs/DEPLOYMENT.md` |
| Design decisions (shared Schwab client, token lifecycle, batches) | `docs/ARCHITECTURE.md` |
| Schwab API usage, accounts, safe live testing | `docs/SCHWAB_API.md` |
| Excel layout | `docs/EXCEL_FORMAT.md` |
| SELL tab and ORO logic | `docs/SELL_FEATURE.md` |
| UI theme, components, icons | `docs/UI_GUIDE.md` |

## Quick start

The app runs on **Windows** (it drives Excel through `xlwings`) and is developed from **WSL**. From the repo root in WSL:

```bash
scripts/build_windows.sh    # create the Windows venv in C:\Users\<you>\build\shaolin-trading, test, build the .exe and ZIP
scripts/run_windows.sh      # run from source with the Windows venv
```

Prerequisites, pip and private package index setup, `.env` configuration and Schwab authentication are in `docs/DEVELOPER_SETUP.md`. Keep `PAPER_TRADING=True` until you are deliberately testing live.

## Important Notes

⚠️ This uses unofficial Schwab APIs which may:
- Change without notice
- Have limitations or rate limits
- Require specific authentication methods
- Not be endorsed by Charles Schwab

⚠️ **This app places real orders.** Always test in paper trading mode (`PAPER_TRADING=True`) first, then with small amounts.

