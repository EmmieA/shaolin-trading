# 📋 Deployment Checklist

Print this out or keep it open during deployment!

---

## Part 1: Building (On Your Dev Machine)

### Pre-Build Checks
- [ ] Application runs successfully on your machine
- [ ] All tests pass
- [ ] Excel integration works
- [ ] Schwab authentication works
- [ ] No critical errors in logs
- [ ] Git committed (good practice)

### Build Process
- [ ] PyInstaller installed: `pip install pyinstaller`
- [ ] Run build: `build.bat` or `pyinstaller shaolin_trading.spec`
- [ ] No errors during build
- [ ] Run packaging script: `python create_deployment_package.py`
- [ ] ZIP file created successfully

### Post-Build Testing
- [ ] Navigate to `dist/ShaolinTrading/`
- [ ] Double-click `ShaolinTrading.exe`
- [ ] Application launches without errors
- [ ] Main window appears
- [ ] Can navigate between tabs
- [ ] **Note the ZIP filename:** ___________________________

---

## Part 2: Transfer (Between Machines)

### Choose Transfer Method
- [ ] USB Drive (copy ZIP to USB)
- [ ] Network Share (copy to shared folder)
- [ ] Cloud Storage (upload to OneDrive/Dropbox/etc)
- [ ] Other: _______________________________

### Verify Transfer
- [ ] ZIP file fully copied to target location
- [ ] File size matches original
- [ ] No corruption (try opening ZIP)

---

## Part 3: Installation (On Target Machine)

### Extract Files
- [ ] Extract ZIP to permanent location
- [ ] **Location:** _______________________________
- [ ] All files extracted successfully
- [ ] Can see `ShaolinTrading.exe` in folder

### Configuration Setup
- [ ] Read `READ_ME_FIRST.txt`
- [ ] Read `INSTALLATION_INSTRUCTIONS.txt`
- [ ] Copy `env.template` to `.env`
- [ ] File named exactly `.env` (not `.env.txt`)

### Edit .env File
- [ ] Open `.env` in text editor (Notepad works)
- [ ] Add Schwab API Key
- [ ] Add Schwab API Secret
- [ ] Set Excel file path (use forward slashes)
- [ ] Set sheet name: `EXCEL_SHEET_NAME_BUY`
- [ ] Set cell ranges:
  - [ ] `CELL_ACCOUNTS`
  - [ ] `CELL_SYMBOLS`
  - [ ] `CELL_QUANTITIES`
  - [ ] `CELL_CURRENT_PRICE`
- [ ] Set `PAPER_TRADING=True` (initially)
- [ ] Save `.env` file

### Verify Configuration
- [ ] `.env` file saved in app folder
- [ ] No typos in variable names
- [ ] Excel file exists at specified path
- [ ] Excel file accessible (not open elsewhere)

---

## Part 4: First Run (On Target Machine)

### Launch Application
- [ ] Double-click `ShaolinTrading.exe`
- [ ] If SmartScreen appears: "More info" → "Run anyway"
- [ ] Application launches
- [ ] No immediate error messages
- [ ] Main window appears

### Initial Setup
- [ ] Navigate to **Settings** tab
- [ ] Click **"Authenticate with Schwab"**
- [ ] Browser opens for login
- [ ] Complete Schwab login
- [ ] Authorize the application
- [ ] Copy callback URL when prompted
- [ ] Paste URL back into application
- [ ] See "Authentication successful" message
- [ ] Check `tokens/` folder has `schwab_token.json`

### Test Load Orders
- [ ] Navigate to **Orders** tab
- [ ] Click **"Load Buy Orders"**
- [ ] Orders appear in table
- [ ] Symbols look correct
- [ ] Quantities look correct
- [ ] Accounts look correct
- [ ] Totals calculate correctly

### Test Submission (Paper Trading)
- [ ] Verify `PAPER_TRADING=True` in Settings tab
- [ ] Check one or more symbols
- [ ] Click **"Submit Orders"**
- [ ] Confirm dialog appears
- [ ] See "Paper Trading Mode" warning
- [ ] Click Yes to confirm
- [ ] See success message
- [ ] Orders appear in **History** tab
- [ ] No error messages

### Review Logs
- [ ] Open `logs/` folder
- [ ] Find today's log file
- [ ] Open in text editor
- [ ] Look for ERROR or WARNING
- [ ] Any issues? Note here: _______________________

---

## Part 5: Going Live (When Ready)

### Pre-Live Checks
- [ ] Tested extensively in paper trading mode
- [ ] Understand the workflow completely
- [ ] Excel file format confirmed correct
- [ ] Authentication working reliably
- [ ] No persistent errors in logs
- [ ] Ready for real trading

### Switch to Live Trading
- [ ] Close application
- [ ] Open `.env` file
- [ ] Change `PAPER_TRADING=True` to `PAPER_TRADING=False`
- [ ] Save `.env` file
- [ ] Restart application
- [ ] Verify "LIVE TRADING MODE" warning in logs

### First Live Test
- [ ] Use small quantities first!
- [ ] Load orders from Excel
- [ ] **Double-check everything**
- [ ] Verify symbols correct
- [ ] Verify quantities correct
- [ ] Verify order type correct
- [ ] Submit orders
- [ ] Confirm submission
- [ ] Check **Active Orders** tab
- [ ] Verify orders in Schwab account
- [ ] Monitor execution

---

## Part 6: Post-Installation

### Create Shortcuts (Optional)
- [ ] Create desktop shortcut to `.exe`
- [ ] Rename shortcut to "Trading App" or similar
- [ ] Test shortcut works

### Backup Important Files
- [ ] Copy `.env` to safe location
- [ ] Copy `tokens/` folder to safe location
- [ ] Note locations: _______________________________

### Documentation
- [ ] Save a copy of these instructions
- [ ] Note any custom configuration
- [ ] Document the Excel file location
- [ ] Document any special setup steps

### Training
- [ ] User knows how to load orders
- [ ] User knows how to review orders
- [ ] User knows how to submit orders
- [ ] User knows where to find logs
- [ ] User knows how to re-authenticate
- [ ] User knows paper vs live mode

---

## Troubleshooting Reference

| Issue | Quick Fix |
|-------|-----------|
| "Configuration incomplete" | Check `.env` exists and has all settings |
| "Excel file not found" | Verify path in `.env`, use forward slashes |
| "Authentication failed" | Re-run auth in Settings tab |
| App won't start | Run as Administrator, check antivirus |
| SmartScreen warning | Click "More info" then "Run anyway" |
| Orders not loading | Check Excel file path and cell ranges |
| Submission fails | Check internet connection, re-auth |
| Missing orders | Verify quantities aren't zero or #DIV/0! |

---

## Contact Info

**Developer:** ______________________________

**Support:** ______________________________

**Notes:** 
_________________________________________
_________________________________________
_________________________________________
_________________________________________

---

## Sign-Off

- [ ] **Developer:** Build successful, package tested
  - Signature: _________________ Date: __________

- [ ] **Installer:** Installation complete, app working
  - Signature: _________________ Date: __________

- [ ] **User:** Training complete, ready to use
  - Signature: _________________ Date: __________

---

**Version:** 1.0  
**Date:** ___________  
**Installation Location:** _______________________________

