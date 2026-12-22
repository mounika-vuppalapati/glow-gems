"""
GLOW GEMS — Where Tradition Meets Elegance
Full-stack Flask application for a South Indian traditional & bridal jewellery store.
Supports local SQLite development mode and production AWS DynamoDB via boto3.
"""

from __future__ import annotations

import os
import re
import secrets
from collections import Counter
from functools import wraps
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

from config import Config
from db import get_repository
from seed_data import CATEGORIES, QUIZ_QUESTIONS

app = Flask(__name__)
app.config.from_object(Config)

# Ensure upload folder exists
Path(Config.UPLOAD_FOLDER).mkdir(parents=True, exist_ok=True)

# Initialize database repository (local SQLite or AWS DynamoDB)
repo = get_repository()

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
PHONE_REGEX = re.compile(r"^[6-9]\d{9}$")
PINCODE_REGEX = re.compile(r"^\d{6}$")
ORDER_STATUSES = ["Confirmed", "Crafting", "Packed", "Shipped", "Delivered", "Cancelled"]
MESSAGE_STATUSES = ["New", "Reviewed", "Resolved"]
STUDIO_IMAGES = [
    ("temple_haram.jpg", "Lakshmi Temple Haram"),
    ("bridal_set.jpg", "Royal Bridal Set"),
    ("kasu_mala.jpg", "Kasu Mala Coin Necklace"),
    ("mango_mala.jpg", "Kemp Manga Mala"),
    ("antique_bangles.jpg", "Antique Temple Bangles"),
    ("jhumka_earrings.jpg", "Temple Bell Jhumkas"),
    ("mangalsutra_thali.jpg", "Gold Mangalsutra Thali"),
    ("choker_necklace.jpg", "Kundan & Kemp Choker"),
    ("oddiyanam_belt.jpg", "Peacock Oddiyanam Belt"),
    ("gold_necklace_classic.jpg", "Classic 22K Gold Necklace"),
    ("hero_jewellery.jpg", "Royal Heritage Display"),
]


