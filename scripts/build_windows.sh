#!/usr/bin/env bash
# Build the Windows .exe from WSL.
#
# PyInstaller can't cross-compile, so this syncs the source to a native Windows
# folder and runs the Windows Python there (UNC paths like \\wsl.localhost\...
# don't work reliably for venvs/builds).
#
# Usage:  scripts/build_windows.sh [--no-install] [--no-package]
# Env:
#   WIN_BUILD_DIR   WSL path of the Windows build folder
#                   (default: /mnt/c/Users/$USER/build/shaolin-trading)
#   WIN_PYTHON      Windows launcher args (default: "py -3.14")
#   PIP_INDEX_URL   Optional package index (e.g. a private package index). Set it in your own
#                   shell or pip config; it is not stored in this repo.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${WIN_BUILD_DIR:-/mnt/c/Users/$USER/build/shaolin-trading}"
WIN_PYTHON="${WIN_PYTHON:-py -3.14}"
DO_INSTALL=1; DO_PACKAGE=1
for a in "$@"; do
  case "$a" in
    --no-install) DO_INSTALL=0 ;;
    --no-package) DO_PACKAGE=0 ;;
    *) echo "Unknown option: $a" >&2; exit 2 ;;
  esac
done

mkdir -p "$DEST"
echo ">> Syncing source to $DEST"
# .env / tokens / data are runtime files and must never be bundled or overwritten.
rsync -a --delete \
  --exclude '.git/' --exclude 'venv/' --exclude 'build/' --exclude 'dist/' \
  --exclude '__pycache__/' --exclude '.env' --exclude 'tokens/' --exclude 'data/' \
  --exclude 'logs/' --exclude '*.zip' --exclude 'startup_diagnostic.txt' \
  --exclude '*:Zone.Identifier' \
  "$SRC"/ "$DEST"/

cd "$DEST"
VENV_PY="$DEST/venv/Scripts/python.exe"

if [ ! -x "$VENV_PY" ]; then
  echo ">> Creating Windows venv ($WIN_PYTHON)"
  # shellcheck disable=SC2086
  cmd.exe /c "$WIN_PYTHON -m venv venv" 2>&1 | grep -v "UNC paths\|CMD.EXE was started" || true
fi

if [ "$DO_INSTALL" = 1 ]; then
  # Public pypi.org is blocked on the restricted network, so pip must be pointed at
  # a private package index. Fail early with a clear message instead of a DNS error mid-install.
  if ! "$VENV_PY" -m pip config list 2>/dev/null | grep -q "index-url"; then
    cat >&2 <<'MSG'
ERROR: pip has no index-url configured for the Windows Python.
pypi.org is blocked on this network; use a private package index. Create
  %APPDATA%\pip\pip.ini   (i.e. C:\Users\<you>\AppData\Roaming\pip\pip.ini)
containing:
  [global]
  index-url = https://<user>:<token>@<your-package-index>/simple
(keep credentials in that file, not in this repo), then re-run.
Use --no-install to skip installing if the venv is already set up.
MSG
    exit 1
  fi
  echo ">> Installing requirements"
  "$VENV_PY" -m pip install --upgrade pip
  "$VENV_PY" -m pip install -r requirements.txt
fi

echo ">> Running tests"
"$VENV_PY" -m pytest -q

echo ">> Building with PyInstaller"
"$VENV_PY" -m PyInstaller --noconfirm --clean shaolin_trading.spec

if [ "$DO_PACKAGE" = 1 ]; then
  echo ">> Creating deployment package"
  "$VENV_PY" -X utf8 create_deployment_package.py
fi

echo ">> Done. Output: $DEST/dist/ShaolinTrading/ShaolinTrading.exe"
