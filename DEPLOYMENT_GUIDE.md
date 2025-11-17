# Shaolin Trading - Deployment Guide

Complete guide for packaging and deploying this application to another computer.

## 🎯 Goal

Package this PyQt6 application so your husband can:
1. Install it on his laptop without needing Python knowledge
2. Configure it with his Excel file and Schwab credentials
3. Run it easily with a double-click

## 📦 Two Deployment Options

### Option 1: Standalone Executable (Recommended) ⭐

**Best for:** Non-technical users, clean installation, no dependencies

**Pros:**
- ✅ No Python installation needed
- ✅ All dependencies bundled
- ✅ Double-click to run
- ✅ Professional deployment

**Cons:**
- ❌ Large file size (~100-150MB)
- ❌ Initial build process required
- ❌ Requires PyInstaller

### Option 2: Simple Python Installation

**Best for:** Quick deployment, developer-friendly users, troubleshooting

**Pros:**
- ✅ Smaller transfer size
- ✅ Easier to debug
- ✅ Can edit code if needed
- ✅ No build process

**Cons:**
- ❌ Requires Python installation
- ❌ Must install dependencies
- ❌ Less user-friendly

---

## Option 1: Standalone Executable (Detailed Steps)

### Phase 1: Build on Your Machine

#### Step 1: Install PyInstaller

```bash
pip install pyinstaller
```

Or let the build script install it automatically.

#### Step 2: Run the Build Script

**On Windows (easiest):**

Double-click `build.bat` or run:

```bash
build.bat
```

**On Windows (manual):**

```bash
pyinstaller shaolin_trading.spec
python create_deployment_package.py
```

**On Mac/Linux:**

```bash
pyinstaller shaolin_trading.spec
python create_deployment_package.py
```

This creates: `ShaolinTrading_Deployment_YYYYMMDD_HHMMSS.zip`

#### Step 3: Test the Build (Important!)

Before deploying, test the executable:

