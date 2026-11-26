"""AWS Lambda handler for Inventory CRUD operations backed by DynamoDB."""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import boto3
from botocore.exceptions import ClientError

TABLE_NAME = os.environ.get("TABLE_NAME", "InventoryItems")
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


def _get_table(table: Any | None = None) -> Any:
    if table is not None:
        return table
    dynamodb = boto3.resource("dynamodb")
    return dynamodb.Table(TABLE_NAME)


def _extract_method_and_id(event: dict[str, Any]) -> tuple[str, str | None]:
    method = (
        event.get("httpMethod")
        or event.get("requestContext", {}).get("http", {}).get("method")
        or ""
    ).upper()
    path_params = event.get("pathParameters") or {}
    item_id = path_params.get("item_id") or path_params.get("id")
    if not item_id:
        raw_path = (event.get("rawPath") or event.get("path") or "").strip("/")
        parts = raw_path.split("/")
        if len(parts) >= 2 and parts[0] == "items":
            item_id = parts[1]
    return method, item_id


def _parse_body(event: dict[str, Any]) -> dict[str, Any]:
    raw_body = event.get("body")
    if not raw_body:
        return {}
    if isinstance(raw_body, dict):
        return raw_body
    return json.loads(raw_body)


def _create_item(table: Any, body: dict[str, Any]) -> dict[str, Any]:
    name = body.get("name")
    if not name:
        return _response(400, {"error": "Field 'name' is required."})

    quantity = int(body.get("quantity", 0))
    if quantity < 0:
        return _response(400, {"error": "Field 'quantity' must be >= 0."})

    item = {
        "item_id": str(body.get("item_id") or f"INV-{uuid.uuid4().hex[:8].upper()}"),
        "name": str(name),
        "category": str(body.get("category", "General")),
        "quantity": quantity,
        "unit_price": Decimal(str(body.get("unit_price", 0))),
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
    """Route API Gateway HTTP/REST events to CRUD handlers."""
    method, item_id = _extract_method_and_id(event)

    if method == "OPTIONS":
        return _response(200, {"message": "OK"})

    try:
        body = _parse_body(event)
    except json.JSONDecodeError:
        return _response(400, {"error": "Invalid JSON request body."})

    ddb_table = _get_table(table)

    if method == "POST":
        return _create_item(ddb_table, body)
    if method == "GET":
        return _get_items(ddb_table, item_id)
    if method == "PUT":
        return _update_item(ddb_table, item_id, body)
    if method == "DELETE":
        return _delete_item(ddb_table, item_id)

    return _response(405, {"error": f"Method '{method}' not allowed."})
