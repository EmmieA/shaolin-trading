# Developer Setup Guide

Setup instructions for developing and running the Shaolin Trading application.

The app drives a live Excel instance through `xlwings`, so it **runs on Windows**. Development happens in **WSL**: you edit code and use git there, and helper scripts sync the source to a native Windows folder and run it with Windows Python.

---

## 📋 Prerequisites

- **Windows** with **Excel** installed (required for xlwings)
- **Python 3.14 for Windows** (`py -3.14`)
- **WSL** with `rsync` installed
- **Schwab API credentials** (from developer.schwab.com)
- **Git**

---

## 🧭 How the Workflow Fits Together

```
WSL repo (edit, git)  ──scripts/*.sh──►  C:\Users\<you>\build\shaolin-trading  (Windows Python venv)
```

- Source of truth is the WSL repo. Never edit the build folder's code.
- The build folder holds the Windows venv and your runtime files: `.env`, `tokens/`, `data/`, `logs/`. The scripts never overwrite or delete these.
- Override the build folder with `WIN_BUILD_DIR` (a WSL path, default `/mnt/c/Users/$USER/build/shaolin-trading`).

---

## 🚀 Initial Setup

### Step 1: Point pip at your package index (only if needed)

If public PyPI is blocked on your network, create `%APPDATA%\pip\pip.ini` (outside the repo, since it can contain credentials):

```
[global]
index-url = https://<user>:<token>@<your-index-host>/simple
```

Escape an `@` in the username as `%40`. Check it with `py -3.14 -m pip config list`.

### Step 2: Build the environment

From the repo root in WSL:

```bash
scripts/build_windows.sh
```

The first run creates the Windows venv, installs `requirements.txt`, runs the tests, builds the PyInstaller executable and creates the deployment ZIP. It stops early with a clear message if pip has no index configured.

Later runs: `--no-install` skips the install, `--no-package` skips the ZIP.

### Step 3: Create the configuration file

In the Windows build folder, copy the template (it is synced there) and edit it:

```powershell
cd C:\Users\<you>\build\shaolin-trading
copy env.template .env
notepad .env
```

### Native Windows alternative

If you work in a Windows shell instead of WSL:

```powershell
py -3.14 -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

---

## ⚙️ Configuration

### Schwab API Credentials

Add to `.env`:

```env
SCHWAB_API_KEY=your_key_here
SCHWAB_API_SECRET=your_secret_here
SCHWAB_CALLBACK_URL=https://localhost:8182
```

**Important:** Remove any quotes around values - paste keys directly.

### Excel File Configuration

```env
# File path (use forward slashes; backslashes are NOT unescaped and will fail)
EXCEL_FILE_PATH=C:/path/to/Portfolio.xlsx

# Sheet name (optionally override per side with EXCEL_SHEET_NAME_BUY / EXCEL_SHEET_NAME_SELL)
EXCEL_SHEET_NAME=TradingInterface

