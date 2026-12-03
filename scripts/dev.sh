#!/usr/bin/env bash
# CampusConnect — start backend (:8000) and frontend (:3000) together.
# Usage:  ./scripts/dev.sh          (from the campusconnect/ folder)
# Stop:   Ctrl+C (stops both)
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"

cleanup() { kill "${BE_PID:-}" "${FE_PID:-}" 2>/dev/null || true; }
trap cleanup EXIT INT TERM

echo "==> Backend  http://localhost:8000  (docs: http://localhost:8000/docs)"
(cd backend && .venv/bin/uvicorn app.main:app --port 8000 --host 127.0.0.1) &
BE_PID=$!

echo "==> Waiting for backend health…"
for _ in $(seq 1 30); do
  curl -sf http://127.0.0.1:8000/api/v1/health >/dev/null 2>&1 && break
  sleep 1
done
curl -sf http://127.0.0.1:8000/api/v1/health >/dev/null || {
  echo "Backend did not become healthy — check the output above." >&2; exit 1; }
echo "==> Backend healthy. Starting frontend…"

echo "==> Frontend http://localhost:3000"
(cd frontend && npm run dev -- --port 3000) &
FE_PID=$!

echo ""
echo "CampusConnect is running:"
echo "  App:  http://localhost:3000"
echo "  API:  http://localhost:8000/docs"
echo "Press Ctrl+C to stop both."
wait
