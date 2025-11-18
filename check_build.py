"""
Check what's actually included in the PyInstaller build.
Run this to see if PyQt6 files are present.
"""
from pathlib import Path
import os

dist_folder = Path("dist/ShaolinTrading")

if not dist_folder.exists():
    print("❌ dist/ShaolinTrading folder not found!")
    print("Run the build first.")
    exit(1)

print("=" * 60)
print("Checking PyInstaller Build Contents")
print("=" * 60)
print()

# Check for PyQt6 files
pyqt6_files = list(dist_folder.rglob("*PyQt6*"))
print(f"PyQt6 files found: {len(pyqt6_files)}")
if pyqt6_files:
    print("\nFirst 10 PyQt6 files:")
    for f in pyqt6_files[:10]:
        print(f"  - {f.relative_to(dist_folder)}")
else:
    print("❌ NO PyQt6 FILES FOUND - This is the problem!")

print()

# Check for Qt DLL files
qt_dlls = list(dist_folder.rglob("Qt6*.dll"))
print(f"Qt6 DLL files found: {len(qt_dlls)}")
if qt_dlls:
    print("\nFirst 5 Qt DLLs:")
    for f in qt_dlls[:5]:
        print(f"  - {f.name}")
else:
    print("❌ NO Qt6 DLLs FOUND!")

print()

# Check total size
total_size = sum(f.stat().st_size for f in dist_folder.rglob('*') if f.is_file())
print(f"Total build size: {total_size / (1024*1024):.1f} MB")

print()
print("=" * 60)

# List all top-level items in dist folder
print("\nTop-level items in dist/ShaolinTrading:")
for item in sorted(dist_folder.iterdir()):
    if item.is_dir():
        file_count = len(list(item.rglob('*')))
        print(f"  📁 {item.name}/ ({file_count} files)")
    else:
        size = item.stat().st_size / 1024
        print(f"  📄 {item.name} ({size:.1f} KB)")

print()
print("=" * 60)

