#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://localhost:7860}"

echo "1. Health check"
curl -fsS "${BASE_URL}/api/v1/health" | grep -q '"status":"ok"'

echo "2. Items check"
curl -fsS "${BASE_URL}/api/v1/items" | grep -q '"D01"'

echo "3. Case A diagnosis check"
curl -fsS -X POST "${BASE_URL}/api/v1/diagnoses" \
  -H "Content-Type: application/json" \
  -d '{"item_id":"D01","option_id":"A","explanation":"1/8 is greater because 8 is greater than 4."}' \
  | grep -q '"misconception_id":"M01"'

echo "4. Exercise attempt check"
curl -fsS -X POST "${BASE_URL}/api/v1/exercises/E01/attempts" \
  -H "Content-Type: application/json" \
  -d '{"option_id":"B","attempt":1}' \
  | grep -q '"correct":false'

echo "Smoke check passed against ${BASE_URL}"
