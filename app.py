"""Kiryana POS & Inventory — Flask + SQLite.

A point-of-sale and stock-management app for a fictional demo kiryana
(general) store in Multan, Pakistan. Single-file Flask app using only
the sqlite3 standard library for storage. No secrets or API keys.
"""
import os
import sqlite3
from datetime import date

from flask import Flask, g, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "kiryana.db")
LOW_STOCK_THRESHOLD = 10


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


SEED_PRODUCTS = [
    # (name, barcode, category, purchase_price, sale_price, stock_qty)
    ("Atta (Flour) 10kg", "1001", "Grocery", 950.00, 1050.00, 45),
    ("Sugar 1kg", "1002", "Grocery", 165.00, 180.00, 60),
    ("Basmati Rice 1kg", "1003", "Grocery", 280.00, 320.00, 40),
    ("Cooking Oil 1L", "1004", "Grocery", 520.00, 580.00, 35),
    ("Ghee 1kg", "1005", "Grocery", 620.00, 690.00, 25),
    ("Tea (Patti) 250g", "1006", "Grocery", 340.00, 380.00, 50),
    ("Milk Powder 400g", "1007", "Dairy", 780.00, 850.00, 20),
    ("Biscuits (Chocolate)", "1008", "Snacks", 45.00, 55.00, 80),
    ("Biscuits (Plain)", "1009", "Snacks", 35.00, 45.00, 90),
    ("Soap (Bath)", "1010", "Personal Care", 85.00, 100.00, 70),
    ("Shampoo 200ml", "1011", "Personal Care", 280.00, 320.00, 30),
    ("Toothpaste", "1012", "Personal Care", 140.00, 165.00, 55),
    ("Detergent Powder 1kg", "1013", "Household", 240.00, 275.00, 40),
    ("Dishwash Bar", "1014", "Household", 55.00, 70.00, 65),
    ("Eggs (Dozen)", "1015", "Dairy", 300.00, 340.00, 30),
    ("Salt 1kg", "1016", "Grocery", 45.00, 55.00, 100),
    ("Red Lentils (Masoor Dal) 1kg", "1017", "Grocery", 260.00, 295.00, 35),
    ("Chickpeas 1kg", "1018", "Grocery", 290.00, 325.00, 28),
    ("Cold Drink 1.5L", "1019", "Beverages", 170.00, 195.00, 48),
    ("Mineral Water 1.5L", "1020", "Beverages", 85.00, 100.00, 60),
]