# ---------------------------------------------------------------------------
# Formatting & Pricing Helpers
# ---------------------------------------------------------------------------
def format_inr(amount: Any) -> str:
    """Format numeric value as Indian Rupee string with Indian digit grouping (₹2,48,500)."""
    try:
        num = round(float(amount))
    except (TypeError, ValueError):
        return "₹0"
    neg = num < 0
    s = str(abs(num))
    if len(s) > 3:
        last_three = s[-3:]
        rest = s[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ",".join(groups) + "," + last_three
    else:
        formatted = s
    return f"-₹{formatted}" if neg else f"₹{formatted}"


app.jinja_env.filters["inr"] = format_inr


def validate_coupon_for_user(code: str | None, user_id: str) -> tuple[dict[str, Any] | None, str | None]:
    """Backend validation for quiz-earned 10% discount coupons."""
    if not code:
        return None, None
    cleaned = code.strip().upper()
    coupon = repo.get_coupon(cleaned)
    if not coupon:
        return None, "Coupon code not found. Complete the Jewellery Quiz to earn a 10% discount."
    if coupon.get("user_id") != user_id:
        return None, "This coupon belongs to a different account."
    if coupon.get("is_used"):
        return None, "This coupon has already been redeemed on a previous order."
    return coupon, None


def calculate_cart_totals(user_id: str, coupon_code: str | None = None) -> dict[str, Any]:
    """Authoritative backend calculation of cart subtotal, coupon discount, shipping, and total."""
    items = repo.get_cart_items(user_id)
    subtotal = round(sum(i["line_total"] for i in items), 2)
    applied_coupon = None
    coupon_error = None
    discount_percent = 0
    discount_amount = 0.0

    candidate_code = coupon_code if coupon_code is not None else session.get("applied_coupon")
    if candidate_code and items:
        coupon, err = validate_coupon_for_user(candidate_code, user_id)
        if coupon:
            applied_coupon = coupon
            discount_percent = int(coupon.get("discount_percent", Config.QUIZ_DISCOUNT_PERCENT))
            discount_amount = round(subtotal * (discount_percent / 100.0), 2)
        else:
            coupon_error = err
            session.pop("applied_coupon", None)

    after_discount = max(0.0, subtotal - discount_amount)
    shipping_fee = 0.0 if (after_discount == 0 or after_discount >= Config.FREE_SHIPPING_THRESHOLD) else float(Config.SHIPPING_FEE)
    grand_total = round(after_discount + shipping_fee, 2)

    return {
        "items": items,
        "item_count": sum(i["quantity"] for i in items),
        "subtotal": subtotal,
        "applied_coupon": applied_coupon,
        "coupon_error": coupon_error,
        "discount_percent": discount_percent,
        "discount_amount": discount_amount,
        "shipping_fee": shipping_fee,
        "grand_total": grand_total,
        "free_shipping_threshold": Config.FREE_SHIPPING_THRESHOLD,
    }


def current_user() -> dict[str, Any] | None:
    user_id = session.get("user_id")
    if not user_id:
        return None
    user = repo.get_user_by_id(user_id)
    if not user:
        session.clear()
        return None
    return user


def attach_pending_quiz_coupon(user_id: str) -> str | None:
    """If a visitor completed the quiz before logging in/registering, save their coupon now."""
    pending = session.pop("pending_quiz_result", None)
    if not pending:
        return None
    coupon = repo.create_coupon(
        user_id=user_id,
        style_recommendation=pending.get("style_recommendation", "Temple Jewellery"),
        discount_percent=Config.QUIZ_DISCOUNT_PERCENT,
    )
    return coupon["coupon_code"]


def is_safe_redirect(target: str | None) -> bool:
    return bool(target and target.startswith("/") and not target.startswith("//"))


def save_uploaded_image(file_storage) -> str | None:
    if not file_storage or not file_storage.filename:
        return None
    filename = secure_filename(file_storage.filename)
    if "." not in filename:
        return None
    ext = filename.rsplit(".", 1)[1].lower()
    if ext not in Config.ALLOWED_IMAGE_EXTENSIONS:
        return None
    unique_name = f"prod_{secrets.token_hex(4)}_{filename}"
    dest = Path(Config.UPLOAD_FOLDER) / unique_name
    file_storage.save(str(dest))
    return unique_name


def parse_product_form(form, files, existing_image: str = "temple_haram.jpg") -> tuple[dict[str, Any] | None, str | None]:
    name = form.get("name", "").strip()
    category = form.get("category", "").strip()
    description = form.get("description", "").strip()
    purity = form.get("purity", "22K BIS Hallmarked (916)").strip()
    finish = form.get("finish", "Antique Temple Gold").strip()

    if len(name) < 3:
        return None, "Product name must be at least 3 characters."
    valid_categories = {c["name"] for c in CATEGORIES}
    if category not in valid_categories:
        return None, "Please select a valid jewellery category."
    if len(description) < 10:
        return None, "Please provide a meaningful product description (at least 10 characters)."

    try:
        price = float(form.get("price", "0"))
        if price <= 0:
            return None, "Price must be greater than ₹0."
    except ValueError:
        return None, "Please enter a valid numeric price."

    try:
        stock = int(form.get("stock", "0"))
        if stock < 0:
            return None, "Stock cannot be negative."
    except ValueError:
        return None, "Stock must be a whole number."

    try:
        weight_grams = float(form.get("weight_grams", "0") or 0)
        if weight_grams < 0:
            weight_grams = 0
    except ValueError:
        weight_grams = 0

    uploaded = save_uploaded_image(files.get("image_file"))
    selected_gallery = form.get("image_choice", "").strip()
    image_name = uploaded or (selected_gallery if selected_gallery else existing_image)

    return {
        "name": name,
        "category": category,
        "price": price,
        "description": description,
        "stock": stock,
        "image": image_name,
        "purity": purity or "22K BIS Hallmarked (916)",
        "weight_grams": weight_grams,
        "finish": finish or "Antique Temple Gold",
        "is_featured": form.get("is_featured") == "on",
        "is_new_arrival": form.get("is_new_arrival") == "on",
        "is_best_seller": form.get("is_best_seller") == "on",
        "is_visible": form.get("is_visible", "on") == "on",
    }, None


# ---------------------------------------------------------------------------
# Auth Decorators
# ---------------------------------------------------------------------------
def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            if request.path.startswith("/api/"):
                return jsonify({"ok": False, "error": "Please sign in to continue.", "login_url": url_for("login")}), 401
            flash("Please sign in to access that page.", "info")
            return redirect(url_for("login", next=request.path))
        return fn(*args, **kwargs)
    return wrapper


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user or user.get("role") != "admin":
            flash("Administrator sign-in is required to access the management suite.", "warning")
            return redirect(url_for("admin_login"))
        return fn(*args, **kwargs)
    return wrapper


# ---------------------------------------------------------------------------
# Template Context
# ---------------------------------------------------------------------------
@app.context_processor
def inject_globals():
    user = current_user()
    cart_count = 0
    wishlist_ids: set[str] = set()
    active_coupon = None
    if user:
        cart_count = repo.count_cart_items(user["user_id"])
        wishlist_ids = repo.get_wishlist_ids(user["user_id"])
        active_coupon = repo.get_user_active_coupon(user["user_id"])
    return {
        "current_user": user,
        "cart_count": cart_count,
        "wishlist_count": len(wishlist_ids),
        "wishlist_ids": wishlist_ids,
        "active_coupon": active_coupon,
        "categories": CATEGORIES,
        "store_name": Config.STORE_NAME,
        "store_tagline": Config.STORE_TAGLINE,
        "storage_backend": repo.backend_name,
        "free_shipping_threshold": Config.FREE_SHIPPING_THRESHOLD,
    }


# ---------------------------------------------------------------------------
# Storefront Routes
# ---------------------------------------------------------------------------
@app.route("/")
def home():
    products = repo.list_products(include_hidden=False)
    featured_products = [p for p in products if p.get("is_featured")][:8]
    new_arrivals = [p for p in products if p.get("is_new_arrival")][:4]
    best_sellers = [p for p in products if p.get("is_best_seller")][:4]
    return render_template(
        "index.html",
        featured_products=featured_products,
        new_arrivals=new_arrivals,
        best_sellers=best_sellers,
        total_products=len(products),
    )


@app.route("/collections")
def collections():
    selected_category = request.args.get("category", "").strip()
    search_query = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "featured").strip()
    tag_filter = request.args.get("tag", "").strip()

    products = repo.list_products(include_hidden=False)

    if selected_category and selected_category.lower() != "all":
        products = [p for p in products if p["category"].lower() == selected_category.lower()]

    if tag_filter == "new":
        products = [p for p in products if p.get("is_new_arrival")]
    elif tag_filter == "best":
        products = [p for p in products if p.get("is_best_seller")]
    elif tag_filter == "featured":
        products = [p for p in products if p.get("is_featured")]

    if search_query:
        q = search_query.lower()
        products = [
            p for p in products
            if q in p["name"].lower()
            or q in p["category"].lower()
            or q in p["description"].lower()
            or q in p.get("finish", "").lower()
        ]

    if sort_by == "price_asc":
        products.sort(key=lambda p: p["price"])
    elif sort_by == "price_desc":
        products.sort(key=lambda p: p["price"], reverse=True)
    elif sort_by == "newest":
        products.sort(key=lambda p: (p.get("is_new_arrival", False), p.get("created_at", "")), reverse=True)
    else:
        products.sort(key=lambda p: (p.get("is_featured", False), p.get("is_best_seller", False)), reverse=True)

    return render_template(
        "collections.html",
        products=products,
        selected_category=selected_category,
        search_query=search_query,
        sort_by=sort_by,
        tag_filter=tag_filter,
    )


