@echo off
REM Manual PyInstaller build with all necessary flags
REM This avoids spec file complexity

echo.
echo ========================================
echo   Manual PyInstaller Build
echo ========================================
echo.

REM Clean previous builds
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo Building with PyInstaller (this may take a few minutes)...
echo.

pyinstaller ^
  --name=ShaolinTrading ^
  --onedir ^
  --windowed ^
  --collect-all PyQt6 ^
  --collect-all qtawesome ^
  --hidden-import=loguru ^
  --hidden-import=xlwings ^
  --hidden-import=openpyxl ^
  --hidden-import=schwab ^
  --hidden-import=pydantic ^
  --hidden-import=requests ^
  --add-data="src;src" ^
  --add-data="config.py;." ^
  --add-data="assets;assets" ^
  main.py

if errorlevel 1 (
    echo.
    echo ERROR: PyInstaller build failed
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Build Complete!
echo ========================================
echo.
echo Output: dist\ShaolinTrading\
echo.
echo Next: Run create_deployment_package.py
echo.
pause

