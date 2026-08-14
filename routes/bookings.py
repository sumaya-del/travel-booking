"""Booking management routes: list, create, view, edit, delete, search."""

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from models import Booking, TRIP_TYPES, STATUSES
from .forms import (
    compute_total_price,
    parse_booking,
    parse_travelers,
    validate_booking,
)

bookings_bp = Blueprint("bookings", __name__)

# Used by both the add and edit pages.
_FORM_EXTRA = {
    "trip_types": TRIP_TYPES,
    "statuses": STATUSES,
}


@bookings_bp.route("/bookings")
def list_bookings():
    bookings = current_app.storage.get_all_bookings()
    return render_template("bookings.html", bookings=bookings)


@bookings_bp.route("/bookings/add", methods=["GET", "POST"])
def add_booking():
    storage = current_app.storage

    if request.method == "POST":
        travelers = parse_travelers(request.form)
        booking = parse_booking(request.form, travelers)
        errors = validate_booking(booking)

        if errors:
            for message in errors.values():
                flash(message, "danger")
            return render_template(
                "booking_form.html",
                mode="add",
                booking=booking,
                errors=errors,
                travelers=[t.to_dict() for t in travelers],
                **_FORM_EXTRA,
            ), 400

        booking.status = "pending"  # new bookings always start pending
        booking.total_price = compute_total_price(booking)
        saved = storage.create_booking(booking)
        flash(
            f"Booking {saved.booking_ref} created successfully with "
            f"{saved.number_of_travelers} traveler(s).",
            "success",
        )
        return redirect(url_for("bookings.booking_detail", booking_id=saved.id))

    return render_template(
        "booking_form.html",
        mode="add",
        booking=Booking(),
        errors={},
        travelers=[],
        **_FORM_EXTRA,
    )


@bookings_bp.route("/bookings/<int:booking_id>")
def booking_detail(booking_id):
    booking = current_app.storage.get_booking(booking_id)
    if booking is None:
        return render_template("404.html", reason="Booking not found."), 404
    return render_template("booking_detail.html", booking=booking)


@bookings_bp.route("/bookings/<int:booking_id>/edit", methods=["GET", "POST"])
def edit_booking(booking_id):
    storage = current_app.storage
    existing = storage.get_booking(booking_id)
    if existing is None:
        return render_template("404.html", reason="Booking not found."), 404

    if request.method == "POST":
        travelers = parse_travelers(request.form)
        booking = parse_booking(request.form, travelers)
        booking.id = booking_id
        booking.booking_ref = existing.booking_ref
        booking.created_at = existing.created_at
        errors = validate_booking(booking)

        if errors:
            for message in errors.values():
                flash(message, "danger")
            return render_template(
                "booking_form.html",
                mode="edit",
                booking=booking,
                booking_id=booking_id,
                booking_ref=existing.booking_ref,
                errors=errors,
                travelers=[t.to_dict() for t in travelers],
                **_FORM_EXTRA,
            ), 400

        booking.total_price = compute_total_price(booking)
        storage.update_booking(booking)
        flash(
            f"Booking {booking.booking_ref} updated successfully.",
            "success",
        )
        return redirect(url_for("bookings.booking_detail", booking_id=booking_id))

    return render_template(
        "booking_form.html",
        mode="edit",
        booking=existing,
        booking_id=booking_id,
        booking_ref=existing.booking_ref,
        errors={},
        travelers=[t.to_dict() for t in existing.travelers],
        **_FORM_EXTRA,
    )


@bookings_bp.route("/bookings/<int:booking_id>/delete", methods=["POST"])
def delete_booking(booking_id):
    storage = current_app.storage
    booking = storage.get_booking(booking_id)
    if booking is None:
        return render_template("404.html", reason="Booking not found."), 404

    storage.delete_booking(booking_id)
    flash(f"Booking {booking.booking_ref} and its travelers were deleted.", "success")
    return redirect(url_for("bookings.list_bookings"))


@bookings_bp.route("/search")
def search():
    storage = current_app.storage

    keyword = request.args.get("q", "").strip()
    status = (request.args.get("status") or "").strip().lower()
    trip_type = (request.args.get("trip_type") or "").strip().lower()
    departure_from = request.args.get("departure_from", "").strip()
    departure_to = request.args.get("departure_to", "").strip()

    # Normalize invalid filter values to empty so search behaves predictably.
    if status not in STATUSES:
        status = ""
    if trip_type not in TRIP_TYPES:
        trip_type = ""

    results = storage.search_bookings(
        keyword=keyword,
        status=status,
        trip_type=trip_type,
        departure_from=departure_from,
        departure_to=departure_to,
    )

    has_criteria = bool(keyword or status or trip_type
                        or departure_from or departure_to)

    return render_template(
        "search.html",
        results=results,
        criteria={
            "q": keyword,
            "status": status,
            "trip_type": trip_type,
            "departure_from": departure_from,
            "departure_to": departure_to,
        },
        has_criteria=has_criteria,
        trip_types=TRIP_TYPES,
        statuses=STATUSES,
    )