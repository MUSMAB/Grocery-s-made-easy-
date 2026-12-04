"""COSC 304 Lab 8 and Lab 9: Administrator sales dashboard."""

from flask import Blueprint, current_app

from db import get_connection
from html_utils import escape_html, format_currency, html_page
from routes.auth import require_login

bp = Blueprint("admin", __name__)


@bp.get("/admin")
def admin_report():

    # STEP 1: Require login
    redirect_response = require_login()

    if redirect_response is not None:
        return redirect_response

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # STEP 2: Calculate total sales for each day
        cursor.execute("""
            SELECT
                CAST(orderDate AS DATE) AS salesDate,
                SUM(totalAmount) AS dailyTotal
            FROM ordersummary
            GROUP BY CAST(orderDate AS DATE)
            ORDER BY salesDate ASC
        """)

        sales = cursor.fetchall()

        # STEP 3: Calculate overall sales metrics (Lab 9)
        cursor.execute("""
            SELECT
                COALESCE(SUM(totalAmount), 0) AS totalRevenue,
                COUNT(*) AS totalOrders,
                COALESCE(AVG(totalAmount), 0) AS averageOrder,
                COUNT(DISTINCT customerId) AS totalCustomers
            FROM ordersummary
        """)

        metrics = cursor.fetchone()

        # STEP 4: Find top five bestselling products (Lab 9)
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

        # STEP 5: Dashboard styling (Lab 9)
        html = """
        <style>
            .dashboard {
                font-family: Arial, sans-serif;
                max-width: 1100px;
                margin: 20px auto;
            }

            .metrics {
                display: grid;
                grid-template-columns:
                    repeat(auto-fit, minmax(200px, 1fr));
                gap: 20px;
                margin-bottom: 30px;
            }

            .metric-card {
                background: #f0f7f4;
                padding: 25px;
                border-radius: 12px;
                border-left: 5px solid #28785c;
            }

            .metric-card h3 {
                color: #555;
                margin: 0;
                font-size: 16px;
            }

            .metric-card h2 {
                color: #28785c;
                font-size: 30px;
                margin: 10px 0;
            }

            .chart-panel {
                border: 1px solid #dddddd;
                border-radius: 12px;
                padding: 25px;
                margin-bottom: 25px;
            }

            .bar-track {
                background: #e8eeeb;
                border-radius: 5px;
                overflow: hidden;
                margin: 5px 0 15px;
            }

            .bar {
                background: #28785c;
                height: 25px;
                border-radius: 5px;
            }

            .chart-label {
                display: flex;
                justify-content: space-between;
                gap: 10px;
            }
        </style>

        <div class="dashboard">

        <h1>Sales Analytics Dashboard</h1>

        <p>Grocery's Made Easy | Sales Performance Overview</p>
        """

        # STEP 6: Display summary metrics (Lab 9)
        html += f"""
        <div class="metrics">

            <div class="metric-card">
                <h3>Total Revenue</h3>
                <h2>{format_currency(metrics.totalRevenue)}</h2>
            </div>

            <div class="metric-card">
                <h3>Total Orders</h3>
                <h2>{metrics.totalOrders}</h2>
            </div>

            <div class="metric-card">
                <h3>Average Order Value</h3>
                <h2>{format_currency(metrics.averageOrder)}</h2>
            </div>

            <div class="metric-card">
                <h3>Unique Purchasing Customers</h3>
                <h2>{metrics.totalCustomers}</h2>
            </div>

        </div>
        """

        # STEP 7: Bestselling products chart (Lab 9)
        html += """
        <div class="chart-panel">

            <h2>Top 5 Bestselling Products</h2>

            <p>Ranked by total units sold.</p>
        """

        max_units = max(
            (row.unitsSold or 0 for row in top_products),
            default=0
        )

        if not top_products:
            html += "<p>No product sales found.</p>"

        for row in top_products:

            units = row.unitsSold or 0

            percentage = (
                units / max_units * 100
                if max_units > 0 else 0
            )

            percentage = max(0, min(100, percentage))

            html += f"""
            <div class="chart-label">
                <strong>{escape_html(row.productName)}</strong>
                <span>{units} units</span>
            </div>

            <div class="bar-track">
                <div class="bar"
                     style="width: {percentage}%;">
                </div>
            </div>
            """

        html += "</div>"

        # STEP 8: Daily sales chart (Lab 9)
        html += """
        <div class="chart-panel">

            <h2>Daily Sales Performance</h2>

            <p>Revenue generated on each order date.</p>
        """

        max_sales = max(
            (float(row.dailyTotal or 0) for row in sales),
            default=0
        )

        if not sales:
            html += "<p>No daily sales found.</p>"

        for row in sales:

            daily_total = float(row.dailyTotal or 0)

            percentage = (
                daily_total / max_sales * 100
                if max_sales > 0 else 0
            )

            percentage = max(0, min(100, percentage))

            html += f"""
            <div class="chart-label">
                <strong>{escape_html(row.salesDate)}</strong>
                <span>{format_currency(daily_total)}</span>
            </div>

            <div class="bar-track">
                <div class="bar"
                     style="width: {percentage}%;">
                </div>
            </div>
            """

        html += "</div>"

        # STEP 9: Build original daily sales report (Lab 8)
        html += """
        <h2>Administrator Sales Report by Day</h2>

        <p>Total sales grouped by order date.</p>

        <table>
            <thead>
                <tr>
                    <th>Order Date</th>
                    <th>Total Order Amount</th>
                </tr>
            </thead>

            <tbody>
        """

        if not sales:
            html += """
            <tr>
                <td colspan="2">No sales found.</td>
            </tr>
            """

        for row in sales:

            html += f"""
            <tr>
                <td>{escape_html(row.salesDate)}</td>
                <td>{format_currency(row.dailyTotal or 0)}</td>
            </tr>
            """

        html += """
            </tbody>
        </table>

        <p>
            <a href="/">Back to Main Page</a>
        </p>

        <p>
            <a href="/logout">Logout</a>
        </p>

        </div>
        """

        return html_page(
            "Sales Analytics Dashboard",
            html
        )

    except Exception:

        current_app.logger.exception(
            "Unable to retrieve administrator sales report"
        )

        return html_page(
            "Sales Report Error",
            "<h1>Unable to retrieve sales report.</h1>"
        ), 500

    finally:
        if connection is not None:
            connection.close()