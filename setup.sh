#!/usr/bin/env bash
# =============================================================================
# UniFi Network Inventory Exporter — Setup Script
# Run this once to set up the Python environment and dependencies.
# Works on Linux and WSL (Windows Subsystem for Linux).
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=== UniFi Inventory Exporter Setup ==="
echo ""

# --- Check Python version ---------------------------------------------------
PYTHON=""
for cmd in python3 python; do
    if command -v "$cmd" &>/dev/null; then
        version=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null || echo "0.0")
        major=$("$cmd" -c "import sys; print(sys.version_info.major)" 2>/dev/null || echo "0")
        minor=$("$cmd" -c "import sys; print(sys.version_info.minor)" 2>/dev/null || echo "0")
        if [ "$major" -ge 3 ] && [ "$minor" -ge 10 ]; then
            PYTHON="$cmd"
            echo "[OK] Found $cmd ($version)"
            break
        fi
    fi
done

if [ -z "$PYTHON" ]; then
    echo "[ERROR] Python 3.10+ is required but not found."
    echo ""
    echo "Install it with:"
    echo "  sudo apt update && sudo apt install python3 python3-venv python3-pip"
    exit 1
fi

# --- Check for venv support -------------------------------------------------
if ! "$PYTHON" -c "import venv" &>/dev/null; then
    echo "[ERROR] Python venv module is not installed."
    echo ""
    echo "Install it with:"
    echo "  sudo apt install python3-venv"
    exit 1
fi

# --- Create virtual environment ---------------------------------------------
if [ -d ".venv" ]; then
    echo "[OK] Virtual environment already exists (.venv/)"
else
    echo "[..] Creating virtual environment..."
    if "$PYTHON" -m venv .venv 2>/dev/null; then
        echo "[OK] Virtual environment created"
    else
        echo "[..] Trying without pip (will bootstrap separately)..."
        "$PYTHON" -m venv --without-pip .venv
        echo "[OK] Virtual environment created (without pip)"
    fi
fi

# --- Ensure pip is available ------------------------------------------------
if ! .venv/bin/python3 -m pip --version &>/dev/null; then
    echo "[..] Installing pip..."
    curl -sS https://bootstrap.pypa.io/get-pip.py -o /tmp/get-pip.py
    .venv/bin/python3 /tmp/get-pip.py --quiet
    rm -f /tmp/get-pip.py
    echo "[OK] pip installed"
else
    echo "[OK] pip is available"
fi

# --- Install dependencies ---------------------------------------------------
echo "[..] Installing dependencies..."
.venv/bin/pip install --quiet -r requirements.txt
echo "[OK] Dependencies installed"

# --- Set up .env file -------------------------------------------------------
if [ -f ".env" ]; then
    echo "[OK] .env file already exists"
else
    cp .env.example .env
    echo "[OK] Created .env from .env.example"
    echo ""
    echo ">>> IMPORTANT: Edit .env and add your credentials before running. <<<"
    echo ""
    echo "    nano .env"
    echo ""
fi

echo ""
echo "=== Setup Complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit .env and fill in your credentials (see .env.example for details)"
echo "  2. Run the exporter:"
echo ""
echo "       ./run.sh"
echo ""
echo "     Or manually:"
echo ""
echo "       .venv/bin/python3 main.py --verbose"
echo ""
