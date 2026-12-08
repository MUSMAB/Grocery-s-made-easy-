"""Administrator sales dashboard."""

from flask import Blueprint, current_app, render_template
from auth import admin_required
from db import get_connection

bp = Blueprint("admin", __name__)


@bp.get("/admin")
@admin_required
def admin_report():

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # 1. Retrieve daily sales
        cursor.execute("""
            SELECT
                CAST(orderDate AS DATE) AS salesDate,
                SUM(totalAmount) AS dailyTotal
            FROM ordersummary
            GROUP BY CAST(orderDate AS DATE)
            ORDER BY salesDate ASC
        """)

        sales = cursor.fetchall()

        # 2. Calculate overall sales metrics
        cursor.execute("""
            SELECT
                COALESCE(SUM(totalAmount), 0) AS totalRevenue,
                COUNT(*) AS totalOrders,
                COALESCE(AVG(totalAmount), 0) AS averageOrder,
                COUNT(DISTINCT customerId) AS totalCustomers
            FROM ordersummary
        """)

        metrics = cursor.fetchone()

        # 3. Retrieve bestselling products
        cursor.execute("""
            SELECT TOP 5
                p.productName,
                SUM(op.quantity) AS unitsSold
            FROM orderproduct op
            JOIN product p
                ON op.productId = p.productId
            GROUP BY p.productId, p.productName
            ORDER BY unitsSold DESC, p.productId ASC
        """)

        top_products = cursor.fetchall()

        # 4. Pass database results to the HTML template
        return render_template(
            "admin/dashboard.html",
            metrics=metrics,
            sales=sales,
            top_products=top_products,
            active_page="overview"
        )

    except Exception:

        current_app.logger.exception(
            "Unable to retrieve administrator sales report"
        )

        return "Unable to retrieve sales report.", 500

    finally:
        if connection is not None:
            connection.close()
