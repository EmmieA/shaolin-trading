# Quick Build Guide - TL;DR Version

For when you just want to build and deploy quickly.

## 🚀 Super Quick Steps

### On Your Computer (Building):

```bash
# 1. Install PyInstaller
pip install pyinstaller

# 2. Build everything (Windows)
build.bat

# Or manually:
pyinstaller shaolin_trading.spec
python create_deployment_package.py
```

✅ Result: `ShaolînTrading_Deployment_YYYYMMDD_HHMMSS.zip`

### Transfer:

Copy the ZIP file to target computer via USB/network/cloud.

### On Target Computer (Installing):

1. Extract ZIP to `C:\ShaolînTrading\` (or wherever)
2. Copy `env.template` to `.env`
3. Edit `.env`:
   - Add Schwab API credentials
   - Set Excel file path
   - Set `PAPER_TRADING=True`
4. Double-click `ShaolînTrading.exe`
5. Settings tab → Authenticate with Schwab
6. Orders tab → Load Buy Orders → Submit

Done! 🎉

---

## 📋 Minimal .env Configuration

```env
SCHWAB_API_KEY=your_key_here
SCHWAB_API_SECRET=your_secret_here
SCHWAB_CALLBACK_URL=https://localhost:8182

PAPER_TRADING=True

EXCEL_FILE_PATH=C:/Users/YourName/Documents/Portfolio.xlsx
EXCEL_SHEET_NAME_BUY=BuyOrders

CELL_ACCOUNTS=B1:Z1
CELL_SYMBOLS=A2:A50
CELL_QUANTITIES=B2:Z50
CELL_CURRENT_PRICE=D2:D50
```

---

## 🐛 Common Issues - Quick Fixes

| Problem | Solution |
|---------|----------|
| Can't build | `pip install -r requirements.txt` |
| Exe won't run | Run as Administrator, check antivirus |
| Config error | Make sure `.env` exists with all settings |
| Excel not found | Check full path, use forward slashes |
| Auth fails | Get new credentials, complete OAuth quickly |
| App crashes | Check `logs/` folder for error details |

---

## 📊 Build Output

After building:
- `dist/ShaolînTrading/` - The built application
- `build/` - Temp files (can delete)
- `*.spec` - Build configuration
- `ShaolînTrading_Deployment_*.zip` - Ready to deploy

---

## Alternative: Skip Building

If PyInstaller gives you trouble:

1. Copy entire project folder to USB
2. On target: Install Python 3.9+
3. Run: `pip install -r requirements.txt`
4. Set up `.env` file
5. Run: `python main.py`

Simple but requires Python on target machine.

---

**Need more details? See `DEPLOYMENT_GUIDE.md`**

