# Developer Setup

The app drives a live Excel instance through `xlwings`, so it **runs on Windows**. Development happens in **WSL**: edit and use git there; scripts sync the source to a native Windows folder and run it with Windows Python (PyInstaller cannot cross-compile either).

```
WSL repo (edit, git)  --scripts/*.sh-->  C:\Users\<you>\build\shaolin-trading  (Windows venv, .env, tokens/, data/, logs/)
```

- The WSL repo is the source of truth. Never edit code in the build folder: the sync deletes it.
- The build folder holds the Windows venv and runtime files (`.env`, `tokens/`, `data/`, `logs/`). The scripts never overwrite or delete these.
- Override the folder with `WIN_BUILD_DIR` (a WSL path; default `/mnt/c/Users/$USER/build/shaolin-trading`).

## Prerequisites

- Windows with Excel; Python 3.14 for Windows (`py -3.14`); WSL with `rsync`
- Schwab API credentials (developer.schwab.com)
- pip able to reach a package index. If public PyPI is blocked on your network, create `%APPDATA%\pip\pip.ini` (outside the repo; it holds credentials):

```
[global]
index-url = https://<user>:<token>@<your-index-host>/simple
```

Escape `@` in the username as `%40`. Check with `py -3.14 -m pip config list`. `build_windows.sh` stops early with instructions if no `index-url` is set. The shipped `.exe` does not need pip or any index.

## First-time setup

1. From the repo root in WSL: `scripts/build_windows.sh` (creates the Windows venv, installs `requirements.txt`, runs the tests, builds the `.exe` and the deployment ZIP).
2. In the build folder, `copy env.template .env` and fill it in (below).
3. Authenticate with Schwab and add account hashes (`SCHWAB_API.md`).

Native Windows shell instead of WSL: `py -3.14 -m venv venv`, activate it, `pip install -r requirements.txt`, `python main.py`; `build.bat` builds the package.

## Configuration (`.env`)

`env.template` documents every setting; copy it rather than writing from scratch. Gotchas:
- `EXCEL_FILE_PATH` must use forward slashes (`C:/path/file.xlsx`). `.env` values are not unescaped, so backslashes, including doubled ones, fail the startup existence check with "Configuration incomplete". Keep the workbook out of OneDrive (file locking).
- Don't put quotes around values.
- `ACCOUNT_HASH_<NAME>=<hash>`, one per account; `<NAME>` matches the Excel account header (case-insensitive). See `SCHWAB_API.md`.
- Excel layout and ranges: `EXCEL_FORMAT.md`. Keep `PAPER_TRADING=True` until live testing is deliberate.

## Running

```bash
scripts/run_windows.sh
```

Syncs the source and launches `main.py` with the Windows venv; the terminal stays attached until you close the window and shows tracebacks. Logs: `logs/shaolin_trading_YYYY-MM-DD.log` in the build folder. Tabs: Buy Orders, Sell Orders, Active Orders, History, Settings. Interactive scripts (`verify_schwab_auth.py`, `get_account_hashes.py`, `verify_excel_config.py`) need a real terminal: run them from PowerShell in the build folder with `venv\Scripts\python.exe`.

## Testing

- Unit tests: `cd /mnt/c/Users/<you>/build/shaolin-trading && ./venv/Scripts/python.exe -m pytest` (only `tests/test_validator.py`; `pytest.ini` limits collection to `tests/`). `build_windows.sh` runs them too. Sync first (`run_windows.sh` or `build_windows.sh`) so the build folder has your latest code.
- Paper trading (`PAPER_TRADING=True`) simulates orders locally; nothing reaches Schwab. The SELL tab does not work in paper mode (`SELL_FEATURE.md`).
- Going live: close the app, set `PAPER_TRADING=False`, restart, check the log for the LIVE TRADING warning, and start with small quantities. The safe live procedure is in `SCHWAB_API.md`.

## Building

```bash
scripts/build_windows.sh                 # full build
scripts/build_windows.sh --no-install    # skip pip install
scripts/build_windows.sh --no-package    # skip the ZIP
```

Output in the build folder: `dist\ShaolinTrading\ShaolinTrading.exe` and `ShaolinTrading_Deployment_<timestamp>.zip`. Shipping and installing it: `DEPLOYMENT.md`.

- A successful build does not prove the app works. Test the `.exe` itself: copy `.env` next to it, launch it, authenticate, and place a paper order. Modules PyInstaller missed typically fail only at the first Schwab call.
- Missing module at runtime: add it to `hidden_imports` in `shaolin_trading.spec` and rebuild.
- xlwings ships `xlwings32-*.dll` / `xlwings64-*.dll`; with xlwings 0.37 they sit in the venv root and no `xlwings*.dll` appears in `dist/`. The built `.exe` was tested and reads the open workbook fine without them in `dist/`, so no action is needed; if Excel integration ever fails in the `.exe` but works from source, check this first.
- PyInstaller prints Authlib deprecation warnings (`httpx` -> `httpx2`, `authlib.jose` -> `joserfc`); they come from `schwab-py`'s dependencies and don't break the build.

## Troubleshooting

| Symptom | Fix |
|---|---|
| Build script: no `index-url` / DNS error for `pypi.org` | Configure `pip.ini` (Prerequisites) |
| "Configuration incomplete" | `.env` missing in the build folder, or `EXCEL_FILE_PATH` uses backslashes or doesn't exist |
| "Module not found" from source | Re-run `build_windows.sh`; run with `venv\Scripts\python.exe`, not the system Python |
| Can't authenticate | Check key/secret and callback URL; complete the flow quickly; delete `tokens/schwab_token.json` and retry |
| Token expired | Refresh token lasts about 7 days; re-authenticate in Settings |
| App won't start | Verify Excel is installed; read `logs/` |
| Excel COM errors | Move the workbook out of OneDrive; close stray Excel processes |
