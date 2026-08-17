"""Supabase (PostgreSQL via PostgREST) storage backend.

Implements the same :class:`BookingStorage` contract as the SQLite backend, so
swapping storage never touches routes, templates, or JavaScript.

Requirements
------------
1. Install the Python client: ``pip install supabase``
2. Create the tables once in your Supabase project — run the SQL in
   ``supabase/schema.sql`` from the Dashboard > SQL Editor.
3. Set ``SUPABASE_URL`` and ``SUPABASE_ANON_KEY`` (see ``.env.example``).
"""

from functools import wraps
from datetime import datetime

from supabase import create_client

from models import Booking, Traveler, User
from .base import BookingStorage


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _translate_error(func):
    """Give a clear setup message when the Supabase tables are missing."""

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - re-raised translated
            text = str(exc)
            if (
                "Could not find the table" in text
                or "PGRST205" in text
                or ("relation" in text and "does not exist" in text)
            ):
                raise RuntimeError(
                    "Supabase tables are not set up yet. Open your Supabase "
                    "Dashboard > SQL Editor and run the SQL from "
                    "supabase/schema.sql once, then restart the app."
                ) from exc
            raise
    return wrapper


class SupabaseStorage(BookingStorage):
    """PostgREST-backed implementation of :class:`BookingStorage`."""

    def __init__(self, url: str, anon_key: str):
        self.url = url
        self.client = create_client(url, anon_key)

    # ------------------------------------------------------------------ #
    # row mappers                                                         #
    # ------------------------------------------------------------------ #
    @staticmethod
    def _row_to_booking(row: dict) -> Booking:
        return Booking(
            id=row["id"],
            booking_ref=row["booking_ref"],
            customer_name=row["customer_name"],
            customer_phone=row["customer_phone"],
            customer_email=row["customer_email"],
            destination=row["destination"],
            departure_date=row["departure_date"],
            return_date=row["return_date"],
            trip_type=row["trip_type"],
            price_per_traveler=float(row["price_per_traveler"] or 0),
            total_price=float(row["total_price"] or 0),
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_traveler(row: dict) -> Traveler:
        return Traveler(
            id=row["id"],
            full_name=row["full_name"],
            phone=row["phone"],
            passport_number=row["passport_number"],
            date_of_birth=row["date_of_birth"],
        )

    @staticmethod
    def _row_to_user(row: dict) -> User:
        return User(
            id=row["id"],
            full_name=row["full_name"],
            email=row["email"],
            phone=row["phone"],
            password_hash=row["password_hash"],
            role=row["role"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    def _hydrate(self, rows) -> list:
        """Attach travelers to booking rows (grouped, single query)."""
        if not rows:
            return []
        ids = [row["id"] for row in rows]
        traveler_rows = (
            self.client.table("travelers")
            .select("*")
            .in_("booking_id", ids)
            .order("id")
            .execute()
            .data
        )
        grouped = {}
        for trow in traveler_rows:
            grouped.setdefault(trow["booking_id"], []).append(
                self._row_to_traveler(trow)
            )
        bookings = []
        for row in rows:
            booking = self._row_to_booking(row)
            booking.travelers = grouped.get(booking.id, [])
            bookings.append(booking)
        return bookings

    def _fetch_bookings(self, ids=None, status="", trip_type="",
                        departure_from="", departure_to=""):
        query = (
            self.client.table("bookings")
            .select("*")
            .order("created_at", desc=True)
            .order("id", desc=True)
        )
        if ids is not None:
            if not ids:
                return []
            query = query.in_("id", list(ids))
        if status:
            query = query.eq("status", status)
        if trip_type:
            query = query.eq("trip_type", trip_type)
        if departure_from:
            query = query.gte("departure_date", departure_from)
        if departure_to:
            query = query.lte("departure_date", departure_to)
        return query.execute().data

    # ------------------------------------------------------------------ #
    # CRUD                                                                #
    # ------------------------------------------------------------------ #
    @_translate_error
    def create_booking(self, booking) -> Booking:
        now = _now()
        row = {
            "booking_ref": "",
            "customer_name": booking.customer_name,
            "customer_phone": booking.customer_phone,
            "customer_email": booking.customer_email,
            "destination": booking.destination,
            "departure_date": booking.departure_date,
            "return_date": booking.return_date or "",
            "trip_type": booking.trip_type,
            "price_per_traveler": booking.price_per_traveler,
            "total_price": booking.total_price,
            "status": booking.status,
            "created_at": now,
            "updated_at": now,
        }
        inserted = self.client.table("bookings").insert(row).execute().data
        booking_id = inserted[0]["id"]
        booking_ref = "TB-{}-{:04d}".format(now[:4], booking_id)
        self.client.table("bookings").update(
            {"booking_ref": booking_ref}
        ).eq("id", booking_id).execute()

        for traveler in booking.travelers:
            self.client.table("travelers").insert(
                {
                    "booking_id": booking_id,
                    "full_name": traveler.full_name,
                    "phone": traveler.phone or "",
                    "passport_number": traveler.passport_number or "",
                    "date_of_birth": traveler.date_of_birth or "",
                }
            ).execute()

        booking.id = booking_id
        booking.booking_ref = booking_ref
        booking.created_at = now
        booking.updated_at = now
        return booking

    @_translate_error
    def get_booking(self, booking_id) -> Booking | None:
        rows = (
            self.client.table("bookings")
            .select("*")
            .eq("id", booking_id)
            .execute()
            .data
        )
        if not rows:
            return None
        return self._hydrate(rows)[0]

    @_translate_error
    def get_all_bookings(self) -> list:
        rows = self._fetch_bookings()
        return self._hydrate(rows)

    @_translate_error
    def update_booking(self, booking) -> Booking:
        updated_at = _now()
        self.client.table("bookings").update(
            {
                "customer_name": booking.customer_name,
                "customer_phone": booking.customer_phone,
                "customer_email": booking.customer_email,
                "destination": booking.destination,
                "departure_date": booking.departure_date,
                "return_date": booking.return_date or "",
                "trip_type": booking.trip_type,
                "price_per_traveler": booking.price_per_traveler,
                "total_price": booking.total_price,
                "status": booking.status,
                "updated_at": updated_at,
            }
        ).eq("id", booking.id).execute()

        # Replace travelers wholesale so no orphans remain.
        self.client.table("travelers").delete().eq(
            "booking_id", booking.id
        ).execute()
        for traveler in booking.travelers:
            self.client.table("travelers").insert(
                {
                    "booking_id": booking.id,
                    "full_name": traveler.full_name,
                    "phone": traveler.phone or "",
                    "passport_number": traveler.passport_number or "",
                    "date_of_birth": traveler.date_of_birth or "",
                }
            ).execute()

        booking.updated_at = updated_at
        return booking

    @_translate_error
    def delete_booking(self, booking_id) -> None:
        self.client.table("travelers").delete().eq(
            "booking_id", booking_id
        ).execute()
        self.client.table("bookings").delete().eq("id", booking_id).execute()

    # ------------------------------------------------------------------ #
    # search                                                              #
    # ------------------------------------------------------------------ #
    @_translate_error
    def search_bookings(self, keyword="", status="", trip_type="",
                        departure_from="", departure_to="") -> list:
        ids = None
        if keyword:
            like = f"%{keyword}%"
            ids = set()
            ids.update(
                row["id"]
                for row in self.client.table("bookings")
                .select("id")
                .ilike("destination", like)
                .execute()
                .data
            )
            ids.update(
                row["id"]
                for row in self.client.table("bookings")
                .select("id")
                .ilike("booking_ref", like)
                .execute()
                .data
            )
            ids.update(
                row["booking_id"]
                for row in self.client.table("travelers")
                .select("booking_id")
                .ilike("full_name", like)
                .execute()
                .data
            )
            if not ids:
                return []

        rows = self._fetch_bookings(ids, status, trip_type,
                                    departure_from, departure_to)
        return self._hydrate(rows)

    # ------------------------------------------------------------------ #
    # dashboard / reporting                                               #
    # ------------------------------------------------------------------ #
    @_translate_error
    def dashboard_stats(self) -> dict:
        def count_with(*filters):
            query = self.client.table("bookings").select("id", count="exact")
            for column, value in filters:
                query = query.eq(column, value)
            return query.execute().count

        total_bookings = count_with()
        total_travelers = self.client.table("travelers").select(
            "id", count="exact"
        ).execute().count
        pending = count_with(("status", "pending"))
        confirmed = count_with(("status", "confirmed"))
        cancelled = count_with(("status", "cancelled"))

        revenue_rows = (
            self.client.table("bookings")
            .select("total_price")
            .in_("status", ["pending", "confirmed"])
            .execute()
            .data
        )
        revenue = sum(float(row["total_price"] or 0) for row in revenue_rows)

        return {
            "total_bookings": total_bookings,
            "total_travelers": total_travelers,
            "pending": pending,
            "confirmed": confirmed,
            "cancelled": cancelled,
            "revenue": revenue,
        }

    @_translate_error
    def recent_bookings(self, limit=5) -> list:
        return self.get_all_bookings()[:limit]

    @_translate_error
    def get_customers(self) -> list:
        rows = (
            self.client.table("bookings")
            .select("customer_name, customer_phone, customer_email, total_price, created_at")
            .execute()
            .data
        )
        grouped = {}
        for row in rows:
            name = row["customer_name"]
            if not name:
                continue
            key = (name, row["customer_phone"], row["customer_email"])
            entry = grouped.get(key)
            if entry is None:
                entry = {
                    "customer_name": name,
                    "customer_phone": row["customer_phone"],
                    "customer_email": row["customer_email"],
                    "booking_count": 0,
                    "total_spent": 0.0,
                    "last_booking": "",
                }
                grouped[key] = entry
            entry["booking_count"] += 1
            entry["total_spent"] += float(row["total_price"] or 0)
            if row["created_at"] > entry["last_booking"]:
                entry["last_booking"] = row["created_at"]

        return sorted(grouped.values(), key=lambda c: c["customer_name"].lower())

    @_translate_error
    def delete_customer(self, customer_name, customer_phone,
                        customer_email) -> int:
        rows = (
            self.client.table("bookings")
            .select("id")
            .eq("customer_name", customer_name)
            .eq("customer_phone", customer_phone or "")
            .eq("customer_email", customer_email or "")
            .execute()
            .data
        )
        booking_ids = [row["id"] for row in rows]
        if not booking_ids:
            return 0
        self.client.table("travelers").delete().in_(
            "booking_id", booking_ids
        ).execute()
        self.client.table("bookings").delete().in_(
            "id", booking_ids
        ).execute()
        return len(booking_ids)

    # ------------------------------------------------------------------ #
    # authentication                                                      #
    # ------------------------------------------------------------------ #
    @_translate_error
    def create_user(self, full_name, email, phone, password_hash) -> User:
        now = _now()
        inserted = (
            self.client.table("users")
            .insert(
                {
                    "full_name": full_name,
                    "email": email,
                    "phone": phone,
                    "password_hash": password_hash,
                    "role": "user",
                    "created_at": now,
                    "updated_at": now,
                }
            )
            .execute()
            .data
        )
        return self._row_to_user(inserted[0])

    @_translate_error
    def get_user(self, user_id) -> User | None:
        rows = (
            self.client.table("users")
            .select("*")
            .eq("id", user_id)
            .execute()
            .data
        )
        return self._row_to_user(rows[0]) if rows else None

    @_translate_error
    def get_user_by_email(self, email) -> User | None:
        rows = (
            self.client.table("users")
            .select("*")
            .ilike("email", email)
            .execute()
            .data
        )
        return self._row_to_user(rows[0]) if rows else None

    @_translate_error
    def update_user(self, user) -> User:
        updated_at = _now()
        self.client.table("users").update(
            {
                "full_name": user.full_name,
                "email": user.email,
                "phone": user.phone,
                "password_hash": user.password_hash,
                "updated_at": updated_at,
            }
        ).eq("id", user.id).execute()
        user.updated_at = updated_at
        return user

    @_translate_error
    def get_all_users(self) -> list:
        rows = (
            self.client.table("users")
            .select("*")
            .order("id")
            .execute()
            .data
        )
        return [self._row_to_user(row) for row in rows]

    @_translate_error
    def delete_user(self, user_id) -> None:
        self.client.table("users").delete().eq("id", user_id).execute()