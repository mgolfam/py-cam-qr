@echo off
REM QR Code Scanner - Windows Launcher
REM Starts the QR code scanner application.

cd /d "%~dp0"

echo Starting QR Code Scanner...
python main.py %*
pause
