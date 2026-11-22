"""Local unit tests for the Inventory Lambda CRUD handler."""

import json
import unittest
from typing import Any

from botocore.exceptions import ClientError

from src.lambda_function import lambda_handler


class InMemoryTable:
    """Minimal DynamoDB Table double for local CRUD testing."""

    def __init__(self) -> None:
        self.rows: dict[str, dict[str, Any]] = {}

    def put_item(self, Item: dict[str, Any], ConditionExpression: str = "") -> dict[str, Any]:
        key = Item["item_id"]
        if "attribute_not_exists" in ConditionExpression and key in self.rows:
            raise ClientError(
                {"Error": {"Code": "ConditionalCheckFailedException", "Message": "Exists"}},
                "PutItem",
            )
        self.rows[key] = dict(Item)
        return {}

    def get_item(self, Key: dict[str, str]) -> dict[str, Any]:
        item = self.rows.get(Key["item_id"])
        return {"Item": dict(item)} if item else {}

    def scan(self) -> dict[str, Any]:
        return {"Items": [dict(v) for v in self.rows.values()]}

    def update_item(
        self,
        Key: dict[str, str],
        ExpressionAttributeNames: dict[str, str],
        ExpressionAttributeValues: dict[str, Any],
        ConditionExpression: str = "",
        **_: Any,
    ) -> dict[str, Any]:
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

    def test_crud_lifecycle(self) -> None:
        # 1. Create
        create_res = lambda_handler(
            {
                "httpMethod": "POST",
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

        # 2. Read single & list
        get_one = lambda_handler(
            {"requestContext": {"http": {"method": "GET"}}, "pathParameters": {"item_id": "INV-001"}},
            table=self.table,
        )
        self.assertEqual(get_one["statusCode"], 200)
        self.assertEqual(json.loads(get_one["body"])["item"]["name"], "USB-C Hub")

        get_all = lambda_handler({"httpMethod": "GET"}, table=self.table)
        self.assertEqual(json.loads(get_all["body"])["count"], 1)

        # 3. Update
        update_res = lambda_handler(
            {
                "httpMethod": "PUT",
                "pathParameters": {"item_id": "INV-001"},
                "body": json.dumps({"quantity": 25}),
            },
            table=self.table,
        )
        self.assertEqual(update_res["statusCode"], 200)
        self.assertEqual(json.loads(update_res["body"])["item"]["quantity"], 25)

        # 4. Delete & verify 404
        delete_res = lambda_handler(
            {"httpMethod": "DELETE", "pathParameters": {"item_id": "INV-001"}},
            table=self.table,
        )
        self.assertEqual(delete_res["statusCode"], 200)

        missing_res = lambda_handler(
            {"httpMethod": "GET", "pathParameters": {"item_id": "INV-001"}},
            table=self.table,
        )
        self.assertEqual(missing_res["statusCode"], 404)

    def test_validation_errors(self) -> None:
        bad_json = lambda_handler({"httpMethod": "POST", "body": "{invalid"}, table=self.table)
        self.assertEqual(bad_json["statusCode"], 400)

        missing_name = lambda_handler(
            {"httpMethod": "POST", "body": json.dumps({"quantity": 1})},
            table=self.table,
        )
        self.assertEqual(missing_name["statusCode"], 400)


if __name__ == "__main__":
    unittest.main()
