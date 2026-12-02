# VoltEdge Electronics

A starter electronics shop built with Python, Flask, SQLAlchemy, SQLite, HTML, Bootstrap and JavaScript.

## Features
- Product catalogue, search and category filtering
- Product detail pages
- Session-based shopping cart
- Checkout and order storage
- Stock reduction when an order is placed
- Password-protected admin area for adding products and updating order status

## Run locally (Windows)
1. Install Python 3.10 or newer.
2. Open this folder in VS Code.
3. Open the terminal in this folder.
4. Create a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```

5. Install dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

6. Set admin credentials in PowerShell:

   ```powershell
   $env:SECRET_KEY="use-a-long-random-secret"
   $env:ADMIN_PASSWORD="choose-a-strong-password"
   ```

7. Initialise the database and sample products:

   ```powershell
   flask --app app init-db
   ```

8. Start the website:

   ```powershell
   python app.py
   ```

9. Visit http://127.0.0.1:5000

## Run locally (Linux / macOS)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
export SECRET_KEY="use-a-long-random-secret"
export ADMIN_PASSWORD="choose-a-strong-password"
flask --app app init-db
python app.py
```

## Admin
Visit `/admin/login` and enter the `ADMIN_PASSWORD` value you set in your environment. Never deploy with a default or shared password.

## Before going live
- Set a strong random `SECRET_KEY` and a unique `ADMIN_PASSWORD` in your hosting provider's environment settings.
- Use PostgreSQL for a production deployment and set `DATABASE_URL`.
- Add CSRF protection, rate limiting, secure cookie settings and proper input validation.
- Configure HTTPS and backups.
- Integrate a real payment provider (for example, Safaricom Daraja) only after testing its sandbox flow.
- Replace sample products, prices and images with accurate stock and product information.
- The checkout currently records an order as Pending; it does not collect or process payment.
- Do not commit `.env`, credentials, customer data or database files to GitHub.
