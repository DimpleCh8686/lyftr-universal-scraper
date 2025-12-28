#!/usr/bin/env bash
set -euo pipefail
PY=python3
VENV_DIR=".venv"
if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtualenv..."
  $PY -m venv $VENV_DIR
fi
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "Installing Playwright browsers..."
python -m playwright install
echo "Starting server on http://localhost:8000"
exec uvicorn main:app --host 0.0.0.0 --port 8000
