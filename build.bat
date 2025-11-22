@echo off
REM ============================================================================
REM Build script for Shaolin Trading deployment package
REM ============================================================================

echo.
echo ========================================
echo   Shaolin Trading - Build Script
echo ========================================
echo.

REM Clean previous build artifacts
echo Cleaning previous build...
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
echo.

REM Check if pyinstaller is installed
python -c "import PyInstaller" 2>nul
if errorlevel 1 (
    echo PyInstaller not found. Installing...
    pip install pyinstaller
    if errorlevel 1 (
        echo.
        echo ERROR: Failed to install PyInstaller
        echo Please run: pip install pyinstaller
        pause
        exit /b 1
    )
)

echo Step 1: Building executable with PyInstaller...
echo.
pyinstaller shaolin_trading.spec
if errorlevel 1 (
    echo.
    echo ERROR: PyInstaller build failed
    echo Check the output above for errors
    pause
    exit /b 1
)

echo.
echo ========================================
echo Step 2: Testing build...
echo.
python test_build.py
if errorlevel 1 (
    echo.
    echo WARNING: Build test failed
    echo Check output above for details
    choice /M "Continue anyway"
    if errorlevel 2 exit /b 1
)

echo.
echo ========================================
echo Step 3: Creating deployment package...
echo.
python create_deployment_package.py
if errorlevel 1 (
    echo.
    echo ERROR: Failed to create deployment package
    pause
    exit /b 1
)

echo.
echo ========================================
echo   BUILD COMPLETE!
echo ========================================
echo.
echo The deployment ZIP file is ready!
echo Transfer it to the target computer and follow
echo the INSTALLATION_INSTRUCTIONS.txt inside.
echo.
pause

