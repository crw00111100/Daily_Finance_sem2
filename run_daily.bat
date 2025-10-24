@echo off
REM ============================================================
REM Daily Finance - Full Automation (includes Git push)
REM ============================================================

echo ============================================================
echo Daily Finance - Master Pipeline with Git Push
echo ============================================================
echo.

REM Switch to the directory where this script is located
cd /d "%~dp0"

echo [Step 1/2] Running Pipeline...
echo.

REM Run Master Pipeline (no auto-push)
python scripts\master_pipeline.py

if errorlevel 1 (
    echo.
    echo ============================================================
    echo Pipeline Failed!
    echo ============================================================
    pause
    exit /b 1
)

echo.
echo ============================================================
echo [Step 2/2] Pushing to GitHub...
echo ============================================================
echo.

REM Change to frontend directory
cd ..\Daily_Finance_Podcast

REM Check if there are any changes
git status --short > nul 2>&1
if errorlevel 1 (
    echo Git repository not found!
    pause
    exit /b 1
)

REM Git operations
echo Adding files...
git add public/

echo Committing...
git commit -m "Update daily content for %date:~0,10%"

if errorlevel 1 (
    echo No changes to commit
) else (
    echo Pushing to GitHub...
    git push
    
    if errorlevel 1 (
        echo.
        echo Failed to push! Check your network and Git credentials.
        pause
        exit /b 1
    )
    
    echo.
    echo ============================================================
    echo Success!
    echo ============================================================
    echo.
    echo Website will update in ~30 seconds
)

echo.
pause