@app.route("/product/<product_id>")
def product_detail(product_id: str):
    product = repo.get_product(product_id)
    if not product or (not product.get("is_visible") and not (current_user() and current_user().get("role") == "admin")):
        abort(404)
    all_products = repo.list_products(include_hidden=False)
    related = [p for p in all_products if p["category"] == product["category"] and p["product_id"] != product_id][:4]
    if len(related) < 4:
        extras = [p for p in all_products if p["product_id"] != product_id and p not in related]
        related.extend(extras[: 4 - len(related)])
    return render_template("product_detail.html", product=product, related_products=related)


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/contact", methods=["GET", "POST"])
def contact():
    form_data = {"name": "", "email": "", "subject": "Bridal Consultation", "message": ""}
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        subject = request.form.get("subject", "General Enquiry").strip()
        message = request.form.get("message", "").strip()
        form_data = {"name": name, "email": email, "subject": subject, "message": message}

        if len(name) < 2:
            flash("Please enter your full name.", "error")
        elif not EMAIL_REGEX.match(email):
            flash("Please enter a valid email address.", "error")
        elif len(message) < 10:
            flash("Please write a message of at least 10 characters so we can assist you well.", "error")
        else:
            repo.create_message(name=name, email=email, subject=subject, message=message)
            flash("Thank you for contacting GLOW GEMS. Our jewellery specialists will respond shortly.", "success")
            return redirect(url_for("contact"))

    user = current_user()
    if user and not form_data["name"]:
        form_data["name"] = user["name"]
        form_data["email"] = user["email"]
    return render_template("contact.html", form_data=form_data)


