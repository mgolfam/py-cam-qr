#!/bin/bash
# QR Code Scanner - Linux/macOS Launcher
# Starts the QR code scanner application.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Starting QR Code Scanner..."
python3 main.py "$@"
