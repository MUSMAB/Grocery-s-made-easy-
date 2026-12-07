"""Administrator product management."""
from flask import (
    Blueprint, render_template, current_app,
    request, redirect, url_for, flash
)
from decimal import Decimal, InvalidOperation
from auth import admin_required
from db import get_connection

bp = Blueprint("admin_products", __name__)


@bp.get("/admin/products")
@admin_required
def list_products():

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                p.productId,
                p.productName,
                p.productPrice,
                p.productDesc,
                p.productImageURL,
                p.categoryId,
                c.categoryName
            FROM product p
            LEFT JOIN category c
                ON p.categoryId = c.categoryId
            ORDER BY p.productId
        """)

        products = cursor.fetchall()

        return render_template(
            "admin/products.html",
            products=products,
            active_page="products"
        )

    except Exception:
        current_app.logger.exception(
            "Unable to retrieve products"
        )

        return "Unable to retrieve products.", 500

    finally:
        if connection is not None:
            connection.close()

@bp.route("/admin/products/add", methods=["GET", "POST"])
@admin_required
def add_product():

    connection = None
    error = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Retrieve available categories
        cursor.execute("""
            SELECT categoryId, categoryName
            FROM category
            ORDER BY categoryName
        """)

        categories = cursor.fetchall()

        if request.method == "POST":

            name = request.form.get("productName", "").strip()
            price = request.form.get("productPrice", "").strip()
            description = request.form.get("productDesc", "").strip()
            image_url = request.form.get("productImageURL", "").strip()
            category = request.form.get("categoryId", "")

            # Validate form inputs
            try:
                price = Decimal(price)

                if not price.is_finite() or price <= 0:
                    error = "Price must be greater than zero."

            except InvalidOperation:
                error = "Enter a valid price."

            if not name:
                error = "Product name is required."

            if category not in [
                str(row.categoryId) for row in categories
            ]:
                error = "Select a valid category."

            # Insert product into the database
            if error is None:

                cursor.execute("""
                    INSERT INTO product (
                        productName,
                        productPrice,
                        productDesc,
                        productImageURL,
                        categoryId
                    )
                    VALUES (?, ?, ?, ?, ?)
                """,
                    name,
                    price,
                    description,
                    image_url,
                    int(category)
                )

                connection.commit()

                return redirect(
                    url_for("admin_products.list_products")
                )

        return render_template(
            "admin/product_form.html",
            categories=categories,
            product=None,
            error=error,
            mode="add",
            active_page="products"
        )

    except Exception:

        if connection is not None:
            connection.rollback()

        current_app.logger.exception(
            "Unable to add product"
        )

        return "Unable to add product.", 500

    finally:
        if connection is not None:
            connection.close()
@bp.route("/admin/products/edit/<int:product_id>",
          methods=["GET", "POST"])
@admin_required
def edit_product(product_id):

    connection = None
    error = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Retrieve the selected product
        cursor.execute("""
            SELECT productId, productName, productPrice,
                   productDesc, productImageURL, categoryId
            FROM product
            WHERE productId = ?
        """, product_id)

        product = cursor.fetchone()

        if product is None:
            return "Product not found.", 404

        # Retrieve available categories
        cursor.execute("""
            SELECT categoryId, categoryName
            FROM category
            ORDER BY categoryName
        """)

        categories = cursor.fetchall()

        if request.method == "POST":

            name = request.form.get("productName", "").strip()
            price = request.form.get("productPrice", "").strip()
            description = request.form.get("productDesc", "").strip()
            image_url = request.form.get("productImageURL", "").strip()
            category = request.form.get("categoryId", "")

            # Validate inputs
            try:
                price = Decimal(price)

                if not price.is_finite() or price <= 0:
                    error = "Price must be greater than zero."

            except InvalidOperation:
                error = "Enter a valid price."

            if not name:
                error = "Product name is required."

            if category not in [
                str(row.categoryId) for row in categories
            ]:
                error = "Select a valid category."

            # Update the existing product
            if error is None:

                cursor.execute("""
                    UPDATE product
                    SET productName = ?,
                        productPrice = ?,
                        productDesc = ?,
                        productImageURL = ?,
                        categoryId = ?
                    WHERE productId = ?
                """,
                    name,
                    price,
                    description,
                    image_url,
                    int(category),
                    product_id
                )

                connection.commit()

                return redirect(
                    url_for("admin_products.list_products")
                )

        return render_template(
            "admin/product_form.html",
            categories=categories,
            product=product,
            error=error,
            mode="edit",
            active_page="products"
        )

    except Exception:

        if connection is not None:
            connection.rollback()

        current_app.logger.exception(
            "Unable to edit product"
        )

        return "Unable to edit product.", 500

    finally:
        if connection is not None:
            connection.close()
@bp.post("/admin/products/delete/<int:product_id>")
@admin_required
def delete_product(product_id):

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Check whether the product exists
        cursor.execute("""
            SELECT productName
            FROM product
            WHERE productId = ?
        """, product_id)

        product = cursor.fetchone()

        if product is None:
            flash("Product not found.", "error")

            return redirect(
                url_for("admin_products.list_products")
            )

        # Check all dependent tables
        dependent_tables = [
            "orderproduct",
            "incart",
            "productinventory",
            "review"
        ]

        for table in dependent_tables:

            cursor.execute(f"""
                SELECT COUNT(*)
                FROM {table}
                WHERE productId = ?
            """, product_id)

            count = cursor.fetchone()[0]

            if count > 0:

                flash(
                    f"Cannot delete this product because "
                    f"it is referenced in {table}.",
                    "error"
                )

                return redirect(
                    url_for("admin_products.list_products")
                )

        # Delete the product
        cursor.execute("""
            DELETE FROM product
            WHERE productId = ?
        """, product_id)

        connection.commit()

        flash("Product deleted successfully.", "success")

        return redirect(
            url_for("admin_products.list_products")
        )

    except Exception:

        if connection is not None:
            connection.rollback()

        current_app.logger.exception(
            "Unable to delete product"
        )

        flash("Unable to delete product.", "error")

        return redirect(
            url_for("admin_products.list_products")
        )

    finally:
        if connection is not None:
            connection.close()