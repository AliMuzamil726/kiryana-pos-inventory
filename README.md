# Kiryana POS & Inventory

A point-of-sale (POS) and inventory management web app for a kiryana / general store — built with **Flask + SQLite**.

## What it is

A small, practical billing system for a local kiryana store in Multan, Pakistan. The shopkeeper can search products by name or barcode, build a bill, take cash, give change — and the stock is reduced automatically. The owner can see today's sales at a glance, check what's running low, and look back at any past bill.

## Who it is for

Local kiryana / general stores and other small neighbourhood shops that still bill on paper or in a notebook and want a simple, fast, offline-friendly system — no subscriptions, no complicated setup.

## Features

- **POS billing** — search products by name or barcode, add to bill, change quantities, subtotal, discount, cash received / change calculated live, complete sale
- **Automatic stock reduction** — completing a sale reduces stock; sales are blocked when stock is insufficient or cash is short
- **Product stock management** — list, add, edit and delete products (name, barcode, category, purchase price, sale price, stock quantity)
- **Barcode / name search** — on both the POS and inventory pages, plus a JSON search API (`/api/search?q=`)
- **Daily sales summary** — dashboard shows today's sales total, number of bills, and top-selling products today
- **Low-stock alerts** — items with stock ≤ 10 are highlighted in red, with a dedicated low-stock list page (`/low-stock`)
- **Sales history** — list of past bills with totals, and a detail page for every bill showing its items

## Tech stack

- Python 3 + Flask 3.0.3
- SQLite (Python `sqlite3` standard library — no ORM, no extra dependencies)
- Jinja2 templates + plain CSS and JavaScript (no build step)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:5000> in your browser.

The SQLite database (`kiryana.db`) is created automatically on first run and seeded with ~20 demo products (atta, sugar, rice, oil, tea, biscuits, soap, etc.). The database file is ignored by git (see `.gitignore`).

To run on a different port:

```bash
PORT=5004 python app.py
```

## Screenshots

<!-- Screenshots to be added. -->
<!-- TODO: add screenshots of the dashboard, POS billing, inventory and bill detail pages here. -->

> **Note:** screenshots have not been added yet — run the app and capture the dashboard, POS, inventory and bill pages to fill this section in.

## Project structure

```
kiryana-pos-inventory/
├── app.py                  # Single Flask app (routes, SQLite, seeding)
├── requirements.txt        # Flask==3.0.3
├── .gitignore              # Ignores *.db, .env, __pycache__/, .venv/
├── README.md
├── static/
│   └── style.css           # All styling
└── templates/
    ├── base.html           # Shared layout / navigation
    ├── dashboard.html      # Daily sales summary, top products, low stock
    ├── pos.html            # POS billing (search, cart, discount, cash/change)
    ├── inventory.html      # Product list with search
    ├── product_form.html   # Add / edit product form
    ├── sales.html          # Sales history
    ├── bill_detail.html    # Single bill with items
    └── low_stock.html      # Low-stock list
```

## Author

**Ali Muzamil** — Python / Full-Stack Web Developer, Multan, Pakistan. Building practical web apps for local businesses.