# ---------------------------------------------------------------------------
# Authentication Routes
# ---------------------------------------------------------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(url_for("dashboard"))

    form_data = {"name": "", "email": ""}
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")
        form_data = {"name": name, "email": email}

        if len(name) < 2:
            flash("Please enter your full name (at least 2 characters).", "error")
        elif not EMAIL_REGEX.match(email):
            flash("Please enter a valid email address.", "error")
        elif len(password) < 6:
            flash("Password must be at least 6 characters long.", "error")
        elif password != confirm_password:
            flash("Passwords do not match. Please try again.", "error")
        elif repo.get_user_by_email(email):
            flash("An account with this email already exists. Please sign in instead.", "error")
        else:
            user = repo.create_user(
                name=name,
                email=email,
                password_hash=generate_password_hash(password),
                role="customer",
            )
            pending_quiz = session.get("pending_quiz_result")
            session.clear()
            session.permanent = True
            session["user_id"] = user["user_id"]
            session["user_role"] = user["role"]
            if pending_quiz:
                session["pending_quiz_result"] = pending_quiz
            saved_coupon = attach_pending_quiz_coupon(user["user_id"])
            if saved_coupon:
                flash(f"Welcome to GLOW GEMS, {name}! Your quiz coupon {saved_coupon} (10% OFF) has been saved to your dashboard.", "success")
            else:
                flash(f"Welcome to GLOW GEMS, {name}! Your account has been created.", "success")
            return redirect(url_for("dashboard"))

    return render_template("register.html", form_data=form_data)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("dashboard"))

    next_url = request.args.get("next", "")
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        next_url = request.form.get("next", "").strip()

        if not EMAIL_REGEX.match(email) or not password:
            flash("Please enter a valid email address and password.", "error")
        else:
            user = repo.get_user_by_email(email)
            if not user or not check_password_hash(user["password_hash"], password):
                flash("Invalid email or password. Please check your credentials and try again.", "error")
            else:
                pending_quiz = session.get("pending_quiz_result")
                session.clear()
                session.permanent = True
                session["user_id"] = user["user_id"]
                session["user_role"] = user["role"]
                if pending_quiz:
                    session["pending_quiz_result"] = pending_quiz
                saved_coupon = attach_pending_quiz_coupon(user["user_id"])
                if saved_coupon:
                    flash(f"Welcome back, {user['name']}! Your quiz coupon {saved_coupon} (10% OFF) is saved on your dashboard.", "success")
                else:
                    flash(f"Welcome back, {user['name']}!", "success")
                if user["role"] == "admin" and not is_safe_redirect(next_url):
                    return redirect(url_for("admin_dashboard"))
                if is_safe_redirect(next_url):
                    return redirect(next_url)
                return redirect(url_for("dashboard"))

    return render_template("login.html", next_url=next_url)


@app.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    flash("You have been signed out gracefully. Visit GLOW GEMS again soon.", "info")
    return redirect(url_for("home"))


# ---------------------------------------------------------------------------
# User Dashboard, Cart, Wishlist, Quiz, Checkout & Orders
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    assert user is not None
    orders = repo.list_orders_for_user(user["user_id"])
    wishlist_items = repo.get_wishlist_items(user["user_id"])
    cart_summary = calculate_cart_totals(user["user_id"])
    coupon = repo.get_user_active_coupon(user["user_id"])
    used_coupon = None
    if not coupon and user.get("quiz_coupon_code"):
        used_coupon = repo.get_coupon(user["quiz_coupon_code"])
    return render_template(
        "dashboard.html",
        orders=orders,
        recent_orders=orders[:4],
        wishlist_items=wishlist_items,
        wishlist_preview=wishlist_items[:4],
        cart_summary=cart_summary,
        coupon=coupon,
        used_coupon=used_coupon,
    )


@app.route("/cart")
@login_required
def cart():
    user = current_user()
    assert user is not None
    summary = calculate_cart_totals(user["user_id"])
    if summary["coupon_error"]:
        flash(summary["coupon_error"], "warning")
    available_coupon = repo.get_user_active_coupon(user["user_id"])
    return render_template("cart.html", summary=summary, available_coupon=available_coupon)


@app.route("/wishlist")
@login_required
def wishlist():
    user = current_user()
    assert user is not None
    items = repo.get_wishlist_items(user["user_id"])
    return render_template("wishlist.html", items=items)


@app.route("/quiz", methods=["GET", "POST"])
def quiz():
    user = current_user()
    result = None

    if request.method == "POST":
        answers = {}
        tag_votes: Counter[str] = Counter()
        missing = []
        for q in QUIZ_QUESTIONS:
            val = request.form.get(q["id"], "").strip()
            matched = next((opt for opt in q["options"] if opt["value"] == val), None)
            if not matched:
                missing.append(q["number"])
            else:
                answers[q["id"]] = matched["label"]
                tag_votes[matched["tag"]] += 1

        if missing:
            flash(f"Please answer all 5 questions (missing question {', '.join(map(str, missing))}).", "error")
        else:
            recommended_category = tag_votes.most_common(1)[0][0]
            all_products = repo.list_products(include_hidden=False)
            recommended_products = [p for p in all_products if p["category"] == recommended_category][:3]
            if len(recommended_products) < 3:
                extras = [p for p in all_products if p not in recommended_products]
                recommended_products.extend(extras[: 3 - len(recommended_products)])

            if user:
                coupon = repo.create_coupon(
                    user_id=user["user_id"],
                    style_recommendation=recommended_category,
                    discount_percent=Config.QUIZ_DISCOUNT_PERCENT,
                )
                result = {
                    "saved_to_profile": True,
                    "coupon_code": coupon["coupon_code"],
                    "discount_percent": coupon["discount_percent"],
                    "is_used": coupon["is_used"],
                    "recommended_category": recommended_category,
                    "recommended_products": recommended_products,
                }
                flash(f"Congratulations! Your 10% coupon {coupon['coupon_code']} is saved to your profile.", "success")
            else:
                session["pending_quiz_result"] = {
                    "style_recommendation": recommended_category,
                }
                result = {
                    "saved_to_profile": False,
                    "coupon_code": None,
                    "discount_percent": Config.QUIZ_DISCOUNT_PERCENT,
                    "is_used": False,
                    "recommended_category": recommended_category,
                    "recommended_products": recommended_products,
                }
                flash("Your style profile is ready! Sign in or register to unlock & save your personal 10% coupon.", "info")

    existing_coupon = repo.get_user_active_coupon(user["user_id"]) if user else None
    return render_template(
        "quiz.html",
        questions=QUIZ_QUESTIONS,
        result=result,
        existing_coupon=existing_coupon,
    )


