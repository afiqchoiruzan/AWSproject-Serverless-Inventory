#!/usr/bin/env bash
# Clean up all AWS resources created for Track C Serverless Inventory System.
# Run in CloudShell (voclabs) for Lambda + S3, and in Tab 1 (awsstudent) for DynamoDB if needed.

set -euo pipefail

export AWS_PAGER=""
FUNCTION_NAME="${FUNCTION_NAME:-inventory-crud-fn}"
TABLE_NAME="${TABLE_NAME:-InventoryItems}"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
BUCKET="${BUCKET_NAME:-inventory-ui-537942-${ACCOUNT_ID:0:4}}"

echo "[1/3] Deleting Lambda Function URL & Function (${FUNCTION_NAME})..."
aws lambda delete-function-url-config --function-name "$FUNCTION_NAME" 2>/dev/null || true
aws lambda delete-function --function-name "$FUNCTION_NAME" 2>/dev/null || true

echo "[2/3] Emptying & deleting S3 Bucket (${BUCKET})..."
aws s3 rm "s3://${BUCKET}" --recursive 2>/dev/null || true
aws s3 rb "s3://${BUCKET}" --force 2>/dev/null || true

echo "[3/3] Deleting DynamoDB Table (${TABLE_NAME})..."
aws dynamodb delete-table --table-name "$TABLE_NAME" 2>/dev/null || \
  echo "Note: If delete-table was denied under voclabs, run 'aws dynamodb delete-table --table-name ${TABLE_NAME}' using awsstudent credentials."

echo "=== CLEANUP COMPLETE ==="
