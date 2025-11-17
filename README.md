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

## Unofficial Schwab API Options

Since Schwab discontinued TD Ameritrade's official API and doesn't provide a public API, we have three community options:

1. **schwab-py** (https://github.com/alexgolec/schwab-py)
   - Most mature and well-documented
   - Active community
   - Recommended starting point

2. **Schwabdev** (https://github.com/tylerebowers/Schwabdev)
   - Lightweight wrapper
   - Simpler interface

3. **schwab-api** (https://github.com/itsjafer/schwab-api)
   - Alternative implementation

## Project Structure

```
shaolin-trading/
├── README.md
├── requirements.txt
├── config.py                 # Configuration management
├── main.py                   # Entry point
├── src/
│   ├── excel_reader.py      # Excel integration
│   ├── order_builder.py     # Construct orders from Excel data
│   ├── schwab_client.py     # Schwab API wrapper
│   ├── gui/
│   │   └── confirmation_dialog.py  # Order review UI
│   └── utils/
│       ├── logger.py        # Transaction logging
│       └── validator.py     # Data validation
└── tests/
    └── test_*.py            # Unit tests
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

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

This includes PyQt6, qt-material (Material Design), QtAwesome (Font Awesome icons), xlwings, schwab-py, and all other dependencies.

### 2. Set Up Credentials
1. Copy `env.template` to `.env`
2. Get Schwab API credentials from https://developer.schwab.com
3. Edit `.env` and add your `SCHWAB_API_KEY` and `SCHWAB_API_SECRET`

### 3. Test Authentication
```bash
python verify_schwab_auth.py
```

This will guide you through OAuth login (work fast - codes expire quickly!)

### 4. Configure Excel Integration
Edit `.env` to point to your Excel file and cell ranges.
See **[EXCEL_MATRIX_FORMAT.md](EXCEL_MATRIX_FORMAT.md)** for matrix layout details.

### 5. Test Excel Reading
```bash
python verify_excel_config.py
```

### 6. Launch the Application
```bash
python main.py
```

See **[START_PYQT.md](START_PYQT.md)** for detailed usage guide!

### 7. Customize UI (Optional)
Want to change themes or styling?
- **Change themes**: See **[THEMES.md](THEMES.md)** for 18+ Material Design options
- **Custom styling**: See **[STYLING_GUIDE.md](STYLING_GUIDE.md)** for fonts, colors, and more
- **Spacing system**: See **[SPACING_GUIDE.md](SPACING_GUIDE.md)** for consistent padding and margins
- **Reusable components**: See **[COMPONENTS_GUIDE.md](COMPONENTS_GUIDE.md)** for DRY component patterns
- **Icons**: See **[ICONS_GUIDE.md](ICONS_GUIDE.md)** for 10,000+ Font Awesome icons

## Deployment & Installation

### For End Users

If you received this application as a standalone executable:
- Follow the instructions in `INSTALLATION_INSTRUCTIONS.txt` inside the ZIP file
- No Python installation required!

### For Developers - Deploying to Other Machines

**Quick Start:** See [QUICK_BUILD_GUIDE.md](QUICK_BUILD_GUIDE.md)

**Complete Guide:** See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md)

Build a standalone Windows executable:
```bash
build.bat
```

This creates a deployment package ready to transfer to any Windows computer.

## Development Status

🚧 **IN DEVELOPMENT** - Always test in paper trading mode first!

## Roadmap

- [ ] Set up project structure
- [ ] Implement Excel reader
- [ ] Create confirmation GUI
- [ ] Integrate Schwab API
- [ ] Add logging and validation
- [ ] Test with paper trading
- [ ] Live trading deployment

## Important Notes

⚠️ This uses unofficial Schwab APIs which may:
- Change without notice
- Have limitations or rate limits
- Require specific authentication methods
- Not be endorsed by Charles Schwab

Always test thoroughly with small amounts or paper trading first.

