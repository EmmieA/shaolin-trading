@echo off
setlocal EnableExtensions EnableDelayedExpansion

rem =====================================================================
rem  upgrade_trading.bat - upgrade Shaolin Trading in place.
rem
rem  Put this file in the Trading folder (the folder that contains
rem  ShaolinTrading\). Drop the new ShaolinTrading_Deployment_*.zip next to
rem  it (or in Downloads), close the app, and double-click this file.
rem  Or: upgrade_trading.bat "C:\path\to\ShaolinTrading_Deployment_x.zip"
rem
rem  What it does:
rem    1. Refuses to run while ShaolinTrading.exe is open (never kills it).
rem    2. Unpacks the ZIP into a staging folder and checks it looks right,
rem       before touching the installed app.
rem    3. Backs up .env, tokens\ and data\ (orders.db, user_settings.json)
rem       to _upgrade_backups\<timestamp>\.
rem    4. Replaces ONLY what the ZIP owns: ShaolinTrading.exe, _internal\
rem       and env.template. The old copies are kept in the backup folder.
rem       Everything else in the app folder - .env, tokens\, data\, logs\
rem       and any other file you added - is never touched.
rem    5. If any step fails, the old version is put back automatically.
rem    6. After a successful upgrade, only the newest 3 backups are kept
rem       (older _upgrade_backups\<timestamp> folders are deleted; see
rem       KEEP_BACKUPS below). Nothing is pruned after a failed run.
rem
rem  Log of every run: upgrade_log.txt (next to this file).
rem  Set UPGRADE_NOPAUSE=1 to skip the pauses (for testing).
rem =====================================================================

set "HERE=%~dp0"
if "%HERE:~-1%"=="\" set "HERE=%HERE:~0,-1%"
set "LOG=%HERE%\upgrade_log.txt"
set "KEEP_BACKUPS=3"
set "RC=0"
set "STAGE="
set "BACKUP="
set "SWAPPED=0"

for /f %%T in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"') do set "STAMP=%%T"
call :log "=== Upgrade started %STAMP% ==="

rem ---- find the installed app --------------------------------------------
set "APP_DIR=%HERE%\ShaolinTrading"
if not exist "%APP_DIR%\ShaolinTrading.exe" (
    if exist "%HERE%\ShaolinTrading.exe" set "APP_DIR=%HERE%"
)
if not exist "%APP_DIR%\ShaolinTrading.exe" (
    call :log "ERROR: no existing install found next to this script. Expected %HERE%\ShaolinTrading\ShaolinTrading.exe"
    call :log "This script upgrades an install; for a first install, extract the ZIP by hand."
    set "RC=1"
    goto :end
)
call :log "Installed app: %APP_DIR%"

rem ---- the app must be closed ---------------------------------------------
tasklist /FI "IMAGENAME eq ShaolinTrading.exe" /NH 2>nul | find /I "ShaolinTrading.exe" >nul
if not errorlevel 1 (
    call :log "ERROR: Shaolin Trading is running. Close it, then run this again. Nothing was changed."
    set "RC=1"
    goto :end
)

rem ---- find the ZIP --------------------------------------------------------
set "ZIP=%~1"
if not defined ZIP call :findzip "%HERE%"
if not defined ZIP call :findzip "%USERPROFILE%\Downloads"
if not defined ZIP (
    call :log "ERROR: no ShaolinTrading_Deployment_*.zip found in %HERE% or your Downloads folder."
    set "RC=1"
    goto :end
)
if not exist "%ZIP%" (
    call :log "ERROR: ZIP not found: %ZIP%"
    set "RC=1"
    goto :end
)
call :log "Upgrading from: %ZIP%"
if not defined UPGRADE_NOPAUSE (
    echo.
    echo Press any key to upgrade, or close this window to cancel.
    pause >nul
)

rem ---- unpack to staging and sanity-check it ------------------------------
set "STAGE=%HERE%\_upgrade_staging"
if exist "%STAGE%" rmdir /s /q "%STAGE%"
mkdir "%STAGE%"
call :log "Unpacking (this takes a minute)..."
tar -xf "%ZIP%" -C "%STAGE%" >nul 2>&1
if errorlevel 1 (
    call :log "tar failed, trying PowerShell..."
    powershell -NoProfile -Command "Expand-Archive -LiteralPath '%ZIP%' -DestinationPath '%STAGE%' -Force" >nul 2>&1
    if errorlevel 1 (
        call :log "ERROR: could not unpack the ZIP (damaged or incomplete copy?). Nothing was changed."
        set "RC=1"
        goto :end
    )
)
set "NEW=%STAGE%\ShaolinTrading_Package\ShaolinTrading"
if not exist "%NEW%\ShaolinTrading.exe" (
    call :log "ERROR: the ZIP doesn't contain ShaolinTrading_Package\ShaolinTrading\ShaolinTrading.exe. Wrong file? Nothing was changed."
    set "RC=1"
    goto :end
)
if not exist "%NEW%\_internal\" (
    call :log "ERROR: the ZIP is missing the _internal folder. Nothing was changed."
    set "RC=1"
    goto :end
)

