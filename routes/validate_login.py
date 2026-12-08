"""Validate customer login."""

from flask import (
    Blueprint,
    current_app,
    redirect,
    request,
    session,
    url_for
)

from db import get_connection

bp = Blueprint("validate_login", __name__)


@bp.post("/validateLogin")
def validate_login():

    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")

    connection = None
    user = None

    # Remove previous authentication information
    session.pop("authenticatedUser", None)
    session.pop("customerId", None)
    session.pop("firstName", None)
    session.pop("lastName", None)
    session.pop("isAdmin", None)

    if username and password:

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute("""
             SELECT customerId, firstName, lastName, isAdmin
                FROM customer
                WHERE userid = ?
                AND password = ?
            """, username, password)

            user = cursor.fetchone()

        except Exception:
            current_app.logger.exception(
                "Unable to validate customer login"
            )

            session["loginMessage"] = (
                "Unable to validate login right now."
            )

            return redirect(url_for("login.login_page"))

        finally:
            if connection is not None:
                connection.close()

    # Successful login
    if user is not None:

        session["authenticatedUser"] = username
        session["customerId"] = user[0]
        session["firstName"] = user[1]
        session["lastName"] = user[2]
        session["isAdmin"] = bool(user[3])
        session.pop("loginMessage", None)
       

        return redirect(url_for("index"))

    # Unsuccessful login
    session["loginMessage"] = "Invalid user ID or password."

    return redirect(url_for("login.login_page"))