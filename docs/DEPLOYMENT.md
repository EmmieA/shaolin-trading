# Shaolin Trading - Deployment Guide

Complete guide for packaging and deploying this application to another computer.

---

## 🎯 Overview

This guide covers creating a standalone executable and deploying it to a target machine. The end user needs **no Python knowledge** - just extract, configure, and run.

**What you'll create:**
- Standalone Windows executable (~100-150MB)
- Self-contained with all dependencies
- Double-click to run
- Professional deployment package

---

## 🚀 Quick Start

**For experienced users:**

```bash
# On development machine (WSL, from the repo root)
scripts/build_windows.sh

# Transfer the created ZIP file to target machine
# Extract and follow INSTALLATION_INSTRUCTIONS.txt inside
```

That's it! Read on for detailed steps.

---

## 📦 Part 1: Building (Development Machine)

### Prerequisites

- Windows with Python 3.14, and WSL with `rsync` (for the WSL workflow)
- pip able to reach a package index (see `DEVELOPER_SETUP.md` if public PyPI is blocked)
- Application tested and working locally

The executable bundles Python and all libraries, so the **target machine needs no Python, pip or package index**.

### Build Process

**Option A: From WSL (recommended)**

```bash
scripts/build_windows.sh
```

This syncs the source to a Windows build folder (`C:\Users\<you>\build\shaolin-trading`), creates the Windows venv, installs requirements, runs the tests, builds the executable and creates the deployment ZIP. Use `--no-install` to skip reinstalling packages and `--no-package` to skip the ZIP.

**Option B: Native Windows shell**

```bat
build.bat
```

or manually, in an activated venv:

```bat
pyinstaller --noconfirm --clean shaolin_trading.spec
python create_deployment_package.py
```

### Output

Creates `ShaolinTrading_Deployment_YYYYMMDD_HHMMSS.zip` in the Windows build folder.

Contains:
- `ShaolinTrading/ShaolinTrading.exe` - The application
- `ShaolinTrading/_internal/` - Bundled dependencies
- `ShaolinTrading/env.template` - Configuration template
- `ShaolinTrading/tokens/`, `logs/`, `data/` - Empty runtime folders
- `INSTALLATION_INSTRUCTIONS.txt` - Setup guide
- `READ_ME_FIRST.txt` - Quick start

### Test Before Deploying

1. In the Windows build folder, go to `dist\ShaolinTrading\`
2. Copy your `.env` next to `ShaolinTrading.exe`
3. Double-click `ShaolinTrading.exe` and verify it launches and shows the UI
4. Authenticate with Schwab and submit a paper-trading order. Modules PyInstaller missed often only fail at the first Schwab call.
5. **Don't proceed if this fails**

---

## 📤 Part 2: Transfer

Choose your method:

**USB Drive**
- Copy ZIP to USB
- Plug into target machine
- Copy to local drive

**Cloud Storage**
- Upload to OneDrive/Dropbox/Google Drive
- Download on target machine

**Network Share**
- Place on shared folder
- Access from target machine

---

## 💻 Part 3: Installation (Target Machine)

### Step 1: Extract Files

1. Right-click ZIP → **Extract All**
2. Choose permanent location (e.g., `C:\Trading\`)
3. ⚠️ **Important:** Don't run from inside the ZIP!

### Step 2: Configure

1. Open the extracted folder
2. **Read** `READ_ME_FIRST.txt`
3. Copy `env.template` to `.env` (exact name, no `.txt` extension)
4. Edit `.env` in a text editor:

```env
# Schwab API credentials (from developer.schwab.com)
SCHWAB_API_KEY=your_key_here
SCHWAB_API_SECRET=your_secret_here

# Excel file path (use forward slashes; backslashes will not work)
EXCEL_FILE_PATH=C:/Trading/Portfolio.xlsx

# Sheet name
EXCEL_SHEET_NAME=TradingInterface

# Cell ranges for matrix format
CELL_ACCOUNTS=C1:G1
CELL_SYMBOLS=A5:A48
CELL_QUANTITIES=C5:G48
CELL_CURRENT_PRICE=B5:B48

# Account hashes (get from Schwab API)
ACCOUNT_HASH_MAIN=your_hash_here
ACCOUNT_HASH_IRA=your_hash_here