rem ---- back up the things that must survive ----------------------------------
set "BACKUP=%HERE%\_upgrade_backups\%STAMP%"
mkdir "%BACKUP%\old_app"
if exist "%APP_DIR%\.env" (
    copy /y "%APP_DIR%\.env" "%BACKUP%\.env" >nul
    if errorlevel 1 (
        call :log "ERROR: could not back up .env. Nothing was changed."
        set "RC=1"
        goto :end
    )
)
for %%D in (tokens data) do (
    if exist "%APP_DIR%\%%D\" (
        robocopy "%APP_DIR%\%%D" "%BACKUP%\%%D" /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP >nul
        if errorlevel 8 (
            call :log "ERROR: could not back up %%D\. Nothing was changed."
            set "RC=1"
            goto :end
        )
    )
)
call :log "Backed up .env, tokens and data to %BACKUP%"

rem ---- swap: move the old app files out, move the new ones in ----------------
set "SWAPPED=1"
for %%I in (ShaolinTrading.exe _internal env.template) do (
    if exist "%APP_DIR%\%%I" (
        move "%APP_DIR%\%%I" "%BACKUP%\old_app\%%I" >nul 2>&1
        if errorlevel 1 (
            call :log "ERROR: could not move %%I out of the way. Is it open somewhere?"
            goto :rollback
        )
    )
)
for %%I in (ShaolinTrading.exe _internal env.template) do (
    if exist "%NEW%\%%I" (
        move "%NEW%\%%I" "%APP_DIR%\%%I" >nul 2>&1
        if errorlevel 1 (
            call :log "ERROR: could not install new %%I."
            goto :rollback
        )
    )
)

rem ---- verify ---------------------------------------------------------------
if not exist "%APP_DIR%\ShaolinTrading.exe" goto :rollback
if not exist "%APP_DIR%\_internal\" goto :rollback
if exist "%BACKUP%\.env" if not exist "%APP_DIR%\.env" (
    call :log "ERROR: .env is missing after the upgrade."
    goto :rollback
)
for %%D in (tokens data) do (
    if exist "%BACKUP%\%%D\" if not exist "%APP_DIR%\%%D\" (
        call :log "ERROR: %%D folder is missing after the upgrade."
        goto :rollback
    )
)

call :log "SUCCESS: upgraded. Kept as they were: .env, tokens\, data\, logs\ and anything else in the app folder."
call :log "Your previous version and a backup are in %BACKUP% (delete when you're happy)."
call :prune_backups
call :log "Start ShaolinTrading.exe. If Schwab says re-authenticate, use Settings (login tokens last about 7 days)."
goto :end

:rollback
call :log "Restoring the previous version..."
for %%I in (ShaolinTrading.exe _internal env.template) do (
    if exist "%BACKUP%\old_app\%%I" (
        if exist "%APP_DIR%\%%I\" rmdir /s /q "%APP_DIR%\%%I" >nul 2>&1
        if exist "%APP_DIR%\%%I" if not exist "%APP_DIR%\%%I\" del /f /q "%APP_DIR%\%%I" >nul 2>&1
        move "%BACKUP%\old_app\%%I" "%APP_DIR%\%%I" >nul 2>&1
    )
)
call :log "UPGRADE FAILED. The previous version was put back; .env, tokens and data were never touched. Details: %LOG%"
set "RC=1"
goto :end

:end
if defined STAGE if exist "%STAGE%" rmdir /s /q "%STAGE%" >nul 2>&1
rem A failed run whose old version is fully back leaves only an empty old_app\ in its backup:
rem delete that backup so failed attempts can never crowd real backups out of the newest 3.
rem (rmdir without /s only succeeds on an empty folder, so a backup that still holds
rem the old version is always kept.)
if not "%RC%"=="0" if defined BACKUP if exist "%BACKUP%\old_app\" rmdir "%BACKUP%\old_app" >nul 2>&1
if not "%RC%"=="0" if defined BACKUP if exist "%BACKUP%\" if not exist "%BACKUP%\old_app\" rmdir /s /q "%BACKUP%" >nul 2>&1
if not defined UPGRADE_NOPAUSE (
    echo.
    pause
)
exit /b %RC%

rem ---- helpers --------------------------------------------------------------
:prune_backups
rem Keep the newest %KEEP_BACKUPS% backups. Only folders named exactly yyyymmdd_hhmmss are
rem considered (and counted), so nothing else in _upgrade_backups\ is ever touched.
set "ROOT=%HERE%\_upgrade_backups"
for /f "skip=%KEEP_BACKUPS% delims=" %%B in ('dir /b /ad /o-n "%ROOT%" 2^>nul ^| findstr /R /X "[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]_[0-9][0-9][0-9][0-9][0-9][0-9]"') do call :prune_one "%%B"
exit /b 0

:prune_one
rmdir /s /q "%ROOT%\%~1" >nul 2>&1
if exist "%ROOT%\%~1" (
    call :log "WARNING: could not remove old backup %~1"
) else (
    call :log "Removed old backup %~1 (keeping the newest %KEEP_BACKUPS%)."
)
exit /b 0

:log
echo(%~1
>>"%LOG%" echo(%~1
exit /b 0

:findzip
rem newest ShaolinTrading_Deployment_*.zip in %1 (file names carry the build timestamp)
for /f "delims=" %%F in ('dir /b /a-d /o-n "%~1\ShaolinTrading_Deployment_*.zip" 2^>nul') do (
    set "ZIP=%~1\%%F"
    goto :eof
)
exit /b 0
