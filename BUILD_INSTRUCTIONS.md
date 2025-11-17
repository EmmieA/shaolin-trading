# Building Shaolin Trading for Distribution

## Overview

This guide will help you create a standalone Windows executable that can be installed on another computer without requiring Python or any dependencies.

## Prerequisites

On your development machine (where you're building), you need:

1. Python 3.9+ installed
2. All dependencies from `requirements.txt` installed
3. PyInstaller (will be added to requirements)

## Step 1: Install PyInstaller

```bash
pip install pyinstaller
```

## Step 2: Build the Executable

From the project root directory, run:

```bash
pyinstaller shaolin_trading.spec
```

This will create a `dist/ShaolinTrading/` folder containing:
- `ShaolinTrading.exe` - The main executable
- All required DLLs and dependencies
- Assets folder with icons/images

## Step 3: Create Deployment Package

After building, you need to create a complete deployment package:

1. The `dist/ShaolinTrading/` folder (from PyInstaller)
2. `env.template` file (user will copy to `.env`)
3. `DEPLOYMENT_README.md` (setup instructions for end user)
4. Empty `tokens/` folder (for OAuth tokens)
5. Empty `logs/` folder (for application logs)
6. Empty `data/` folder (for the database)

A script `create_deployment_package.py` has been provided to automate this.

Run it after building:

```bash
python create_deployment_package.py
```

This creates `ShaolinTrading_Deployment.zip` ready to transfer.

## Step 4: Transfer to Target Machine

Copy `ShaolینTrading_Deployment.zip` to the target computer via:
- USB drive
- Network share
- Email (if size permits)
- Cloud storage (OneDrive, Dropbox, etc.)

## Step 5: Installation on Target Machine

See `DEPLOYMENT_README.md` inside the package for end-user instructions.

## Troubleshooting Build Issues

### xlwings DLL errors
If you get errors about xlwings DLLs, ensure they're copied:
- `xlwings32-0.33.16.dll`
- `xlwings64-0.33.16.dll`

They should be automatically included, but you can manually copy them to `dist/ShaolinTrading/` if needed.

### Missing assets
The `assets/checkmark.svg` file is required for the UI. It's automatically included in the spec file.

### PyQt6 issues
Make sure you're building on the same architecture (64-bit) as the target machine.

## Alternative: Simple Python Installation

If PyInstaller doesn't work or you prefer a simpler approach:

1. Install Python 3.9+ on target machine
2. Copy entire project folder
3. Run `pip install -r requirements.txt`
4. Run `python main.py`

This requires more setup but is sometimes more reliable.

## File Size

The PyInstaller package will be approximately 100-150MB due to:
- PyQt6 libraries
- Python runtime
- Various dependencies

This is normal for PyQt6 applications.

