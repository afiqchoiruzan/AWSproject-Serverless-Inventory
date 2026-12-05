"""AWS Lambda handler for Serverless Inventory Management API (Track C).

Supports:
- GET /                 : API info & available endpoints
- GET /health           : Live DynamoDB connectivity health check
- POST /items           : Create item (requires X-API-Key if API_KEY env is set)
- GET /items            : List all items
- GET /items/{item_id}  : Get single item by ID
- PUT /items/{item_id}  : Update item fields (requires X-API-Key if API_KEY env is set)
- DELETE /items/{item_id}: Delete item (requires X-API-Key if API_KEY env is set)
"""

from __future__ import annotations

import hmac
import json
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import boto3
from botocore.exceptions import ClientError

_DEFAULT_HEADERS = {
    "Content-Type": "application/json",
}


class DecimalEncoder(json.JSONEncoder):
    """Serialize DynamoDB Decimal values to int or float for JSON responses."""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)


def _response(status_code: int, payload: dict[str, Any] | list[Any]) -> dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": _DEFAULT_HEADERS,
        "body": json.dumps(payload, cls=DecimalEncoder),
    }


def _get_table_name() -> str:
    return os.environ.get("TABLE_NAME", "InventoryItems")


def _get_table(table: Any | None = None) -> Any:
    if table is not None:
        return table
    dynamodb = boto3.resource("dynamodb")
    return dynamodb.Table(_get_table_name())


def _extract_request_info(event: dict[str, Any]) -> tuple[str, str, str | None]:
    method = (
        event.get("httpMethod")
        or event.get("requestContext", {}).get("http", {}).get("method")
        or ""
    ).upper()
    raw_path = (event.get("rawPath") or event.get("path") or "/").strip()
    path_params = event.get("pathParameters") or {}
    item_id = path_params.get("item_id") or path_params.get("id")
    if not item_id:
        parts = raw_path.strip("/").split("/")
        if len(parts) >= 2 and parts[0] == "items":
            item_id = parts[1]
    return method, raw_path, item_id


def _is_authorized(event: dict[str, Any]) -> bool:
    expected_key = os.environ.get("API_KEY", "").strip()
    if not expected_key:
        return True
    headers = event.get("headers") or {}
    provided_key = ""
    for k, v in headers.items():
        if k.lower() == "x-api-key" and isinstance(v, str):
            provided_key = v.strip()
            break
    return bool(provided_key) and hmac.compare_digest(provided_key, expected_key)


def _parse_body(event: dict[str, Any]) -> dict[str, Any]:
    raw_body = event.get("body")
    if not raw_body:
        return {}
    if isinstance(raw_body, dict):
        return raw_body
    return json.loads(raw_body)


