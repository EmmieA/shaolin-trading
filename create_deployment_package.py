"""
Create a complete deployment package for Shaolin Trading.

This script packages the PyInstaller build output along with necessary
configuration files and empty directories for easy deployment.

Usage:
    1. Build with PyInstaller first: pyinstaller shaolin_trading.spec
    2. Run this script: python create_deployment_package.py
    3. Transfer the resulting zip file to target machine
"""

import shutil
import zipfile
from pathlib import Path
from datetime import datetime

def create_deployment_package():
    """Create deployment package with all necessary files."""
    
    print("Creating Shaolin Trading deployment package...")
    
    # Paths
    dist_folder = Path("dist/ShaolinTrading")
    package_folder = Path("ShaolinTrading_Package")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_name = f"ShaolinTrading_Deployment_{timestamp}.zip"
    
    # Check if build exists
    if not dist_folder.exists():
        print("❌ Error: Build not found!")
        print("Please run 'pyinstaller shaolin_trading.spec' first")
        return False
    
    # Clean previous package
    if package_folder.exists():
        shutil.rmtree(package_folder)
    
    # Create package structure
    print("📦 Creating package structure...")
    package_folder.mkdir()
    
    # Copy PyInstaller output
    print("📋 Copying executable and dependencies...")
    app_folder = package_folder / "ShaolinTrading"
    shutil.copytree(dist_folder, app_folder)
    
    # Create necessary directories
    print("📁 Creating data directories...")
    (app_folder / "tokens").mkdir(exist_ok=True)
    (app_folder / "logs").mkdir(exist_ok=True)
    (app_folder / "data").mkdir(exist_ok=True)
    
    # Copy configuration template
    print("⚙️  Copying configuration template...")
    shutil.copy("env.template", app_folder / "env.template")
    
    # Create deployment README
    print("📝 Creating setup instructions...")
    deployment_readme = """# Shaolin Trading - Installation Instructions

## Quick Start

1. **Extract this folder** to a location on your computer (e.g., `C:\\Users\\YourName\\ShaolinTrading\\`)

2. **Configure the application:**
   - Copy `env.template` to `.env`
   - Edit `.env` with your settings (see Configuration section below)

3. **Run the application:**
   - Double-click `ShaolinTrading.exe`

## Configuration

### Step 1: Create .env file

1. Find the file named `env.template` in the application folder
2. Make a copy of it in the same folder
3. Rename the copy to `.env` (just `.env`, no other name)
4. Open `.env` with Notepad or any text editor

### Step 2: Fill in Schwab API Credentials

```
SCHWAB_API_KEY=your_api_key_here
SCHWAB_API_SECRET=your_api_secret_here
```

Get these from: https://developer.schwab.com

### Step 3: Set Excel File Path

```
EXCEL_FILE_PATH=C:/Users/YourName/Documents/Portfolio.xlsx
```

**Important:**
- Use forward slashes (`/`), not backslashes (backslashes are not converted and the file won't be found)
- Provide the full path to your Excel file
- Make sure the file exists before running

### Step 4: Configure Excel Sheet and Ranges

```
EXCEL_SHEET_NAME=TradingInterface
CELL_ACCOUNTS=B1:Z1
CELL_SYMBOLS=A2:A50
CELL_QUANTITIES=B2:Z50
CELL_CURRENT_PRICE=AA2:AA50
```

Adjust these to match your Excel layout.

### Step 5: Set Trading Mode

**For initial testing (RECOMMENDED):**
```
PAPER_TRADING=True
```

**For live trading (after testing):**
```
PAPER_TRADING=False
```

⚠️ **ALWAYS test in paper trading mode first!**

## First Run

1. Double-click `ShaolinTrading.exe`
2. Go to the **Settings** tab
3. Click **"Authenticate with Schwab"**
4. Follow the OAuth login process
5. Once authenticated, go to the **Buy Orders** tab
6. Click **"Load Buy Orders"** to load from Excel
7. Review the orders
8. Click **"Submit Orders"** when ready

## Folder Structure

```
ShaolinTrading/
├── ShaolinTrading.exe    ← Run this
├── .env                  ← Your configuration (you create this)
├── env.template          ← Template for .env
├── tokens/               ← OAuth tokens (auto-generated)
├── logs/                 ← Application logs
├── data/                 ← Order history database
└── [many DLL files]      ← Dependencies (don't modify)
```

## Troubleshooting

### "Configuration incomplete" error
- Make sure `.env` file exists (not `env.template`)
- Check that all required settings are filled in
- Verify Excel file path is correct

### Can't authenticate with Schwab
- Check that API credentials are correct
- Ensure you're following the OAuth prompts quickly
- Check logs in `logs/` folder for details

### Excel file not found
- Verify the full path in `EXCEL_FILE_PATH`
- Make sure Excel file exists at that location
- Use forward slashes in the path (not backslashes)

### Application won't start
- Check `logs/shaolin_trading_YYYY-MM-DD.log` for errors
- Ensure you have Excel installed (required for xlwings)
- Try running as Administrator

## Logs

Application logs are saved in the `logs/` folder:
- `shaolin_trading_YYYY-MM-DD.log` - Daily log files

Check these if you encounter any issues.

## Updating

To update to a new version:
1. Keep your `.env` file (copy it somewhere safe)
2. Keep your `tokens/` folder (to avoid re-authenticating)
3. Keep your `data/` folder (order history)
4. Replace everything else with new version files
5. Restore your `.env`, `tokens/`, and `data/` folders

## Safety Notes

✅ **Always test in paper trading mode first**
✅ **Review orders carefully before submitting**
✅ **Start with small amounts when going live**
✅ **Check logs regularly**
✅ **Keep backups of your configuration**

## Support

For issues or questions:
- Check the logs in `logs/` folder
- Review the Excel file format
- Verify Schwab API credentials
- Test authentication separately

---

Built with PyQt6 | Python | Schwab API
"""
    
    with open(package_folder / "INSTALLATION_INSTRUCTIONS.txt", "w", encoding='utf-8') as f:
        f.write(deployment_readme)
    
    # Create a quick start shortcut text file
    quick_start = """QUICK START GUIDE
=================

1. Copy env.template to .env
2. Edit .env with your Schwab credentials and Excel file path
3. Run ShaolinTrading.exe
4. Go to Settings → Authenticate with Schwab
5. Load orders from Excel in the Buy Orders tab
6. Submit orders

See INSTALLATION_INSTRUCTIONS.txt for full details.
"""
    
    with open(package_folder / "READ_ME_FIRST.txt", "w", encoding='utf-8') as f:
        f.write(quick_start)
    
    # Create zip file
    print(f"🗜️  Creating ZIP archive: {zip_name}")
    with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file_path in package_folder.rglob('*'):
            if file_path.is_file():
                arcname = file_path.relative_to(package_folder.parent)
                zipf.write(file_path, arcname)
                
    # Clean up temporary package folder
    shutil.rmtree(package_folder)
    
    # Get file size
    size_mb = Path(zip_name).stat().st_size / (1024 * 1024)
    
    print("✅ Deployment package created successfully!")
    print(f"📦 Package: {zip_name}")
    print(f"💾 Size: {size_mb:.1f} MB")
    print()
    print("Next steps:")
    print("1. Transfer this ZIP file to the target computer")
    print("2. Extract it to a folder (e.g., C:\\ShaolinTrading\\)")
    print("3. Follow instructions in INSTALLATION_INSTRUCTIONS.txt")
    
    return True

if __name__ == "__main__":
    try:
        create_deployment_package()
    except Exception as e:
        print(f"❌ Error creating package: {e}")
        import traceback
        traceback.print_exc()

