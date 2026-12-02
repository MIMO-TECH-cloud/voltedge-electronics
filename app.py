import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-key")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///voltedge.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    description = db.Column(db.Text, nullable=False)
    price = db.Column(db.Integer, nullable=False)
    image_url = db.Column(db.String(500), default="")
    stock = db.Column(db.Integer, default=0)

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    customer_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=False)
    address = db.Column(db.Text, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(30), default="Pending")
    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")

class OrderItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("order.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    product_name = db.Column(db.String(120), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Integer, nullable=False)

def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login"))
        return view(*args, **kwargs)
    return wrapped

def cart_details():
    cart = session.get("cart", {})
    items, total = [], 0
    for product_id, quantity in cart.items():
        product = db.session.get(Product, int(product_id))
        if product and quantity > 0:
            subtotal = product.price * quantity
            items.append({"product": product, "quantity": quantity, "subtotal": subtotal})
            total += subtotal
    return items, total

@app.context_processor
def inject_cart_count():
    return {"cart_count": sum(session.get("cart", {}).values())}

@app.route("/")
def home():
    featured = Product.query.order_by(Product.id.desc()).limit(4).all()
    return render_template("home.html", featured=featured)

@app.route("/shop")
def shop():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    query = Product.query
    if search:
        query = query.filter(Product.name.ilike(f"%{search}%"))
    if category:
        query = query.filter_by(category=category)
    products = query.order_by(Product.name).all()
    categories = [row[0] for row in db.session.query(Product.category).distinct().all()]
    return render_template("shop.html", products=products, categories=categories,
                           selected_category=category, search=search)

@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        abort(404)
    return render_template("product.html", product=product)

@app.post("/cart/add/<int:product_id>")
def add_to_cart(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        abort(404)
    if product.stock < 1:
        flash("Sorry, this item is currently out of stock.", "error")
        return redirect(request.referrer or url_for("shop"))
    cart = session.get("cart", {})
    key = str(product_id)
    current = cart.get(key, 0)
    if current < product.stock:
        cart[key] = current + 1
        session["cart"] = cart
        flash(f"{product.name} added to your cart.", "success")
    else:
        flash("You have added all available stock to your cart.", "error")
    return redirect(request.referrer or url_for("shop"))

@app.route("/cart")
def cart():
    items, total = cart_details()
    return render_template("cart.html", items=items, total=total)

@app.post("/cart/update")
def update_cart():
    cart = session.get("cart", {})
    for product_id, quantity in request.form.items():
        if product_id.isdigit():
            try:
                quantity = int(quantity)
            except ValueError:
                quantity = 1
            product = db.session.get(Product, int(product_id))
            if quantity <= 0:
                cart.pop(product_id, None)
            elif product:
                cart[product_id] = min(quantity, product.stock)
    session["cart"] = cart
    flash("Your cart has been updated.", "success")
    return redirect(url_for("cart"))

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, total = cart_details()
    if not items:
        flash("Your cart is empty. Add a product before checking out.", "error")
        return redirect(url_for("shop"))
    if request.method == "POST":
        name = request.form.get("customer_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()
        if not all([name, email, phone, address]):
            flash("Please complete all the checkout fields.", "error")
            return render_template("checkout.html", items=items, total=total)
        # Re-check stock before saving the order.
        for item in items:
            if item["quantity"] > item["product"].stock:
                flash(f"Not enough stock for {item['product'].name}. Please update your cart.", "error")
                return redirect(url_for("cart"))
        order = Order(customer_name=name, email=email, phone=phone, address=address, total=total)
        db.session.add(order)
        for item in items:
            product = item["product"]
            product.stock -= item["quantity"]
            db.session.add(OrderItem(order=order, product_id=product.id,
                                     product_name=product.name, quantity=item["quantity"],
                                     unit_price=product.price))
        db.session.commit()
        session["cart"] = {}
        return redirect(url_for("order_success", order_id=order.id))
    return render_template("checkout.html", items=items, total=total)

@app.route("/order-success/<int:order_id>")
def order_success(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        abort(404)
    return render_template("order_success.html", order=order)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        admin_password = os.environ.get("ADMIN_PASSWORD")
        if not admin_password:
            flash("Set the ADMIN_PASSWORD environment variable before using the admin area.", "error")
        elif check_password_hash(generate_password_hash(admin_password), password):
            session["is_admin"] = True
            return redirect(url_for("admin_dashboard"))
        else:
            flash("Incorrect password.", "error")
    return render_template("admin_login.html")

@app.post("/admin/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("home"))

@app.route("/admin")
@admin_required
def admin_dashboard():
    products = Product.query.order_by(Product.name).all()
    orders = Order.query.order_by(Order.id.desc()).all()
    return render_template("admin.html", products=products, orders=orders)

@app.route("/admin/products/new", methods=["GET", "POST"])
@admin_required
def new_product():
    if request.method == "POST":
        try:
            product = Product(
                name=request.form["name"].strip(),
                category=request.form["category"].strip(),
                description=request.form["description"].strip(),
                price=int(request.form["price"]),
                image_url=request.form.get("image_url", "").strip(),
                stock=int(request.form["stock"])
            )
            if not product.name or not product.category or product.price < 0 or product.stock < 0:
                raise ValueError()
            db.session.add(product)
            db.session.commit()
            flash("Product added successfully.", "success")
            return redirect(url_for("admin_dashboard"))
        except (ValueError, KeyError):
            flash("Check the product details and enter valid numbers for price and stock.", "error")
    return render_template("product_form.html")

@app.post("/admin/orders/<int:order_id>/status")
@admin_required
def update_order_status(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        abort(404)
    status = request.form.get("status")
    if status in ["Pending", "Processing", "Shipped", "Completed", "Cancelled"]:
        order.status = status
        db.session.commit()
        flash("Order status updated.", "success")
    return redirect(url_for("admin_dashboard"))

@app.cli.command("init-db")
def init_db():
    """Create tables and add sample products if the catalogue is empty."""
    db.create_all()
    if Product.query.count() == 0:
        samples = [
            Product(name="Nova X Smartphone", category="Phones", description="A sleek everyday smartphone with a bright display, dependable performance and plenty of room for your apps.", price=24999, stock=12, image_url="https://images.unsplash.com/photo-1592750475338-74b7b21085ab?w=900"),
            Product(name="AeroBook 14 Laptop", category="Laptops", description="A lightweight laptop for work, study and everyday tasks. Check the final specifications with the seller before ordering.", price=64999, stock=7, image_url="https://images.unsplash.com/photo-1496181133206-80ce9b88a853?w=900"),
            Product(name="Pulse Wireless Headphones", category="Audio", description="Comfortable wireless headphones for music, calls and travel.", price=5999, stock=18, image_url="https://images.unsplash.com/photo-150t?auto=format"),
            Product(name="SoundBox Bluetooth Speaker", category="Audio", description="A compact speaker for your desk, room or outdoor listening.", price=4499, stock=15, image_url="https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=900"),
            Product(name="Smart Watch Active", category="Wearables", description="A versatile smartwatch for notifications, activity tracking and daily convenience.", price=7999, stock=10, image_url="https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=900"),
            Product(name="4K Smart Television", category="TVs", description="A large-screen smart TV for streaming, films and entertainment.", price=52999, stock=5, image_url="https://images.unsplash.com/photo-1593359677879-a4bb92f829d1?w=900"),
        ]
        # Replace the sample headphone image with a stable image URL.
        samples[2].image_url = "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=900".replace(" ", "")
        db.session.add_all(samples)
        db.session.commit()
    print("Database is ready. Sample products were added if the catalogue was empty.")

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)