1. Navigate to `dist/ShaolinTrading/`
2. Double-click `ShaolinTrading.exe`
3. Verify it launches and shows the UI
4. Test basic functionality (don't submit real orders)

### Phase 2: Transfer to Target Machine

#### Method 1: USB Drive
1. Copy the ZIP file to a USB drive
2. Plug into target laptop
3. Copy from USB to laptop

#### Method 2: Network Share
1. Place ZIP on shared network folder
2. Access from target laptop
3. Copy to local drive

#### Method 3: Cloud Storage
1. Upload to OneDrive/Dropbox/Google Drive
2. Download on target laptop
3. Extract locally

#### Method 4: Email
If file is under your email attachment limit (~25MB usually too small, but worth noting).

### Phase 3: Installation on Target Machine

The user (your husband) should:

1. **Extract the ZIP file:**
   - Right-click → Extract All
   - Choose a permanent location (e.g., `C:\ShaolinTrading\`)
   - ⚠️ Don't run from inside the ZIP!

2. **Set up configuration:**
   - Open the extracted folder
   - Read `READ_ME_FIRST.txt`
   - Follow instructions in `INSTALLATION_INSTRUCTIONS.txt`

3. **Key setup steps:**
   - Copy `env.template` to `.env`
   - Edit `.env` with his information:
     - Schwab API credentials
     - Excel file path
     - Sheet names and cell ranges
     - Trading mode (start with `PAPER_TRADING=True`)

4. **First run:**
   - Double-click `ShaolinTrading.exe`
   - If Windows SmartScreen appears, click "More info" → "Run anyway"
   - Go to Settings tab
   - Authenticate with Schwab

5. **Test:**
   - Load orders from Excel
   - Review in the table
   - Submit in paper trading mode
   - Check logs for any errors

---

## Option 2: Simple Python Installation

### Phase 1: Prepare Transfer Package

Create a simple ZIP of the project:

```bash
# Exclude unnecessary files
zip -r shaolin_trading_simple.zip . \
  -x "*.pyc" \
  -x "__pycache__/*" \
  -x ".git/*" \
  -x "venv/*" \
  -x "dist/*" \
  -x "build/*" \
  -x ".env" \
  -x "tokens/*" \
  -x "logs/*"
```

Or on Windows, just copy the entire folder to a USB drive (excluding venv, dist, build folders).

### Phase 2: Installation on Target Machine

1. **Install Python:**
   - Download from https://www.python.org/downloads/
   - Version 3.9 or higher
   - ✅ Check "Add Python to PATH" during installation

2. **Extract project files:**
   - Extract ZIP to permanent location (e.g., `C:\ShaolinTrading\`)

3. **Install dependencies:**
   - Open Command Prompt or PowerShell
   - Navigate to project folder: `cd C:\ShaolinTrading`
   - Run: `pip install -r requirements.txt`
   - Wait for all packages to install

4. **Configure:**
   - Copy `env.template` to `.env`
   - Edit `.env` with settings

5. **Run:**
   - Double-click `main.py` (if .py files open with Python)
   - Or from command line: `python main.py`

---

## 📋 Pre-Deployment Checklist

Before deploying to target machine:

- [ ] Application runs successfully on your machine
- [ ] All features tested (load orders, submit, view history)
- [ ] Excel integration works with sample file
- [ ] Authentication flow tested
- [ ] Logs folder generates properly
- [ ] Database creates correctly
- [ ] Paper trading mode works
- [ ] UI renders correctly
- [ ] No console errors
- [ ] Build creates without errors (if using PyInstaller)
- [ ] Test executable launches (if using PyInstaller)

## 📝 Setup Checklist for Target Machine

For your husband to complete:

- [ ] Application extracted to permanent location
- [ ] `.env` file created from template
- [ ] Schwab API credentials added
- [ ] Excel file path configured
- [ ] Excel sheet names configured
- [ ] Cell ranges configured (if using matrix format)
- [ ] Paper trading mode enabled initially
- [ ] Application launches successfully
- [ ] Schwab authentication completed
- [ ] Tokens saved in `tokens/` folder
- [ ] Test orders loaded from Excel
- [ ] Test orders submitted (paper trading)
- [ ] Logs reviewed for errors
- [ ] Live trading tested with small amount
- [ ] Regular workflow tested

## 🔧 Configuration Help

### Critical `.env` Settings

```env
# Schwab credentials (from developer.schwab.com)
SCHWAB_API_KEY=your_key_here
SCHWAB_API_SECRET=your_secret_here

# Excel file (full path, forward slashes)
EXCEL_FILE_PATH=C:/Users/YourName/Documents/Portfolio.xlsx

# Sheet names
EXCEL_SHEET_NAME_BUY=BuyOrders
EXCEL_SHEET_NAME_SELL=SellOrders

# Cell ranges for matrix format
CELL_ACCOUNTS=B1:Z1
CELL_SYMBOLS=A2:A50
CELL_QUANTITIES=B2:Z50
CELL_CURRENT_PRICE=D2:D50

# ALWAYS start in paper trading mode!
PAPER_TRADING=True
```

## 🐛 Troubleshooting

### Build Issues (Your Machine)

**"PyInstaller command not found"**
```bash
pip install pyinstaller
```

**"Module not found" errors during build**
- Ensure all dependencies installed: `pip install -r requirements.txt`
- Try rebuilding: delete `build/` and `dist/`, run again

**Build succeeds but exe doesn't run**
- Test on your machine first
- Check if antivirus is blocking
- Review spec file for missing imports
- Try adding `--debug all` to PyInstaller command

### Deployment Issues (Target Machine)

**"Configuration incomplete" error**
- `.env` file must exist (not `env.template`)
- All required fields must be filled in
- Check for typos in setting names

**"Excel file not found"**
- Verify full path is correct
- Use forward slashes: `C:/Users/Name/file.xlsx`
- Or double backslashes: `C:\\Users\\Name\\file.xlsx`
- Ensure file exists at that location

**"Can't authenticate with Schwab"**
- API credentials must be correct
- Complete OAuth flow quickly (tokens expire)
- Check internet connection
- Review logs in `logs/` folder

**Application won't start**
- Check Windows SmartScreen (click "More info" → "Run anyway")
- Ensure Excel is installed (required for xlwings)
- Check logs for specific errors
- Try running as Administrator

**"Permission denied" errors**
- Don't run from inside ZIP file (extract first)
- Choose location with write permissions
- Try running as Administrator
- Check antivirus isn't blocking

## 📊 File Sizes

Expected sizes for reference:

- **Source code only:** ~5MB
- **With venv:** ~500MB (not included in deployment)
- **PyInstaller build:** ~100-150MB
- **Simple Python deployment:** ~5MB (requires Python on target)

## 🔒 Security Notes

### Before Transfer:

1. **Don't include sensitive files:**
   - ✅ DO NOT include your `.env` file
   - ✅ DO NOT include `tokens/` folder
   - ✅ DO NOT include `data/` folder with your order history
   - ✅ DO include `env.template` as a template

2. **Clean the package:**
   - Remove any test data
   - Remove development logs
   - Remove cache files (`__pycache__`, `.pyc`)

### On Target Machine:

1. **Credentials:**
   - User must get their own Schwab API credentials
   - Tokens are user-specific (can't be shared)

2. **Excel file:**
   - Must be on local machine or accessible network drive
   - Path must be readable by application

3. **Permissions:**
   - Application needs write access for logs and database
   - Choose installation location with appropriate permissions

## 🚀 Post-Installation

After successful installation:

1. **Test workflow:**
   - Load real Excel file
   - Review orders look correct
   - Submit in paper trading mode
   - Verify nothing breaks

2. **Going live:**
   - Only after thorough testing
   - Change `.env`: `PAPER_TRADING=False`
   - Start with small amounts
   - Monitor logs closely

3. **Create backup:**
   - Save a copy of working `.env` file
   - Backup `tokens/` folder (to avoid re-auth)
   - Document any custom configuration

4. **Create desktop shortcut (optional):**
   - Right-click on `ShaolinTrading.exe`
   - Send to → Desktop (create shortcut)
   - Rename to something friendly like "Trading App"

## 📞 Support Strategy

If issues arise:

1. **Check logs first:**
   - `logs/shaolin_trading_YYYY-MM-DD.log`
   - Look for ERROR or WARNING lines
   - Recent timestamps show latest activity

2. **Common solutions:**
   - Restart application
   - Re-authenticate with Schwab
   - Verify Excel file is accessible
   - Check `.env` configuration
   - Review cell ranges match Excel layout

3. **Remote assistance:**
   - Can use TeamViewer/AnyDesk for remote help
   - Have user send log files for review
   - Screenshot error messages

## 🎓 Training Your Husband

Suggested orientation:

1. **Show him the UI:**
   - Orders tab: Load and submit
   - Active Orders tab: Monitor pending
   - History tab: Review past orders
   - Settings tab: Configuration and auth

2. **Walk through workflow:**
   - Update Excel with desired trades
   - Load orders in app
   - Review table (uncheck symbols if needed)
   - Adjust order type/duration if needed
   - Submit orders
   - Check Active Orders tab

3. **Key safety points:**
   - Always review before submitting
   - Start in paper trading mode
   - Check logs if anything seems wrong
   - Don't modify dropdowns unless you know what they do
   - Refresh button updates from Excel

4. **Troubleshooting basics:**
   - Where to find logs
   - How to re-authenticate
   - How to reload from Excel
   - When to restart app

## ✅ Success Criteria

Installation is successful when:

- ✅ Application launches without errors
- ✅ Can authenticate with Schwab
- ✅ Can load orders from Excel file
- ✅ Orders display correctly in table
- ✅ Can submit orders (paper trading first)
- ✅ Logs are being written
- ✅ Order history saves to database
- ✅ User understands basic workflow

---

## Quick Command Reference

```bash
# Build standalone executable
pyinstaller shaolin_trading.spec

# Create deployment package
python create_deployment_package.py

# Or use the automated script (Windows)
build.bat

# Install dependencies (target machine, Option 2)
pip install -r requirements.txt

# Run application (source installation)
python main.py
```

---

**Good luck with the deployment! 🚀**

Remember: Test thoroughly in paper trading mode before going live!

