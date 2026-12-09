
"""COSC 304 Lab 10: Product reviews and ratings."""

import hmac
import secrets

from flask import (
    Blueprint,
    current_app,
    redirect,
    request,
    session,
    url_for,
)

from db import get_connection
from html_utils import escape_html, html_page

bp = Blueprint("reviews", __name__)


def error_page(message, status=400):
    """Display a helpful error without exposing internal details."""
    html = f"""
    <h1>Product Reviews</h1>
    <p>{escape_html(message)}</p>
    <p><a href="/listprod">Back to Shopping</a></p>
    """
    return html_page("Product Reviews", html), status


def get_product_id():
    """Validate the product ID from the query or submitted form."""
    if request.method == "POST":
        raw_id = request.form.get("productId", "")
    else:
        raw_id = request.args.get("productId", "")

    if not raw_id.isdecimal():
        return None

    product_id = int(raw_id)

    if not 1 <= product_id <= 2147483647:
        return None

    return product_id


def review_token():
    """Create a session-based token to protect the review form."""
    if "review_csrf" not in session:
        session["review_csrf"] = secrets.token_urlsafe(32)

    return session["review_csrf"]


@bp.route("/reviews", methods=["GET", "POST"])
def product_reviews():

    product_id = get_product_id()

    if product_id is None:
        return error_page("Invalid product ID.")

    connection = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        # Check that the product exists.
        cursor.execute("""
            SELECT productName
            FROM product
            WHERE productId = ?
        """, product_id)

        product = cursor.fetchone()

        if product is None:
            return error_page("Product not found.", 404)

        product_name = product[0]

        # -----------------------------------------
        # SUBMIT A PRODUCT REVIEW
        # -----------------------------------------
        if request.method == "POST":

            username = session.get("authenticatedUser")

            if not username:
                return redirect(url_for("login.login_page"))

            submitted_token = request.form.get("csrf_token", "")
            expected_token = session.get("review_csrf", "")

            if (
                not expected_token
                or not hmac.compare_digest(
                    submitted_token, expected_token
                )
            ):
                return error_page(
                    "Invalid form session. Refresh and try again.",
                    403
                )

            rating_text = request.form.get("rating", "")
            comment = request.form.get("comment", "").strip()

            # Validate rating on the server, not just in HTML.
            if rating_text not in ("1", "2", "3", "4", "5"):
                return error_page(
                    "Rating must be between 1 and 5."
                )

            if not 5 <= len(comment) <= 1000:
                return error_page(
                    "Review must contain 5 to 1000 characters."
                )

            # Read the customer from the authenticated username.
            # Never trust a customerId submitted by the browser.
            cursor.execute("""
                SELECT customerId
                FROM customer
                WHERE userid = ?
            """, username)

            customer = cursor.fetchone()

            if customer is None:
                return error_page(
                    "Customer account not found.", 404
                )

            customer_id = customer[0]

            # Only one review per customer per product.
            cursor.execute("""
                SELECT reviewId
                FROM review WITH (UPDLOCK, HOLDLOCK)
                WHERE customerId = ?
                  AND productId = ?
            """, customer_id, product_id)

            if cursor.fetchone() is not None:
                connection.rollback()

                return error_page(
                    "You have already reviewed this product.",
                    409
                )

            # Save the review with a parameterized SQL query.
            cursor.execute("""
                INSERT INTO review (
                    reviewRating,
                    reviewDate,
                    customerId,
                    productId,
                    reviewComment
                )
                VALUES (?, GETDATE(), ?, ?, ?)
            """,
                int(rating_text),
                customer_id,
                product_id,
                comment
            )

            connection.commit()

            # Redirect after POST to prevent browser refresh
            # from resubmitting the review.
            return redirect(
                url_for(
                    "reviews.product_reviews",
                    productId=product_id
                )
            )

        # -----------------------------------------
        # DISPLAY PRODUCT RATINGS
        # -----------------------------------------
        cursor.execute("""
            SELECT
                COUNT(*) AS reviewCount,
                AVG(CAST(reviewRating AS FLOAT)) AS averageRating
            FROM review
            WHERE productId = ?
        """, product_id)

        summary = cursor.fetchone()

        review_count = summary[0]
        average_rating = summary[1]

        html = f"""
        <h1>Reviews for {escape_html(product_name)}</h1>

        <p>
            <a href="{url_for('product.product_details',
                              id=product_id)}">
                Back to Product Details
            </a>
        </p>
        """

        if review_count:
            html += f"""
            <h2>Average Rating: {average_rating:.1f} / 5</h2>
            <p>Based on {review_count} customer reviews.</p>
            """
        else:
            html += """
            <h2>No Ratings Yet</h2>
            <p>Be the first customer to review this product.</p>
            """

        cursor.execute("""
            SELECT
                r.reviewRating,
                r.reviewDate,
                r.reviewComment,
                c.firstName
            FROM review AS r
            INNER JOIN customer AS c
                ON r.customerId = c.customerId
            WHERE r.productId = ?
            ORDER BY r.reviewDate DESC, r.reviewId DESC
        """, product_id)

        rows = cursor.fetchall()

        html += "<h2>Customer Reviews</h2>"

        for row in rows:
            stars = "★" * int(row.reviewRating)
            stars += "☆" * (5 - int(row.reviewRating))

            reviewer = escape_html(row.firstName or "Customer")
            comment = escape_html(row.reviewComment or "")
            date = row.reviewDate.strftime("%Y-%m-%d")

            html += f"""
            <div style="
                border-bottom:1px solid #ddd;
                padding:16px 0;
            ">
                <h3>{reviewer}</h3>

                <p>
                    <strong>{stars}</strong>
                    ({int(row.reviewRating)} / 5)
                </p>

                <p>{comment}</p>

                <small>Reviewed on {date}</small>
            </div>
            """

        # -----------------------------------------
        # WRITE A REVIEW FORM
        # -----------------------------------------
        username = session.get("authenticatedUser")

        if username:
            cursor.execute("""
                SELECT COUNT(*)
                FROM review AS r
                INNER JOIN customer AS c
                    ON r.customerId = c.customerId
                WHERE r.productId = ?
                  AND c.userid = ?
            """, product_id, username)

            already_reviewed = cursor.fetchone()[0] > 0

            if already_reviewed:
                html += """
                <h2>Your Review</h2>
                <p>You have already reviewed this product.</p>
                """
            else:
                token = escape_html(review_token())

                html += f"""
                <h2>Write a Review</h2>

                <form method="POST" action="/reviews">

                    <input
                        type="hidden"
                        name="productId"
                        value="{product_id}">

                    <input
                        type="hidden"
                        name="csrf_token"
                        value="{token}">

                    <p>
                        <label for="rating">Your Rating</label>
                        <select
                            id="rating"
                            name="rating"
                            required>
                            <option value="5">5 - Excellent</option>
                            <option value="4">4 - Good</option>
                            <option value="3">3 - Average</option>
                            <option value="2">2 - Poor</option>
                            <option value="1">1 - Very Poor</option>
                        </select>
                    </p>

                    <p>
                        <label for="comment">Your Review</label>
                        <textarea
                            id="comment"
                            name="comment"
                            rows="5"
                            minlength="5"
                            maxlength="1000"
                            required></textarea>
                    </p>

                    <p>
                        <button type="submit">
                            Submit Review
                        </button>
                    </p>
                </form>
                """
        else:
            html += """
            <h2>Want to write a review?</h2>

            <p>
                <a class="button" href="/login">
                    Log In to Review
                </a>
            </p>
            """

        return html_page(
            f"Reviews - {product_name}",
            html
        )

    except Exception:
        if connection is not None:
            connection.rollback()

        current_app.logger.exception(
            "Unable to process product reviews"
        )

        return html_page(
            "Review Error",
            "<h1>Unable to process product reviews.</h1>"
        ), 500

    finally:
        if connection is not None:
            connection.close()
