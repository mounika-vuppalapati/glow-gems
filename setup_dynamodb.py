"""
GLOW GEMS — AWS DynamoDB Table Setup & Seeding Script

Creates all required DynamoDB tables with appropriate partition keys, sort keys,
and a Global Secondary Index on Users(email), then seeds sample jewellery products
and the initial admin account.

Usage:
    export STORAGE_BACKEND=dynamodb
    export AWS_REGION=ap-south-1
    python3 setup_dynamodb.py
"""

from __future__ import annotations

import boto3
from botocore.exceptions import ClientError
from werkzeug.security import generate_password_hash

from config import Config
from db import DynamoDBRepository
from seed_data import SAMPLE_PRODUCTS


TABLE_DEFINITIONS = [
    {
        "TableName": Config.TABLE_USERS,
        "KeySchema": [{"AttributeName": "user_id", "KeyType": "HASH"}],
        "AttributeDefinitions": [
            {"AttributeName": "user_id", "AttributeType": "S"},
            {"AttributeName": "email", "AttributeType": "S"},
        ],
        "GlobalSecondaryIndexes": [
            {
                "IndexName": "email-index",
                "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                "Projection": {"ProjectionType": "ALL"},
            }
        ],
        "BillingMode": "PAY_PER_REQUEST",
    },
    {
        "TableName": Config.TABLE_PRODUCTS,
        "KeySchema": [{"AttributeName": "product_id", "KeyType": "HASH"}],
        "AttributeDefinitions": [
            {"AttributeName": "product_id", "AttributeType": "S"},
        ],
        "BillingMode": "PAY_PER_REQUEST",
    },
    {
        "TableName": Config.TABLE_CART,
        "KeySchema": [
            {"AttributeName": "user_id", "KeyType": "HASH"},
            {"AttributeName": "product_id", "KeyType": "RANGE"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "user_id", "AttributeType": "S"},
            {"AttributeName": "product_id", "AttributeType": "S"},
        ],
        "BillingMode": "PAY_PER_REQUEST",
    },
    {
        "TableName": Config.TABLE_WISHLIST,
        "KeySchema": [
            {"AttributeName": "user_id", "KeyType": "HASH"},
            {"AttributeName": "product_id", "KeyType": "RANGE"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "user_id", "AttributeType": "S"},
            {"AttributeName": "product_id", "AttributeType": "S"},
        ],
        "BillingMode": "PAY_PER_REQUEST",
    },
    {
        "TableName": Config.TABLE_ORDERS,
        "KeySchema": [
            {"AttributeName": "user_id", "KeyType": "HASH"},
            {"AttributeName": "order_id", "KeyType": "RANGE"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "user_id", "AttributeType": "S"},
            {"AttributeName": "order_id", "AttributeType": "S"},
        ],
        "BillingMode": "PAY_PER_REQUEST",
    },
    {
        "TableName": Config.TABLE_MESSAGES,
        "KeySchema": [
            {"AttributeName": "message_id", "KeyType": "HASH"},
            {"AttributeName": "created_at", "KeyType": "RANGE"},
        ],
        "AttributeDefinitions": [
            {"AttributeName": "message_id", "AttributeType": "S"},
            {"AttributeName": "created_at", "AttributeType": "S"},
        ],
        "BillingMode": "PAY_PER_REQUEST",
    },
    {
        "TableName": Config.TABLE_COUPONS,
        "KeySchema": [{"AttributeName": "coupon_code", "KeyType": "HASH"}],
        "AttributeDefinitions": [
            {"AttributeName": "coupon_code", "AttributeType": "S"},
        ],
        "BillingMode": "PAY_PER_REQUEST",
    },
]


def create_tables() -> None:
    kwargs = {"region_name": Config.AWS_REGION}
    if Config.DYNAMODB_ENDPOINT_URL:
        kwargs["endpoint_url"] = Config.DYNAMODB_ENDPOINT_URL
    client = boto3.client("dynamodb", **kwargs)

    for definition in TABLE_DEFINITIONS:
        name = definition["TableName"]
        try:
            client.create_table(**definition)
            print(f"[+] Creating table: {name} ...")
            waiter = client.get_waiter("table_exists")
            waiter.wait(TableName=name)
            print(f"[✓] Table ready: {name}")
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ResourceInUseException":
                print(f"[=] Table already exists: {name}")
            else:
                raise


def seed_data() -> None:
    repo = DynamoDBRepository()

    # Seed admin user if absent
    if not repo.get_user_by_email(Config.ADMIN_EMAIL):
        repo.create_user(
            name=Config.ADMIN_NAME,
            email=Config.ADMIN_EMAIL,
            password_hash=generate_password_hash(Config.ADMIN_PASSWORD),
            role="admin",
        )
        print(f"[✓] Seeded admin account: {Config.ADMIN_EMAIL}")
    else:
        print(f"[=] Admin account already exists: {Config.ADMIN_EMAIL}")

    # Seed sample products
    for item in SAMPLE_PRODUCTS:
        if not repo.get_product(item["product_id"]):
            repo.create_product(item)
            print(f"[+] Seeded product: {item['product_id']} — {item['name']}")
        else:
            print(f"[=] Product exists: {item['product_id']}")


if __name__ == "__main__":
    print(f"Setting up GLOW GEMS DynamoDB tables in region '{Config.AWS_REGION}'...")
    create_tables()
    seed_data()
    print("\nAll DynamoDB tables and sample data are ready!")
