# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Shaolin Trading application.
This bundles the entire application into a standalone executable.

To build:
    pyinstaller shaolin_trading.spec

Output will be in: dist/ShaolinTrading/
"""

import sys
from pathlib import Path
from PyInstaller.utils.hooks import collect_all, collect_submodules

block_cipher = None

# Collect ALL PyQt6 modules, data files, and binaries
pyqt6_datas, pyqt6_binaries, pyqt6_hiddenimports = collect_all('PyQt6')
qtawesome_datas, qtawesome_binaries, qtawesome_hiddenimports = collect_all('qtawesome')

# Collect all source files
src_files = [
    ('src', 'src'),
    ('config.py', '.'),
    ('assets', 'assets'),
]

# Add PyQt6 and qtawesome data files
src_files.extend(pyqt6_datas)
src_files.extend(qtawesome_datas)

# Hidden imports that PyInstaller might miss
hidden_imports = [
    # Logging
    'loguru',
    'loguru._logger',
    # Excel
    'xlwings',
    'openpyxl',
    'openpyxl.cell',
    'openpyxl.styles',
    # Schwab API
    'schwab',
    'schwab.auth',
    'schwab.client',
    'schwab.orders',
    'schwab.orders.common',
    'schwab.orders.equities',
    # Other dependencies
    'dotenv',
    'pydantic',
    'pydantic_core',
    'requests',
    'psutil',
    'json',
    'sqlite3',
    # Application modules
    'src.gui_pyqt.main_window',
    'src.gui_pyqt.orders_tab',
    'src.gui_pyqt.active_orders_tab',
    'src.gui_pyqt.history_tab',
    'src.gui_pyqt.settings_tab',
    'src.gui_pyqt.schwab_oauth_dialog',
    'src.gui_pyqt.etrade_oauth_dialog',
    'src.gui_pyqt.components',
    'src.gui_pyqt.spacing',
    'src.database.db',
    'src.database.models',
    'src.excel_reader_matrix',
    'src.order_builder',
    'src.schwab_client',
    'src.utils.logger',
    'src.utils.validator',
]

# Add all PyQt6 and qtawesome hidden imports from collect_all
hidden_imports.extend(pyqt6_hiddenimports)
hidden_imports.extend(qtawesome_hiddenimports)

# Combine binaries
all_binaries = []
all_binaries.extend(pyqt6_binaries)
all_binaries.extend(qtawesome_binaries)

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=all_binaries,
    datas=src_files,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'numpy',
        'pandas',
        'scipy',
        'PIL',
        'tkinter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='ShaolinTrading',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # Set to False for GUI app (no console window)
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,  # Add icon path here if you create one: icon='assets/app_icon.ico'
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='ShaolinTrading',
)

