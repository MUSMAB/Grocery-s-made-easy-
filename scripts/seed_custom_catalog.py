
"""COSC 304 Lab 10: Mustafa's Food Cart custom grocery catalog.

Adds 16 grocery products, categories, inventory, and SVG images.

Safe to rerun:
- Existing products are not duplicated.
- Existing inventory quantities are not reset.
- Existing customers, orders, and reviews are preserved.
"""

from decimal import Decimal
from html import escape
from pathlib import Path
import re
import sys


# --------------------------------------------------
# PROJECT SETUP
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[1]

# Allow imports from the main project folder.
sys.path.insert(0, str(ROOT))

from db import get_connection


# --------------------------------------------------
# CUSTOM GROCERY PRODUCTS
# --------------------------------------------------

# Each item contains:
# (category, product name, price, description, stock)

PRODUCTS = [
    (
        "Fruits",
        "Fresh Bananas 1 kg",
        "2.49",
        "Fresh ripe bananas, approximately one kilogram.",
        100,
    ),
    (
        "Fruits",
        "Gala Apples 1 kg",
        "4.99",
        "Crisp and sweet Gala apples, one kilogram.",
        80,
    ),
    (
        "Fruits",
        "Fresh Blueberries 170 g",
        "4.49",
        "Fresh blueberries in a 170 gram package.",
        60,
    ),
    (
        "Vegetables",
        "Baby Spinach 142 g",
        "3.99",
        "Washed baby spinach for salads and cooking.",
        55,
    ),
    (
        "Vegetables",
        "Roma Tomatoes 1 kg",
        "4.29",
        "Fresh Roma tomatoes, approximately one kilogram.",
        75,
    ),
    (
        "Vegetables",
        "Mini Cucumbers 6 Pack",
        "4.49",
        "Six fresh mini cucumbers.",
        65,
    ),
    (
        "Dairy",
        "Whole Milk 2 L",
        "5.49",
        "Fresh whole dairy milk, two litres.",
        70,
    ),
    (
        "Dairy",
        "Plain Greek Yogurt 750 g",
        "6.99",
        "Thick plain Greek-style yogurt, 750 grams.",
        50,
    ),
    (
        "Dairy",
        "Large Eggs 12 Pack",
        "5.29",
        "One dozen large chicken eggs.",
        85,
    ),
    (
        "Bakery",
        "Whole Wheat Bread 600 g",
        "3.49",
        "Soft sliced whole wheat bread, 600 grams.",
        90,
    ),
    (
        "Bakery",
        "Plain Bagels 6 Pack",
        "3.99",
        "Six soft plain bagels.",
        65,
    ),
    (
        "Pantry",
        "Basmati Rice 2 kg",
        "9.99",
        "Long-grain basmati rice, two kilograms.",
        110,
    ),
    (
        "Pantry",
        "Red Lentils 900 g",
        "4.49",
        "Dry split red lentils for soups and curries.",
        95,
    ),
    (
        "Pantry",
        "Extra Virgin Olive Oil 500 mL",
        "10.99",
        "Extra virgin olive oil, 500 millilitres.",
        55,
    ),
    (
        "Beverages",
        "Orange Juice 1.54 L",
        "4.99",
        "Orange juice in a 1.54 litre carton.",
        75,
    ),
    (
        "Snacks",
        "Roasted Almonds 250 g",
        "7.49",
        "Crunchy roasted almonds, 250 gram pack.",
        65,
    ),
]


# --------------------------------------------------
# PRODUCT IMAGE COLORS
# --------------------------------------------------

CATEGORY_COLORS = {
    "Fruits": ("#FFF0CB", "#C27B26"),
    "Vegetables": ("#E3F1DF", "#427949"),
    "Dairy": ("#E4EDFA", "#476F9D"),
    "Bakery": ("#F9E9DA", "#A96A39"),
    "Pantry": ("#F2E9D7", "#91713B"),
    "Beverages": ("#E1F1F2", "#39888F"),
    "Snacks": ("#F1E4EC", "#98577D"),
}


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def slugify(text):
    """Convert a product name to a safe filename."""

    result = re.sub(
        r"[^a-z0-9]+",
        "-",
        text.lower()
    )

    return result.strip("-")


