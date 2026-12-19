#!/usr/bin/env bash
set -euo pipefail

uvicorn backend.app.main:app --reload --port 8000 &
BACKEND_PID=$!
trap 'kill "$BACKEND_PID" 2>/dev/null || true' EXIT

cd frontend
npm run dev