def init_db():
    db = sqlite3.connect(DB_PATH)
    db.executescript(
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            barcode TEXT NOT NULL UNIQUE,
            category TEXT NOT NULL DEFAULT 'Grocery',
            purchase_price REAL NOT NULL DEFAULT 0,
            sale_price REAL NOT NULL DEFAULT 0,
            stock_qty INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_no TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            subtotal REAL NOT NULL DEFAULT 0,
            discount REAL NOT NULL DEFAULT 0,
            total REAL NOT NULL DEFAULT 0,
            cash_received REAL NOT NULL DEFAULT 0,
            change_amount REAL NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id INTEGER NOT NULL REFERENCES sales(id),
            product_id INTEGER REFERENCES products(id),
            product_name TEXT NOT NULL,
            qty INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            line_total REAL NOT NULL
        );
        """
    )
    count = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        db.executemany(
            "INSERT INTO products (name, barcode, category, purchase_price,"
            " sale_price, stock_qty) VALUES (?, ?, ?, ?, ?, ?)",
            SEED_PRODUCTS,
        )
    db.commit()
    db.close()


def today_str():
    return date.today().isoformat()


@app.route("/")
def dashboard():
    db = get_db()
    today = today_str()
    row = db.execute(
        "SELECT COALESCE(SUM(total), 0) AS total, COUNT(*) AS bills"
        " FROM sales WHERE date(created_at) = ?",
        (today,),
    ).fetchone()
    top = db.execute(
        "SELECT si.product_name, SUM(si.qty) AS qty,"
        " SUM(si.line_total) AS amount FROM sale_items si"
        " JOIN sales s ON s.id = si.sale_id"
        " WHERE date(s.created_at) = ?"
        " GROUP BY si.product_name ORDER BY qty DESC LIMIT 5",
        (today,),
    ).fetchall()
    low = db.execute(
        "SELECT * FROM products WHERE stock_qty <= ? ORDER BY stock_qty ASC",
        (LOW_STOCK_THRESHOLD,),
    ).fetchall()
    recent = db.execute(
        "SELECT * FROM sales ORDER BY id DESC LIMIT 10"
    ).fetchall()
    return render_template(
        "dashboard.html",
        today_total=row["total"],
        today_bills=row["bills"],
        top_products=top,
        low_stock=low,
        recent_sales=recent,
        threshold=LOW_STOCK_THRESHOLD,
        today=today,
    )


@app.route("/pos")
def pos():
    db = get_db()
    q = (request.args.get("q") or "").strip()
    if q:
        products = db.execute(
            "SELECT * FROM products WHERE name LIKE ? OR barcode LIKE ?"
            " ORDER BY name",
            (f"%{q}%", f"%{q}%"),
        ).fetchall()
    else:
        products = db.execute("SELECT * FROM products ORDER BY name").fetchall()
    return render_template("pos.html", products=products, q=q)


@app.route("/api/search")
def api_search():
    db = get_db()
    q = (request.args.get("q") or "").strip()
    if not q:
        rows = db.execute("SELECT * FROM products ORDER BY name LIMIT 20").fetchall()
    else:
        rows = db.execute(
            "SELECT * FROM products WHERE name LIKE ? OR barcode LIKE ?"
            " ORDER BY name LIMIT 20",
            (f"%{q}%", f"%{q}%"),
        ).fetchall()
    return jsonify([dict(r) for r in rows])


@app.route("/api/complete-sale", methods=["POST"])
def complete_sale():
    data = request.get_json(force=True, silent=True) or {}
    items = data.get("items") or []
    if not items:
        return jsonify({"error": "Bill is empty."}), 400
    try:
        discount = float(data.get("discount") or 0)
        cash_received = float(data.get("cash_received") or 0)
    except (TypeError, ValueError):
        return jsonify({"error": "Discount / cash must be numbers."}), 400
    if discount < 0 or cash_received < 0:
        return jsonify({"error": "Discount / cash cannot be negative."}), 400

    db = get_db()
    subtotal = 0.0
    lines = []
    for item in items:
        try:
            product_id = int(item["product_id"])
            qty = int(item["qty"])
        except (KeyError, TypeError, ValueError):
            return jsonify({"error": "Invalid bill item."}), 400
        if qty <= 0:
            return jsonify({"error": "Quantity must be at least 1."}), 400
        product = db.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if product is None:
            return jsonify({"error": f"Product {product_id} not found."}), 400
        if product["stock_qty"] < qty:
            return jsonify(
                {"error": f"Not enough stock for {product['name']}"
                          f" (only {product['stock_qty']} left)."}
            ), 400
        line_total = product["sale_price"] * qty
        subtotal += line_total
        lines.append((product, qty, line_total))

    total = max(subtotal - discount, 0.0)
    if cash_received < total:
        return jsonify(
            {"error": f"Cash received (Rs {cash_received:.2f}) is less than"
                      f" total (Rs {total:.2f})."}
        ), 400
    change = cash_received - total

    # Bill number: KRY-YYYYMMDD-#### based on today's count.
    today = today_str()
    count_today = db.execute(
        "SELECT COUNT(*) FROM sales WHERE date(created_at) = ?", (today,)
    ).fetchone()[0]
    bill_no = f"KRY-{today.replace('-', '')}-{count_today + 1:04d}"
    created_at = __import__("datetime").datetime.now().isoformat(timespec="seconds")
    cur = db.execute(
        "INSERT INTO sales (bill_no, created_at, subtotal, discount, total,"
        " cash_received, change_amount) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (bill_no, created_at, subtotal, discount, total, cash_received, change),
    )
    sale_id = cur.lastrowid
    for product, qty, line_total in lines:
        db.execute(
            "INSERT INTO sale_items (sale_id, product_id, product_name, qty,"
            " unit_price, line_total) VALUES (?, ?, ?, ?, ?, ?)",
            (sale_id, product["id"], product["name"], qty,
             product["sale_price"], line_total),
        )
        db.execute(
            "UPDATE products SET stock_qty = stock_qty - ? WHERE id = ?",
            (qty, product["id"]),
        )
    db.commit()
    return jsonify({"sale_id": sale_id, "bill_no": bill_no, "total": total,
                    "change": change})


@app.route("/inventory")
def inventory():
    db = get_db()
    q = (request.args.get("q") or "").strip()
    if q:
        products = db.execute(
            "SELECT * FROM products WHERE name LIKE ? OR barcode LIKE ?"
            " OR category LIKE ? ORDER BY name",
            (f"%{q}%", f"%{q}%", f"%{q}%"),
        ).fetchall()
    else:
        products = db.execute("SELECT * FROM products ORDER BY name").fetchall()
    return render_template(
        "inventory.html", products=products, q=q,
        threshold=LOW_STOCK_THRESHOLD,
    )


@app.route("/products/add", methods=["GET", "POST"])
def add_product():
    if request.method == "POST":
        db = get_db()
        name = request.form["name"].strip()
        barcode = request.form["barcode"].strip()
        category = request.form.get("category", "Grocery").strip() or "Grocery"
        try:
            purchase = float(request.form.get("purchase_price") or 0)
            sale = float(request.form.get("sale_price") or 0)
            stock = int(request.form.get("stock_qty") or 0)
        except ValueError:
            return render_template("product_form.html", product=None,
                                   error="Prices and stock must be numbers."), 400
        if not name or not barcode:
            return render_template("product_form.html", product=None,
                                   error="Name and barcode are required."), 400
        try:
            db.execute(
                "INSERT INTO products (name, barcode, category, purchase_price,"
                " sale_price, stock_qty) VALUES (?, ?, ?, ?, ?, ?)",
                (name, barcode, category, purchase, sale, stock),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return render_template("product_form.html", product=None,
                                   error=f"Barcode {barcode} already exists."), 400
        return redirect(url_for("inventory"))
    return render_template("product_form.html", product=None, error=None)


@app.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
def edit_product(product_id):
    db = get_db()
    product = db.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if product is None:
        return "Product not found.", 404
    if request.method == "POST":
        name = request.form["name"].strip()
        barcode = request.form["barcode"].strip()
        category = request.form.get("category", "Grocery").strip() or "Grocery"
        try:
            purchase = float(request.form.get("purchase_price") or 0)
            sale = float(request.form.get("sale_price") or 0)
            stock = int(request.form.get("stock_qty") or 0)
        except ValueError:
            return render_template("product_form.html", product=product,
                                   error="Prices and stock must be numbers."), 400
        if not name or not barcode:
            return render_template("product_form.html", product=product,
                                   error="Name and barcode are required."), 400
        try:
            db.execute(
                "UPDATE products SET name=?, barcode=?, category=?,"
                " purchase_price=?, sale_price=?, stock_qty=? WHERE id=?",
                (name, barcode, category, purchase, sale, stock, product_id),
            )
            db.commit()
        except sqlite3.IntegrityError:
            return render_template("product_form.html", product=product,
                                   error=f"Barcode {barcode} already exists."), 400
        return redirect(url_for("inventory"))
    return render_template("product_form.html", product=product, error=None)


@app.route("/products/<int:product_id>/delete", methods=["POST"])
def delete_product(product_id):
    db = get_db()
    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    return redirect(url_for("inventory"))


@app.route("/sales")
def sales():
    db = get_db()
    rows = db.execute("SELECT * FROM sales ORDER BY id DESC").fetchall()
    return render_template("sales.html", sales=rows)


@app.route("/sales/<int:sale_id>")
def bill_detail(sale_id):
    db = get_db()
    sale = db.execute(
        "SELECT * FROM sales WHERE id = ?", (sale_id,)
    ).fetchone()
    if sale is None:
        return "Bill not found.", 404
    items = db.execute(
        "SELECT * FROM sale_items WHERE sale_id = ? ORDER BY id", (sale_id,)
    ).fetchall()
    return render_template("bill_detail.html", sale=sale, items=items)


@app.route("/low-stock")
def low_stock():
    db = get_db()
    products = db.execute(
        "SELECT * FROM products WHERE stock_qty <= ? ORDER BY stock_qty ASC",
        (LOW_STOCK_THRESHOLD,),
    ).fetchall()
    return render_template(
        "low_stock.html", products=products, threshold=LOW_STOCK_THRESHOLD,
    )


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port)
