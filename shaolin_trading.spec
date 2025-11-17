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

block_cipher = None

# Collect all source files
src_files = [
    ('src', 'src'),
    ('config.py', '.'),
    ('assets', 'assets'),
]

# Hidden imports that PyInstaller might miss
hidden_imports = [
    'PyQt6.QtCore',
    'PyQt6.QtGui', 
    'PyQt6.QtWidgets',
    'PyQt6.QtCharts',
    'qtawesome',
    'qtawesome.iconic_font',
    'loguru',
    'xlwings',
    'openpyxl',
    'schwab',
    'dotenv',
    'pydantic',
    'pydantic_core',
    'requests',
    'psutil',
    'src.gui_pyqt.main_window',
    'src.gui_pyqt.orders_tab',
    'src.gui_pyqt.active_orders_tab',
    'src.gui_pyqt.history_tab',
    'src.gui_pyqt.settings_tab',
    'src.gui_pyqt.oauth_dialog',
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

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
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

