#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
rsync -rcv --exclude '__pycache__' --exclude '.DS_Store' code.py src/ /Volumes/CIRCUITPY/
sync
