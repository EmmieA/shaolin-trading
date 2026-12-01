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

### 🎨 Modern UI
- **Material Design** styling with 18+ built-in themes
- **Custom styling** support (fonts, colors, rounded corners)
- **Multi-tab interface** for orders, history, and settings
- **Symbol-based organization** - disable orders by symbol across all accounts
- **Real-time refresh** from Excel while preserving selections

### 🛡️ Safety Features
- ✅ Always show review screen before submission
- ✅ Require explicit confirmation
- ✅ Comprehensive transaction logging
- ✅ Data validation before API calls
- ✅ Graceful error handling
- ✅ Support for paper trading testing

### 📊 Order Management
- **Submit Orders** - Load from Excel, review, and submit
- **Active Orders** - View and manage pending orders
- **Cancel & Replace** - Modify orders quickly
- **Order History** - Track all executed orders

## Development Setup

The app drives a live Excel instance through `xlwings`, so it **runs on Windows**. Development can still happen in WSL: edit and use git in WSL, and the scripts below sync the source to a native Windows folder and run it with Windows Python.

### Prerequisites
- Windows with Excel installed
- Python 3.14 for Windows (`py -3.14`)
- WSL with `rsync` (for the scripts)
- Schwab API credentials from https://developer.schwab.com

### 1. Configure pip (only if public PyPI is blocked on your network)
Point pip at your package index in `%APPDATA%\pip\pip.ini` (kept outside the repo, since it can contain credentials):

```
[global]
index-url = https://<user>:<token>@<your-index-host>/simple
```

### 2. Build the environment
From the repo root in WSL:

```bash
scripts/build_windows.sh
```

This syncs the source to `C:\Users\<you>\build\shaolin-trading` (override with `WIN_BUILD_DIR`), creates a Windows venv there, installs `requirements.txt`, runs the tests, builds the PyInstaller executable and creates the deployment ZIP. Use `--no-install` once the venv exists, and `--no-package` to skip the ZIP.

### 3. Set up credentials and Excel
In the Windows build folder, copy `env.template` to `.env` and fill it in (`SCHWAB_API_KEY`, `SCHWAB_API_SECRET`, `EXCEL_FILE_PATH`, the `CELL_*` ranges and your `ACCOUNT_HASH_*` entries). Use forward slashes in `EXCEL_FILE_PATH`. See [docs/EXCEL_FORMAT.md](docs/EXCEL_FORMAT.md) for the matrix layout.

`.env`, `tokens/`, `data/` and `logs/` live in the Windows folder and are never overwritten by the scripts.

### 4. Run from source
```bash
scripts/run_windows.sh
```

This re-syncs the source and launches `main.py` with the Windows venv. Keep `PAPER_TRADING=True` while testing. The first launch needs a Schwab OAuth login, and Schwab refresh tokens expire after about 7 days.

### 5. Run the tests
```bash
cd /mnt/c/Users/<you>/build/shaolin-trading && ./venv/Scripts/python.exe -m pytest
```

### 6. Customize UI (Optional)
- **Custom styling**: [docs/STYLING_GUIDE.md](docs/STYLING_GUIDE.md)
- **Spacing system**: [docs/SPACING_GUIDE.md](docs/SPACING_GUIDE.md)
- **Reusable components**: [docs/COMPONENTS_GUIDE.md](docs/COMPONENTS_GUIDE.md)
- **Icons**: [docs/ICONS_GUIDE.md](docs/ICONS_GUIDE.md)

## Deployment & Installation

### For End Users
If you received this application as a standalone executable, follow `INSTALLATION_INSTRUCTIONS.txt` inside the ZIP file. No Python installation is required, only Excel and your own `.env`.

### For Developers
`scripts/build_windows.sh` produces `dist/ShaolinTrading/ShaolinTrading.exe` and a deployment ZIP in the Windows build folder. Copy the ZIP to the target machine. Test the built `.exe` as well as running from source, because PyInstaller can miss modules that only load at runtime (for example, on the first Schwab call).

See [docs/BUILD_INSTRUCTIONS.md](docs/BUILD_INSTRUCTIONS.md) and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for more detail. `build.bat` still works from a native Windows shell.

## Important Notes

⚠️ This uses unofficial Schwab APIs which may:
- Change without notice
- Have limitations or rate limits
- Require specific authentication methods
- Not be endorsed by Charles Schwab

⚠️ **This app places real orders.** Always test in paper trading mode (`PAPER_TRADING=True`) first, then with small amounts.

