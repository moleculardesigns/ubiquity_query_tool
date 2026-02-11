#!/usr/bin/env bash
# =============================================================================
# UniFi Network Inventory Exporter — Run Script
# Runs the exporter using the virtual environment created by setup.sh.
# =============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
    echo "Error: Virtual environment not found. Run setup.sh first:"
    echo "  bash setup.sh"
    exit 1
fi

.venv/bin/python3 main.py --verbose "$@"
