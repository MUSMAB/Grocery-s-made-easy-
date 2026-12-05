"""COSC 304 Lab 8: Login form."""

from flask import Blueprint, session, render_template
from html_utils import escape_html, html_page

bp = Blueprint("login", __name__)


@bp.get("/login")
def login_page():

    # Display a message after an unsuccessful login
    message = session.pop("loginMessage", None)

    notice = (
        f"<p>{escape_html(message)}</p>"
        if message
        else ""
    )
    return render_template("login.html", message=message)
