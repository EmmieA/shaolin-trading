# Developer Setup Guide

Complete setup instructions for running the Shaolin Trading application in development mode.

---

## 📋 Prerequisites

- **Python 3.9+** installed
- **Excel** installed (required for xlwings)
- **Schwab API credentials** (get from developer.schwab.com)
- **Git** (optional, for cloning)

---

## 🚀 Initial Setup

### Step 1: Virtual Environment

**Create virtual environment** (one time only):

```bash
python -m venv venv
```

**Activate virtual environment:**

```bash
# Git Bash (Windows):
source venv/Scripts/activate

# CMD (Windows):
venv\Scripts\activate.bat

# PowerShell (Windows):
venv\Scripts\Activate.ps1

# Linux/Mac:
source venv/bin/activate
```

💡 You'll see `(venv)` appear in your terminal when activated.

⚠️ **Important:** You need to activate the virtual environment **every time** you open a new terminal!

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

This installs:
- PyQt6 (GUI framework)
- schwab-py (Schwab API client)
- xlwings (Excel integration)
- loguru (logging)
- python-dotenv (configuration)
- pydantic (data validation)
- Other utilities

### Step 3: Create Configuration File

```bash
# Copy the template
cp env.template .env

# Edit with your settings
# Use any text editor (VSCode, Notepad++, etc.)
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
# File path (use forward slashes)
EXCEL_FILE_PATH=C:/path/to/Portfolio.xlsx

# Sheet names
EXCEL_SHEET_NAME_BUY=GlobalBuy
EXCEL_SHEET_NAME_SELL=GlobalSell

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

### Run Authentication Test

```bash
python verify_schwab_auth.py
```

**What happens:**

1. Browser opens → Log in to Schwab
2. Authorize the app → Click "Allow"
3. Browser shows error page → **This is normal!**
4. Copy entire URL from browser address bar
5. Paste it back in the terminal
6. Done! You'll see your accounts listed

**Expected output:**

```
✓ Successfully connected to Schwab API!

Found 3 account(s):

  1. Account: ****1234
     Hash: ABC123...

  2. Account: ****5678
     Hash: DEF456...
```

### Add Account Hashes

Copy the hashes from the output and add to `.env`:

```env
# Use names that match your Excel file
ACCOUNT_HASH_ORO=hash_from_auth_test
ACCOUNT_HASH_MAIN=another_hash
ACCOUNT_HASH_MIRA=third_hash
```

**What you get:**
- ✅ Schwab API working
- ✅ Authentication token saved (`tokens/schwab_token.json`)
- ✅ Account hashes configured
- ✅ Ready to run

---

## 🎯 Running the Application

### Launch GUI

```bash
python main.py
```

The PyQt6 application opens with tabs:
- **Submit Orders** - Load from Excel and submit
- **Active Orders** - Monitor pending orders
- **History** - View past orders
- **Settings** - Configuration and authentication

### Basic Workflow

1. **Load Orders:**
   - Click "Load BUY Orders" or "Load SELL Orders"
   - Orders populate from Excel

2. **Review:**
   - Check symbols, quantities, accounts
   - Uncheck any orders you don't want to submit

3. **Submit:**
   - Click "Submit Orders"
   - Review confirmation dialog
   - Confirm (paper trading mode won't place real orders)

4. **Monitor:**
   - Check History tab for submitted orders
   - Review logs in `logs/` folder

---

## 🧪 Testing

### Verify Configuration

```bash
# Test Excel configuration
python verify_excel_config.py

# Test account mapping
python verify_account_mapping.py

# Test Schwab authentication
python verify_schwab_auth.py
```

### Paper Trading Mode

**Always test first in paper trading:**

1. Ensure `.env` has `PAPER_TRADING=True`
2. Load orders from Excel
3. Submit orders
4. Verify they appear in History tab
5. Check logs for any errors

**No real orders are placed in paper trading mode!**

### Going Live

⚠️ **Only after extensive testing!**

1. Close application
2. Edit `.env`: Set `PAPER_TRADING=False`
3. Restart application
4. Verify "LIVE TRADING MODE" warning in logs
5. Start with small quantities
6. Build confidence gradually

---

## 📁 Project Structure

```
shaolin-trading/
├── main.py                      # Application entry point
├── config.py                    # Configuration management
├── requirements.txt             # Python dependencies
├── .env                         # Your configuration (not in git)
├── env.template                 # Configuration template
├── src/
│   ├── schwab_client.py        # Schwab API client
│   ├── excel_reader_matrix.py  # Excel integration
│   ├── order_builder.py        # Order construction
│   ├── gui_pyqt/               # GUI components
│   │   ├── main_window.py
│   │   ├── orders_tab.py
│   │   ├── active_orders_tab.py
│   │   ├── history_tab.py
│   │   └── settings_tab.py
│   └── database/               # Order tracking
│       ├── db.py
│       └── models.py
├── logs/                        # Application logs
├── tokens/                      # OAuth tokens
└── data/                        # Order database
```

---

## 🛠️ Common Commands

```bash
# Activate virtual environment (do every time)
source venv/Scripts/activate

# Run application
python main.py

# Run tests
python verify_schwab_auth.py
python verify_excel_config.py

# Deactivate virtual environment
deactivate

# Update dependencies
pip install -r requirements.txt --upgrade
```

---

## 🐛 Troubleshooting

### "Configuration incomplete"
- Check `.env` file exists (not `env.template`)
- Verify all required fields filled
- Check for typos in variable names

### "Excel file not found"
- Use forward slashes: `C:/path/to/file.xlsx`
- Verify file exists at that location
- Don't keep file in OneDrive (file locking issues)

### "Can't authenticate with Schwab"
- Verify API key and secret correct
- Complete OAuth flow quickly
- Check internet connection
- Delete old token and re-authenticate

### "Module not found" errors
- Activate virtual environment first
- Run `pip install -r requirements.txt`
- Check you're in project directory

### Application won't start
- Check PyQt6 installed: `python -c "import PyQt6; print('OK')"`
- Verify Excel is installed
- Review logs in `logs/` folder
- Try running as Administrator

### Token refresh issues
- Token auto-refreshes every 30 minutes
- Refresh token lasts 7 days
- If expired, re-authenticate in Settings tab

---

## 📚 Additional Documentation

- **Excel Setup:** `EXCEL_FORMAT.md`
- **Deployment:** `DEPLOYMENT.md` 
- **Components:** `COMPONENTS_GUIDE.md`
- **Credentials:** `CREDENTIAL_SETUP.md`

---

## 🎓 Next Steps

After successful setup:

1. **Test thoroughly** in paper trading mode
2. **Review logs** after each action
3. **Understand the workflow** before going live
4. **Start small** with live orders
5. **Monitor execution** closely

For deployment to another machine, see `DEPLOYMENT.md`.

---

## 💡 Pro Tips

- Always activate the virtual environment first
- Keep backups of your Excel file
- Review confirmation dialogs carefully
- Check logs regularly for warnings
- Test new features in paper trading mode
- Update dependencies periodically

---

**Ready to run:**

```bash
source venv/Scripts/activate
python main.py
```

Good luck! 🚀

