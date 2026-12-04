#!/usr/bin/env bash
# Standalone launcher for the LOBOT LSC-32 Visual Servo Mapper & Centering Web App.
# Usage: ./run_lsc32_calibrator.sh [port]

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT="${1:-8090}"
URL="http://127.0.0.1:${PORT}"

cd "$ROOT_DIR"

if ! id -nG "$USER" | grep -qw "dialout"; then
  echo "[Tip] If /dev/ttyUSB0 gives Permission Denied, run once and re-login:"
  echo "      sudo usermod -aG dialout $USER"
fi

echo "Starting LOBOT LSC-32 Calibrator at ${URL} ..."
echo "Press Ctrl+C to stop."

# Open the browser shortly after the server binds
(
  sleep 1
  if command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$URL" >/dev/null 2>&1 &
  fi
) &

if command -v uv >/dev/null 2>&1; then
  LSC32_PORT="$PORT" exec uv run python tools/lsc32_calibrator/server.py
elif [ -x "$ROOT_DIR/.venv/bin/python" ]; then
  LSC32_PORT="$PORT" exec "$ROOT_DIR/.venv/bin/python" tools/lsc32_calibrator/server.py
else
  LSC32_PORT="$PORT" exec python3 tools/lsc32_calibrator/server.py
fi
