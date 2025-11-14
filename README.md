<<<<<<< HEAD
# E-commerce Data System (Synthetic)

This project generates realistic synthetic e-commerce data, loads it into a SQLite database, and provides a sample SQL join query for analytics and demos.

## Project Structure
- `data/` — generated CSVs
- `generate_data.py` — creates 5 CSV files using Faker (seeded for reproducibility)
- `load_to_sqlite.py` — creates `ecommerce.db`, loads CSVs, adds indices, validates FKs, prints summary
- `join_query.sql` — joins customers, orders, order_items, products, payments
- `requirements.txt` — Python dependencies

## Schemas (CSV/SQLite)
- `customers.csv`: `id`, `first_name`, `last_name`, `email`, `phone`, `address`, `city`, `state`, `country`, `created_at`
- `products.csv`: `id`, `name`, `category`, `price`, `cost`, `stock`, `created_at`
- `orders.csv`: `id`, `customer_id`, `order_date`, `status`, `shipping_address`, `city`, `state`, `country`
- `order_items.csv`: `id`, `order_id`, `product_id`, `quantity`, `unit_price`, `discount`
- `payments.csv`: `id`, `order_id`, `payment_date`, `amount`, `method`, `status`, `transaction_id`

## Assumptions / Defaults
- Locale `en_US`, currency USD
- Row counts: customers=200, products=100, orders=300, order_items=700, payments=300
- One payment per order
- Date range: last ~18 months; created_at precedes related activity
- Random seed: 42
- Timestamps: ISO-8601

## How to Run (Windows PowerShell)

1. Install dependencies
```powershell
python -m pip install -r requirements.txt
```

2. Generate synthetic data (CSV files in `data/`)
```powershell
python generate_data.py
```
Expected output counts:
- customers: 200
- products: 100
- orders: 300
- order_items: 700
- payments: 300

3. Create and load the SQLite database
```powershell
python load_to_sqlite.py
```
This creates `ecommerce.db` in the project root, prints table row counts, and validates FK integrity.

4. Run the join query (optional)
You can run the query using the `sqlite3` CLI or a DB browser.
- Using PowerShell + sqlite3 (if available in PATH):
```powershell
sqlite3 ecommerce.db ".read join_query.sql"
```

## Push to GitHub (optional)
Initialize a new git repo and push:
```powershell
git init
git add .
git commit -m "E-commerce synthetic data system: generator, loader, join query"
# Create a repo on GitHub first, then set the remote:
# Replace <USER> and <REPO> accordingly

git branch -M main
git remote add origin https://github.com/<USER>/<REPO>.git
git push -u origin main
```

## Notes
- The generator uses weighted distributions for payment methods/statuses to improve realism.
- All joins assume one payment per order as generated.
=======
# Ecom
>>>>>>> 4f1354a3690c5938f7f1a5b8d2d74ba2d981e86d