def make_artwork(category, name):
    """Create a simple SVG image for a product."""

    filename = slugify(name) + ".svg"

    folder = ROOT / "static" / "img" / "products"

    folder.mkdir(
        parents=True,
        exist_ok=True
    )
    png_filename = slugify(name) + ".png"

    if (folder / png_filename).exists():
        return f"img/products/{png_filename}"
    background, accent = CATEGORY_COLORS[category]

    words = name.split()

    lines = []
    current = ""

    for word in words:

        candidate = (current + " " + word).strip()

        if len(candidate) > 20 and current:
            lines.append(current)
            current = word
        else:
            current = candidate

    if current:
        lines.append(current)

    title_lines = ""

    for index, line in enumerate(lines):

        y = 285 + index * 36

        title_lines += (
            f'<text x="300" y="{y}" '
            'text-anchor="middle" '
            'font-size="28" '
            'font-weight="700" '
            f'fill="{accent}">'
            f'{escape(line)}'
            '</text>'
        )

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="600"
         height="420"
         viewBox="0 0 600 420">

        <rect
            width="600"
            height="420"
            fill="{background}"
        />

        <circle
            cx="300"
            cy="150"
            r="102"
            fill="{accent}"
            opacity="0.13"
        />

        <circle
            cx="300"
            cy="150"
            r="69"
            fill="{accent}"
            opacity="0.22"
        />

        <circle
            cx="300"
            cy="150"
            r="36"
            fill="{accent}"
            opacity="0.42"
        />

        <text
            x="300"
            y="48"
            text-anchor="middle"
            font-family="Arial, sans-serif"
            font-size="18"
            font-weight="700"
            fill="{accent}">
            MUSTAFA'S FOOD CART
        </text>

        <g font-family="Arial, sans-serif">
            {title_lines}
        </g>

        <text
            x="300"
            y="383"
            text-anchor="middle"
            font-family="Arial, sans-serif"
            font-size="18"
            fill="{accent}">
            {escape(category.upper())}
        </text>

    </svg>
    """

    image_path = folder / filename

    image_path.write_text(
        svg,
        encoding="utf-8"
    )

    # Path relative to Flask's static folder.
    return f"img/products/{filename}"


def has_identity(cursor, table, column):
    """Check if SQL Server automatically generates IDs."""

    cursor.execute(
        """
        SELECT COLUMNPROPERTY(
            OBJECT_ID(?),
            ?,
            'IsIdentity'
        )
        """,
        f"{table}",
        column,
    )

    result = cursor.fetchone()

    return result is not None and result[0] == 1


def next_id(cursor, table, column):
    """Get the next ID when a table has no IDENTITY column."""

    # These identifiers are fixed in this script,
    # not accepted from website input.
    cursor.execute(
        f"""
        SELECT ISNULL(MAX({column}), 0) + 1
        FROM {table} WITH (TABLOCKX, HOLDLOCK)
        """
    )

    return int(cursor.fetchone()[0])


# --------------------------------------------------
# CATEGORY CREATION
# --------------------------------------------------

def get_or_create_category(
    cursor,
    category,
    identity
):
    """Return category ID or create a new category."""

    cursor.execute(
        """
        SELECT categoryId
        FROM category
        WHERE categoryName = ?
        """,
        category
    )

    row = cursor.fetchone()

    if row is not None:
        return int(row[0])

    if identity:

        cursor.execute(
            """
            INSERT INTO category (categoryName)
            OUTPUT INSERTED.categoryId
            VALUES (?)
            """,
            category
        )

        return int(cursor.fetchone()[0])

    category_id = next_id(
        cursor,
        "category",
        "categoryId"
    )

    cursor.execute(
        """
        INSERT INTO category (
            categoryId,
            categoryName
        )
        VALUES (?, ?)
        """,
        category_id,
        category
    )

    return category_id


# --------------------------------------------------
# PRODUCT CREATION
# --------------------------------------------------

def create_product(
    cursor,
    name,
    price,
    description,
    category_id,
    image_path,
    identity
):
    """Add a product only if it does not already exist."""

    cursor.execute(
        """
        SELECT productId
        FROM product
        WHERE productName = ?
        """,
        name
    )

    existing = cursor.fetchone()

    if existing is not None:

        print(f"SKIP existing product: {name}")

        return int(existing[0]), False

    if identity:

        cursor.execute(
            """
            INSERT INTO product (
                productName,
                productPrice,
                productImageURL,
                productImage,
                productDesc,
                categoryId
            )
            OUTPUT INSERTED.productId
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            name,
            price,
            image_path,
            b"",
            description,
            category_id
        )

        product_id = int(cursor.fetchone()[0])

    else:

        product_id = next_id(
            cursor,
            "product",
            "productId"
        )

        cursor.execute(
            """
            INSERT INTO product (
                productId,
                productName,
                productPrice,
                productImageURL,
                productImage,
                productDesc,
                categoryId
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            product_id,
            name,
            price,
            image_path,
            b"",
            description,
            category_id
        )

    print(f"ADD product {product_id}: {name}")

    return product_id, True


# --------------------------------------------------
# WAREHOUSE INVENTORY
# --------------------------------------------------

def ensure_inventory(
    cursor,
    product_id,
    quantity,
    price
):
    """Create inventory for Warehouse 1 if missing."""

    cursor.execute(
        """
        SELECT quantity
        FROM productinventory
        WHERE productId = ?
          AND warehouseId = 1
        """,
        product_id
    )

    existing = cursor.fetchone()

    # Preserve existing stock.
    if existing is not None:
        return

    cursor.execute(
        """
        INSERT INTO productinventory (
            productId,
            warehouseId,
            quantity,
            price
        )
        VALUES (?, 1, ?, ?)
        """,
        product_id,
        quantity,
        price
    )


# --------------------------------------------------
# MAIN CATALOG SETUP
# --------------------------------------------------

def main():

    connection = None

    try:

        connection = get_connection()
        connection.autocommit = False

        cursor = connection.cursor()

        # Verify Warehouse 1 exists.
        cursor.execute(
            """
            SELECT COUNT(*)
            FROM warehouse
            WHERE warehouseId = 1
            """
        )

        warehouse_exists = cursor.fetchone()[0]

        if warehouse_exists == 0:
            raise RuntimeError(
                "Warehouse 1 does not exist."
            )

        # Check primary key configurations.
        category_identity = has_identity(
            cursor,
            "category",
            "categoryId"
        )

        product_identity = has_identity(
            cursor,
            "product",
            "productId"
        )

        created_count = 0

        for (
            category,
            name,
            price_text,
            description,
            stock
        ) in PRODUCTS:

            price = Decimal(price_text)

            # Get or create the category.
            category_id = get_or_create_category(
                cursor,
                category,
                category_identity
            )

            # Create artwork for the product.
            image_path = make_artwork(
                category,
                name
            )

            # Get or create the product.
            product_id, created = create_product(
                cursor,
                name,
                price,
                description,
                category_id,
                image_path,
                product_identity
            )

            # Add initial inventory if necessary.
            ensure_inventory(
                cursor,
                product_id,
                stock,
                price
            )

            if created:
                created_count += 1

        # Save all database changes together.
        connection.commit()

        print()
        print("=" * 45)
        print("CUSTOM GROCERY CATALOG COMPLETED")
        print("=" * 45)

        print(
            "New products created:",
            created_count
        )

        print(
            "Products in custom catalog:",
            len(PRODUCTS)
        )

        print(
            "Existing products and inventory preserved."
        )

    except Exception:

        if connection is not None:
            connection.rollback()

        raise

    finally:

        if connection is not None:
            connection.close()


if __name__ == "__main__":
    main()
