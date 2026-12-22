# GLOW GEMS — Where Tradition Meets Elegance

A complete, modern, responsive full-stack **South Indian traditional and bridal jewellery e-commerce web application** built with **HTML5, CSS3, JavaScript, Python (Flask)**, and dual storage supporting both **local SQLite development** and production **AWS DynamoDB (via boto3)** hosted on **AWS EC2** with **AWS IAM** role-based access.

> **Academic Demonstration Notice:** All checkout payments run strictly in **Demo Mode**. No real payment gateways or card details are collected.

---

## ✨ Key Features

- **Luxury Heritage Storefront** — Cream, antique 22K gold, royal temple maroon, and white aesthetic with responsive design (mobile, tablet, desktop), smooth hover/reveal animations, and 12 custom studio South Indian jewellery photographs.
- **9 Curated South Indian Categories** — Bridal Jewellery, Temple Jewellery, Gold Jewellery, Antique Jewellery, Necklace Sets, Bangles, Earrings, Mangalsutra, and Bridal Sets.
- **Authentication & User Dashboard** — Secure registration and login with Werkzeug password hashing, HttpOnly SameSite cookies, logout, and a personalized **User Dashboard** displaying saved quiz coupons, style match, recent orders, and wishlist preview.
- **Shopping Cart & Wishlist** — Backend-persisted cart (add, increment/decrement, remove, live INR totals) and wishlist (save, remove, move to cart).
- **Interactive Jewellery Preference Quiz & 10% Coupon** — 5-question style quiz recommending a signature collection and issuing a unique backend-validated `GLOW10-XXXXXX` coupon saved directly under the user's profile (guests who take the quiz automatically receive their coupon upon login/registration!).
- **Demo Checkout & My Orders** — Full shipping address validation (Indian mobile & 6-digit PIN), live stock verification and decrement, single-use coupon redemption, demo order confirmation receipt, and customer order history.
- **Role-Protected Admin Atelier (`/admin`)** — Separate admin login, KPI dashboard, full product CRUD (add/edit/image upload/studio gallery picker/inline stock update/hide-show/delete), customer order status updates, and contact messages inbox.
- **About Us & Contact Us** — Heritage story page and validated contact form saved to the database for admin review.

---

## 📁 Project Structure

```text
glow-gems/
├── app.py                    # Flask application, storefront/user/admin routes & JSON APIs
├── config.py                 # Environment-driven configuration (zero hardcoded secrets)
├── db.py                     # Dual-backend repository: Local SQLite + AWS DynamoDB (boto3)
├── seed_data.py              # 9 categories, 16 sample South Indian ornaments & 5 quiz questions
├── setup_dynamodb.py         # Creates DynamoDB tables + GSI & seeds initial products/admin
├── iam_policy.json           # Least-privilege AWS IAM policy template for EC2 role
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── .gitignore                # Excludes .env, local DB, __pycache__, venv
├── static/
│   ├── css/style.css         # Complete luxury South Indian design system
│   ├── js/main.js            # Cart, wishlist, coupon, quiz, modal & toast interactions
│   └── images/               # 12 studio South Indian bridal jewellery photographs
└── templates/
    ├── base.html             # Header, announcement bar, nav, mobile drawer, footer
    ├── _product_card.html    # Reusable product card component
    ├── index.html            # Home page
    ├── collections.html      # Filterable & searchable collections page
    ├── product_detail.html   # Product details, specs, stock, wishlist, cart
    ├── login.html            # Customer login
    ├── register.html         # Customer registration
    ├── dashboard.html        # User dashboard (profile, saved coupon, orders, wishlist)
    ├── cart.html             # Shopping cart & coupon redemption
    ├── wishlist.html         # Wishlist with move-to-cart
    ├── quiz.html             # 5-question bridal preference quiz
    ├── checkout.html         # Demo checkout form & order summary
    ├── order_confirmation.html # Receipt & demo payment badge
    ├── orders.html           # Customer order history
    ├── about.html            # About GLOW GEMS
    ├── contact.html          # Validated contact form
    ├── error.html            # Custom 403 / 404 / 500 error view
    └── admin/
        ├── login.html        # Dedicated admin login portal
        └── dashboard.html    # Admin Atelier (Products, Orders, Messages)
```

---

## 🚀 Quick Start (Local Development)

No AWS account is required to run and demonstrate the full application locally! The local backend uses SQLite mirroring the exact DynamoDB table/key structure.

### 1. Navigate to the project folder
```bash
cd glow-gems
```

