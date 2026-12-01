# Setup Guide - Shaolin Trading

For the full development workflow (WSL scripts, Windows build folder, pip configuration), see `DEVELOPER_SETUP.md`. This guide covers configuring and first-running the app.

## Prerequisites

1. **Windows** with **Excel** installed (xlwings drives Excel)
2. **Python 3.14** (for building or running from source)
3. **Schwab account** with trading permissions and a Schwab developer app (https://developer.schwab.com)

## Step-by-Step Setup

### 1. Install the app

Either run from source (see `DEVELOPER_SETUP.md`) or use the deployment ZIP built by `scripts/build_windows.sh` (see `BUILD_INSTRUCTIONS.md`); the ZIP needs no Python.

### 2. Configure environment variables

Copy `env.template` to `.env` in the folder the app runs from (the project/build folder, or next to `ShaolinTrading.exe`) and edit it.

**Required settings:**

```env
SCHWAB_API_KEY=your_key
SCHWAB_API_SECRET=your_secret

# Use forward slashes; backslashes are not unescaped and the file will not be found
EXCEL_FILE_PATH=C:/Users/YourName/Documents/portfolio.xlsx
EXCEL_SHEET_NAME=TradingInterface

# Cell ranges (adjust to match your Excel layout)
CELL_ACCOUNTS=B1:Z1
CELL_SYMBOLS=A2:A50
CELL_QUANTITIES=B2:Z50

# Start in paper trading mode (STRONGLY RECOMMENDED)
PAPER_TRADING=True
```

Also add one `ACCOUNT_HASH_<NAME>=...` line per account, where `<NAME>` matches the account header in Excel. `env.template` documents every setting.

### 3. Prepare your Excel file

The app reads a matrix: account names across the top row, symbols down the first column, share quantities in the grid, and an optional column marking symbols to sell. Errors such as `#DIV/0!` are skipped. See `EXCEL_FORMAT.md` for the exact layout. Check your configuration with `verify_excel_config.py`.

### 4. Authenticate with Schwab

Run `verify_schwab_auth.py`, or use **Settings** → **Authenticate with Schwab** in the app. The browser shows an error page after you authorize; that is normal. Copy the full URL and paste it back. The token is saved to `tokens/schwab_token.json` and refreshes automatically; the refresh token lasts about 7 days. Then run `get_account_hashes.py` and add the hashes to `.env`.

### 5. Test in paper trading mode

Before going live, **always test in paper trading mode** (`PAPER_TRADING=True`). Launch the app, load orders on the **Buy Orders** or **Sell Orders** tab, review them and submit. Orders are validated and simulated; nothing is sent to Schwab. Everything is logged to `logs/shaolin_trading_YYYY-MM-DD.log`.

### 6. Go live (when ready)

⚠️ **ONLY after thorough testing:**

1. Close the app, set `PAPER_TRADING=False` in `.env`, and restart
2. Start with small quantities and check results in your Schwab account

## Troubleshooting

### "Configuration incomplete" error
- Make sure `.env` exists (not `env.template`) in the folder the app runs from
- Check that `EXCEL_FILE_PATH` uses forward slashes and the file exists

### "Excel file not found" error
- Verify the path in `EXCEL_FILE_PATH` on this machine
- Make sure the file isn't open exclusively or stored in OneDrive

### xlwings errors
- Ensure Excel is installed (xlwings requires it) and close any stuck Excel processes

### Schwab API errors
- Verify credentials and re-authenticate if the token has expired
- Check `logs/` for the specific error

## Safety Features

1. ✅ **Data Validation** - All orders are validated before submission
2. ✅ **Confirmation Dialog** - Review orders before they're sent
3. ✅ **Paper Trading Mode** - Test without risk
4. ✅ **Logging** - Everything is logged
5. ✅ **Safety Limits** - Configurable maximum order sizes
6. ✅ **Error Handling** - Graceful failure with informative messages