@app.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    user = current_user()
    assert user is not None
    summary = calculate_cart_totals(user["user_id"])

    if not summary["items"]:
        flash("Your shopping cart is empty. Discover our heritage collections first.", "info")
        return redirect(url_for("collections"))

    form_data = {
        "full_name": user["name"],
        "phone": "",
        "shipping_address": "",
        "city": "",
        "state": "Tamil Nadu",
        "pincode": "",
        "coupon_code": summary["applied_coupon"]["coupon_code"] if summary["applied_coupon"] else "",
    }

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        phone = re.sub(r"\D", "", request.form.get("phone", ""))
        address = request.form.get("shipping_address", "").strip()
        city = request.form.get("city", "").strip()
        state = request.form.get("state", "").strip()
        pincode = request.form.get("pincode", "").strip()
        coupon_input = request.form.get("coupon_code", "").strip().upper()

        form_data = {
            "full_name": full_name,
            "phone": phone,
            "shipping_address": address,
            "city": city,
            "state": state,
            "pincode": pincode,
            "coupon_code": coupon_input,
        }

        if len(full_name) < 2:
            flash("Please enter the recipient's full name.", "error")
        elif not PHONE_REGEX.match(phone):
            flash("Please enter a valid 10-digit Indian mobile number.", "error")
        elif len(address) < 8:
            flash("Please enter a complete delivery address.", "error")
        elif len(city) < 2 or len(state) < 2:
            flash("Please enter both city and state.", "error")
        elif not PINCODE_REGEX.match(pincode):
            flash("Please enter a valid 6-digit Indian PIN code.", "error")
        else:
            # Re-validate coupon strictly on backend
            coupon_code_to_use = coupon_input if coupon_input else None
            if coupon_code_to_use:
                coupon_obj, coupon_err = validate_coupon_for_user(coupon_code_to_use, user["user_id"])
                if coupon_err:
                    flash(coupon_err, "error")
                    return render_template("checkout.html", summary=summary, form_data=form_data)
            else:
                coupon_obj = None

            # Verify live stock for every item
            live_summary = calculate_cart_totals(user["user_id"], coupon_code=coupon_code_to_use or "")
            for item in live_summary["items"]:
                product = repo.get_product(item["product_id"])
                if not product or not product["is_visible"]:
                    flash(f"'{item['product']['name']}' is no longer available.", "error")
                    return redirect(url_for("cart"))
                if item["quantity"] > product["stock"]:
                    flash(
                        f"Only {product['stock']} unit(s) left in stock for '{product['name']}'. Please adjust your cart.",
                        "error",
                    )
                    return redirect(url_for("cart"))

            # Decrement stock safely
            for item in live_summary["items"]:
                ok = repo.decrement_stock(item["product_id"], item["quantity"])
                if not ok:
                    flash(f"Insufficient stock for '{item['product']['name']}'. Please review your cart.", "error")
                    return redirect(url_for("cart"))

            order_items = [
                {
                    "product_id": i["product_id"],
                    "name": i["product"]["name"],
                    "category": i["product"]["category"],
                    "image": i["product"]["image"],
                    "unit_price": float(i["product"]["price"]),
                    "quantity": int(i["quantity"]),
                    "line_total": float(i["line_total"]),
                }
                for i in live_summary["items"]
            ]

            order = repo.create_order({
                "user_id": user["user_id"],
                "customer_name": full_name,
                "customer_email": user["email"],
                "items": order_items,
                "subtotal": live_summary["subtotal"],
                "discount_percent": live_summary["discount_percent"],
                "discount_amount": live_summary["discount_amount"],
                "coupon_code": coupon_obj["coupon_code"] if coupon_obj else None,
                "shipping_fee": live_summary["shipping_fee"],
                "total_amount": live_summary["grand_total"],
                "shipping_address": address,
                "city": city,
                "state": state,
                "pincode": pincode,
                "phone": phone,
            })

            if coupon_obj:
                repo.mark_coupon_used(coupon_obj["coupon_code"])

            session.pop("applied_coupon", None)
            repo.clear_cart(user["user_id"])
            flash(f"Demo order {order['order_id']} has been placed successfully!", "success")
            return redirect(url_for("order_confirmation", order_id=order["order_id"]))

    return render_template("checkout.html", summary=summary, form_data=form_data)


@app.route("/order-confirmation/<order_id>")
@login_required
def order_confirmation(order_id: str):
    user = current_user()
    assert user is not None
    order = repo.get_order(user["user_id"], order_id)
    if not order:
        abort(404)
    return render_template("order_confirmation.html", order=order)


