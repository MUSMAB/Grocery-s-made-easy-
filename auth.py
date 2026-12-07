from functools import wraps
from flask import session, redirect, url_for, abort


def admin_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        print("Logged in user:", session.get("authenticatedUser"), flush=True)
        print("Admin status:", session.get("isAdmin"), flush=True)

        if not session.get("authenticatedUser"):
            return redirect(url_for("login.login_page"))

        if not session.get("isAdmin"):
            abort(403)

        return func(*args, **kwargs)

    return wrapper