### 2. Create & activate a virtual environment (recommended)
```bash
python3 -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables (optional locally)
```bash
cp .env.example .env
```
By default, `STORAGE_BACKEND=local` is active. You can optionally set a strong `SECRET_KEY` and custom `ADMIN_EMAIL` / `ADMIN_PASSWORD`.

### 5. Run the Flask server
```bash
python3 app.py
```

Open your browser at: **http://127.0.0.1:5005**

### Default Local Demo Admin Account
*(Override anytime via `ADMIN_EMAIL` and `ADMIN_PASSWORD` in `.env`)*
- **Admin Portal:** http://127.0.0.1:5005/admin/login
- **Email:** `admin@glowgems.in`
- **Password:** `GlowAdmin@2026`

*(Customers register their own accounts directly from `/register`.)*

---

## ☁️ Production Setup: AWS DynamoDB, IAM & EC2

GLOW GEMS never hardcodes AWS credentials. When `STORAGE_BACKEND=dynamodb`, `boto3` automatically authenticates using the attached **EC2 IAM Role** (recommended) or standard AWS CLI environment configuration.

### 1. DynamoDB Table Design

| Table Name | Partition Key | Sort Key | Global Secondary Index | Purpose |
| :--- | :--- | :--- | :--- | :--- |
| `glow_gems_users` | `user_id` (S) | — | `email-index` on `email` (S) | Customers, admins, hashed passwords, quiz match |
| `glow_gems_products` | `product_id` (S) | — | — | Jewellery catalogue, INR price, stock, visibility |
| `glow_gems_cart` | `user_id` (S) | `product_id` (S) | — | Per-user shopping cart items & quantities |
| `glow_gems_wishlist` | `user_id` (S) | `product_id` (S) | — | Per-user saved favourites |
| `glow_gems_orders` | `user_id` (S) | `order_id` (S) | — | Customer orders, items snapshot, demo payment status |
| `glow_gems_contact_messages` | `message_id` (S) | `created_at` (S) | — | Customer enquiries from `/contact` |
| `glow_gems_coupons` | `coupon_code` (S) | — | — | Quiz-earned 10% single-use coupons tied to `user_id` |

### 2. Create an IAM Role for EC2 (Least Privilege)
1. Open **AWS IAM Console → Policies → Create Policy → JSON**.
2. Paste the contents of [`iam_policy.json`](iam_policy.json) and replace `YOUR_ACCOUNT_ID` and region (`ap-south-1` if different) with your AWS account ID.
3. Name it `GlowGemsDynamoDBPolicy` and create it.
4. Go to **IAM → Roles → Create Role → AWS Service → EC2**.
5. Attach `GlowGemsDynamoDBPolicy` and name the role `GlowGemsEC2Role`.

### 3. Launch & Configure AWS EC2
1. Launch an **Ubuntu 22.04/24.04 LTS** `t3.micro` / `t2.micro` instance.
2. Under **Advanced Details → IAM instance profile**, select `GlowGemsEC2Role`.
3. Configure the **Security Group**:
   - Allow **SSH (22)** from your IP only.
   - Allow **HTTP (80)** (and **HTTPS (443)** if adding TLS) from `0.0.0.0/0`.
   - Allow **TCP 5000** only if testing without Nginx.
4. SSH into your EC2 instance and set up the app:
```bash
sudo apt update && sudo apt install -y python3-pip python3-venv nginx
cd /var/www/glow-gems
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 4. Configure `.env` for DynamoDB
```bash
cp .env.example .env
nano .env
```
Set:
```env
SECRET_KEY=<generate-via-secrets.token_hex(32)>
STORAGE_BACKEND=dynamodb
AWS_REGION=ap-south-1
DYNAMODB_TABLE_PREFIX=glow_gems_
ADMIN_EMAIL=admin@glowgems.in
ADMIN_PASSWORD=<strong-unique-password>
```
*(Leave `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` completely unset on EC2 so `boto3` uses the IAM Role!)*

### 5. Create Tables & Seed Sample Jewellery
```bash
python3 setup_dynamodb.py
```
This creates all 7 DynamoDB tables in `PAY_PER_REQUEST` (on-demand) billing mode, waits until active, and seeds the 16 South Indian ornaments and admin account.

### 6. Run with Gunicorn
```bash
gunicorn --workers 3 --bind 0.0.0.0:5000 app:app
```
Verify the health check endpoint:
```bash
curl http://127.0.0.1:5000/api/health
```
Expected response:
```json
{"app":"GLOW GEMS","demo_payment_mode":true,"status":"ok","storage_backend":"dynamodb"}
```
For production, proxy port `80` → `127.0.0.1:5000` with Nginx and run Gunicorn under a `systemd` service so it restarts automatically.

---

## 🔒 Security Best Practices Included

- Passwords hashed with `werkzeug.security.generate_password_hash` (salted scrypt/pbkdf2).
- Zero hardcoded AWS keys — uses IAM Role / environment variables via `python-dotenv`.
- Role-based access protection (`@admin_required`) on every `/admin/*` endpoint.
- Ownership checks on cart, wishlist, orders, and quiz coupons (`coupon.user_id == current_user.user_id`).
- Authoritative backend recalculation of cart totals, shipping fees, and 10% coupon discounts at checkout.
- `HttpOnly` and `SameSite=Lax` session cookies, safe redirects, `secure_filename` for uploads, and strict input validation.
- No real payment processing or card collection.
