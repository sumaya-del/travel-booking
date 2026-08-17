"""SQLite storage backend.

SQLite ships with the Python standard library, so the project runs with zero
external database setup. The schema and queries are deliberately simple and
mirror what a Supabase PostgreSQL implementation would look like.
"""

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from models import Booking, Traveler, User
from .base import BookingStorage

_SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_ref       TEXT NOT NULL DEFAULT '',
    customer_name     TEXT NOT NULL DEFAULT '',
    customer_phone    TEXT NOT NULL DEFAULT '',
    customer_email    TEXT NOT NULL DEFAULT '',
    destination       TEXT NOT NULL,
    departure_date    TEXT NOT NULL,
    return_date       TEXT NOT NULL DEFAULT '',
    trip_type         TEXT NOT NULL DEFAULT 'one-way'
                      CHECK (trip_type IN ('one-way', 'round-trip')),
    price_per_traveler REAL NOT NULL DEFAULT 0,
    total_price       REAL NOT NULL DEFAULT 0,
    status            TEXT NOT NULL DEFAULT 'pending'
                      CHECK (status IN ('pending', 'confirmed', 'cancelled')),
    created_at        TEXT NOT NULL,
    updated_at        TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS travelers (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id       INTEGER NOT NULL,
    full_name        TEXT NOT NULL,
    phone            TEXT NOT NULL DEFAULT '',
    passport_number  TEXT NOT NULL DEFAULT '',
    date_of_birth    TEXT NOT NULL DEFAULT '',
    FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_travelers_booking_id ON travelers (booking_id);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings (status);
CREATE INDEX IF NOT EXISTS idx_bookings_departure ON bookings (departure_date);

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    phone         TEXT NOT NULL DEFAULT '',
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user',
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class SqliteStorage(BookingStorage):
    """SQLite implementation of :class:`BookingStorage`."""

    def __init__(self, db_path: str):
        self.db_path = db_path
        parent = os.path.dirname(os.path.abspath(db_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        self._initialize()

    # -- connection helpers -------------------------------------------------
    @contextmanager
    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=15)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _initialize(self):
        with self._connect() as conn:
            conn.executescript(_SCHEMA)

    # -- row mappers --------------------------------------------------------
    @staticmethod
    def _row_to_booking(row) -> Booking:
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
            price_per_traveler=row["price_per_traveler"],
            total_price=row["total_price"],
            status=row["status"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_traveler(row) -> Traveler:
        return Traveler(
            id=row["id"],
            full_name=row["full_name"],
            phone=row["phone"],
            passport_number=row["passport_number"],
            date_of_birth=row["date_of_birth"],
        )

    def _load_travelers(self, conn, booking_id):
        rows = conn.execute(
            "SELECT * FROM travelers WHERE booking_id = ? ORDER BY id",
            (booking_id,),
        ).fetchall()
        return [self._row_to_traveler(row) for row in rows]

    # -- CRUD ---------------------------------------------------------------
    def create_booking(self, booking) -> Booking:
        created_at = _now()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO bookings
                    (booking_ref, customer_name, customer_phone, customer_email,
                     destination, departure_date, return_date, trip_type,
                     price_per_traveler, total_price, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "",
                    booking.customer_name,
                    booking.customer_phone,
                    booking.customer_email,
                    booking.destination,
                    booking.departure_date,
                    booking.return_date or "",
                    booking.trip_type,
                    booking.price_per_traveler,
                    booking.total_price,
                    booking.status,
                    created_at,
                    created_at,
                ),
            )
            booking_id = cursor.lastrowid
            booking_ref = "TB-{}-{:04d}".format(created_at[:4], booking_id)
            conn.execute(
                "UPDATE bookings SET booking_ref = ? WHERE id = ?",
                (booking_ref, booking_id),
            )
            self._insert_travelers(conn, booking_id, booking.travelers)

            booking.id = booking_id
            booking.booking_ref = booking_ref
            booking.created_at = created_at
            booking.updated_at = created_at
        return booking

    def get_booking(self, booking_id) -> Booking | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM bookings WHERE id = ?", (booking_id,)
            ).fetchone()
            if row is None:
                return None
            booking = self._row_to_booking(row)
            booking.travelers = self._load_travelers(conn, booking_id)
        return booking

    def get_all_bookings(self) -> list:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM bookings ORDER BY created_at DESC, id DESC"
            ).fetchall()
            bookings = []
            for row in rows:
                booking = self._row_to_booking(row)
                booking.travelers = self._load_travelers(conn, row["id"])
                bookings.append(booking)
        return bookings

    def update_booking(self, booking) -> Booking:
        updated_at = _now()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE bookings SET
                    customer_name = ?, customer_phone = ?, customer_email = ?,
                    destination = ?, departure_date = ?, return_date = ?,
                    trip_type = ?, price_per_traveler = ?, total_price = ?,
                    status = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    booking.customer_name,
                    booking.customer_phone,
                    booking.customer_email,
                    booking.destination,
                    booking.departure_date,
                    booking.return_date or "",
                    booking.trip_type,
                    booking.price_per_traveler,
                    booking.total_price,
                    booking.status,
                    updated_at,
                    booking.id,
                ),
            )
            # Replace travelers wholesale so the booking never keeps orphans.
            conn.execute(
                "DELETE FROM travelers WHERE booking_id = ?", (booking.id,)
            )
            self._insert_travelers(conn, booking.id, booking.travelers)
            booking.updated_at = updated_at
        return booking

    def delete_booking(self, booking_id) -> None:
        with self._connect() as conn:
            # Explicit delete as well as relying on CASCADE, so no orphans
            # remain even with a backend that does not support cascades.
            conn.execute(
                "DELETE FROM travelers WHERE booking_id = ?", (booking_id,)
            )
            conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))

    def _insert_travelers(self, conn, booking_id, travelers):
        for traveler in travelers:
            conn.execute(
                """
                INSERT INTO travelers
                    (booking_id, full_name, phone, passport_number, date_of_birth)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    booking_id,
                    traveler.full_name,
                    traveler.phone or "",
                    traveler.passport_number or "",
                    traveler.date_of_birth or "",
                ),
            )

    # -- search -------------------------------------------------------------
    def search_bookings(self, keyword="", status="", trip_type="",
                        departure_from="", departure_to="") -> list:
        conditions = []
        params = []

        if keyword:
            like = f"%{keyword}%"
            conditions.append(
                "(b.destination LIKE ? OR b.booking_ref LIKE ? OR EXISTS "
                "(SELECT 1 FROM travelers t WHERE t.booking_id = b.id AND t.full_name LIKE ?))"
            )
            params += [like, like, like]

        if status:
            conditions.append("b.status = ?")
            params.append(status)

        if trip_type:
            conditions.append("b.trip_type = ?")
            params.append(trip_type)

        if departure_from:
            conditions.append("b.departure_date >= ?")
            params.append(departure_from)

        if departure_to:
            conditions.append("b.departure_date <= ?")
            params.append(departure_to)

        sql = "SELECT b.* FROM bookings b"
        if conditions:
            sql += " WHERE " + " AND ".join(conditions)
        sql += " ORDER BY b.created_at DESC, b.id DESC"

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            bookings = []
            for row in rows:
                booking = self._row_to_booking(row)
                booking.travelers = self._load_travelers(conn, row["id"])
                bookings.append(booking)
        return bookings

    # -- dashboard / reporting -----------------------------------------------
    def dashboard_stats(self) -> dict:
        with self._connect() as conn:
            total_bookings = conn.execute(
                "SELECT COUNT(*) AS c FROM bookings"
            ).fetchone()["c"]
            total_travelers = conn.execute(
                "SELECT COUNT(*) AS c FROM travelers"
            ).fetchone()["c"]
            pending = conn.execute(
                "SELECT COUNT(*) AS c FROM bookings WHERE status = 'pending'"
            ).fetchone()["c"]
            confirmed = conn.execute(
                "SELECT COUNT(*) AS c FROM bookings WHERE status = 'confirmed'"
            ).fetchone()["c"]
            cancelled = conn.execute(
                "SELECT COUNT(*) AS c FROM bookings WHERE status = 'cancelled'"
            ).fetchone()["c"]
            revenue = conn.execute(
                "SELECT COALESCE(SUM(total_price), 0) AS s FROM bookings "
                "WHERE status IN ('pending', 'confirmed')"
            ).fetchone()["s"]

        return {
            "total_bookings": total_bookings,
            "total_travelers": total_travelers,
            "pending": pending,
            "confirmed": confirmed,
            "cancelled": cancelled,
            "revenue": float(revenue or 0.0),
        }

    def recent_bookings(self, limit=5) -> list:
        return self.get_all_bookings()[:limit]

    def get_customers(self) -> list:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    b.customer_name,
                    b.customer_phone,
                    b.customer_email,
                    COUNT(b.id)              AS booking_count,
                    COALESCE(SUM(b.total_price), 0) AS total_spent,
                    MAX(b.created_at)        AS last_booking
                FROM bookings b
                WHERE b.customer_name <> ''
                GROUP BY b.customer_name, b.customer_phone, b.customer_email
                ORDER BY b.customer_name
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_customer(self, customer_name, customer_phone,
                        customer_email) -> int:
        with self._connect() as conn:
            cursor = conn.execute(
                "SELECT id FROM bookings WHERE customer_name = ? "
                "AND customer_phone = ? AND customer_email = ?",
                (customer_name, customer_phone or "",
                 customer_email or ""),
            )
            booking_ids = [row["id"] for row in cursor.fetchall()]
            if not booking_ids:
                return 0
            placeholders = ",".join("?" * len(booking_ids))
            conn.execute(
                f"DELETE FROM travelers WHERE booking_id IN ({placeholders})",
                booking_ids,
            )
            conn.execute(
                f"DELETE FROM bookings WHERE id IN ({placeholders})",
                booking_ids,
            )
        return len(booking_ids)

    # -- authentication ------------------------------------------------------
    @staticmethod
    def _row_to_user(row) -> User:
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

    def create_user(self, full_name, email, phone, password_hash) -> User:
        now = _now()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (full_name, email, phone, password_hash,
                                   role, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'user', ?, ?)
                """,
                (full_name, email, phone, password_hash, now, now),
            )
            user = User(
                id=cursor.lastrowid,
                full_name=full_name,
                email=email,
                phone=phone,
                password_hash=password_hash,
                role="user",
                created_at=now,
                updated_at=now,
            )
        return user

    def get_user(self, user_id) -> User | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            return self._row_to_user(row) if row else None

    def get_user_by_email(self, email) -> User | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE lower(email) = lower(?)", (email,)
            ).fetchone()
            return self._row_to_user(row) if row else None

    def update_user(self, user) -> User:
        updated_at = _now()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE users SET full_name = ?, email = ?, phone = ?,
                                 password_hash = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    user.full_name,
                    user.email,
                    user.phone,
                    user.password_hash,
                    updated_at,
                    user.id,
                ),
            )
            user.updated_at = updated_at
        return user

    def get_all_users(self) -> list:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM users ORDER BY id"
            ).fetchall()
            return [self._row_to_user(row) for row in rows]

    def delete_user(self, user_id) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))