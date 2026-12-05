#!/usr/bin/env bash
# Comprehensive Verification Suite for Final Project Evaluation:
# 1) API Functionality & Negative Tests
# 2) Data Persistence Test (across Lambda cold-start / config refresh)
# 3) Security Tests (X-API-Key 401, CORS, S3 Read-Only 403)
# 4) Failure & Recovery Test (misconfigured TABLE_NAME -> 503 -> restore -> 200)
#
# Usage:
#   bash scripts/test-full.sh "<LAMBDA_FUNCTION_URL>" "<API_KEY>" "<S3_BUCKET_NAME>"

set -euo pipefail

export AWS_PAGER=""
BASE="${1:?Usage: bash scripts/test-full.sh <LAMBDA_FUNCTION_URL> <API_KEY> <S3_BUCKET_NAME>}"
API_KEY="${2:?Missing API_KEY}"
BUCKET="${3:?Missing S3_BUCKET_NAME}"
FUNCTION_NAME="${FUNCTION_NAME:-inventory-crud-fn}"
TABLE_NAME="${TABLE_NAME:-InventoryItems}"
BASE="${BASE%/}"

echo "================================================================"
echo " 1. API FUNCTIONALITY & NEGATIVE TESTS"
echo "================================================================"
echo "--- GET /health ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" "$BASE/health"

echo "--- POST /items (Create INV-100) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" -X POST "$BASE/items" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"item_id":"INV-100","name":"Wireless Presenter","category":"Accessories","quantity":8,"unit_price":320000}'

echo "--- POST /items (Duplicate ID -> Expect 409) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" -X POST "$BASE/items" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"item_id":"INV-100","name":"Duplicate","quantity":1}'

echo "--- POST /items (Negative Quantity -> Expect 400) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" -X POST "$BASE/items" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"item_id":"INV-BAD","name":"Invalid","quantity":-5}'

echo "--- GET /items/INV-100 ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" "$BASE/items/INV-100"

echo "--- PUT /items/INV-100 (Update quantity -> 15) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" -X PUT "$BASE/items/INV-100" \
  -H "Content-Type: application/json" \
  -H "X-API-Key: $API_KEY" \
  -d '{"quantity":15}'

echo ""
echo "================================================================"
echo " 2. DATA PERSISTENCE TEST (FORCE LAMBDA COLD START)"
echo "================================================================"
echo "Forcing Lambda container recycle via description update..."
aws lambda update-function-configuration \
  --function-name "$FUNCTION_NAME" \
  --description "Persistence test refresh at $(date -u +%Y-%m-%dT%H:%M:%SZ)" >/dev/null
aws lambda wait function-updated-v2 --function-name "$FUNCTION_NAME"

echo "--- GET /items/INV-100 AFTER LAMBDA RECYCLE (Expect 200 & quantity=15) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" "$BASE/items/INV-100"

echo ""
echo "================================================================"
echo " 3. SECURITY TESTS (AUTH 401 + S3 PUBLIC WRITE 403)"
echo "================================================================"
echo "--- POST /items WITHOUT X-API-Key (Expect 401 Unauthorized) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" -X POST "$BASE/items" \
  -H "Content-Type: application/json" \
  -d '{"item_id":"INV-UNAUTH","name":"Blocked","quantity":1}'

echo "--- DELETE /items/INV-100 WITH WRONG X-API-Key (Expect 401 Unauthorized) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" -X DELETE "$BASE/items/INV-100" \
  -H "X-API-Key: wrong-key"

echo "--- S3 Anonymous PUT to Public Bucket (Expect 403 Forbidden) ---"
curl -s -o /dev/null -w "S3_ANON_PUT_HTTP_STATUS:%{http_code}\n" \
  -X PUT "https://${BUCKET}.s3.amazonaws.com/unauthorized.txt" -d "blocked"

echo ""
echo "================================================================"
echo " 4. FAILURE & RECOVERY TEST (TABLE MISCONFIGURATION -> 503 -> 200)"
echo "================================================================"
echo "[Step 4a] Simulating storage outage (TABLE_NAME=NonExistentTable)..."
aws lambda update-function-configuration \
  --function-name "$FUNCTION_NAME" \
  --environment "Variables={TABLE_NAME=NonExistentTable,API_KEY=${API_KEY}}" >/dev/null
aws lambda wait function-updated-v2 --function-name "$FUNCTION_NAME"

echo "--- GET /health DURING FAILURE (Expect 503 Unhealthy) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" "$BASE/health"

echo "[Step 4b] Restoring configuration (TABLE_NAME=${TABLE_NAME})..."
aws lambda update-function-configuration \
  --function-name "$FUNCTION_NAME" \
  --environment "Variables={TABLE_NAME=${TABLE_NAME},API_KEY=${API_KEY}}" >/dev/null
aws lambda wait function-updated-v2 --function-name "$FUNCTION_NAME"

echo "--- GET /health AFTER RECOVERY (Expect 200 Healthy) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" "$BASE/health"

echo "--- GET /items/INV-100 AFTER RECOVERY (Data Intact!) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" "$BASE/items/INV-100"

echo "--- CLEANUP TEST ITEM (DELETE /items/INV-100) ---"
curl -s -w "\nHTTP_STATUS:%{http_code}\n" -X DELETE "$BASE/items/INV-100" \
  -H "X-API-Key: $API_KEY"

echo "=== ALL 4 TEST SUITES COMPLETED ==="
