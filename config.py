import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


class Config:
    # Security — always override SECRET_KEY via environment variable in production
    SECRET_KEY = os.environ.get("SECRET_KEY") or "glow-gems-local-dev-change-in-production-9f4c2b8a"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7  # 7 days

    # Storage backend: "local" (SQLite mirroring DynamoDB schema) or "dynamodb"
    STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "local").strip().lower()

    # Local SQLite database path
    LOCAL_DB_PATH = os.environ.get("LOCAL_DB_PATH", str(BASE_DIR / "glow_gems_local.db"))

    # AWS DynamoDB settings (never hardcode AWS access keys; use IAM Role or env vars)
    AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")
    DYNAMODB_ENDPOINT_URL = os.environ.get("DYNAMODB_ENDPOINT_URL") or None
    DYNAMODB_TABLE_PREFIX = os.environ.get("DYNAMODB_TABLE_PREFIX", "glow_gems_")

    # Table names
    TABLE_USERS = f"{DYNAMODB_TABLE_PREFIX}users"
    TABLE_PRODUCTS = f"{DYNAMODB_TABLE_PREFIX}products"
    TABLE_CART = f"{DYNAMODB_TABLE_PREFIX}cart"
    TABLE_WISHLIST = f"{DYNAMODB_TABLE_PREFIX}wishlist"
    TABLE_ORDERS = f"{DYNAMODB_TABLE_PREFIX}orders"
    TABLE_MESSAGES = f"{DYNAMODB_TABLE_PREFIX}contact_messages"
    TABLE_COUPONS = f"{DYNAMODB_TABLE_PREFIX}coupons"

    # Demo admin credentials (override via environment variables!)
    ADMIN_EMAIL = os.environ.get("ADMIN_EMAIL", "admin@glowgems.in").strip().lower()
    ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "GlowAdmin@2026")
    ADMIN_NAME = os.environ.get("ADMIN_NAME", "GLOW GEMS Curator")

    # Quiz / coupon configuration
    QUIZ_DISCOUNT_PERCENT = 10
    DEMO_PAYMENT_MODE = True

    # Uploads
    UPLOAD_FOLDER = str(BASE_DIR / "static" / "images")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max
    ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

    # Store metadata
    STORE_NAME = "GLOW GEMS"
    STORE_TAGLINE = "Where Tradition Meets Elegance"
    FREE_SHIPPING_THRESHOLD = 50000
    SHIPPING_FEE = 499
