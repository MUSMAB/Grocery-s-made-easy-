
"""COSC 304: Display/search products and provide cart links."""

from flask import Blueprint, request, current_app, url_for

from db import get_connection
from html_utils import escape_html, format_currency, html_page

bp = Blueprint("listprod", __name__)


@bp.get("/listprod")
def list_products():

    # Get product search term from the URL
    name = request.args.get("productName", "")

    # Search form
    form = (
        "<h1>Search for the products you want to buy:</h1>"
        '<form method="get" action="/listprod">'
        f'<input type="text" name="productName" '
        f'size="50" value="{escape_html(name)}">'
        '<input type="submit" value="Submit"> '
        '<input type="reset" value="Reset"> '
        '(Leave blank for all products)'
        '</form>'
    )

    connection = None

    try:
        # STEP 1: Connect to SQL Server
        connection = get_connection()
        cursor = connection.cursor()

        # STEP 2: Search using a parameterized SQL query
        if name.strip():

            cursor.execute("""
                SELECT
                    productId,
                    productName,
                    productPrice
                FROM product
                WHERE productName LIKE ?
                ORDER BY productName
            """, f"%{name.strip()}%")

        else:

            cursor.execute("""
                SELECT
                    productId,
                    productName,
                    productPrice
                FROM product
                ORDER BY productName
            """)

<<<<<<< Updated upstream
=======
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
>>>>>>> Stashed changes
        products = cursor.fetchall()

        # STEP 3: Build product table
        html = """
        <table>
            <thead>
                <tr>
                    <th>Product ID</th>
                    <th>Image</th>
                    <th>Product Name</th>
                    <th>Price</th>
                    <th>Add to Cart</th>
                </tr>
            </thead>
            <tbody>
        """

        # STEP 4: Display every returned product
        for product in products:

            # Add to Cart link
            cart_url = url_for(
                "addcart.add_to_cart",
                id=product.productId,
                name=product.productName,
                price=product.productPrice
            )
            image_url = str(product.productImageURL or "").strip()

<<<<<<< Updated upstream
            # Lab 8: Product detail link
            # Correct function name is product_details
            detail_url = url_for(
                "product.product_details",
                id=product.productId
            )

=======
            if image_url.startswith("img/"):
                image_url = url_for("static", filename=image_url)

            image_html = (
                f'<img src="{escape_html(image_url)}" '
                f'alt="{escape_html(product.productName)}" '
                'style="width:100px; height:100px; object-fit:contain; border-radius:8px;">'
                if image_url else "No image"
            )
>>>>>>> Stashed changes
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
                    {format_currency(product.productPrice)}
                </td>

                <td>
                    <a href="{escape_html(cart_url)}">
                        Add to Cart
                    </a>
                </td>
            </tr>
            """

        html += """
            </tbody>
        </table>
        """

        # Display message if no matching products
        if not products:
            html += "<p>No matching products found.</p>"

        return html_page(
            "Product Search",
            form + html
        )

    except Exception:

        current_app.logger.exception(
            "Unable to list products"
        )

        return html_page(
            "Product Search Error",
            form + "<p>Unable to search products.</p>"
        ), 500

    finally:
        if connection is not None:
            connection.close()

