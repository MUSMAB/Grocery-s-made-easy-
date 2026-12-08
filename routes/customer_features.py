
"""COSC 304 Lab 10: Customer registration and account editing."""

import re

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
from routes.auth import require_login


bp = Blueprint("customer_features", __name__)


# Fields stored in the existing customer table.
CUSTOMER_FIELDS = [
    ("firstName", "First Name", 40),
    ("lastName", "Last Name", 40),
    ("email", "Email", 50),
    ("phonenum", "Phone Number", 20),
    ("address", "Address", 50),
    ("city", "City", 40),
    ("state", "Province / State", 20),
    ("postalCode", "Postal Code", 20),
    ("country", "Country", 40),
]


def get_customer_details():
    """Read customer details from the form."""
    return {
        name: request.form.get(name, "").strip()
        for name, label, limit in CUSTOMER_FIELDS
    }


def validate_details(details):
    """Validate customer information."""

    for name, label, limit in CUSTOMER_FIELDS:
        value = details.get(name, "")

        if not value:
            return f"{label} is required."

        if len(value) > limit:
            return f"{label} cannot exceed {limit} characters."

    email = details["email"]

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return "Please enter a valid email address."

    return None


def render_customer_form(
    title,
    details=None,
    error="",
    editing=False
):
    """Display registration or account editing form."""

    details = details or {}

    action = "/edit-account" if editing else "/register"

    inputs = ""

    for name, label, limit in CUSTOMER_FIELDS:
        value = escape_html(str(details.get(name) or ""))
        input_type = "email" if name == "email" else "text"

        inputs += f"""
        <p>
            <label for="{name}">{label}</label><br>
            <input
                type="{input_type}"
                id="{name}"
                name="{name}"
                value="{value}"
                maxlength="{limit}"
                required>
        </p>
        """

    registration_fields = ""

    if not editing:
        username = escape_html(
            str(details.get("userid") or "")
        )

        registration_fields = f"""
        <p>
            <label for="userid">Username</label><br>
            <input
                type="text"
                id="userid"
                name="userid"
                value="{username}"
                maxlength="20"
                autocomplete="username"
                required>
        </p>

        <p>
            <label for="password">Password</label><br>
            <input
                type="password"
                id="password"
                name="password"
                minlength="8"
                maxlength="30"
                autocomplete="new-password"
                required>
        </p>

        <p>
            <label for="confirmPassword">
                Confirm Password
            </label><br>
            <input
                type="password"
                id="confirmPassword"
                name="confirmPassword"
                minlength="8"
                maxlength="30"
                autocomplete="new-password"
                required>
        </p>
        """

    error_html = ""

    if error:
        error_html = (
            '<p style="color:red;">'
            + escape_html(error)
            + "</p>"
        )

    button = "Save Changes" if editing else "Create Account"

    html = f"""
    <h1>{escape_html(title)}</h1>

    {error_html}

    <form method="POST" action="{action}">

        {registration_fields}

        {inputs}

        <button type="submit">{button}</button>

    </form>

    <p>
        <a href="/login">Login</a>
        |
        <a href="/customer">My Account</a>
        |
        <a href="/">Home</a>
    </p>
    """

    return html_page(title, html)


# --------------------------------------------------
# REGISTER ACCOUNT
# --------------------------------------------------

