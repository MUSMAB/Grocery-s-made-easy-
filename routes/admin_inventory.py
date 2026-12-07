"""Administrator warehouse inventory management."""

from flask import (
    Blueprint, render_template, current_app,
    request, redirect, url_for, flash
)
from auth import admin_required
from db import get_connection
from decimal import Decimal, InvalidOperation

bp = Blueprint("admin_inventory", __name__)


@bp.get("/admin/inventory")
@admin_required
def list_inventory():

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # 1. Retrieve search and filter inputs
        q = request.args.get("q", "").strip()
        selected_warehouse = request.args.get("warehouseId", "")

        # 2. Retrieve all warehouses
        cursor.execute("""
            SELECT warehouseId, warehouseName
            FROM warehouse
            ORDER BY warehouseName
        """)

        warehouses = cursor.fetchall()
        # Retrieve available products
        cursor.execute("""
            SELECT productId, productName
            FROM product
            ORDER BY productName
        """)

        products = cursor.fetchall()

        # 3. Base inventory query
        sql = """
            SELECT
                pi.productId,
                pi.warehouseId,
                p.productName,
                w.warehouseName,
                pi.quantity,
                pi.price,
                p.productPrice
            FROM productinventory pi
            JOIN product p
                ON pi.productId = p.productId
            JOIN warehouse w
                ON pi.warehouseId = w.warehouseId
            WHERE 1 = 1
        """

        params = []

        # 4. Search by product name
        if q:
            sql += " AND p.productName LIKE ?"
            params.append(f"%{q}%")

        # 5. Filter by warehouse
        if selected_warehouse:

            if selected_warehouse not in [
                str(w.warehouseId) for w in warehouses
            ]:
                return "Invalid warehouse.", 400

            sql += " AND pi.warehouseId = ?"
            params.append(int(selected_warehouse))

        sql += " ORDER BY w.warehouseName, p.productName"

        cursor.execute(sql, *params)

        inventory = cursor.fetchall()

        # 6. Calculate inventory statistics
        summary = {
            "records": len(inventory),

            "units": sum(
                row.quantity or 0 for row in inventory
            ),

            "low": sum(
                1 for row in inventory
                if 0 < (row.quantity or 0) <= 10
            ),

            "empty": sum(
                1 for row in inventory
                if (row.quantity or 0) == 0
            )
        }

        # 7. Display inventory
        return render_template(
            "admin/inventory.html",
            warehouses=warehouses,
            products=products,
            inventory=inventory,
            summary=summary,
            q=q,
            selected_warehouse=selected_warehouse,
            active_page="inventory",
            preview=False
        )

    except Exception:

        current_app.logger.exception(
            "Unable to retrieve inventory"
        )

        return "Unable to retrieve inventory.", 500

    finally:
        if connection is not None:
            connection.close()


@bp.post("/admin/inventory/update")
@admin_required
def update_inventory():

    connection = None

    try:

        # 1. Retrieve form values
        product_id = int(request.form.get("productId", ""))
        warehouse_id = int(request.form.get("warehouseId", ""))
        quantity = int(request.form.get("quantity", ""))

        # 2. Validate quantity
        if quantity < 0 or quantity > 2147483647:

            flash("Invalid stock quantity.", "error")

            return redirect(
                url_for("admin_inventory.list_inventory")
            )

        # 3. Connect to database
        connection = get_connection()
        cursor = connection.cursor()

        # 4. Update the selected inventory record
        cursor.execute("""
            UPDATE productinventory
            SET quantity = ?
            WHERE productId = ?
              AND warehouseId = ?
        """, quantity, product_id, warehouse_id)

        if cursor.rowcount == 0:

            connection.rollback()

            flash("Inventory record not found.", "error")

        else:

            connection.commit()

            flash(
                "Stock quantity updated successfully.",
                "success"
            )

    except (ValueError, TypeError):

        flash("Enter a valid whole-number quantity.", "error")

    except Exception:

        if connection is not None:
            connection.rollback()

        current_app.logger.exception(
            "Unable to update inventory"
        )

        flash("Unable to update inventory.", "error")

    finally:
        if connection is not None:
            connection.close()

    return redirect(
        url_for("admin_inventory.list_inventory")
    )
@bp.post("/admin/inventory/add")
@admin_required
def add_inventory():

    connection = None

    try:
        product_id = int(request.form.get("productId", ""))
        warehouse_id = int(request.form.get("warehouseId", ""))
        quantity = int(request.form.get("quantity", ""))
        price = Decimal(request.form.get("price", ""))

        # Validate inputs
        if quantity < 0 or quantity > 2147483647:
            flash("Invalid stock quantity.", "error")
            return redirect(url_for("admin_inventory.list_inventory"))

        if not price.is_finite() or price < 0:
            flash("Invalid inventory price.", "error")
            return redirect(url_for("admin_inventory.list_inventory"))

        connection = get_connection()
        cursor = connection.cursor()

        # Check whether this inventory record already exists
        cursor.execute("""
            SELECT COUNT(*)
            FROM productinventory
            WHERE productId = ?
              AND warehouseId = ?
        """, product_id, warehouse_id)

        if cursor.fetchone()[0] > 0:

            flash(
                "This product already exists in this warehouse. "
                "Update its existing quantity instead.",
                "error"
            )

        else:

            cursor.execute("""
                INSERT INTO productinventory (
                    productId,
                    warehouseId,
                    quantity,
                    price
                )
                VALUES (?, ?, ?, ?)
            """, product_id, warehouse_id, quantity, price)

            connection.commit()

            flash("Inventory record added successfully.", "success")

    except (ValueError, TypeError, InvalidOperation):

        flash("Enter valid inventory information.", "error")

    except Exception:

        if connection is not None:
            connection.rollback()

        current_app.logger.exception("Unable to add inventory")

        flash("Unable to add inventory.", "error")

    finally:
        if connection is not None:
            connection.close()

    return redirect(url_for("admin_inventory.list_inventory"))