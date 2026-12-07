from flask import Blueprint, redirect, session, url_for

bp = Blueprint("logout", __name__)


@bp.get("/logout")
def log_out():

    session.pop("authenticatedUser", None)
    session.pop("customerId", None)
    session.pop("firstName", None)
    session.pop("lastName", None)
    session.pop("loginMessage", None)

    session.pop("logged_in_user", None)
    session.pop("login_userid", None)
    session.pop("isAdmin", None)
    return redirect(url_for("index"))