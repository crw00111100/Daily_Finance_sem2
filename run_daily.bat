@echo off
REM ============================================================
REM Daily Finance - One-click automation script
REM ============================================================

echo ============================================================
echo Daily Finance - Master Pipeline
echo ============================================================
echo.

REM Switch to the directory where the script is located
cd /d "%~dp0"

echo [Running] Master Pipeline...
echo.
echo This will:
echo   1. Generate daily news analysis
echo   2. Create AI podcast audio
echo   3. Sync to frontend
echo   4. Auto-deploy to website
echo   5. Clean up old files (7+ days)
echo.
echo Estimated time: 20-25 minutes
echo.

REM Run Master Pipeline
python scripts\master_pipeline.py

if errorlevel 1 (
    echo.
    echo ============================================================
echo Failed!
    echo ============================================================
    pause
    exit /b 1
)

echo.
echo ============================================================
echo Complete!
echo ============================================================
pause