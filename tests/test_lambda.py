"""Local unit tests for Inventory Lambda CRUD, health check, security, and failure handling."""

import json
import os
import unittest
from typing import Any

from botocore.exceptions import ClientError

from src.lambda_function import lambda_handler


class InMemoryTable:
    """Minimal DynamoDB Table double for local testing."""

    def __init__(self, fail_with_not_found: bool = False) -> None:
        self.rows: dict[str, dict[str, Any]] = {}
        self.fail_with_not_found = fail_with_not_found

    def _check_failure(self, op: str) -> None:
        if self.fail_with_not_found:
            raise ClientError(
                {"Error": {"Code": "ResourceNotFoundException", "Message": "Table not found"}},
                op,
            )

    def put_item(self, Item: dict[str, Any], ConditionExpression: str = "") -> dict[str, Any]:
        self._check_failure("PutItem")
        key = Item["item_id"]
        if "attribute_not_exists" in ConditionExpression and key in self.rows:
            raise ClientError(
                {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Exists"}},
                "PutItem",
            )
        self.rows[key] = dict(Item)
        return {}

    def get_item(self, Key: dict[str, str]) -> dict[str, Any]:
        self._check_failure("GetItem")
        item = self.rows.get(Key["item_id"])
        return {"Item": dict(item)} if item else {}

    def scan(self, **_: Any) -> dict[str, Any]:
        self._check_failure("Scan")
        return {"Items": [dict(v) for v in self.rows.values()]}

    def update_item(
        self,
        Key: dict[str, str],
        ExpressionAttributeNames: dict[str, str],
        ExpressionAttributeValues: dict[str, Any],
        ConditionExpression: str = "",
        **_: Any,
    ) -> dict[str, Any]:
        self._check_failure("UpdateItem")
        key = Key["item_id"]
        if "attribute_exists" in ConditionExpression and key not in self.rows:
            raise ClientError(
                {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Missing"}},
                "UpdateItem",
            )
        for placeholder, attr in ExpressionAttributeNames.items():
            val_key = ":" + placeholder.lstrip("#")
            self.rows[key][attr] = ExpressionAttributeValues[val_key]
        return {"Attributes": dict(self.rows[key])}

    def delete_item(self, Key: dict[str, str], ConditionExpression: str = "") -> dict[str, Any]:
        self._check_failure("DeleteItem")
        key = Key["item_id"]
        if "attribute_exists" in ConditionExpression and key not in self.rows:
            raise ClientError(
                {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Missing"}},
                "DeleteItem",
            )
        self.rows.pop(key, None)
        return {}


class TestInventoryLambda(unittest.TestCase):
    def setUp(self) -> None:
        self.table = InMemoryTable()
        os.environ.pop("API_KEY", None)

    def tearDown(self) -> None:
        os.environ.pop("API_KEY", None)

    def test_root_and_health(self) -> None:
        root_res = lambda_handler({"httpMethod": "GET", "rawPath": "/"}, table=self.table)
        self.assertEqual(root_res["statusCode"], 200)

        health_ok = lambda_handler({"httpMethod": "GET", "rawPath": "/health"}, table=self.table)
        self.assertEqual(health_ok["statusCode"], 200)
        self.assertEqual(json.loads(health_ok["body"])["status"], "healthy")

        broken_table = InMemoryTable(fail_with_not_found=True)
        health_fail = lambda_handler({"httpMethod": "GET", "rawPath": "/health"}, table=broken_table)
        self.assertEqual(health_fail["statusCode"], 503)

    def test_crud_lifecycle(self) -> None:
        create_res = lambda_handler(
            {
                "httpMethod": "POST",
                "rawPath": "/items",
                "body": json.dumps(
                    {
                        "item_id": "INV-001",
                        "name": "USB-C Hub",
                        "category": "Accessories",
                        "quantity": 10,
                        "unit_price": 250000,
                    }
                ),
            },
            table=self.table,
        )
        self.assertEqual(create_res["statusCode"], 201)

        get_one = lambda_handler(
            {"requestContext": {"http": {"method": "GET"}}, "rawPath": "/items/INV-001"},
            table=self.table,
        )
        self.assertEqual(get_one["statusCode"], 200)
        self.assertEqual(json.loads(get_one["body"])["item"]["name"], "USB-C Hub")

        update_res = lambda_handler(
            {
                "httpMethod": "PUT",
                "rawPath": "/items/INV-001",
                "body": json.dumps({"quantity": 25}),
            },
            table=self.table,
        )
        self.assertEqual(update_res["statusCode"], 200)
        self.assertEqual(json.loads(update_res["body"])["item"]["quantity"], 25)

        delete_res = lambda_handler(
            {"httpMethod": "DELETE", "rawPath": "/items/INV-001"},
            table=self.table,
        )
        self.assertEqual(delete_res["statusCode"], 200)

        missing_res = lambda_handler(
            {"httpMethod": "GET", "rawPath": "/items/INV-001"},
            table=self.table,
        )
        self.assertEqual(missing_res["statusCode"], 404)

    def test_api_key_security(self) -> None:
        os.environ["API_KEY"] = "test-secret-key"

        # Read remains allowed without key
        read_res = lambda_handler({"httpMethod": "GET", "rawPath": "/items"}, table=self.table)
        self.assertEqual(read_res["statusCode"], 200)

        # Write without key -> 401
        unauth_res = lambda_handler(
            {"httpMethod": "POST", "rawPath": "/items", "body": json.dumps({"name": "Mouse"})},
            table=self.table,
        )
        self.assertEqual(unauth_res["statusCode"], 401)

        # Write with valid key -> 201
        auth_res = lambda_handler(
            {
                "httpMethod": "POST",
                "rawPath": "/items",
                "headers": {"X-API-Key": "test-secret-key"},
                "body": json.dumps({"item_id": "INV-SEC", "name": "Mouse", "quantity": 2}),
            },
            table=self.table,
        )
        self.assertEqual(auth_res["statusCode"], 201)

    def test_validation_and_storage_failure(self) -> None:
        bad_json = lambda_handler({"httpMethod": "POST", "rawPath": "/items", "body": "{bad"}, table=self.table)
        self.assertEqual(bad_json["statusCode"], 400)

        neg_qty = lambda_handler(
            {"httpMethod": "POST", "rawPath": "/items", "body": json.dumps({"name": "Pen", "quantity": -1})},
            table=self.table,
        )
        self.assertEqual(neg_qty["statusCode"], 400)

        broken_table = InMemoryTable(fail_with_not_found=True)
        outage_res = lambda_handler({"httpMethod": "GET", "rawPath": "/items"}, table=broken_table)
        self.assertEqual(outage_res["statusCode"], 503)


if __name__ == "__main__":
    unittest.main()
