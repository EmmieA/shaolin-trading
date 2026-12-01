# Building Shaolin Trading for Distribution

## Overview

This guide creates a standalone Windows executable that runs on another computer without Python or any dependencies installed. The `.exe` bundles the Python runtime and all libraries, so the target machine needs no pip, PyPI or package index access.

PyInstaller cannot cross-compile, so the executable must be built with **Windows Python**. If you develop in WSL, `scripts/build_windows.sh` handles this for you.

## Prerequisites

1. Windows with Python 3.14 (`py -3.14`)
2. WSL with `rsync` (only for the WSL workflow)
3. pip able to reach a package index. If public PyPI is blocked on your network, configure `%APPDATA%\pip\pip.ini` as described in `DEVELOPER_SETUP.md`.

## Build from WSL (recommended)

From the repo root:

```bash
scripts/build_windows.sh
```

This will:
1. Sync the source to `C:\Users\<you>\build\shaolin-trading` (override with `WIN_BUILD_DIR`). `.env`, `tokens/`, `data/` and `logs/` there are never touched.
2. Create the Windows venv if it doesn't exist and install `requirements.txt`
3. Run the tests
4. Build the executable with `shaolin_trading.spec`
5. Create the deployment ZIP

Options: `--no-install` skips the package install, `--no-package` skips the ZIP.

## Build from a native Windows shell

```bat
build.bat
```

or manually, inside an activated venv with the requirements installed:

```bat
pyinstaller --noconfirm --clean shaolin_trading.spec
python create_deployment_package.py
```

## Output

All output is in the Windows build folder:

- `dist\ShaolinTrading\ShaolinTrading.exe` - the application, with `_internal\` and the assets
- `ShaolinTrading_Deployment_YYYYMMDD_HHMMSS.zip` - the deployment package

The ZIP contains:
- `ShaolinTrading\` - the executable and its dependencies, plus empty `tokens\`, `logs\` and `data\` folders and `env.template`
- `INSTALLATION_INSTRUCTIONS.txt` - end-user setup guide
- `READ_ME_FIRST.txt` - quick start

`.env`, tokens and order history are never included.

## Test the build before deploying

A successful build does not prove the app works. Test the `.exe` itself, not just a source run:

1. Copy your `.env` next to `dist\ShaolinTrading\ShaolinTrading.exe`
2. Double-click the `.exe` and confirm the window opens
3. Authenticate with Schwab and submit a paper-trading order. Modules that PyInstaller missed often only fail at the first Schwab call.

## Transfer to the target machine

Copy the ZIP via USB drive, network share or cloud storage. Installation steps are in `INSTALLATION_INSTRUCTIONS.txt` inside the package and in `DEPLOYMENT.md`. The target machine needs Excel and its own `.env`, and must re-authenticate with Schwab (tokens are not transferable).

## Troubleshooting Build Issues

### pip cannot reach a package index
If the build script reports a DNS error for `pypi.org` or says no `index-url` is configured, set up `pip.ini` (see Prerequisites).

### xlwings DLL errors
Ensure the xlwings DLLs (`xlwings32-*.dll` and `xlwings64-*.dll`) are present in `dist\ShaolinTrading\`. They are normally included automatically; copy them from the venv's `site-packages\xlwings` folder if needed.

### Missing modules at runtime
If the `.exe` starts but fails later with an import error, add the module to `hidden_imports` in `shaolin_trading.spec` and rebuild.

### Missing assets
The `assets/checkmark.svg` file is required for the UI. It is included by the spec file.

### PyQt6 issues
Build on the same architecture (64-bit) as the target machine.

## File Size

The package is approximately 100-150MB because it includes the PyQt6 libraries, the Python runtime and all dependencies. This is normal for PyQt6 applications.