@app.route("/orders")
@login_required
def orders():
    user = current_user()
    assert user is not None
    user_orders = repo.list_orders_for_user(user["user_id"])
    return render_template("orders.html", orders=user_orders)


# ---------------------------------------------------------------------------
# JSON APIs (Cart, Wishlist, Coupon, Health)
# ---------------------------------------------------------------------------
@app.route("/api/health")
def api_health():
    return jsonify({
        "status": "ok",
        "app": Config.STORE_NAME,
        "storage_backend": repo.backend_name,
        "demo_payment_mode": Config.DEMO_PAYMENT_MODE,
    })


@app.route("/api/cart/add", methods=["POST"])
@login_required
def api_cart_add():
    user = current_user()
    assert user is not None
    data = request.get_json(silent=True) or request.form
    product_id = (data.get("product_id") or "").strip()
    try:
        qty = max(1, int(data.get("quantity", 1)))
    except (TypeError, ValueError):
        qty = 1

    product = repo.get_product(product_id)
    if not product or not product.get("is_visible"):
        return jsonify({"ok": False, "error": "Product not found."}), 404
    if product["stock"] <= 0:
        return jsonify({"ok": False, "error": "This piece is currently out of stock."}), 400

    existing_qty = repo.get_cart_item_qty(user["user_id"], product_id)
    new_qty = min(product["stock"], existing_qty + qty)
    if existing_qty >= product["stock"]:
        return jsonify({"ok": False, "error": f"Only {product['stock']} available in stock."}), 400

    repo.set_cart_item(user["user_id"], product_id, new_qty)
    summary = calculate_cart_totals(user["user_id"])
    return jsonify({
        "ok": True,
        "message": f"Added '{product['name']}' to your cart.",
        "cart_count": summary["item_count"],
        "subtotal_formatted": format_inr(summary["subtotal"]),
    })


