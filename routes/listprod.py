
"""COSC 304 Lab 10: Advanced product search and filtering."""

from decimal import Decimal, InvalidOperation

from flask import Blueprint, current_app, request, url_for

from db import get_connection
from html_utils import escape_html, format_currency, html_page
from scripts.seed_custom_catalog import PRODUCTS

# Only show our custom grocery catalog to shoppers.
CUSTOM_PRODUCT_NAMES = {product[1] for product in PRODUCTS}

bp = Blueprint("listprod", __name__)

SORT_OPTIONS = {
    "name_asc": "p.productName ASC",
    "name_desc": "p.productName DESC",
    "price_asc": "p.productPrice ASC, p.productName ASC",
    "price_desc": "p.productPrice DESC, p.productName ASC",
}


def price_filter(raw_value):
    raw_value = raw_value.strip()

    if not raw_value:
        return None

    try:
        value = Decimal(raw_value)
    except InvalidOperation:
        raise ValueError("Please enter a valid price.")

    if not value.is_finite() or value < 0:
        raise ValueError("Prices cannot be negative.")

    if value > Decimal("99999999.99"):
        raise ValueError("Price is too large.")

    return value


def option(value, label, selected_value):
    selected = " selected" if value == selected_value else ""

    return (
        f'<option value="{escape_html(value)}"{selected}>'
        f'{escape_html(label)}</option>'
    )


@bp.get("/listprod")
def list_products():

    name = request.args.get("productName", "").strip()
    category_id = request.args.get("category", "").strip()
    min_raw = request.args.get("minPrice", "").strip()
    max_raw = request.args.get("maxPrice", "").strip()
    sort = request.args.get("sort", "name_asc")

    if sort not in SORT_OPTIONS:
        sort = "name_asc"

    connection = None

    try:
        min_price = price_filter(min_raw)
        max_price = price_filter(max_raw)

        if (
            min_price is not None
            and max_price is not None
            and min_price > max_price
        ):
            raise ValueError(
                "Minimum price cannot exceed maximum price."
            )

        if category_id and not category_id.isdecimal():
            raise ValueError("Invalid category.")

        connection = get_connection()
        cursor = connection.cursor()

        # Load categories for the dropdown.
        cursor.execute("""
            SELECT categoryId, categoryName
            FROM category
            ORDER BY categoryName
        """)

        categories = cursor.fetchall()

        category_options = option("", "All categories", category_id)

        for category in categories:
            category_options += option(
                str(category.categoryId),
                category.categoryName,
                category_id
            )

        sort_options = ""
        sort_labels = {
            "name_asc": "Name: A to Z",
            "name_desc": "Name: Z to A",
            "price_asc": "Price: Low to High",
            "price_desc": "Price: High to Low",
        }

        for key, label in sort_labels.items():
            sort_options += option(key, label, sort)

        form = f"""
        <h1>Shop Our Products</h1>

        <h2>Advanced Product Search</h2>

        <form method="get" action="/listprod">

            <p>
                <label>Product name</label>
                <input
                    type="search"
                    name="productName"
                    value="{escape_html(name)}"
                    placeholder="Search products">
            </p>

            <p>
                <label>Category</label>
                <select name="category">
                    {category_options}
                </select>
            </p>

            <p>
                <label>Minimum price ($)</label>
                <input
                    type="number"
                    name="minPrice"
                    step="0.01"
                    min="0"
                    value="{escape_html(min_raw)}">
            </p>

            <p>
                <label>Maximum price ($)</label>
                <input
                    type="number"
                    name="maxPrice"
                    step="0.01"
                    min="0"
                    value="{escape_html(max_raw)}">
            </p>

            <p>
                <label>Sort products</label>
                <select name="sort">
                    {sort_options}
                </select>
            </p>

            <button type="submit">Apply Filters</button>

            <a class="button secondary" href="/listprod">
                Clear Filters
            </a>
        </form>
        """

        # Build WHERE clauses using parameterized values.
        conditions = []
        params = []

        if name:
            conditions.append("p.productName LIKE ?")
            params.append(f"%{name}%")

        if category_id:
            conditions.append("p.categoryId = ?")
            params.append(int(category_id))

        if min_price is not None:
            conditions.append("p.productPrice >= ?")
            params.append(min_price)

        if max_price is not None:
            conditions.append("p.productPrice <= ?")
            params.append(max_price)

        where_sql = (
            "WHERE " + " AND ".join(conditions)
            if conditions else ""
        )

        # ORDER BY uses a fixed whitelist, not arbitrary input.
        order_sql = SORT_OPTIONS[sort]

        query = f"""
            SELECT
                p.productId,
                p.productName,
                p.productPrice,
                p.productImageURL,
                c.categoryName
            FROM product AS p
            LEFT JOIN category AS c
                ON p.categoryId = c.categoryId
            {where_sql}
            ORDER BY {order_sql}
        """

        cursor.execute(query, *params)
        products = cursor.fetchall()

        # Hide original Lab 7 sample products from the storefront.
        products = [
        product
        for product in products
        if product.productName in CUSTOM_PRODUCT_NAMES
        ]

        html = form

        html += f"""
        <h2>Results ({len(products)} products)</h2>

        <table>
            <thead>
                <tr>
                    <th>Product ID</th>
                    <th>Image</th>
                    <th>Product Name</th>
                    <th>Category</th>
                    <th>Price</th>
                    <th>Add to Cart</th>
                </tr>
            </thead>
            <tbody>
        """

        for product in products:

            detail_url = url_for(
                "product.product_details",
                id=product.productId
            )

            cart_url = url_for(
                "addcart.add_to_cart",
                id=product.productId,
                name=product.productName,
                price=product.productPrice
            )
            image_url = str(product.productImageURL or "").strip()

            if image_url.startswith("img/"):
                image_url = url_for("static", filename=image_url)

            image_html = (
                f'<img src="{escape_html(image_url)}" '
                f'alt="{escape_html(product.productName)}" '
                'style="width:100px; height:100px; object-fit:contain; border-radius:8px;">'
                if image_url else "No image"
            )
            html += f"""
            <tr>
                <td>{product.productId}</td>
                <td>{image_html}</td>
                <td>
                    <a href="{escape_html(detail_url)}">
                        {escape_html(product.productName)}
                    </a>
                </td>

                <td>
                    {escape_html(product.categoryName or "Other")}
                </td>

                <td>{format_currency(product.productPrice)}</td>

                <td>
                    <a href="{escape_html(cart_url)}">
                        Add to Cart
                    </a>
                </td>
            </tr>
            """

        html += "</tbody></table>"

        if not products:
            html += """
            <p>No products match your selected filters.</p>
            <p>Try another search or clear your filters.</p>
            """

        return html_page("Advanced Product Search", html)

    except ValueError as error:
        return html_page(
            "Invalid Search",
            f"<h1>Invalid Search</h1>"
            f"<p>{escape_html(str(error))}</p>"
            '<p><a href="/listprod">Try Again</a></p>'
        ), 400

    except Exception:
        current_app.logger.exception(
            "Unable to retrieve filtered products"
        )

        return html_page(
            "Product Search Error",
            "<h1>Unable to search products.</h1>"
        ), 500

    finally:
        if connection is not None:
            connection.close()
