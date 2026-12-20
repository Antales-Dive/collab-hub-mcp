#!/usr/bin/env bash
set -euo pipefail

PORT="${COLLAB_HUB_PORT:-8787}"
NO_TUNNEL=0

for arg in "$@"; do
  case "$arg" in
    --no-tunnel) NO_TUNNEL=1 ;;
    --port=*) PORT="${arg#*=}" ;;
  esac
done

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

if [ ! -d ".venv" ]; then
  echo "[collab-hub-mcp] Creating virtual environment via uv sync..."
  uv sync
fi

PYTHON_BIN="$ROOT_DIR/.venv/bin/python"
mkdir -p "$ROOT_DIR/data"

echo "[1/2] Starting collab-hub-mcp on 127.0.0.1:${PORT}..."
"$PYTHON_BIN" -m collab_hub_mcp --host 127.0.0.1 --port "$PORT" >"$ROOT_DIR/data/server.log" 2>"$ROOT_DIR/data/server.err.log" &
SERVER_PID=$!

cleanup() {
  echo ""
  echo "Stopping collab-hub-mcp (PID $SERVER_PID)..."
  kill "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

for _ in $(seq 1 30); do
  if curl -fsS "http://127.0.0.1:${PORT}/health" >/dev/null 2>&1; then
    break
  fi
  sleep 0.3
done

echo "[1/2] Local Dashboard ready: http://127.0.0.1:${PORT}/"

if [ "$NO_TUNNEL" -eq 1 ]; then
  echo "[2/2] Running in local-only mode. Press Ctrl+C to stop."
  wait "$SERVER_PID"
else
  "$PYTHON_BIN" -m collab_hub_mcp.tunnel_runner "$PORT"
fi
