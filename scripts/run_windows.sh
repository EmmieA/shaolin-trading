#!/usr/bin/env bash
# Run the app from source on Windows (no PyInstaller build), launched from WSL.
#
# Syncs the source to the native Windows build folder and starts main.py with the
# Windows venv created by build_windows.sh. Run build_windows.sh at least once first.
#
# Usage:  scripts/run_windows.sh
# Env:    WIN_BUILD_DIR  WSL path of the Windows folder
#                        (default: /mnt/c/Users/$USER/build/shaolin-trading)
# Note:   .env, tokens/, data/ and logs/ live in the Windows folder and are never
#         overwritten by the sync. Create .env there once.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${WIN_BUILD_DIR:-/mnt/c/Users/$USER/build/shaolin-trading}"
VENV_PY="$DEST/venv/Scripts/python.exe"

if [ ! -x "$VENV_PY" ]; then
  echo "ERROR: $VENV_PY not found. Run scripts/build_windows.sh first to create the venv." >&2
  exit 1
fi

echo ">> Syncing source to $DEST"
rsync -a --delete \
  --exclude '.git/' --exclude 'venv/' --exclude 'build/' --exclude 'dist/' \
  --exclude '__pycache__/' --exclude '.env' --exclude 'tokens/' --exclude 'data/' \
  --exclude 'logs/' --exclude '*.zip' --exclude 'startup_diagnostic.txt' \
  --exclude '*:Zone.Identifier' \
  "$SRC"/ "$DEST"/

if [ ! -f "$DEST/.env" ]; then
  echo "WARNING: $DEST/.env not found. Copy env.template to .env there and fill it in." >&2
fi

echo ">> Launching main.py (close the app window to return)"
cd "$DEST"
exec "$VENV_PY" main.py
