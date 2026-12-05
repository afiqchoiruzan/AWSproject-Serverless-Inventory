#!/usr/bin/env bash
# Reproducible Track C deployer for AWS CloudShell (voclabs role).
# Usage:
#   API_KEY="your-demo-key" bash scripts/deploy.sh
#
# Prerequisite: DynamoDB table 'InventoryItems' created via awsstudent credentials.

set -euo pipefail

export AWS_PAGER=""
REGION="${AWS_DEFAULT_REGION:-us-east-1}"
TABLE_NAME="${TABLE_NAME:-InventoryItems}"
FUNCTION_NAME="${FUNCTION_NAME:-inventory-crud-fn}"
API_KEY="${API_KEY:-}"
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
ROLE_ARN="arn:aws:iam::${ACCOUNT_ID}:role/LabRole"
BUCKET="${BUCKET_NAME:-inventory-ui-537942-${ACCOUNT_ID:0:4}}"

echo "[1/4] Packaging Lambda function..."
zip -q -j function.zip src/lambda_function.py

echo "[2/4] Deploying AWS Lambda (${FUNCTION_NAME})..."
if aws lambda get-function --function-name "$FUNCTION_NAME" >/dev/null 2>&1; then
  aws lambda update-function-code --function-name "$FUNCTION_NAME" --zip-file fileb://function.zip >/dev/null
  aws lambda wait function-updated-v2 --function-name "$FUNCTION_NAME"
  aws lambda update-function-configuration \
    --function-name "$FUNCTION_NAME" \
    --environment "Variables={TABLE_NAME=${TABLE_NAME},API_KEY=${API_KEY}}" >/dev/null
  aws lambda wait function-updated-v2 --function-name "$FUNCTION_NAME"
else
  aws lambda create-function \
    --function-name "$FUNCTION_NAME" \
    --runtime python3.12 \
    --role "$ROLE_ARN" \
    --handler lambda_function.lambda_handler \
    --zip-file fileb://function.zip \
    --environment "Variables={TABLE_NAME=${TABLE_NAME},API_KEY=${API_KEY}}" >/dev/null
  aws lambda wait function-active-v2 --function-name "$FUNCTION_NAME"
fi

echo "[3/4] Configuring Lambda Function URL + CORS (including x-api-key)..."
CORS_CFG='AllowOrigins=["*"],AllowMethods=["*"],AllowHeaders=["content-type","x-api-key"]'
if FUNC_URL=$(aws lambda get-function-url-config --function-name "$FUNCTION_NAME" --query FunctionUrl --output text 2>/dev/null); then
  aws lambda update-function-url-config \
    --function-name "$FUNCTION_NAME" \
    --auth-type NONE \
    --cors "$CORS_CFG" >/dev/null
else
  FUNC_URL=$(aws lambda create-function-url-config \
    --function-name "$FUNCTION_NAME" \
    --auth-type NONE \
    --cors "$CORS_CFG" \
    --query FunctionUrl --output text)
fi

aws lambda add-permission \
  --function-name "$FUNCTION_NAME" \
  --statement-id FunctionURLAllowPublicAccess \
  --action lambda:InvokeFunctionUrl \
  --principal "*" \
  --function-url-auth-type NONE >/dev/null 2>&1 || true

aws lambda add-permission \
  --function-name "$FUNCTION_NAME" \
  --statement-id FunctionURLAllowInvokeFunction \
  --action lambda:InvokeFunction \
  --principal "*" \
  --invoked-via-function-url >/dev/null 2>&1 || true

echo "[4/4] Deploying S3 Static Website (${BUCKET})..."
aws s3 mb "s3://${BUCKET}" --region "$REGION" >/dev/null 2>&1 || true
aws s3api put-public-access-block \
  --bucket "$BUCKET" \
  --public-access-block-configuration "BlockPublicAcls=false,IgnorePublicAcls=false,BlockPublicPolicy=false,RestrictPublicBuckets=false"
aws s3 website "s3://${BUCKET}" --index-document index.html
aws s3api put-bucket-policy --bucket "$BUCKET" \
  --policy "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Sid\":\"PublicRead\",\"Effect\":\"Allow\",\"Principal\":\"*\",\"Action\":\"s3:GetObject\",\"Resource\":\"arn:aws:s3:::${BUCKET}/*\"}]}"
aws s3 cp frontend/index.html "s3://${BUCKET}/index.html" --content-type "text/html" >/dev/null

echo "=== DEPLOY COMPLETE ==="
echo "LAMBDA_FUNCTION_URL=${FUNC_URL%/}"
echo "S3_WEBSITE_URL=http://${BUCKET}.s3-website-${REGION}.amazonaws.com"
echo "API_KEY_PROTECTION=$(if [ -n "$API_KEY" ]; then echo 'ENABLED'; else echo 'DISABLED'; fi)"
