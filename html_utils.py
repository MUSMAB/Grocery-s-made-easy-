"""Shared HTML helpers and store page layout."""

from decimal import Decimal
from html import escape
from flask import session


def escape_html(value):
    return escape(
        "" if value is None else str(value),
        quote=True
    )


def format_currency(value):
    return f"${Decimal(str(value)):.2f}"


def html_page(title, body):

    # Account navigation
    if session.get("authenticatedUser"):

        name = escape_html(
            session.get("firstName")
            or session.get("authenticatedUser")
        )

        account_links = f"""
            <a href="/customer">Hi, {name}</a>
            <a href="/logout">Log out</a>
        """

    else:
        account_links = """
            <a href="/login">Log in</a>
        """

    admin_links = ""

    if session.get("authenticatedUser") and session.get("isAdmin"):
        admin_links = """
            <a href="/admin">Admin</a>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="en">

    <head>
        <meta charset="utf-8">
        <meta name="viewport"
              content="width=device-width, initial-scale=1">

        <title>{escape_html(title)} | Mustafa's Food Cart</title>

        <link rel="stylesheet"
              href="/static/css/homepage.css">

        <link rel="stylesheet"
              href="/static/css/store.css">
    </head>

    <body>

        <div class="announcement-bar">
            GOOD FOOD. SIMPLE SHOPPING.
        </div>

        <header class="header">
            <div class="wrap navbar">

                <a class="logo" href="/">
                    mustafa's<span>food cart.</span>
                </a>

                <nav class="nav-links">
                    <a href="/">Home</a>
                    <a href="/listprod">Shop</a>
                </nav>

                <form class="search"
                      action="/listprod"
                      method="GET">

                    <input name="productName"
                           type="search"
                           placeholder="Search groceries..."
                           aria-label="Search products">

                    <button type="submit" aria-label="Search">
                        <svg viewBox="0 0 24 24">
                            <circle cx="10.5" cy="10.5" r="6.5"/>
                            <path d="m16 16 4 4"/>
                        </svg>
                    </button>

                </form>

                <nav class="nav-actions">

                    {account_links}
                    {admin_links}

                    <a href="/showcart">
                        <svg viewBox="0 0 24 24">
                            <path d="M3 4h2l2.5 11h10.7l2-8H6"/>
                            <circle cx="9" cy="20" r="1"/>
                            <circle cx="18" cy="20" r="1"/>
                        </svg>
                        Cart
                    </a>

                </nav>

            </div>
        </header>

        <main class="wrap store-content">
            {body}
        </main>

        <footer class="footer">
            <div class="wrap">
                <span>
                    Mustafa's Food Cart · Mustafa &amp; Lamia
                </span>

                <nav class="footer-links">
                    <a href="/">Home</a>
                    <a href="/listprod">Shop</a>
                    {admin_links}
                </nav>
            </div>
        </footer>

    </body>
    </html>
    """