@bp.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return render_customer_form("Create Your Account")

    username = request.form.get("userid", "").strip()
    password = request.form.get("password", "")
    confirm_password = request.form.get(
        "confirmPassword", ""
    )

    details = get_customer_details()
    form_values = {**details, "userid": username}

    error = validate_details(details)

    if not re.fullmatch(r"[A-Za-z0-9_]{3,20}", username):
        error = (
            "Username must contain 3-20 letters, "
            "numbers, or underscores."
        )

    elif not 8 <= len(password) <= 30:
        error = "Password must contain 8-30 characters."

    elif password != confirm_password:
        error = "Passwords do not match."

    if error:
        return render_customer_form(
            "Create Your Account",
            form_values,
            error
        ), 400

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        # Check whether the username is already taken.
        cursor.execute("""
            SELECT customerId
            FROM customer WITH (UPDLOCK, HOLDLOCK)
            WHERE userid = ?
        """, username)

        if cursor.fetchone() is not None:
            conn.rollback()

            return render_customer_form(
                "Create Your Account",
                form_values,
                "That username already exists."
            ), 409

        # Always register as a normal customer.
        # isAdmin = 0 prevents public admin registration.
        cursor.execute("""
            INSERT INTO customer (
                firstName,
                lastName,
                email,
                phonenum,
                address,
                city,
                state,
                postalCode,
                country,
                userid,
                password,
                isAdmin
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
        """,
            details["firstName"],
            details["lastName"],
            details["email"],
            details["phonenum"],
            details["address"],
            details["city"],
            details["state"],
            details["postalCode"],
            details["country"],
            username,
            password
        )

        conn.commit()

        return html_page(
            "Registration Successful",
            """
            <h1>Account Created Successfully!</h1>

            <p>
                Welcome to Mustafa's Food Cart!
                Your customer account has been created.
            </p>

            <p>
                <a class="button" href="/login">
                    Log In
                </a>
            </p>
            """
        )

    except Exception:
        if conn is not None:
            conn.rollback()

        current_app.logger.exception(
            "Customer registration failed"
        )

        return html_page(
            "Registration Error",
            """
            <h1>Registration Failed</h1>
            <p>Unable to create account. Please try again.</p>
            <p><a href="/register">Back to Registration</a></p>
            """
        ), 500

    finally:
        if conn is not None:
            conn.close()


# --------------------------------------------------
# EDIT ACCOUNT
# --------------------------------------------------

@bp.route("/edit-account", methods=["GET", "POST"])
def edit_account():

    login_redirect = require_login()

    if login_redirect is not None:
        return login_redirect

    # Identity is taken from the login session,
    # never from a user-supplied URL parameter.
    username = session["authenticatedUser"]

    conn = None

    try:
        conn = get_connection()
        cursor = conn.cursor()

        if request.method == "GET":

            cursor.execute("""
                SELECT
                    firstName,
                    lastName,
                    email,
                    phonenum,
                    address,
                    city,
                    state,
                    postalCode,
                    country
                FROM customer
                WHERE userid = ?
            """, username)

            row = cursor.fetchone()

            if row is None:
                return html_page(
                    "Account Not Found",
                    "<h1>Account not found.</h1>"
                ), 404

            details = {
                name: row[index]
                for index, (name, label, limit)
                in enumerate(CUSTOMER_FIELDS)
            }

            return render_customer_form(
                "Edit My Account",
                details,
                editing=True
            )

        details = get_customer_details()
        error = validate_details(details)

        if error:
            return render_customer_form(
                "Edit My Account",
                details,
                error,
                editing=True
            ), 400

        cursor.execute("""
            UPDATE customer
            SET
                firstName = ?,
                lastName = ?,
                email = ?,
                phonenum = ?,
                address = ?,
                city = ?,
                state = ?,
                postalCode = ?,
                country = ?
            WHERE userid = ?
        """,
            details["firstName"],
            details["lastName"],
            details["email"],
            details["phonenum"],
            details["address"],
            details["city"],
            details["state"],
            details["postalCode"],
            details["country"],
            username
        )

        if cursor.rowcount != 1:
            conn.rollback()

            return html_page(
                "Account Not Found",
                "<h1>Account not found.</h1>"
            ), 404

        conn.commit()

        session["firstName"] = details["firstName"]
        session["lastName"] = details["lastName"]

        return redirect(
            url_for("customer.customer_information")
        )

    except Exception:
        if conn is not None:
            conn.rollback()

        current_app.logger.exception(
            "Customer account editing failed"
        )

        return html_page(
            "Account Error",
            "<h1>Unable to save your changes.</h1>"
        ), 500

    finally:
        if conn is not None:
            conn.close()
