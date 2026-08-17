"""Travel Booking Management System — Flask application entry point.

Run locally:
    python app.py

Deploy with gunicorn:
    gunicorn app:app
"""

import os

from dotenv import load_dotenv

# Load .env (let existing environment variables win) BEFORE config import so
# SUPABASE_URL / SUPABASE_ANON_KEY / STORAGE_BACKEND are picked up.
load_dotenv()

from flask import Flask, render_template
from werkzeug.security import generate_password_hash

from config import Config
from storage import build_storage
from routes.auth import auth_bp
from routes.dashboard import dashboard_bp
from routes.bookings import bookings_bp
from routes.customers import customers_bp


def _ensure_demo_account(app) -> None:
    """Enforce the single demo account (no sign-ups allowed).

    Registration is disabled; this keeps the users table in exactly the state
    required by the product: one account with the configured credentials.
    """
    storage = app.storage
    email = app.config["DEMO_EMAIL"].lower()
    password_hash = generate_password_hash(app.config["DEMO_PASSWORD"])

    try:
        # Only the single demo account is permitted — drop anything else.
        for user in storage.get_all_users():
            if user.email.lower() != email:
                storage.delete_user(user.id)

        demo = storage.get_user_by_email(email)
        if demo is None:
            storage.create_user(
                full_name=app.config["DEMO_FULL_NAME"],
                email=email,
                phone="",
                password_hash=password_hash,
            )
        else:
            # Keep the configured login credentials authoritative every start.
            demo.full_name = app.config["DEMO_FULL_NAME"]
            demo.phone = ""
            demo.password_hash = password_hash
            storage.update_user(demo)
    except Exception:
        # Never take the app down because the account sync failed; the routes
        # surface the real storage error (e.g. missing Supabase tables) anyway.
        app.logger.warning(
            "Could not synchronize the demo account.",
            exc_info=True,
        )


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Allow runtime override (used by tests and by ops environments).
    app.config["DB_PATH"] = os.environ.get("DB_PATH", app.config["DB_PATH"])

    os.makedirs(app.instance_path, exist_ok=True)

    # The storage layer is behind an interface; swap implementations here.
    app.storage = build_storage(app)

    # Enforce the single demo account (registration is disabled).
    _ensure_demo_account(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(bookings_bp)
    app.register_blueprint(customers_bp)

    register_template_helpers(app)
    register_error_handlers(app)
    return app


def register_template_helpers(app: Flask) -> None:
    @app.context_processor
    def inject_globals():
        from datetime import datetime
        from flask import session
        lookup = {}
        user_id = session.get("user_id")
        if user_id:
            user = app.storage.get_user(user_id)
            if user:
                lookup["current_user"] = user
        return {
            "current_user": lookup.get("current_user"),
            "app_name": app.config["APP_NAME"],
            "app_tagline": app.config["APP_TAGLINE"],
            "currency_symbol": app.config["CURRENCY_SYMBOL"],
            "current_year": datetime.now().year,
        }

    @app.template_filter("currency")
    def currency(value):
        symbol = app.config["CURRENCY_SYMBOL"]
        try:
            return f"{symbol}{float(value):,.2f}"
        except (TypeError, ValueError):
            return f"{symbol}0.00"

    @app.template_filter("status_color")
    def status_color(status):
        return {
            "pending": "warning",
            "confirmed": "success",
            "cancelled": "danger",
        }.get(status, "secondary")

    @app.template_filter("js_str")
    def js_str(value):
        """Escape a value so it is safe inside a JS string embedded in an
        HTML attribute (e.g. onsubmit confirm messages)."""
        text = str(value or "")
        return (
            text.replace("\\", "\\u005c")
            .replace("'", "\\u0027")
            .replace('"', "\\u0022")
            .replace("\n", " ")
            .replace("\r", " ")
        )


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(404)
    def not_found(error):
        return render_template("404.html"), 404

    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("Unexpected server error")
        return render_template("500.html"), 500


app = create_app()

if __name__ == "__main__":
    app.run(
        debug=os.environ.get("FLASK_DEBUG", "1") == "1",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
    )