# ALWAYS start in paper trading!
PAPER_TRADING=True
```

### Step 3: First Run

1. Double-click `ShaolinTrading.exe`
2. If Windows SmartScreen appears:
   - Click **"More info"**
   - Click **"Run anyway"**
3. Application should launch

### Step 4: Authenticate

1. Navigate to **Settings** tab
2. Click **"Authenticate with Schwab"**
3. Browser opens for login
4. Complete Schwab OAuth flow
5. Paste callback URL when prompted
6. Verify "Authentication successful"

### Step 5: Test with Paper Trading

1. Go to the **Buy Orders** tab
2. Load the orders from Excel
3. Verify orders appear correctly
4. Select orders to submit
5. Click **"Submit Orders"**
6. Confirm paper trading mode warning
7. Check **History** tab for results
8. Review `logs/` folder for any errors

---

## ✅ Checklist

### Pre-Build
- [ ] App runs successfully on dev machine
- [ ] All features tested
- [ ] Excel integration works
- [ ] Authentication tested
- [ ] No critical errors

### Building
- [ ] Run `scripts/build_windows.sh` (or `build.bat`)
- [ ] Build completes without errors
- [ ] ZIP file created
- [ ] Tested exe in `dist\ShaolinTrading\` (including a Schwab call)

### Installation
- [ ] ZIP transferred to target machine
- [ ] Extracted to permanent location
- [ ] `.env` file created and configured
- [ ] Excel file path set correctly
- [ ] API credentials added
- [ ] Paper trading enabled

### First Run
- [ ] Application launches
- [ ] Schwab authentication completed
- [ ] Orders load from Excel
- [ ] Orders display correctly
- [ ] Test submission works (paper trading)
- [ ] History saves properly
- [ ] No errors in logs

---

## 🔧 Troubleshooting

### Build Issues

**pip can't reach a package index**
- Public PyPI is blocked on the restricted network; configure `pip.ini` (see `DEVELOPER_SETUP.md`)

**"Module not found" during build or at runtime**
- Re-run `scripts/build_windows.sh` to reinstall into the Windows venv
- Add the module to `hidden_imports` in `shaolin_trading.spec` and rebuild
- The build script uses `--clean`, so stale `build/` output isn't the cause

**Exe doesn't run on dev machine**
- Check antivirus isn't blocking
- Review PyInstaller warnings
- Test with `--debug all` flag

### Installation Issues

**"Configuration incomplete"**
- Verify `.env` exists (not `env.template`)
- Check all required fields filled
- No typos in setting names

**"Excel file not found"**
- Use forward slashes: `C:/path/to/file.xlsx` (backslashes are not unescaped)
- Verify file exists at that location
- Excel file must NOT be in OneDrive (file locking issues)

**"Can't authenticate with Schwab"**
- Verify API credentials correct
- Complete OAuth flow quickly
- Check internet connection
- Review logs in `logs/` folder

**Application won't start**
- Windows SmartScreen: Click "More info" → "Run anyway"
- Excel must be installed (required for xlwings)
- Check logs for specific errors
- Try running as Administrator

**Excel COM errors**
- Move Excel file OUT of OneDrive (causes file locks)
- Close Excel if open
- Wait for OneDrive sync to complete

### Runtime Issues

**"Token expired" / Authentication fails**
- Re-authenticate in Settings tab
- Token refresh happens automatically (30-min access token, 7-day refresh token)

**Orders not loading**
- Verify Excel file path correct
- Check cell ranges match Excel layout
- Ensure Excel file not open elsewhere
- Review error messages in logs

**Submission fails**
- Check internet connection
- Verify authentication still valid
- Review order details for errors
- Check logs for specific error message

---

## 🔒 Security Notes

### During Build
**DO NOT include:**
- ❌ Your `.env` file
- ❌ `tokens/` folder
- ❌ `data/` folder (order history)
- ❌ Any personal data

**DO include:**
- ✅ `env.template`
- ✅ Application code
- ✅ Documentation

### On Target Machine
- End user needs their own Schwab API credentials
- Tokens are user-specific (not transferable)
- Keep `.env` and `tokens/` backed up
- Store credentials securely

---

## 🎓 Going Live

### Pre-Live Checklist
- [ ] Extensively tested in paper trading mode
- [ ] Understand complete workflow
- [ ] Excel format confirmed correct
- [ ] No persistent errors in logs
- [ ] Ready for real trades

### Switch to Live Trading

1. Close application
2. Open `.env` file
3. Change `PAPER_TRADING=True` to `PAPER_TRADING=False`
4. Save and close `.env`
5. Restart application
6. Verify "LIVE TRADING MODE" warning in logs

### First Live Orders

1. **Start small** - test with minimal quantities
2. **Double-check** everything before submitting
3. Verify symbols, quantities, accounts correct
4. Review order type and duration
5. Submit and monitor execution
6. Check orders appear in Schwab account

---

## 📊 Updates

When code changes and you need to redeploy:

### On Development Machine
1. Make and test changes
2. Run `scripts/build_windows.sh`
3. Transfer new ZIP to target machine

### On Target Machine
1. **Backup** these files:
   - `.env` (configuration)
   - `tokens/` folder (authentication)
   - `data/` folder (order history)
2. Extract new ZIP over existing folder
   - Say "Yes" to overwrite
   - Your backed-up files won't be touched (they're not in the ZIP)
3. Restore backups if needed
4. Restart application

**Note:** The deployment ZIP doesn't include `.env`, `tokens/`, or `data/`, so they're automatically preserved during updates!

---

## 🎯 Quick Reference

### Build Commands
```bash
# Complete build, from WSL
scripts/build_windows.sh

# Run from source on Windows, from WSL
scripts/run_windows.sh
```

### Common Paths
- **Windows build folder:** `C:\Users\<you>\build\shaolin-trading`
- **Build output:** `dist\ShaolinTrading\` (in the build folder)
- **Deployment ZIP:** `ShaolinTrading_Deployment_*.zip` (in the build folder)
- **Logs:** `logs/shaolin_trading_YYYY-MM-DD.log`
- **Tokens:** `tokens/schwab_token.json`
- **Database:** `data/orders.db`

### File Sizes
- Source code: ~5MB
- Deployment package: 100-150MB
- This is normal for PyQt6 applications

---

## ✅ Success Criteria

Deployment is successful when:

- ✅ Application launches without errors
- ✅ Can authenticate with Schwab
- ✅ Can load orders from Excel
- ✅ Orders display correctly
- ✅ Can submit orders (test paper trading first)
- ✅ Logs generate properly
- ✅ Order history saves to database
- ✅ End user understands basic workflow

---

**Remember:** Always test thoroughly in paper trading mode before going live! 🚀

