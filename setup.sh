#!/bin/bash
# QR Code Scanner - Linux/macOS Setup Script
# This script installs all required dependencies.

set -e

echo "============================================"
echo "QR Code Scanner - Setup"
echo "============================================"
echo

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed."
    echo "Install it via your package manager:"
    echo "  Ubuntu/Debian: sudo apt install python3 python3-pip python3-tk"
    echo "  macOS: brew install python3 python-tk"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo "[OK] Found Python $PYTHON_VERSION"

# Check for zbar library (required by pyzbar)
echo
echo "-- Checking system dependencies --"
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    if ! ldconfig -p | grep -q libzbar; then
        echo "[INFO] Installing libzbar (required by pyzbar)..."
        sudo apt-get update && sudo apt-get install -y libzbar0
    else
        echo "[OK] libzbar found"
    fi
elif [[ "$OSTYPE" == "darwin"* ]]; then
    if ! brew list zbar &> /dev/null 2>&1; then
        echo "[INFO] Installing zbar (required by pyzbar)..."
        brew install zbar
    else
        echo "[OK] zbar found"
    fi
fi

# Install Python packages
echo
echo "-- Installing Python packages --"
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt

echo
echo "============================================"
echo "Setup complete!"
echo "Run the application: python3 main.py"
echo "Run tests: python3 tests.py"
echo "Run diagnostics: python3 diagnose.py"
echo "============================================"