# Cell ranges for matrix format
CELL_ACCOUNTS=C1:G1          # Account names in row 1
CELL_SYMBOLS=A5:A48          # Symbols in column A
CELL_QUANTITIES=C5:G48       # Quantity matrix
CELL_CURRENT_PRICE=B5:B48    # Optional: RTD prices
```

See `EXCEL_FORMAT.md` for detailed Excel setup.

### Safety Settings

```env
# ALWAYS start in paper trading mode!
PAPER_TRADING=True
```

---

## 🔐 Authentication Setup

### Run the authentication script

Run it from PowerShell in the build folder (it is interactive):

```powershell
venv\Scripts\python.exe verify_schwab_auth.py
```

**What happens:**

1. Browser opens → Log in to Schwab
2. Authorize the app → Click "Allow"
3. Browser shows error page → **This is normal!**
4. Copy entire URL from browser address bar
5. Paste it back in the terminal (work fast - codes expire quickly)
6. Done! You'll see your accounts listed

You can also authenticate from the app: **Settings** tab → **Authenticate with Schwab**.

The token is saved to `tokens/schwab_token.json` in the build folder. Access tokens refresh automatically every 30 minutes; the refresh token lasts about 7 days, after which you must authenticate again.

### Add Account Hashes

Run `get_account_hashes.py` (same way) after authenticating, then add the hashes to `.env`:

```env
# Names must match the account headers in your Excel file
ACCOUNT_HASH_ORO=hash_from_auth_test
ACCOUNT_HASH_MAIN=another_hash
ACCOUNT_HASH_MIRA=third_hash
```

---

## 🎯 Running the Application

### From source (day-to-day development)

From the repo root in WSL:

```bash
scripts/run_windows.sh
```

This re-syncs the source and launches `main.py` with the Windows venv. The window opens on Windows; the terminal stays attached until you close it. Tracebacks print to the terminal and everything is logged to `logs/` in the build folder.

### Built executable

`scripts/build_windows.sh` produces `dist\ShaolinTrading\ShaolinTrading.exe` in the build folder. Test the `.exe` as well as running from source: PyInstaller can miss modules that only load at runtime (for example on the first Schwab call). Put a `.env` next to the `.exe` first.

### Tabs

- **Buy Orders / Sell Orders** - Load from Excel, review and submit
- **Active Orders** - Monitor pending orders
- **History** - View past orders
- **Settings** - Configuration and authentication

### Basic Workflow

1. **Load Orders:** open the Buy Orders or Sell Orders tab; orders populate from Excel
2. **Review:** check symbols, quantities, accounts; uncheck anything you don't want to submit
3. **Submit:** review the confirmation dialog and confirm (paper trading mode won't place real orders)
4. **Monitor:** check Active Orders and History; review `logs/` for errors

---

## 🧪 Testing

### Unit tests

```bash
cd /mnt/c/Users/<you>/build/shaolin-trading
./venv/Scripts/python.exe -m pytest
```

`scripts/build_windows.sh` also runs them. Run `scripts/run_windows.sh` (or the build script) first so the build folder has your latest code.

### Verify configuration

```powershell
venv\Scripts\python.exe verify_excel_config.py     # Excel configuration
venv\Scripts\python.exe verify_schwab_auth.py      # Schwab authentication
```

To check account mappings, use **Settings** → **Test Account Mappings**.

### Paper Trading Mode

**Always test first in paper trading:**

1. Ensure `.env` has `PAPER_TRADING=True`
2. Load orders from Excel
3. Submit orders
4. Verify they appear in the History tab
5. Check logs for any errors

**No real orders are placed in paper trading mode!**

### Going Live

⚠️ **Only after extensive testing!**

1. Close the application
2. Edit `.env`: set `PAPER_TRADING=False`
3. Restart the application
4. Verify the live trading warning in the logs
5. Start with small quantities

---

## 📁 Project Structure

```
shaolin-trading/
├── main.py                      # Application entry point
├── config.py                    # Configuration (reads .env)
├── requirements.txt             # Python dependencies
├── env.template                 # Configuration template
├── shaolin_trading.spec         # PyInstaller spec
├── scripts/
│   ├── build_windows.sh         # Build the .exe from WSL
│   └── run_windows.sh           # Run from source on Windows, from WSL
├── src/
│   ├── schwab_client.py         # Schwab API client
│   ├── excel_reader_matrix.py   # Excel integration
│   ├── order_builder.py         # Order construction
│   ├── gui_pyqt/                # GUI (buy/sell/active/history/settings tabs)
│   ├── database/                # Order tracking (SQLite)
│   └── utils/                   # Logging and order validation
└── tests/
```

Runtime files (`.env`, `tokens/`, `data/`, `logs/`, `venv/`) live in the Windows build folder, not in the repo.

---

## 🛠️ Common Commands

```bash
scripts/run_windows.sh                    # Run from source
scripts/build_windows.sh                  # Full build (install, test, exe, zip)
scripts/build_windows.sh --no-install     # Rebuild without reinstalling packages
scripts/build_windows.sh --no-package     # Skip creating the ZIP
```

To update dependencies, edit `requirements.txt` and run `scripts/build_windows.sh`. `schwab-py` is pinned on purpose: upgrade it deliberately and re-test authentication and order placement.

---

## 🐛 Troubleshooting

### Build script says pip has no index-url
- Public PyPI is blocked on the restricted network. Complete Step 1.

### "Configuration incomplete"
- Check `.env` exists in the **build folder** (not `env.template`)
- Check `EXCEL_FILE_PATH` uses forward slashes and the file exists
- Verify all required fields are filled and variable names are spelled correctly

### "Excel file not found"
- Use forward slashes: `C:/path/to/file.xlsx`
- Verify the file exists at that location on this machine
- Don't keep the file in OneDrive (file locking issues)

### "Can't authenticate with Schwab"
- Verify API key and secret are correct
- Complete the OAuth flow quickly
- Delete `tokens/schwab_token.json` and authenticate again

### "Module not found" errors
- Run `scripts/build_windows.sh` to (re)install into the Windows venv
- Run from the build folder with `venv\Scripts\python.exe`, not the system Python

### Application won't start
- Verify Excel is installed
- Review `logs/` in the build folder
- Try running as Administrator

### Token refresh issues
- Access tokens refresh every 30 minutes; the refresh token lasts about 7 days
- If expired, re-authenticate in the Settings tab

---

## 📚 Additional Documentation

- **Build:** `BUILD_INSTRUCTIONS.md`
- **Deployment:** `DEPLOYMENT.md`
- **Excel Setup:** `EXCEL_FORMAT.md`
- **UI (theme, components, spacing, icons):** `UI_GUIDE.md`
