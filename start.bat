@echo off
REM ============================================
REM LogiGuard - Quick Start Script (Windows)
REM ============================================
REM This script starts both modules and opens the frontend

color 0B
cls
echo.
echo ╔════════════════════════════════════════╗
echo ║     LogiGuard - Fraud Detection        ║
echo ║            Quick Start                 ║
echo ╚════════════════════════════════════════╝
echo.

setlocal enabledelayedexpansion

REM Get current directory
set "SCRIPT_DIR=%cd%"
echo 📁 Working directory: %SCRIPT_DIR%
echo.

REM Check if modules exist
if not exist "module_01" (
    color 0C
    echo ❌ Error: module_01 directory not found
    echo Please run this script from the LogiGuard root directory
    pause
    exit /b 1
)

if not exist "module_02" (
    color 0C
    echo ❌ Error: module_02 directory not found
    echo Please run this script from the LogiGuard root directory
    pause
    exit /b 1
)

if not exist "frontend" (
    color 0C
    echo ❌ Error: frontend directory not found
    echo Frontend files may not be installed
    pause
    exit /b 1
)

echo ⚙️  Checking Python environment...

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    color 0C
    echo ❌ Python not found. Please install Python 3.8 or higher
    echo https://www.python.org/downloads/
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo ✓ Found Python %PYTHON_VERSION%

echo.
echo 📦 Checking required packages...

REM Check Flask
python -c "import flask" >nul 2>&1
if errorlevel 1 (
    echo Installing Flask and Flask-CORS...
    python -m pip install flask flask-cors --quiet
) else (
    echo ✓ Flask installed
)

REM Check FastAPI
python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo Installing FastAPI and Uvicorn...
    python -m pip install fastapi uvicorn --quiet
) else (
    echo ✓ FastAPI installed
)

REM Check scikit-learn
python -c "import sklearn" >nul 2>&1
if errorlevel 1 (
    echo Installing scikit-learn and dependencies...
    python -m pip install scikit-learn joblib numpy pandas --quiet
) else (
    echo ✓ scikit-learn installed
)

echo.
echo 🚀 Starting modules...
echo.

REM Start Module 01 (Flask)
echo Starting Module 01 (Behavioral Analysis - Flask)
start "LogiGuard Module 01" cmd /k "cd module_01\src && python app.py"
timeout /t 3 /nobreak

REM Start Module 02 (FastAPI)
echo Starting Module 02 (Spatial Intelligence - FastAPI)
start "LogiGuard Module 02" cmd /k "cd module_02\src && python app.py"
timeout /t 3 /nobreak

cls
echo.
echo ╔════════════════════════════════════════╗
echo ║      ✓ All modules started!            ║
echo ╚════════════════════════════════════════╝
echo.
echo 🌐 API Endpoints:
echo   Module 01 (Flask):    http://localhost:5000
echo   Module 02 (FastAPI):  http://localhost:8000
echo.
echo 📊 Frontend: %SCRIPT_DIR%\frontend\index.html
echo.
echo Opening frontend in browser...
start "" "%SCRIPT_DIR%\frontend\index.html"

echo.
echo ✓ LogiGuard is running!
echo.
echo 📝 Note: The server windows will remain open. Close them to stop.
echo.
pause
