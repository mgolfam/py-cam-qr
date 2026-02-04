@echo off
REM QR Code Scanner - Windows Setup Script
REM This script installs all required dependencies.

echo ============================================
echo QR Code Scanner - Setup
echo ============================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Download from: https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    pause
    exit /b 1
)

for /f "tokens=2" %%i in ('python --version 2^>^&1') do echo [OK] Found Python %%i

echo.
echo -- Installing Python packages --
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo.
echo ============================================
echo Setup complete!
echo Run the application: python main.py
echo Run tests: python tests.py
echo Run diagnostics: python diagnose.py
echo ============================================
pause
