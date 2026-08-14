"""Core domain models: a Booking and its Travelers.

A booking always belongs to a single customer/contact person and can contain
ONE OR MANY travelers. The total price is derived from the price per traveler
multiplied by the number of travelers.

These are plain data objects (dataclasses) on purpose: they have no knowledge of
where data is stored (SQLite today, Supabase PostgreSQL later).
"""

from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------
TRIP_TYPES = ("one-way", "round-trip")
TRIP_TYPE_LABELS = {
    "one-way": "One-way",
    "round-trip": "Round-trip",
}

STATUSES = ("pending", "confirmed", "cancelled")
STATUS_LABELS = {
    "pending": "Pending",
    "confirmed": "Confirmed",
    "cancelled": "Cancelled",
}
DEFAULT_STATUS = "pending"


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
@dataclass
class Traveler:
    """A single person included in a booking."""

    full_name: str = ""
    phone: str = ""
    passport_number: str = ""
    date_of_birth: str = ""
    id: int | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "full_name": self.full_name,
            "phone": self.phone,
            "passport_number": self.passport_number,
            "date_of_birth": self.date_of_birth,
        }


@dataclass
class Booking:
    """A travel booking that groups one or many travelers."""

    destination: str = ""
    departure_date: str = ""
    return_date: str = ""
    trip_type: str = "one-way"
    price_per_traveler: float = 0.0
    status: str = DEFAULT_STATUS
    id: int | None = None
    booking_ref: str = ""
    customer_name: str = ""
    customer_phone: str = ""
    customer_email: str = ""
    total_price: float = 0.0
    created_at: str = ""
    updated_at: str = ""
    travelers: list = field(default_factory=list)

    @property
    def number_of_travelers(self) -> int:
        return len(self.travelers)

    @property
    def trip_type_label(self) -> str:
        return TRIP_TYPE_LABELS.get(self.trip_type, self.trip_type)

    @property
    def status_label(self) -> str:
        return STATUS_LABELS.get(self.status, self.status)

    @property
    def is_round_trip(self) -> bool:
        return self.trip_type == "round-trip"
