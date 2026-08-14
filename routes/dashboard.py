"""Dashboard and landing routes."""

from flask import Blueprint, current_app, render_template

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
def index():
    """Professional landing page."""
    return render_template("index.html")


@dashboard_bp.route("/dashboard")
def dashboard():
    """Dashboard built exclusively from real stored data."""
    storage = current_app.storage
    stats = storage.dashboard_stats()
    recent_bookings = storage.recent_bookings(limit=5)
    return render_template(
        "dashboard.html",
        stats=stats,
        bookings=recent_bookings,
    )