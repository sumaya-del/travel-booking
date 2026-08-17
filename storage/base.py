"""Storage interface.

Every storage backend must implement this contract. Routes and templates only
ever depend on these methods, which makes it trivial to swap the local SQLite
backend for Supabase PostgreSQL without touching the frontend.

Example Supabase implementation sketch (for the future):

    class SupabaseStorage(BookingStorage):
        def create_booking(self, booking):
            data = self.client.table("bookings").insert(booking...).execute()
            return booking with id/server values filled in
        # ... same signature for every other method
"""

from abc import ABC, abstractmethod


class BookingStorage(ABC):
    """Abstract contract all storage backends implement."""

    @abstractmethod
    def create_booking(self, booking):
        """Persist a booking (including its travelers). Returns the booking
        with generated fields (id, booking_ref, created_at) filled in."""

    @abstractmethod
    def get_booking(self, booking_id):
        """Return a single booking (with travelers) or None."""

    @abstractmethod
    def get_all_bookings(self):
        """Return every booking (with travelers), newest first."""

    @abstractmethod
    def update_booking(self, booking):
        """Persist changes to a booking and replace its travelers.
        Returns the updated booking."""

    @abstractmethod
    def delete_booking(self, booking_id):
        """Delete a booking AND every traveler that belongs to it."""

    @abstractmethod
    def search_bookings(self, keyword="", status="", trip_type="",
                        departure_from="", departure_to=""):
        """Return bookings matching the given criteria (with travelers)."""

    @abstractmethod
    def dashboard_stats(self):
        """Return aggregated dashboard statistics as a dict."""

    @abstractmethod
    def recent_bookings(self, limit=5):
        """Return the `limit` most recent bookings (with travelers)."""

    @abstractmethod
    def get_customers(self):
        """Return deduplicated customer/contact information derived from
        real bookings. No fake data is ever generated here."""

    @abstractmethod
    def delete_customer(self, customer_name, customer_phone, customer_email):
        """Delete every booking (and its travelers) that belongs to the
        customer identified by the given name, phone, and email.
        Returns the number of bookings deleted."""

    # -- authentication ------------------------------------------------------
    @abstractmethod
    def create_user(self, full_name, email, phone, password_hash):
        """Create a user account. Raises an error on duplicate email."""

    @abstractmethod
    def get_user(self, user_id):
        """Return a single user by id, or None."""

    @abstractmethod
    def get_user_by_email(self, email):
        """Return a single user by email (case-insensitive), or None."""

    @abstractmethod
    def update_user(self, user):
        """Persist changes to a user account. Returns the updated user."""

    @abstractmethod
    def get_all_users(self):
        """Return every user account, ordered oldest first."""

    @abstractmethod
    def delete_user(self, user_id):
        """Permanently remove a user account by id."""