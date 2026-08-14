"""Server-side validation and form parsing for booking forms.

The browser enforces the same rules in static/js/app.js; this module is the
authoritative check that guarantees invalid bookings are never saved.
"""

import re
from datetime import datetime

from models import TRIP_TYPES, STATUSES, DEFAULT_STATUS
from models import Booking, Traveler


def valid_date(value: str) -> bool:
    if not value:
        return False
    try:
        datetime.strptime(value, "%Y-%m-%d")
        return True
    except (TypeError, ValueError):
        return False


def parse_travelers(form) -> list:
    """Group submitted traveler fields by their row index.

    Inputs arrive as ``travelers[0][full_name]``, ``travelers[1][phone]``, ...
    Using the index (instead of aligned lists) keeps rows intact even when a
    user clears a field before submitting.
    """
    indices = set()
    pattern = re.compile(r"^travelers\[(\d+)\]\[(\w+)\]$")
    for key in form.keys():
        match = pattern.match(key)
        if match:
            indices.add(int(match.group(1)))

    travelers = []
    for index in sorted(indices):
        travelers.append(
            Traveler(
                full_name=(form.get(f"travelers[{index}][full_name]") or "").strip(),
                phone=(form.get(f"travelers[{index}][phone]") or "").strip(),
                passport_number=(
                    form.get(f"travelers[{index}][passport_number]") or ""
                ).strip(),
                date_of_birth=(
                    form.get(f"travelers[{index}][date_of_birth]") or ""
                ).strip(),
            )
        )
    return travelers


def parse_booking(form, travelers: list) -> Booking:
    """Build a Booking from form values (before validation)."""
    trip_type = (form.get("trip_type") or "").strip().lower()
    price_raw = (form.get("price_per_traveler") or "").strip()
    price = None
    try:
        price = float(price_raw)
    except (TypeError, ValueError):
        price = None

    return Booking(
        customer_name=(form.get("customer_name") or "").strip(),
        customer_phone=(form.get("customer_phone") or "").strip(),
        customer_email=(form.get("customer_email") or "").strip(),
        destination=(form.get("destination") or "").strip(),
        departure_date=(form.get("departure_date") or "").strip(),
        return_date=(form.get("return_date") or "").strip(),
        trip_type=trip_type if trip_type in TRIP_TYPES else "",
        price_per_traveler=price,
        status=(form.get("status") or DEFAULT_STATUS).strip().lower(),
        travelers=travelers,
    )


def compute_total_price(booking: Booking) -> float:
    return booking.price_per_traveler * booking.number_of_travelers


def validate_booking(booking: Booking) -> dict:
    """Return a dict of field -> error message. Empty dict means valid."""
    errors = {}

    if not booking.customer_name:
        errors["customer_name"] = "Contact person name is required."

    if not booking.destination:
        errors["destination"] = "Destination is required."

    if not booking.departure_date:
        errors["departure_date"] = "Departure date is required."
    elif not valid_date(booking.departure_date):
        errors["departure_date"] = "Departure date must be a valid date."

    if booking.trip_type not in TRIP_TYPES:
        errors["trip_type"] = "Trip type must be One-way or Round-trip."

    if booking.trip_type == "round-trip":
        if not booking.return_date:
            errors["return_date"] = "Return date is required for a round-trip."
        elif not valid_date(booking.return_date):
            errors["return_date"] = "Return date must be a valid date."
        elif valid_date(booking.departure_date) and booking.return_date < booking.departure_date:
            errors["return_date"] = "Return date cannot be before the departure date."
    else:
        if booking.return_date and not valid_date(booking.return_date):
            errors["return_date"] = "Return date must be a valid date."
        elif (
            booking.return_date
            and valid_date(booking.departure_date)
            and booking.return_date < booking.departure_date
        ):
            errors["return_date"] = "Return date cannot be before the departure date."

    if not isinstance(booking.price_per_traveler, (int, float)):
        errors["price_per_traveler"] = "Price must be a valid number."
    elif booking.price_per_traveler < 0:
        errors["price_per_traveler"] = "Price must be zero or greater."

    if booking.status not in STATUSES:
        errors["status"] = "Status must be Pending, Confirmed, or Cancelled."

    if not booking.travelers:
        errors["travelers"] = "At least one traveler is required."
    else:
        for index, traveler in enumerate(booking.travelers, start=1):
            if not traveler.full_name:
                errors[f"traveler_{index}"] = (
                    f"Traveler {index}: full name is required."
                )
            if traveler.date_of_birth and not valid_date(traveler.date_of_birth):
                errors[f"traveler_{index}"] = (
                    f"Traveler {index}: date of birth must be a valid date."
                )

    return errors
