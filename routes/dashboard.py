"""Dashboard and landing routes."""

import os
from collections import Counter

from flask import (
    Blueprint,
    Response,
    current_app,
    render_template,
)

dashboard_bp = Blueprint("dashboard", __name__)

# Status bar/donut colors (match the Bootstrap badge colors used elsewhere).
_STATUS_COLORS = {
    "pending": "#ffc107",
    "confirmed": "#198754",
    "cancelled": "#dc3545",
}


def _static_file(relative_path: str, mimetype: str):
    """Serve a static file with an explicit MIME type."""
    full_path = os.path.join(current_app.static_folder, relative_path)
    with open(full_path, "rb") as file:
        data = file.read()
    return Response(data, mimetype=mimetype)


@dashboard_bp.route("/sw.js")
def service_worker():
    """Installable mobile app: service worker (served at root scope)."""
    return _static_file("sw.js", "application/javascript")


@dashboard_bp.route("/manifest.webmanifest")
def web_manifest():
    """Installable mobile app: web app manifest."""
    return _static_file("manifest.json", "application/manifest+json")


def _status_chart_data(stats: dict) -> dict:
    """Build self-updating chart inputs (donut gradient + legend rows)."""
    total = int(stats["total_bookings"] or 0) or 1
    items = []
    cumulative = 0
    stops = []
    for key, color in _STATUS_COLORS.items():
        count = int(stats.get(key, 0))
        pct = round(count * 100 / total)
        items.append(
            {
                "key": key,
                "label": key.capitalize(),
                "count": count,
                "pct": pct,
                "color": color,
            }
        )
        if pct:
            stops.append(f"{color} {cumulative}% {cumulative + pct}%")
            cumulative += pct
    if cumulative < 100:
        stops.append(f"#e9ecef {cumulative}% 100%")
    return {
        "segments": items,
        "gradient": f"conic-gradient({' , '.join(stops)})",
        "total": int(stats["total_bookings"] or 0),
    }


@dashboard_bp.route("/")
def index():
    """Professional landing page."""
    return render_template("index.html")


@dashboard_bp.route("/dashboard")
def dashboard():
    """Dashboard built exclusively from real stored data."""
    storage = current_app.storage
    stats = storage.dashboard_stats()
    all_bookings = storage.get_all_bookings()
    recent_bookings = all_bookings[:5]

    # Top destinations — computed from the actual booking records.
    counts = Counter(booking.destination for booking in all_bookings)
    top_destinations = sorted(
        ({"destination": name, "count": count} for name, count in counts.items()),
        key=lambda item: (-item["count"], item["destination"].lower()),
    )
    max_count = max((item["count"] for item in top_destinations), default=1)
    for item in top_destinations:
        item["pct"] = round(item["count"] * 100 / max_count)

    return render_template(
        "dashboard.html",
        stats=stats,
        bookings=recent_bookings,
        status_chart=_status_chart_data(stats),
        top_destinations=top_destinations,
    )