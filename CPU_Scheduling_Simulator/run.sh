#!/usr/bin/env bash
# Build the C engines (if needed) and start the GUI.
set -e
cd "$(dirname "$0")"
command -v gcc >/dev/null  || { echo "gcc not found.  Run: sudo apt install build-essential"; exit 1; }
python3 -c "import tkinter" 2>/dev/null || { echo "Tkinter not found.  Run: sudo apt install python3-tk"; exit 1; }
make -s all
exec python3 gui/app.py