def _health_check(table: Any) -> dict[str, Any]:
    table_name = _get_table_name()
    try:
        table.scan(Limit=1)
    except ClientError as exc:
        err_code = exc.response.get("Error", {}).get("Code", "UnknownError")
        print(f"[HEALTH_ERROR] table={table_name} code={err_code} detail={exc}")
        return _response(
            503,
            {
                "status": "unhealthy",
                "database": "disconnected",
                "table": table_name,
                "error_code": err_code,
            },
        )
    return _response(
        200,
        {
            "status": "healthy",
            "database": "connected",
            "table": table_name,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
    )


def _create_item(table: Any, body: dict[str, Any]) -> dict[str, Any]:
    name = body.get("name")
    if not name or not str(name).strip():
        return _response(400, {"error": "Field 'name' is required."})

    try:
        quantity = int(body.get("quantity", 0))
        unit_price = Decimal(str(body.get("unit_price", 0)))
    except Exception:
        return _response(400, {"error": "Fields 'quantity' and 'unit_price' must be numeric."})

    if quantity < 0 or unit_price < 0:
        return _response(400, {"error": "Fields 'quantity' and 'unit_price' must be >= 0."})

    item = {
        "item_id": str(body.get("item_id") or f"INV-{uuid.uuid4().hex[:8].upper()}").strip(),
        "name": str(name).strip(),
        "category": str(body.get("category", "General")).strip() or "General",
        "quantity": quantity,
        "unit_price": unit_price,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    try:
        table.put_item(
            Item=item,
            ConditionExpression="attribute_not_exists(item_id)",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return _response(409, {"error": f"Item '{item['item_id']}' already exists."})
        raise

    return _response(201, {"message": "Item created", "item": item})


def _get_items(table: Any, item_id: str | None) -> dict[str, Any]:
    if item_id:
        res = table.get_item(Key={"item_id": item_id})
        item = res.get("Item")
        if not item:
            return _response(404, {"error": f"Item '{item_id}' not found."})
        return _response(200, {"item": item})

    res = table.scan()
    items = res.get("Items", [])
    return _response(200, {"count": len(items), "items": items})


def _update_item(table: Any, item_id: str | None, body: dict[str, Any]) -> dict[str, Any]:
    if not item_id:
        return _response(400, {"error": "Path parameter 'item_id' is required."})

    allowed_fields = ("name", "category", "quantity", "unit_price")
    updates = {k: body[k] for k in allowed_fields if k in body}
    if not updates:
        return _response(400, {"error": "No updatable fields provided."})

    if "quantity" in updates:
        updates["quantity"] = int(updates["quantity"])
        if updates["quantity"] < 0:
            return _response(400, {"error": "Field 'quantity' must be >= 0."})
    if "unit_price" in updates:
        updates["unit_price"] = Decimal(str(updates["unit_price"]))
        if updates["unit_price"] < 0:
            return _response(400, {"error": "Field 'unit_price' must be >= 0."})

    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    expr_names = {f"#{k}": k for k in updates}
    expr_values = {f":{k}": v for k, v in updates.items()}
    update_expr = "SET " + ", ".join(f"#{k} = :{k}" for k in updates)

    try:
        res = table.update_item(
            Key={"item_id": item_id},
            UpdateExpression=update_expr,
            ExpressionAttributeNames=expr_names,
            ExpressionAttributeValues=expr_values,
            ConditionExpression="attribute_exists(item_id)",
            ReturnValues="ALL_NEW",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return _response(404, {"error": f"Item '{item_id}' not found."})
        raise

    return _response(200, {"message": "Item updated", "item": res.get("Attributes", {})})


def _delete_item(table: Any, item_id: str | None) -> dict[str, Any]:
    if not item_id:
        return _response(400, {"error": "Path parameter 'item_id' is required."})

    try:
        table.delete_item(
            Key={"item_id": item_id},
            ConditionExpression="attribute_exists(item_id)",
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return _response(404, {"error": f"Item '{item_id}' not found."})
        raise

    return _response(200, {"message": f"Item '{item_id}' deleted."})


def lambda_handler(
    event: dict[str, Any],
    context: Any = None,
    *,
    table: Any | None = None,
) -> dict[str, Any]:
    """Route Lambda Function URL / API Gateway events to CRUD and health handlers."""
    method, raw_path, item_id = _extract_request_info(event)

    if method == "OPTIONS":
        return _response(200, {"message": "OK"})

    if method == "GET" and raw_path in ("", "/"):
        return _response(
            200,
            {
                "service": "Cloud Inventory Management API",
                "track": "Track C - Serverless",
                "endpoints": [
                    "GET /",
                    "GET /health",
                    "POST /items",
                    "GET /items",
                    "GET /items/{item_id}",
                    "PUT /items/{item_id}",
                    "DELETE /items/{item_id}",
                ],
            },
        )

    ddb_table = _get_table(table)

    if method == "GET" and raw_path.rstrip("/") == "/health":
        return _health_check(ddb_table)

    if method in ("POST", "PUT", "DELETE") and not _is_authorized(event):
        print(f"[SECURITY_DENIED] method={method} path={raw_path} reason=invalid_api_key")
        return _response(401, {"error": "Unauthorized: valid X-API-Key header required."})

    try:
        body = _parse_body(event)
    except json.JSONDecodeError:
        return _response(400, {"error": "Invalid JSON request body."})

    try:
        if method == "POST":
            return _create_item(ddb_table, body)
        if method == "GET":
            return _get_items(ddb_table, item_id)
        if method == "PUT":
            return _update_item(ddb_table, item_id, body)
        if method == "DELETE":
            return _delete_item(ddb_table, item_id)
    except ClientError as exc:
        err_code = exc.response.get("Error", {}).get("Code", "DynamoDBError")
        print(f"[STORAGE_ERROR] method={method} path={raw_path} code={err_code} detail={exc}")
        return _response(
            503,
            {
                "error": "Database service unavailable. Check table configuration or retry.",
                "error_code": err_code,
            },
        )

    return _response(405, {"error": f"Method '{method}' not allowed."})
