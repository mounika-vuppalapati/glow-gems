"""
GLOW GEMS — Dual-Backend Database Repository
Supports:
  1. local    -> SQLite mirroring the exact DynamoDB table/key architecture (zero AWS setup)
  2. dynamodb -> Real Amazon DynamoDB via boto3 (IAM Role on EC2 or env credentials)

Switch seamlessly with STORAGE_BACKEND=local|dynamodb in .env.
"""

from __future__ import annotations

import json
import secrets
import sqlite3
import string
import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from werkzeug.security import generate_password_hash

from config import Config
from seed_data import SAMPLE_PRODUCTS


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def generate_coupon_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    suffix = "".join(secrets.choice(alphabet) for _ in range(6))
    return f"GLOW10-{suffix}"


def generate_order_id() -> str:
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(4))
    return f"GG-ORD-{date_part}-{suffix}"


def _to_dynamo(value: Any) -> Any:
    """Recursively convert Python floats to Decimal for boto3 DynamoDB writes."""
    if isinstance(value, bool):
        return value
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, dict):
        return {k: _to_dynamo(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_to_dynamo(v) for v in value]
    return value


def _from_dynamo(value: Any) -> Any:
    """Recursively convert DynamoDB Decimal values back to int/float for JSON & Jinja."""
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)
    if isinstance(value, dict):
        return {k: _from_dynamo(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_dynamo(v) for v in value]
    return value


class LocalSQLiteRepository:
    """Local development repository backed by SQLite, mirroring DynamoDB tables & keys."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self.backend_name = "local"
        self._init_schema()
        self._seed_defaults()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    user_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'customer',
                    quiz_coupon_code TEXT,
                    quiz_style_recommendation TEXT,
                    quiz_completed_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS products (
                    product_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    category TEXT NOT NULL,
                    price REAL NOT NULL,
                    description TEXT NOT NULL,
                    stock INTEGER NOT NULL DEFAULT 0,
                    image TEXT NOT NULL,
                    purity TEXT DEFAULT '22K BIS Hallmarked (916)',
                    weight_grams REAL DEFAULT 0,
                    finish TEXT DEFAULT 'Antique Temple Gold',
                    is_featured INTEGER NOT NULL DEFAULT 0,
                    is_new_arrival INTEGER NOT NULL DEFAULT 0,
                    is_best_seller INTEGER NOT NULL DEFAULT 0,
                    is_visible INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS cart (
                    user_id TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    quantity INTEGER NOT NULL DEFAULT 1,
                    added_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, product_id)
                );

                CREATE TABLE IF NOT EXISTS wishlist (
                    user_id TEXT NOT NULL,
                    product_id TEXT NOT NULL,
                    added_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, product_id)
                );

                CREATE TABLE IF NOT EXISTS orders (
                    user_id TEXT NOT NULL,
                    order_id TEXT NOT NULL,
                    customer_name TEXT NOT NULL,
                    customer_email TEXT NOT NULL,
                    items_json TEXT NOT NULL,
                    subtotal REAL NOT NULL,
                    discount_percent REAL NOT NULL DEFAULT 0,
                    discount_amount REAL NOT NULL DEFAULT 0,
                    coupon_code TEXT,
                    shipping_fee REAL NOT NULL DEFAULT 0,
                    total_amount REAL NOT NULL,
                    shipping_address TEXT NOT NULL,
                    city TEXT NOT NULL,
                    state TEXT NOT NULL,
                    pincode TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    payment_mode TEXT NOT NULL DEFAULT 'DEMO_MODE',
                    payment_status TEXT NOT NULL DEFAULT 'Demo — No Real Payment',
                    order_status TEXT NOT NULL DEFAULT 'Confirmed',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (user_id, order_id)
                );

                CREATE TABLE IF NOT EXISTS contact_messages (
                    message_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    subject TEXT DEFAULT 'General Enquiry',
                    message TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'New'
                );

                CREATE TABLE IF NOT EXISTS coupons (
                    coupon_code TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    discount_percent INTEGER NOT NULL DEFAULT 10,
                    is_used INTEGER NOT NULL DEFAULT 0,
                    style_recommendation TEXT,
                    created_at TEXT NOT NULL,
                    used_at TEXT
                );
                """
            )

    def _seed_defaults(self) -> None:
        # Ensure default admin user exists
        if not self.get_user_by_email(Config.ADMIN_EMAIL):
            self.create_user(
                name=Config.ADMIN_NAME,
                email=Config.ADMIN_EMAIL,
                password_hash=generate_password_hash(Config.ADMIN_PASSWORD),
                role="admin",
            )

        # Seed sample products only if products table is empty
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            for item in SAMPLE_PRODUCTS:
                self.create_product(item)

    @staticmethod
    def _row_to_product(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "product_id": row["product_id"],
            "name": row["name"],
            "category": row["category"],
            "price": int(row["price"]) if float(row["price"]).is_integer() else float(row["price"]),
            "description": row["description"],
            "stock": int(row["stock"]),
            "image": row["image"],
            "purity": row["purity"] or "22K BIS Hallmarked (916)",
            "weight_grams": float(row["weight_grams"] or 0),
            "finish": row["finish"] or "Antique Temple Gold",
            "is_featured": bool(row["is_featured"]),
            "is_new_arrival": bool(row["is_new_arrival"]),
            "is_best_seller": bool(row["is_best_seller"]),
            "is_visible": bool(row["is_visible"]),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    @staticmethod
    def _row_to_order(row: sqlite3.Row) -> dict[str, Any]:
        return {
            "user_id": row["user_id"],
            "order_id": row["order_id"],
            "customer_name": row["customer_name"],
            "customer_email": row["customer_email"],
            "items": json.loads(row["items_json"]),
            "subtotal": round(float(row["subtotal"]), 2),
            "discount_percent": float(row["discount_percent"]),
            "discount_amount": round(float(row["discount_amount"]), 2),
            "coupon_code": row["coupon_code"],
            "shipping_fee": round(float(row["shipping_fee"]), 2),
            "total_amount": round(float(row["total_amount"]), 2),
            "shipping_address": row["shipping_address"],
            "city": row["city"],
            "state": row["state"],
            "pincode": row["pincode"],
            "phone": row["phone"],
            "payment_mode": row["payment_mode"],
            "payment_status": row["payment_status"],
            "order_status": row["order_status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # --- Users ---
    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row) if row else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email = ?", (email.strip().lower(),)).fetchone()
        return dict(row) if row else None

    def create_user(self, name: str, email: str, password_hash: str, role: str = "customer") -> dict[str, Any]:
        now = utc_now_iso()
        user = {
            "user_id": str(uuid.uuid4()),
            "name": name.strip(),
            "email": email.strip().lower(),
            "password_hash": password_hash,
            "role": role,
            "quiz_coupon_code": None,
            "quiz_style_recommendation": None,
            "quiz_completed_at": None,
            "created_at": now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (user_id, name, email, password_hash, role,
                                   quiz_coupon_code, quiz_style_recommendation, quiz_completed_at, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user["user_id"], user["name"], user["email"], user["password_hash"],
                    user["role"], None, None, None, now,
                ),
            )
        return user

    def update_user_quiz(self, user_id: str, coupon_code: str, style_recommendation: str) -> None:
        now = utc_now_iso()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE users
                SET quiz_coupon_code = ?, quiz_style_recommendation = ?, quiz_completed_at = ?
                WHERE user_id = ?
                """,
                (coupon_code, style_recommendation, now, user_id),
            )

    def count_users(self) -> int:
        with self._connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM users WHERE role = 'customer'").fetchone()[0])

    # --- Products ---
    def list_products(self, include_hidden: bool = False) -> list[dict[str, Any]]:
        query = "SELECT * FROM products" if include_hidden else "SELECT * FROM products WHERE is_visible = 1"
        query += " ORDER BY created_at DESC"
        with self._connect() as conn:
            rows = conn.execute(query).fetchall()
        return [self._row_to_product(r) for r in rows]

    def get_product(self, product_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM products WHERE product_id = ?", (product_id,)).fetchone()
        return self._row_to_product(row) if row else None

    def create_product(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        product_id = data.get("product_id") or f"GG-{secrets.token_hex(3).upper()}"
        product = {
            "product_id": product_id,
            "name": data["name"].strip(),
            "category": data["category"].strip(),
            "price": float(data["price"]),
            "description": data["description"].strip(),
            "stock": max(0, int(data.get("stock", 0))),
            "image": data.get("image") or "temple_haram.jpg",
            "purity": data.get("purity") or "22K BIS Hallmarked (916)",
            "weight_grams": float(data.get("weight_grams") or 0),
            "finish": data.get("finish") or "Antique Temple Gold",
            "is_featured": bool(data.get("is_featured", False)),
            "is_new_arrival": bool(data.get("is_new_arrival", False)),
            "is_best_seller": bool(data.get("is_best_seller", False)),
            "is_visible": bool(data.get("is_visible", True)),
            "created_at": now,
            "updated_at": now,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO products (
                    product_id, name, category, price, description, stock, image,
                    purity, weight_grams, finish, is_featured, is_new_arrival,
                    is_best_seller, is_visible, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    product["product_id"], product["name"], product["category"], product["price"],
                    product["description"], product["stock"], product["image"], product["purity"],
                    product["weight_grams"], product["finish"], int(product["is_featured"]),
                    int(product["is_new_arrival"]), int(product["is_best_seller"]),
                    int(product["is_visible"]), now, now,
                ),
            )
        return product

    def update_product(self, product_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        existing = self.get_product(product_id)
        if not existing:
            return None
        merged = {**existing, **updates, "updated_at": utc_now_iso()}
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE products SET
                    name = ?, category = ?, price = ?, description = ?, stock = ?,
                    image = ?, purity = ?, weight_grams = ?, finish = ?,
                    is_featured = ?, is_new_arrival = ?, is_best_seller = ?,
                    is_visible = ?, updated_at = ?
                WHERE product_id = ?
                """,
                (
                    merged["name"], merged["category"], float(merged["price"]), merged["description"],
                    max(0, int(merged["stock"])), merged["image"], merged["purity"],
                    float(merged["weight_grams"]), merged["finish"],
                    int(bool(merged["is_featured"])), int(bool(merged["is_new_arrival"])),
                    int(bool(merged["is_best_seller"])), int(bool(merged["is_visible"])),
                    merged["updated_at"], product_id,
                ),
            )
        return self.get_product(product_id)

    def delete_product(self, product_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM products WHERE product_id = ?", (product_id,))
            conn.execute("DELETE FROM cart WHERE product_id = ?", (product_id,))
            conn.execute("DELETE FROM wishlist WHERE product_id = ?", (product_id,))
        return cur.rowcount > 0

    def decrement_stock(self, product_id: str, qty: int) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "UPDATE products SET stock = stock - ?, updated_at = ? WHERE product_id = ? AND stock >= ?",
                (qty, utc_now_iso(), product_id, qty),
            )
        return cur.rowcount > 0

    # --- Cart ---
    def get_cart_items(self, user_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT product_id, quantity, added_at FROM cart WHERE user_id = ? ORDER BY added_at DESC",
                (user_id,),
            ).fetchall()
        items = []
        for row in rows:
            product = self.get_product(row["product_id"])
            if product and product["is_visible"]:
                qty = int(row["quantity"])
                items.append({
                    "product_id": product["product_id"],
                    "quantity": qty,
                    "added_at": row["added_at"],
                    "product": product,
                    "line_total": round(float(product["price"]) * qty, 2),
                })
        return items

    def set_cart_item(self, user_id: str, product_id: str, quantity: int) -> None:
        if quantity <= 0:
            self.remove_cart_item(user_id, product_id)
            return
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO cart (user_id, product_id, quantity, added_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, product_id) DO UPDATE SET quantity = excluded.quantity
                """,
                (user_id, product_id, int(quantity), utc_now_iso()),
            )

    def get_cart_item_qty(self, user_id: str, product_id: str) -> int:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT quantity FROM cart WHERE user_id = ? AND product_id = ?",
                (user_id, product_id),
            ).fetchone()
        return int(row["quantity"]) if row else 0

    def remove_cart_item(self, user_id: str, product_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM cart WHERE user_id = ? AND product_id = ?", (user_id, product_id))

    def clear_cart(self, user_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM cart WHERE user_id = ?", (user_id,))

    def count_cart_items(self, user_id: str) -> int:
        with self._connect() as conn:
            val = conn.execute(
                """
                SELECT COALESCE(SUM(c.quantity), 0)
                FROM cart c JOIN products p ON c.product_id = p.product_id
                WHERE c.user_id = ? AND p.is_visible = 1
                """,
                (user_id,),
            ).fetchone()[0]
        return int(val or 0)

    # --- Wishlist ---
    def get_wishlist_items(self, user_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT product_id, added_at FROM wishlist WHERE user_id = ? ORDER BY added_at DESC",
                (user_id,),
            ).fetchall()
        items = []
        for row in rows:
            product = self.get_product(row["product_id"])
            if product and product["is_visible"]:
                items.append({
                    "product_id": product["product_id"],
                    "added_at": row["added_at"],
                    "product": product,
                })
        return items

    def get_wishlist_ids(self, user_id: str) -> set[str]:
        with self._connect() as conn:
            rows = conn.execute("SELECT product_id FROM wishlist WHERE user_id = ?", (user_id,)).fetchall()
        return {r["product_id"] for r in rows}

    def add_wishlist_item(self, user_id: str, product_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "INSERT OR IGNORE INTO wishlist (user_id, product_id, added_at) VALUES (?, ?, ?)",
                (user_id, product_id, utc_now_iso()),
            )

    def remove_wishlist_item(self, user_id: str, product_id: str) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM wishlist WHERE user_id = ? AND product_id = ?", (user_id, product_id))

    # --- Coupons ---
    def create_coupon(self, user_id: str, style_recommendation: str, discount_percent: int = 10) -> dict[str, Any]:
        # Reuse existing active coupon if user already has an unused one
        existing = self.get_user_active_coupon(user_id)
        if existing:
            self.update_user_quiz(user_id, existing["coupon_code"], style_recommendation)
            with self._connect() as conn:
                conn.execute(
                    "UPDATE coupons SET style_recommendation = ? WHERE coupon_code = ?",
                    (style_recommendation, existing["coupon_code"]),
                )
            return self.get_coupon(existing["coupon_code"])  # type: ignore[return-value]

        code = generate_coupon_code()
        now = utc_now_iso()
        coupon = {
            "coupon_code": code,
            "user_id": user_id,
            "discount_percent": int(discount_percent),
            "is_used": False,
            "style_recommendation": style_recommendation,
            "created_at": now,
            "used_at": None,
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO coupons (coupon_code, user_id, discount_percent, is_used,
                                     style_recommendation, created_at, used_at)
                VALUES (?, ?, ?, 0, ?, ?, NULL)
                """,
                (code, user_id, int(discount_percent), style_recommendation, now),
            )
        self.update_user_quiz(user_id, code, style_recommendation)
        return coupon

    def get_coupon(self, coupon_code: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM coupons WHERE coupon_code = ?",
                (coupon_code.strip().upper(),),
            ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["is_used"] = bool(d["is_used"])
        return d

    def get_user_active_coupon(self, user_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM coupons WHERE user_id = ? AND is_used = 0 ORDER BY created_at DESC LIMIT 1",
                (user_id,),
            ).fetchone()
        if not row:
            return None
        d = dict(row)
        d["is_used"] = bool(d["is_used"])
        return d

    def mark_coupon_used(self, coupon_code: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE coupons SET is_used = 1, used_at = ? WHERE coupon_code = ?",
                (utc_now_iso(), coupon_code.strip().upper()),
            )

    # --- Orders ---
    def create_order(self, order_data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        order_id = order_data.get("order_id") or generate_order_id()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO orders (
                    user_id, order_id, customer_name, customer_email, items_json,
                    subtotal, discount_percent, discount_amount, coupon_code,
                    shipping_fee, total_amount, shipping_address, city, state,
                    pincode, phone, payment_mode, payment_status, order_status,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    order_data["user_id"], order_id, order_data["customer_name"],
                    order_data["customer_email"], json.dumps(order_data["items"]),
                    float(order_data["subtotal"]), float(order_data.get("discount_percent", 0)),
                    float(order_data.get("discount_amount", 0)), order_data.get("coupon_code"),
                    float(order_data.get("shipping_fee", 0)), float(order_data["total_amount"]),
                    order_data["shipping_address"], order_data["city"], order_data["state"],
                    order_data["pincode"], order_data["phone"],
                    "DEMO_MODE", "Demo — No Real Payment", "Confirmed", now, now,
                ),
            )
        return self.get_order(order_data["user_id"], order_id)  # type: ignore[return-value]

    def get_order(self, user_id: str, order_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM orders WHERE user_id = ? AND order_id = ?",
                (user_id, order_id),
            ).fetchone()
        return self._row_to_order(row) if row else None

    def list_orders_for_user(self, user_id: str) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM orders WHERE user_id = ? ORDER BY created_at DESC",
                (user_id,),
            ).fetchall()
        return [self._row_to_order(r) for r in rows]

    def list_all_orders(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM orders ORDER BY created_at DESC").fetchall()
        return [self._row_to_order(r) for r in rows]

    def update_order_status(self, user_id: str, order_id: str, status: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE orders SET order_status = ?, updated_at = ? WHERE user_id = ? AND order_id = ?",
                (status, utc_now_iso(), user_id, order_id),
            )
        return self.get_order(user_id, order_id)

    # --- Contact Messages ---
    def create_message(self, name: str, email: str, subject: str, message: str) -> dict[str, Any]:
        now = utc_now_iso()
        msg_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO contact_messages (message_id, created_at, name, email, subject, message, status)
                VALUES (?, ?, ?, ?, ?, ?, 'New')
                """,
                (msg_id, now, name.strip(), email.strip().lower(), subject.strip() or "General Enquiry", message.strip()),
            )
        return {
            "message_id": msg_id, "created_at": now, "name": name.strip(),
            "email": email.strip().lower(), "subject": subject.strip() or "General Enquiry",
            "message": message.strip(), "status": "New",
        }

    def list_messages(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM contact_messages ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    def update_message_status(self, message_id: str, created_at: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE contact_messages SET status = ? WHERE message_id = ?",
                (status, message_id),
            )


class DynamoDBRepository:
    """Production AWS DynamoDB repository using boto3 (uses IAM Role or env credentials)."""

    def __init__(self) -> None:
        import boto3
        from boto3.dynamodb.conditions import Attr, Key

        self.backend_name = "dynamodb"
        self.Key = Key
        self.Attr = Attr
        kwargs: dict[str, Any] = {"region_name": Config.AWS_REGION}
        if Config.DYNAMODB_ENDPOINT_URL:
            kwargs["endpoint_url"] = Config.DYNAMODB_ENDPOINT_URL
        self.ddb = boto3.resource("dynamodb", **kwargs)

        self.users_table = self.ddb.Table(Config.TABLE_USERS)
        self.products_table = self.ddb.Table(Config.TABLE_PRODUCTS)
        self.cart_table = self.ddb.Table(Config.TABLE_CART)
        self.wishlist_table = self.ddb.Table(Config.TABLE_WISHLIST)
        self.orders_table = self.ddb.Table(Config.TABLE_ORDERS)
        self.messages_table = self.ddb.Table(Config.TABLE_MESSAGES)
        self.coupons_table = self.ddb.Table(Config.TABLE_COUPONS)

    # --- Users ---
    def get_user_by_id(self, user_id: str) -> dict[str, Any] | None:
        resp = self.users_table.get_item(Key={"user_id": user_id})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        resp = self.users_table.query(
            IndexName="email-index",
            KeyConditionExpression=self.Key("email").eq(email.strip().lower()),
            Limit=1,
        )
        items = resp.get("Items", [])
        return _from_dynamo(items[0]) if items else None

    def create_user(self, name: str, email: str, password_hash: str, role: str = "customer") -> dict[str, Any]:
        user = {
            "user_id": str(uuid.uuid4()),
            "name": name.strip(),
            "email": email.strip().lower(),
            "password_hash": password_hash,
            "role": role,
            "quiz_coupon_code": "",
            "quiz_style_recommendation": "",
            "quiz_completed_at": "",
            "created_at": utc_now_iso(),
        }
        self.users_table.put_item(Item=user)
        return user

    def update_user_quiz(self, user_id: str, coupon_code: str, style_recommendation: str) -> None:
        self.users_table.update_item(
            Key={"user_id": user_id},
            UpdateExpression="SET quiz_coupon_code = :c, quiz_style_recommendation = :s, quiz_completed_at = :t",
            ExpressionAttributeValues={
                ":c": coupon_code,
                ":s": style_recommendation,
                ":t": utc_now_iso(),
            },
        )

    def count_users(self) -> int:
        resp = self.users_table.scan(
            FilterExpression=self.Attr("role").eq("customer"),
            Select="COUNT",
        )
        return int(resp.get("Count", 0))

    # --- Products ---
    def list_products(self, include_hidden: bool = False) -> list[dict[str, Any]]:
        if include_hidden:
            resp = self.products_table.scan()
        else:
            resp = self.products_table.scan(FilterExpression=self.Attr("is_visible").eq(True))
        items = [_from_dynamo(i) for i in resp.get("Items", [])]
        while "LastEvaluatedKey" in resp:
            kw: dict[str, Any] = {"ExclusiveStartKey": resp["LastEvaluatedKey"]}
            if not include_hidden:
                kw["FilterExpression"] = self.Attr("is_visible").eq(True)
            resp = self.products_table.scan(**kw)
            items.extend(_from_dynamo(i) for i in resp.get("Items", []))
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def get_product(self, product_id: str) -> dict[str, Any] | None:
        resp = self.products_table.get_item(Key={"product_id": product_id})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def create_product(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        product = {
            "product_id": data.get("product_id") or f"GG-{secrets.token_hex(3).upper()}",
            "name": data["name"].strip(),
            "category": data["category"].strip(),
            "price": float(data["price"]),
            "description": data["description"].strip(),
            "stock": max(0, int(data.get("stock", 0))),
            "image": data.get("image") or "temple_haram.jpg",
            "purity": data.get("purity") or "22K BIS Hallmarked (916)",
            "weight_grams": float(data.get("weight_grams") or 0),
            "finish": data.get("finish") or "Antique Temple Gold",
            "is_featured": bool(data.get("is_featured", False)),
            "is_new_arrival": bool(data.get("is_new_arrival", False)),
            "is_best_seller": bool(data.get("is_best_seller", False)),
            "is_visible": bool(data.get("is_visible", True)),
            "created_at": now,
            "updated_at": now,
        }
        self.products_table.put_item(Item=_to_dynamo(product))
        return product

    def update_product(self, product_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        existing = self.get_product(product_id)
        if not existing:
            return None
        merged = {**existing, **updates, "product_id": product_id, "updated_at": utc_now_iso()}
        merged["stock"] = max(0, int(merged["stock"]))
        merged["price"] = float(merged["price"])
        merged["weight_grams"] = float(merged.get("weight_grams") or 0)
        self.products_table.put_item(Item=_to_dynamo(merged))
        return _from_dynamo(merged)

    def delete_product(self, product_id: str) -> bool:
        self.products_table.delete_item(Key={"product_id": product_id})
        return True

    def decrement_stock(self, product_id: str, qty: int) -> bool:
        from botocore.exceptions import ClientError

        try:
            self.products_table.update_item(
                Key={"product_id": product_id},
                UpdateExpression="SET stock = stock - :q, updated_at = :u",
                ConditionExpression="stock >= :q",
                ExpressionAttributeValues={":q": int(qty), ":u": utc_now_iso()},
            )
            return True
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                return False
            raise

    # --- Cart ---
    def get_cart_items(self, user_id: str) -> list[dict[str, Any]]:
        resp = self.cart_table.query(KeyConditionExpression=self.Key("user_id").eq(user_id))
        items = []
        for raw in resp.get("Items", []):
            row = _from_dynamo(raw)
            product = self.get_product(row["product_id"])
            if product and product.get("is_visible"):
                qty = int(row["quantity"])
                items.append({
                    "product_id": product["product_id"],
                    "quantity": qty,
                    "added_at": row.get("added_at", ""),
                    "product": product,
                    "line_total": round(float(product["price"]) * qty, 2),
                })
        return items

    def set_cart_item(self, user_id: str, product_id: str, quantity: int) -> None:
        if quantity <= 0:
            self.remove_cart_item(user_id, product_id)
            return
        self.cart_table.put_item(
            Item={
                "user_id": user_id,
                "product_id": product_id,
                "quantity": int(quantity),
                "added_at": utc_now_iso(),
            }
        )

    def get_cart_item_qty(self, user_id: str, product_id: str) -> int:
        resp = self.cart_table.get_item(Key={"user_id": user_id, "product_id": product_id})
        item = resp.get("Item")
        return int(item["quantity"]) if item else 0

    def remove_cart_item(self, user_id: str, product_id: str) -> None:
        self.cart_table.delete_item(Key={"user_id": user_id, "product_id": product_id})

    def clear_cart(self, user_id: str) -> None:
        resp = self.cart_table.query(KeyConditionExpression=self.Key("user_id").eq(user_id))
        with self.cart_table.batch_writer() as batch:
            for item in resp.get("Items", []):
                batch.delete_item(Key={"user_id": user_id, "product_id": item["product_id"]})

    def count_cart_items(self, user_id: str) -> int:
        return sum(i["quantity"] for i in self.get_cart_items(user_id))

    # --- Wishlist ---
    def get_wishlist_items(self, user_id: str) -> list[dict[str, Any]]:
        resp = self.wishlist_table.query(KeyConditionExpression=self.Key("user_id").eq(user_id))
        items = []
        for raw in resp.get("Items", []):
            row = _from_dynamo(raw)
            product = self.get_product(row["product_id"])
            if product and product.get("is_visible"):
                items.append({
                    "product_id": product["product_id"],
                    "added_at": row.get("added_at", ""),
                    "product": product,
                })
        return items

    def get_wishlist_ids(self, user_id: str) -> set[str]:
        resp = self.wishlist_table.query(KeyConditionExpression=self.Key("user_id").eq(user_id))
        return {item["product_id"] for item in resp.get("Items", [])}

    def add_wishlist_item(self, user_id: str, product_id: str) -> None:
        self.wishlist_table.put_item(
            Item={"user_id": user_id, "product_id": product_id, "added_at": utc_now_iso()}
        )

    def remove_wishlist_item(self, user_id: str, product_id: str) -> None:
        self.wishlist_table.delete_item(Key={"user_id": user_id, "product_id": product_id})

    # --- Coupons ---
    def create_coupon(self, user_id: str, style_recommendation: str, discount_percent: int = 10) -> dict[str, Any]:
        existing = self.get_user_active_coupon(user_id)
        if existing:
            self.coupons_table.update_item(
                Key={"coupon_code": existing["coupon_code"]},
                UpdateExpression="SET style_recommendation = :s",
                ExpressionAttributeValues={":s": style_recommendation},
            )
            self.update_user_quiz(user_id, existing["coupon_code"], style_recommendation)
            return self.get_coupon(existing["coupon_code"])  # type: ignore[return-value]

        code = generate_coupon_code()
        coupon = {
            "coupon_code": code,
            "user_id": user_id,
            "discount_percent": int(discount_percent),
            "is_used": False,
            "style_recommendation": style_recommendation,
            "created_at": utc_now_iso(),
            "used_at": "",
        }
        self.coupons_table.put_item(Item=coupon)
        self.update_user_quiz(user_id, code, style_recommendation)
        return coupon

    def get_coupon(self, coupon_code: str) -> dict[str, Any] | None:
        resp = self.coupons_table.get_item(Key={"coupon_code": coupon_code.strip().upper()})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def get_user_active_coupon(self, user_id: str) -> dict[str, Any] | None:
        resp = self.coupons_table.scan(
            FilterExpression=self.Attr("user_id").eq(user_id) & self.Attr("is_used").eq(False)
        )
        items = [_from_dynamo(i) for i in resp.get("Items", [])]
        if not items:
            return None
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items[0]

    def mark_coupon_used(self, coupon_code: str) -> None:
        self.coupons_table.update_item(
            Key={"coupon_code": coupon_code.strip().upper()},
            UpdateExpression="SET is_used = :u, used_at = :t",
            ExpressionAttributeValues={":u": True, ":t": utc_now_iso()},
        )

    # --- Orders ---
    def create_order(self, order_data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        order = {
            "user_id": order_data["user_id"],
            "order_id": order_data.get("order_id") or generate_order_id(),
            "customer_name": order_data["customer_name"],
            "customer_email": order_data["customer_email"],
            "items": order_data["items"],
            "subtotal": float(order_data["subtotal"]),
            "discount_percent": float(order_data.get("discount_percent", 0)),
            "discount_amount": float(order_data.get("discount_amount", 0)),
            "coupon_code": order_data.get("coupon_code") or "",
            "shipping_fee": float(order_data.get("shipping_fee", 0)),
            "total_amount": float(order_data["total_amount"]),
            "shipping_address": order_data["shipping_address"],
            "city": order_data["city"],
            "state": order_data["state"],
            "pincode": order_data["pincode"],
            "phone": order_data["phone"],
            "payment_mode": "DEMO_MODE",
            "payment_status": "Demo — No Real Payment",
            "order_status": "Confirmed",
            "created_at": now,
            "updated_at": now,
        }
        self.orders_table.put_item(Item=_to_dynamo(order))
        return order

    def get_order(self, user_id: str, order_id: str) -> dict[str, Any] | None:
        resp = self.orders_table.get_item(Key={"user_id": user_id, "order_id": order_id})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def list_orders_for_user(self, user_id: str) -> list[dict[str, Any]]:
        resp = self.orders_table.query(KeyConditionExpression=self.Key("user_id").eq(user_id))
        items = [_from_dynamo(i) for i in resp.get("Items", [])]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def list_all_orders(self) -> list[dict[str, Any]]:
        resp = self.orders_table.scan()
        items = [_from_dynamo(i) for i in resp.get("Items", [])]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def update_order_status(self, user_id: str, order_id: str, status: str) -> dict[str, Any] | None:
        self.orders_table.update_item(
            Key={"user_id": user_id, "order_id": order_id},
            UpdateExpression="SET order_status = :s, updated_at = :u",
            ExpressionAttributeValues={":s": status, ":u": utc_now_iso()},
        )
        return self.get_order(user_id, order_id)

    # --- Contact Messages ---
    def create_message(self, name: str, email: str, subject: str, message: str) -> dict[str, Any]:
        msg = {
            "message_id": str(uuid.uuid4()),
            "created_at": utc_now_iso(),
            "name": name.strip(),
            "email": email.strip().lower(),
            "subject": subject.strip() or "General Enquiry",
            "message": message.strip(),
            "status": "New",
        }
        self.messages_table.put_item(Item=msg)
        return msg

    def list_messages(self) -> list[dict[str, Any]]:
        resp = self.messages_table.scan()
        items = [_from_dynamo(i) for i in resp.get("Items", [])]
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return items

    def update_message_status(self, message_id: str, created_at: str, status: str) -> None:
        self.messages_table.update_item(
            Key={"message_id": message_id, "created_at": created_at},
            UpdateExpression="SET #st = :s",
            ExpressionAttributeNames={"#st": "status"},
            ExpressionAttributeValues={":s": status},
        )


def get_repository() -> LocalSQLiteRepository | DynamoDBRepository:
    if Config.STORAGE_BACKEND == "dynamodb":
        return DynamoDBRepository()
    return LocalSQLiteRepository(Config.LOCAL_DB_PATH)
