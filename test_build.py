"""
Test the PyInstaller build to ensure it works before deployment.

This script checks that:
1. The build exists
2. Key files are present
3. The executable can be found
4. Basic structure is correct

Run this AFTER building with PyInstaller but BEFORE creating deployment package.

Usage:
    python test_build.py
"""

import sys
from pathlib import Path
import subprocess

def test_build():
    """Test the PyInstaller build."""
    
    print("=" * 60)
    print("  Shaolin Trading - Build Verification")
    print("=" * 60)
    print()
    
    errors = []
    warnings = []
    
    # Check if dist folder exists
    dist_folder = Path("dist/ShaolinTrading")
    if not dist_folder.exists():
        errors.append("❌ Build folder not found: dist/ShaolinTrading/")
        errors.append("   Run: pyinstaller shaolin_trading.spec")
        print_results(errors, warnings)
        return False
    
    print("✅ Build folder found")
    
    # Check for executable
    exe_path = dist_folder / "ShaolinTrading.exe"
    if not exe_path.exists():
        errors.append("❌ Executable not found: ShaolinTrading.exe")
    else:
        print("✅ Executable found")
        size_mb = exe_path.stat().st_size / (1024 * 1024)
        print(f"   Size: {size_mb:.1f} MB")
    
    # Check for critical files/folders (PyInstaller puts them in _internal)
    internal_folder = dist_folder / "_internal"
    critical_items = [
        ("config.py", "file"),
        ("src", "folder"),
        ("assets", "folder"),
    ]
    
    print("\nChecking critical files...")
    for item_name, item_type in critical_items:
        item_path = internal_folder / item_name
        if not item_path.exists():
            warnings.append(f"⚠️  Missing {item_type}: {item_name}")
        else:
            print(f"✅ Found {item_type}: {item_name}")
    
    # Check for asset files
    assets_folder = internal_folder / "assets"
    if assets_folder.exists():
        checkmark_svg = assets_folder / "checkmark.svg"
        if checkmark_svg.exists():
            print("✅ Found: assets/checkmark.svg")
        else:
            warnings.append("⚠️  Missing: assets/checkmark.svg (UI may look wrong)")
    
    # Check for src structure
    src_folder = internal_folder / "src"
    if src_folder.exists():
        src_items = [
            "gui_pyqt",
            "database",
            "excel_reader_matrix.py",
            "order_builder.py",
            "schwab_client.py",
        ]
        missing_src = []
        for item in src_items:
            if not (src_folder / item).exists():
                missing_src.append(item)
        
        if missing_src:
            warnings.append(f"⚠️  Missing source files: {', '.join(missing_src)}")
        else:
            print("✅ Source structure complete")
    
    # Count total files
    file_count = len(list(dist_folder.rglob('*')))
    print(f"\n📊 Total files in build: {file_count}")
    
    # Check build size
    total_size = sum(f.stat().st_size for f in dist_folder.rglob('*') if f.is_file())
    total_size_mb = total_size / (1024 * 1024)
    print(f"💾 Total build size: {total_size_mb:.1f} MB")
    
    if total_size_mb > 200:
        warnings.append("⚠️  Build size is large (>200MB). This is unusual but may be OK.")
    
    # Test if executable runs (optional - opens the app briefly)
    print("\n" + "=" * 60)
    response = input("Test launch the executable? (y/n): ").lower().strip()
    
    if response == 'y':
        print("\n🚀 Launching executable...")
        print("   Please check if the window appears and close it.")
        print("   Press Ctrl+C here if it hangs.")
        try:
            # Launch the exe (won't wait for it to close)
            if sys.platform == 'win32':
                subprocess.Popen([str(exe_path)])
                print("✅ Executable launched successfully")
                print("   Close the app window to continue...")
            else:
                print("⚠️  Launch test only works on Windows")
        except Exception as e:
            errors.append(f"❌ Failed to launch executable: {e}")
    
    # Print summary
    print("\n" + "=" * 60)
    print_results(errors, warnings)
    
    if not errors:
        print("\n✅ Build verification PASSED!")
        print("\nNext steps:")
        print("1. Run: python create_deployment_package.py")
        print("2. Transfer the ZIP file to target machine")
        return True
    else:
        print("\n❌ Build verification FAILED!")
        print("\nFix the errors above and rebuild:")
        print("   pyinstaller shaolin_trading.spec")
        return False

def print_results(errors, warnings):
    """Print errors and warnings."""
    if errors:
        print("\n🚨 ERRORS:")
        for error in errors:
            print(f"  {error}")
    
    if warnings:
        print("\n⚠️  WARNINGS:")
        for warning in warnings:
            print(f"  {warning}")
    
    if not errors and not warnings:
        print("\n✨ No issues found!")

if __name__ == "__main__":
    try:
        success = test_build()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️  Test interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

