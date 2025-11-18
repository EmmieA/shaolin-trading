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
# On development machine
./build.bat

# Transfer the created ZIP file to target machine
# Extract and follow INSTALLATION_INSTRUCTIONS.txt inside
```

That's it! Read on for detailed steps.

---

## 📦 Part 1: Building (Development Machine)

### Prerequisites

- Python 3.9+ with all dependencies installed (`pip install -r requirements.txt`)
- Application tested and working locally
- PyInstaller installed (or let `build.bat` install it)

### Build Process

**Option A: Automated (Recommended)**

```bash
./build.bat
```

This will:
1. Install PyInstaller if needed
2. Build the executable
3. Test the build
4. Create deployment ZIP with instructions

**Option B: Manual**

```bash
pyinstaller shaolin_trading.spec
python create_deployment_package.py
```

### Output

Creates: `ShaolinTrading_Deployment_YYYYMMDD_HHMMSS.zip`

Contains:
- `ShaolinTrading.exe` - The application
- `_internal/` - Bundled dependencies
- `env.template` - Configuration template
- `INSTALLATION_INSTRUCTIONS.txt` - Setup guide
- `READ_ME_FIRST.txt` - Quick start

### Test Before Deploying

1. Navigate to `dist/ShaolinTrading/`
2. Double-click `ShaolinTrading.exe`
3. Verify it launches and shows UI
4. **Don't proceed if this fails**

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

# Excel file path (use forward slashes or double backslashes)
EXCEL_FILE_PATH=C:/Trading/Portfolio.xlsx

# Sheet names
EXCEL_SHEET_NAME_BUY=GlobalBuy
EXCEL_SHEET_NAME_SELL=GlobalSell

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
2. Click **"Re-authenticate with Schwab"**
3. Browser opens for login
4. Complete Schwab OAuth flow
5. Paste callback URL when prompted
6. Verify "Authentication successful"

### Step 5: Test with Paper Trading

1. Go to **Orders** tab
2. Click **"Load BUY Orders"**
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
- [ ] Run `build.bat`
- [ ] Build completes without errors
- [ ] ZIP file created
- [ ] Tested exe in `dist/ShaolinTrading/`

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

**"PyInstaller not found"**
```bash
pip install pyinstaller
```

**"Module not found" during build**
- Ensure all dependencies installed: `pip install -r requirements.txt`
- Check `shaolin_trading.spec` has required hidden imports
- Try rebuilding: delete `build/` and `dist/`, run again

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
- Use forward slashes: `C:/path/to/file.xlsx`
- Or double backslashes: `C:\\path\\to\\file.xlsx`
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
2. Run `./build.bat`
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
# Complete build
./build.bat

# Manual build
pyinstaller shaolin_trading.spec
python create_deployment_package.py

# Test build
python test_build.py
```

### Common Paths
- **Build output:** `dist/ShaolinTrading/`
- **Deployment ZIP:** `ShaolinTrading_Deployment_*.zip`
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