@app.route("/api/cart/update", methods=["POST"])
@login_required
def api_cart_update():
    user = current_user()
    assert user is not None
    data = request.get_json(silent=True) or request.form
    product_id = (data.get("product_id") or "").strip()
    try:
        qty = int(data.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Invalid quantity."}), 400

    if qty <= 0:
        repo.remove_cart_item(user["user_id"], product_id)
    else:
        product = repo.get_product(product_id)
        if not product:
            return jsonify({"ok": False, "error": "Product not found."}), 404
        if qty > product["stock"]:
            return jsonify({"ok": False, "error": f"Only {product['stock']} unit(s) available in stock.", "max_stock": product["stock"]}), 400
        repo.set_cart_item(user["user_id"], product_id, qty)

    summary = calculate_cart_totals(user["user_id"])
    item_obj = next((i for i in summary["items"] if i["product_id"] == product_id), None)
    return jsonify({
        "ok": True,
        "cart_count": summary["item_count"],
        "line_total": item_obj["line_total"] if item_obj else 0,
        "line_total_formatted": format_inr(item_obj["line_total"]) if item_obj else "₹0",
        "subtotal_formatted": format_inr(summary["subtotal"]),
        "discount_formatted": format_inr(summary["discount_amount"]),
        "shipping_formatted": "Complimentary" if summary["shipping_fee"] == 0 else format_inr(summary["shipping_fee"]),
        "grand_total_formatted": format_inr(summary["grand_total"]),
        "applied_coupon": summary["applied_coupon"]["coupon_code"] if summary["applied_coupon"] else None,
        "discount_percent": summary["discount_percent"],
    })


@app.route("/api/cart/remove", methods=["POST"])
@login_required
def api_cart_remove():
    user = current_user()
    assert user is not None
    data = request.get_json(silent=True) or request.form
    product_id = (data.get("product_id") or "").strip()
    repo.remove_cart_item(user["user_id"], product_id)
    summary = calculate_cart_totals(user["user_id"])
    return jsonify({
        "ok": True,
        "message": "Item removed from cart.",
        "cart_count": summary["item_count"],
        "subtotal_formatted": format_inr(summary["subtotal"]),
        "discount_formatted": format_inr(summary["discount_amount"]),
        "shipping_formatted": "Complimentary" if summary["shipping_fee"] == 0 else format_inr(summary["shipping_fee"]),
        "grand_total_formatted": format_inr(summary["grand_total"]),
    })


@app.route("/api/cart/apply-coupon", methods=["POST"])
@login_required
def api_cart_apply_coupon():
    user = current_user()
    assert user is not None
    data = request.get_json(silent=True) or request.form
    code = (data.get("coupon_code") or "").strip().upper()
    if not code:
        return jsonify({"ok": False, "error": "Please enter a coupon code."}), 400

    coupon, err = validate_coupon_for_user(code, user["user_id"])
    if err or not coupon:
        return jsonify({"ok": False, "error": err or "Invalid coupon."}), 400

    session["applied_coupon"] = coupon["coupon_code"]
    summary = calculate_cart_totals(user["user_id"], coupon_code=coupon["coupon_code"])
    return jsonify({
        "ok": True,
        "message": f"Coupon {coupon['coupon_code']} applied ({coupon['discount_percent']}% OFF)!",
        "coupon_code": coupon["coupon_code"],
        "discount_percent": summary["discount_percent"],
        "discount_formatted": format_inr(summary["discount_amount"]),
        "shipping_formatted": "Complimentary" if summary["shipping_fee"] == 0 else format_inr(summary["shipping_fee"]),
        "grand_total_formatted": format_inr(summary["grand_total"]),
    })


@app.route("/api/cart/remove-coupon", methods=["POST"])
@login_required
def api_cart_remove_coupon():
    user = current_user()
    assert user is not None
    session.pop("applied_coupon", None)
    summary = calculate_cart_totals(user["user_id"], coupon_code="")
    return jsonify({
        "ok": True,
        "message": "Coupon removed.",
        "subtotal_formatted": format_inr(summary["subtotal"]),
        "shipping_formatted": "Complimentary" if summary["shipping_fee"] == 0 else format_inr(summary["shipping_fee"]),
        "grand_total_formatted": format_inr(summary["grand_total"]),
    })


@app.route("/api/wishlist/toggle", methods=["POST"])
@login_required
def api_wishlist_toggle():
    user = current_user()
    assert user is not None
    data = request.get_json(silent=True) or request.form
    product_id = (data.get("product_id") or "").strip()
    product = repo.get_product(product_id)
    if not product or not product.get("is_visible"):
        return jsonify({"ok": False, "error": "Product not found."}), 404

    ids = repo.get_wishlist_ids(user["user_id"])
    if product_id in ids:
        repo.remove_wishlist_item(user["user_id"], product_id)
        wishlisted = False
        msg = f"Removed '{product['name']}' from your wishlist."
    else:
        repo.add_wishlist_item(user["user_id"], product_id)
        wishlisted = True
        msg = f"Saved '{product['name']}' to your wishlist."

    return jsonify({
        "ok": True,
        "wishlisted": wishlisted,
        "message": msg,
        "wishlist_count": len(repo.get_wishlist_ids(user["user_id"])),
    })


@app.route("/api/wishlist/remove", methods=["POST"])
@login_required
def api_wishlist_remove():
    user = current_user()
    assert user is not None
    data = request.get_json(silent=True) or request.form
    product_id = (data.get("product_id") or "").strip()
    repo.remove_wishlist_item(user["user_id"], product_id)
    return jsonify({
        "ok": True,
        "message": "Removed from wishlist.",
        "wishlist_count": len(repo.get_wishlist_ids(user["user_id"])),
    })


@app.route("/api/wishlist/move-to-cart", methods=["POST"])
@login_required
def api_wishlist_move_to_cart():
    user = current_user()
    assert user is not None
    data = request.get_json(silent=True) or request.form
    product_id = (data.get("product_id") or "").strip()
    product = repo.get_product(product_id)
    if not product or not product.get("is_visible"):
        return jsonify({"ok": False, "error": "Product not found."}), 404
    if product["stock"] <= 0:
        return jsonify({"ok": False, "error": "This piece is currently out of stock."}), 400

    existing_qty = repo.get_cart_item_qty(user["user_id"], product_id)
    new_qty = min(product["stock"], existing_qty + 1)
    repo.set_cart_item(user["user_id"], product_id, new_qty)
    repo.remove_wishlist_item(user["user_id"], product_id)

    return jsonify({
        "ok": True,
        "message": f"Moved '{product['name']}' to your cart.",
        "cart_count": repo.count_cart_items(user["user_id"]),
        "wishlist_count": len(repo.get_wishlist_ids(user["user_id"])),
    })


# ---------------------------------------------------------------------------
# Admin Dashboard Routes
# ---------------------------------------------------------------------------
@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    user = current_user()
    if user and user.get("role") == "admin":
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        candidate = repo.get_user_by_email(email)
        if not candidate or candidate.get("role") != "admin" or not check_password_hash(candidate["password_hash"], password):
            flash("Invalid administrator credentials.", "error")
        else:
            session.clear()
            session.permanent = True
            session["user_id"] = candidate["user_id"]
            session["user_role"] = "admin"
            flash("Welcome to the GLOW GEMS Admin Atelier.", "success")
            return redirect(url_for("admin_dashboard"))

    return render_template("admin/login.html", demo_admin_email=Config.ADMIN_EMAIL)


@app.route("/admin")
@admin_required
def admin_dashboard():
    active_tab = request.args.get("tab", "products")
    products = repo.list_products(include_hidden=True)
    orders_list = repo.list_all_orders()
    messages = repo.list_messages()
    total_customers = repo.count_users()

    total_revenue = sum(o["total_amount"] for o in orders_list if o["order_status"] != "Cancelled")
    low_stock_count = sum(1 for p in products if p["stock"] <= 3)
    new_messages_count = sum(1 for m in messages if m["status"] == "New")

    return render_template(
        "admin/dashboard.html",
        active_tab=active_tab,
        products=products,
        orders=orders_list,
        messages=messages,
        total_customers=total_customers,
        total_revenue=total_revenue,
        low_stock_count=low_stock_count,
        new_messages_count=new_messages_count,
        order_statuses=ORDER_STATUSES,
        message_statuses=MESSAGE_STATUSES,
        studio_images=STUDIO_IMAGES,
    )


@app.route("/admin/products/add", methods=["POST"])
@admin_required
def admin_add_product():
    data, err = parse_product_form(request.form, request.files)
    if err or not data:
        flash(err or "Could not add product.", "error")
        return redirect(url_for("admin_dashboard", tab="products"))
    product = repo.create_product(data)
    flash(f"Added '{product['name']}' ({product['product_id']}) to the catalogue.", "success")
    return redirect(url_for("admin_dashboard", tab="products"))


@app.route("/admin/products/<product_id>/edit", methods=["POST"])
@admin_required
def admin_edit_product(product_id: str):
    existing = repo.get_product(product_id)
    if not existing:
        flash("Product not found.", "error")
        return redirect(url_for("admin_dashboard", tab="products"))
    data, err = parse_product_form(request.form, request.files, existing_image=existing["image"])
    if err or not data:
        flash(err or "Could not update product.", "error")
        return redirect(url_for("admin_dashboard", tab="products"))
    repo.update_product(product_id, data)
    flash(f"Updated '{data['name']}' successfully.", "success")
    return redirect(url_for("admin_dashboard", tab="products"))


@app.route("/admin/products/<product_id>/stock", methods=["POST"])
@admin_required
def admin_update_stock(product_id: str):
    existing = repo.get_product(product_id)
    if not existing:
        flash("Product not found.", "error")
        return redirect(url_for("admin_dashboard", tab="products"))
    try:
        stock = max(0, int(request.form.get("stock", "0")))
    except ValueError:
        flash("Stock must be a whole number.", "error")
        return redirect(url_for("admin_dashboard", tab="products"))
    repo.update_product(product_id, {"stock": stock})
    flash(f"Stock updated for '{existing['name']}' → {stock} units.", "success")
    return redirect(url_for("admin_dashboard", tab="products"))


@app.route("/admin/products/<product_id>/toggle-visibility", methods=["POST"])
@admin_required
def admin_toggle_visibility(product_id: str):
    existing = repo.get_product(product_id)
    if not existing:
        flash("Product not found.", "error")
        return redirect(url_for("admin_dashboard", tab="products"))
    new_vis = not existing.get("is_visible", True)
    repo.update_product(product_id, {"is_visible": new_vis})
    label = "visible in store" if new_vis else "hidden from customers"
    flash(f"'{existing['name']}' is now {label}.", "success")
    return redirect(url_for("admin_dashboard", tab="products"))


@app.route("/admin/products/<product_id>/delete", methods=["POST"])
@admin_required
def admin_delete_product(product_id: str):
    existing = repo.get_product(product_id)
    if not existing:
        flash("Product not found.", "error")
        return redirect(url_for("admin_dashboard", tab="products"))
    repo.delete_product(product_id)
    flash(f"Deleted '{existing['name']}' from the catalogue.", "info")
    return redirect(url_for("admin_dashboard", tab="products"))


@app.route("/admin/orders/<user_id>/<order_id>/status", methods=["POST"])
@admin_required
def admin_update_order_status(user_id: str, order_id: str):
    status = request.form.get("order_status", "").strip()
    if status not in ORDER_STATUSES:
        flash("Invalid order status.", "error")
        return redirect(url_for("admin_dashboard", tab="orders"))
    order = repo.update_order_status(user_id, order_id, status)
    if not order:
        flash("Order not found.", "error")
    else:
        flash(f"Order {order_id} status updated to '{status}'.", "success")
    return redirect(url_for("admin_dashboard", tab="orders"))


@app.route("/admin/messages/<message_id>/status", methods=["POST"])
@admin_required
def admin_update_message_status(message_id: str):
    status = request.form.get("status", "Reviewed").strip()
    created_at = request.form.get("created_at", "").strip()
    if status not in MESSAGE_STATUSES:
        status = "Reviewed"
    repo.update_message_status(message_id, created_at, status)
    flash(f"Message marked as {status}.", "success")
    return redirect(url_for("admin_dashboard", tab="messages"))


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------
@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403, title="Access Restricted", message="You do not have permission to view this page."), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, title="Jewel Not Found", message="The page or ornament you are looking for could not be found."), 404


@app.errorhandler(500)
def server_error(_e):
    return render_template("error.html", code=500, title="Momentary Interruption", message="Something unexpected happened on our end. Please try again in a moment."), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5005))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    print(f"✨ Starting GLOW GEMS ({repo.backend_name} backend) on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=debug)
