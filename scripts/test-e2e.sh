#!/usr/bin/env bash
# End-to-end CRUD verification script against the deployed Lambda Function URL.
# Usage: bash scripts/test-e2e.sh "https://<your-lambda-url>.lambda-url.us-east-1.on.aws"

set -euo pipefail

BASE="${1:?Usage: bash scripts/test-e2e.sh <LAMBDA_FUNCTION_URL>}"
BASE="${BASE%/}"

echo "=== 1. POST /items ==="
curl -s -X POST "$BASE/items" \
  -H "Content-Type: application/json" \
  -d '{"item_id":"INV-002","name":"Mechanical Keyboard","category":"Electronics","quantity":5,"unit_price":650000}'
echo ""

echo "=== 2. GET /items ==="
curl -s "$BASE/items"
echo ""

echo "=== 3. GET /items/INV-002 ==="
curl -s "$BASE/items/INV-002"
echo ""

echo "=== 4. PUT /items/INV-002 ==="
curl -s -X PUT "$BASE/items/INV-002" \
  -H "Content-Type: application/json" \
  -d '{"quantity":12}'
echo ""

echo "=== 5. DELETE /items/INV-002 ==="
curl -s -X DELETE "$BASE/items/INV-002"
echo ""
