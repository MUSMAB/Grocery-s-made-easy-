from routes.customer_features import bp as customer_features_bp
from routes.reviews import bp as reviews_bp
"""COSC 304 Lab 7 and Lab 8 Grocery Store."""

import os
from pathlib import Path

from flask import Flask, send_file, render_template
from auth import admin_required
from html_utils import html_page

# ---------------------------------------------
# LAB 7 ROUTES
# ---------------------------------------------

from routes import (
    addcart,
    checkout,
    listorder,
    listprod,
    loaddata,
    order,
    showcart
)

# ---------------------------------------------
# LAB 8 ROUTES
# ---------------------------------------------

from routes.product import bp as product_bp
from routes.display_image import bp as display_image_bp
from routes.login import bp as login_bp
from routes.validate_login import bp as validate_login_bp
from routes.logout import bp as logout_bp
from routes.admin import bp as admin_bp
from routes.admin_products import bp as admin_products_bp
from routes.admin_inventory import bp as admin_inventory_bp
from routes.customer import bp as customer_bp
from routes.ship import bp as ship_bp

from examples import register_examples


# ---------------------------------------------
# CREATE FLASK APPLICATION
# ---------------------------------------------

app = Flask(__name__)

# Flask session secret key
# Use an environment variable in production.
app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "cosc304-local-lab-session-secret"
)


# ---------------------------------------------
# HOME PAGE
# ---------------------------------------------

@app.get("/")
def index():
    return render_template("index.html")

# ---------------------------------------------
# LAB 8: SHIPMENT TEST MENU
# ---------------------------------------------

@app.get("/shipment-tests")
@admin_required
def shipment_tests():

    html = """
    <h1>Shipment Testing</h1>

    <p>Process shipments using Warehouse 1.</p>

    <p>
        Successful shipments permanently reduce inventory.
        Only process orders intended for testing.
    </p>

    <form method="POST" action="/ship">

        <label for="orderId">Order ID:</label>

        <input type="number"
               id="orderId"
               name="orderId"
               min="1"
               required>

        <button type="submit">
            Process Shipment
        </button>

    </form>

    <p>
        <a href="/admin/inventory">View Inventory</a>
    </p>

    <p>
        <a href="/listorder">View Orders</a>
    </p>

    <p>
        <a href="/admin">Back to Dashboard</a>
    </p>
    """

    return html_page("Shipment Tests", html)


# ---------------------------------------------
# REGISTER LAB 7 ROUTES
# ---------------------------------------------

for module in (
    loaddata,
    listorder,
    listprod,
    addcart,
    showcart,
    checkout,
    order
):
    app.register_blueprint(module.bp)


# ---------------------------------------------
# REGISTER LAB 8 ROUTES
# ---------------------------------------------

# Product details and images (10 marks)
app.register_blueprint(product_bp)
app.register_blueprint(display_image_bp)

# Login and administrator sales report (5 marks)
app.register_blueprint(login_bp)
app.register_blueprint(validate_login_bp)
app.register_blueprint(logout_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(admin_products_bp)
app.register_blueprint(admin_inventory_bp)
# Customer information (5 marks)
app.register_blueprint(customer_bp)
app.register_blueprint(customer_features_bp)
app.register_blueprint(reviews_bp)

# Shipment transactions (5 marks)
app.register_blueprint(ship_bp)


# ---------------------------------------------
# EXISTING EXAMPLE ROUTES
# ---------------------------------------------

register_examples(app)


# ---------------------------------------------
# START FLASK APPLICATION
# ---------------------------------------------

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        use_reloader=False
    )