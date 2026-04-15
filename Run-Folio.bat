@echo off
title Folio — Research Intelligence
cd /d "%~dp0"

echo.
echo  =========================================
echo   Folio - Research Intelligence
echo  =========================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python not found.
    echo  Install Python 3.10+ from https://python.org and try again.
    pause
    exit /b 1
)

if not exist ".venv" (
    echo  [1/3] Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo  ERROR: Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo  Done.
    echo.
)

echo  [2/3] Installing dependencies (this may take a few minutes on first run)...
echo        You will see download progress below - please wait.
echo.
.venv\Scripts\pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo  ERROR: Dependency installation failed.
    pause
    exit /b 1
)

echo.
echo  [3/3] Starting Folio...
echo        Your browser will open automatically.
echo        To stop: press Ctrl+C in this window.
echo.

.venv\Scripts\streamlit run app.py

pause
