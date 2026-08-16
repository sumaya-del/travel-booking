"""Application configuration.

All values can be overridden through environment variables so the same codebase
can be tuned per environment (development, staging, production).
"""

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    """Base configuration for the Travel Booking Management System."""

    APP_NAME = "Travel Booking Management System"
    APP_TAGLINE = "Manage travel bookings, travelers, destinations, dates, and payments in one organized system."

    # Change in production (e.g. set via environment variable).
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-key-change-in-production")

    # Local storage location. The storage layer is intentionally behind an
    # interface, so this path can later be replaced by Supabase PostgreSQL
    # without touching the frontend.
    DB_PATH = os.environ.get(
        "DB_PATH", os.path.join(BASE_DIR, "instance", "travel_booking.db")
    )

    # --- Supabase (PostgreSQL) ----------------------------------------------
    # When both are set, the app uses Supabase automatically. Keep these out of
    # version control (see .env / .env.example) — never commit real keys.
    SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
    SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")

    # "auto" = Supabase when configured, otherwise SQLite.
    # "sqlite" / "supabase" = force a backend (used by tests).
    STORAGE_BACKEND = os.environ.get("STORAGE_BACKEND", "auto").lower()

    # --- Single demo account ------------------------------------------------
    # The system intentionally allows exactly ONE user account. Registration is
    # disabled and the app enforces this account at startup (see app.py).
    DEMO_EMAIL = os.environ.get("DEMO_EMAIL", "demo@gnail.com")
    DEMO_PASSWORD = os.environ.get("DEMO_PASSWORD", "demo12345")
    DEMO_FULL_NAME = os.environ.get("DEMO_FULL_NAME", "Demo User")

    CURRENCY_SYMBOL = os.environ.get("CURRENCY_SYMBOL", "$")
    DATE_DISPLAY_FORMAT = "%b %d, %Y"

    MAX_CONTENT_LENGTH = 1 * 1024 * 1024