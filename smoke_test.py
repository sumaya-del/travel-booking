"""End-to-end smoke test using Flask's test client.

Run with:  python smoke_test.py
Uses a temporary SQLite database so it never touches real data.
These tests force the SQLite backend and never talk to Supabase.
"""

import os
import tempfile
import unittest

# Force the local backend + a temp DB *before* importing the Flask app (the
# import creates the app at module level).
os.environ["STORAGE_BACKEND"] = "sqlite"
os.environ["DB_PATH"] = os.path.join(
    tempfile.mkdtemp(prefix="tbms_test_"), "test.db"
)

from app import create_app  # noqa: E402
from config import Config  # noqa: E402


class SmokeTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmpdir = os.path.dirname(os.environ["DB_PATH"])
        cls.db_path = os.environ["DB_PATH"]

    def setUp(self):
        # Fresh database for every test so state never leaks between tests.
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.app = create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def tearDown(self):
        pass

    # ---- page rendering ---------------------------------------------------
    def test_pages_render(self):
        for url in ["/", "/dashboard", "/bookings", "/bookings/add", "/search",
                    "/customers", "/profile", "/sw.js", "/manifest.webmanifest",
                    "/nonexistent"]:
            resp = self.client.get(url)
            if url == "/nonexistent":
                self.assertEqual(resp.status_code, 404)
            else:
                self.assertEqual(resp.status_code, 200, url)

    def test_empty_dashboard(self):
        resp = self.client.get("/dashboard")
        self.assertIn(b"No bookings yet", resp.data)

    # ---- validation -------------------------------------------------------
    def test_invalid_booking_rejected(self):
        resp = self.client.post("/bookings/add", data={
            "customer_name": "",
            "destination": "",
            "departure_date": "",
            "return_date": "2026-09-01",
            "trip_type": "round-trip",
            "price_per_traveler": "abc",
            "travelers[0][full_name]": "",
        }, follow_redirects=True)
        self.assertNotIn(b"Booking TB-", resp.data)  # invalid: nothing saved
        self.assertNotIn(b"created successfully", resp.data)
        self.assertIn(b"Contact person name is required.", resp.data)
        self.assertIn(b"Destination is required.", resp.data)
        self.assertIn(b"Departure date is required.", resp.data)
        self.assertIn(b"Price must be a valid number.", resp.data)
        self.assertIn(b"Traveler 1: full name is required.", resp.data)

    def test_return_before_departure_rejected(self):
        resp = self.client.post("/bookings/add", data={
            "customer_name": "Ahmed Ali",
            "destination": "Dubai",
            "departure_date": "2026-09-20",
            "return_date": "2026-09-10",
            "trip_type": "round-trip",
            "price_per_traveler": "100",
            "travelers[0][full_name]": "Ahmed Ali",
        }, follow_redirects=True)
        self.assertIn(b"Return date cannot be before the departure date.", resp.data)

    # ---- full CRUD with many travelers ------------------------------------
    def test_create_read_update_delete(self):
        # Create
        resp = self.client.post("/bookings/add", data={
            "customer_name": "Fatima Hassan",
            "customer_phone": "+234 800 000 0000",
            "customer_email": "fatima@example.com",
            "destination": "Dubai",
            "departure_date": "2026-09-10",
            "return_date": "2026-09-20",
            "trip_type": "round-trip",
            "price_per_traveler": "150.50",
            "travelers[0][full_name]": "Ahmed Ali",
            "travelers[0][phone]": "+1 111",
            "travelers[1][full_name]": "Fatima Hassan",
            "travelers[1][passport_number]": "P123456",
            "travelers[2][full_name]": "Mohamed Omar",
            "travelers[2][date_of_birth]": "1990-05-15",
        }, follow_redirects=True)
        self.assertIn(b"Booking TB-2026-0001 created successfully", resp.data)
        self.assertIn(b"3 traveler(s)", resp.data)

        # Detail page shows all travelers
        resp = self.client.get("/bookings/1")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Ahmed Ali", resp.data)
        self.assertIn(b"Fatima Hassan", resp.data)
        self.assertIn(b"Mohamed Omar", resp.data)
        self.assertIn(b"P123456", resp.data)
        # total = 150.50 * 3 = 451.50
        self.assertIn(b"451.50", resp.data)

        # Dashboard reflects real stats
        resp = self.client.get("/dashboard")
        self.assertIn(b"Total Bookings", resp.data)
        self.assertIn(b">1<", resp.data)

        # Edit: add a traveler and change price -> 200 * 4 = 800
        resp = self.client.post("/bookings/1/edit", data={
            "customer_name": "Fatima Hassan",
            "destination": "Dubai",
            "departure_date": "2026-09-10",
            "return_date": "2026-09-20",
            "trip_type": "round-trip",
            "price_per_traveler": "200",
            "status": "confirmed",
            "travelers[0][full_name]": "Ahmed Ali",
            "travelers[1][full_name]": "Fatima Hassan",
            "travelers[2][full_name]": "Mohamed Omar",
            "travelers[3][full_name]": "Aisha Abdullahi",
        }, follow_redirects=True)
        self.assertIn(b"Booking TB-2026-0001 updated successfully", resp.data)
        resp = self.client.get("/bookings/1")
        self.assertIn(b"Aisha Abdullahi", resp.data)
        self.assertIn(b"800.00", resp.data)
        self.assertIn(b">4<", resp.data)

        # Search by traveler name
        resp = self.client.get("/search?q=Aisha")
        self.assertIn(b"TB-2026-0001", resp.data)

        # Search by status filter
        resp = self.client.get("/search?status=confirmed")
        self.assertIn(b"TB-2026-0001", resp.data)
        resp = self.client.get("/search?status=pending")
        self.assertNotIn(b"TB-2026-0001", resp.data)

        # Customers page derived from bookings
        resp = self.client.get("/customers")
        self.assertIn(b"Fatima Hassan", resp.data)

        # Delete
        resp = self.client.post("/bookings/1/delete", follow_redirects=True)
        self.assertIn(b"and its travelers were deleted", resp.data)
        resp = self.client.get("/bookings/1")
        self.assertEqual(resp.status_code, 404)

        # No orphan travelers remain
        import sqlite3
        conn = sqlite3.connect(self.app.config["DB_PATH"])
        count = conn.execute("SELECT COUNT(*) FROM travelers").fetchone()[0]
        conn.close()
        self.assertEqual(count, 0)

    def test_one_way_booking(self):
        resp = self.client.post("/bookings/add", data={
            "customer_name": "Yusuf Hassan",
            "destination": "Cairo",
            "departure_date": "2026-10-01",
            "return_date": "",
            "trip_type": "one-way",
            "price_per_traveler": "80",
            "travelers[0][full_name]": "Yusuf Hassan",
        }, follow_redirects=True)
        self.assertIn(b"created successfully", resp.data)

    def test_delete_missing_booking(self):
        resp = self.client.post("/bookings/999/delete")
        self.assertEqual(resp.status_code, 404)

    # ---- customer deletion -------------------------------------------------
    def test_delete_customer_removes_all_their_bookings(self):
        base = {
            "destination": "Dubai",
            "departure_date": "2026-09-10",
            "return_date": "",
            "trip_type": "one-way",
            "price_per_traveler": "100",
            "travelers[0][full_name]": "Sameer Adam",
        }
        for i in range(2):
            data = dict(base)
            data["customer_name"] = "Sameer Adam"
            data["customer_phone"] = "+234 111"
            data["customer_email"] = "sameer@example.com"
            resp = self.client.post("/bookings/add", data=data,
                                    follow_redirects=True)
            self.assertIn(b"created successfully", resp.data)

        # A different customer must NOT be affected.
        other = dict(base)
        other["customer_name"] = "Nadia Bello"
        other["customer_phone"] = "+234 222"
        other["customer_email"] = "nadia@example.com"
        self.client.post("/bookings/add", data=other, follow_redirects=True)

        resp = self.client.get("/customers")
        self.assertIn(b"Sameer Adam", resp.data)
        self.assertIn(b"Nadia Bello", resp.data)

        # Delete Sameer -> both of his bookings disappear, Nadia stays.
        resp = self.client.post("/customers/delete", data={
            "customer_name": "Sameer Adam",
            "customer_phone": "+234 111",
            "customer_email": "sameer@example.com",
        }, follow_redirects=True)
        self.assertIn(b"Sameer Adam", resp.data)
        self.assertIn(b"2 bookings", resp.data)

        resp = self.client.get("/customers")
        self.assertNotIn(b"Sameer Adam", resp.data)
        self.assertIn(b"Nadia Bello", resp.data)

        resp = self.client.post("/customers/delete", data={
            "customer_name": "Nadia Bello",
            "customer_phone": "+234 222",
            "customer_email": "nadia@example.com",
        }, follow_redirects=True)
        self.assertIn(b"Nadia Bello", resp.data)
        self.assertIn(b"1 booking", resp.data)

        resp = self.client.get("/bookings")
        self.assertIn(b"No bookings yet", resp.data)

    # ---- authentication (single demo account; registration disabled) ------
    def test_register_disabled(self):
        resp = self.client.get("/register")
        self.assertEqual(resp.status_code, 404)

    def test_single_demo_account_enforced(self):
        users = self.app.storage.get_all_users()
        self.assertEqual(len(users), 1)
        self.assertEqual(users[0].email.lower(), "demo@gnail.com")

    def test_demo_login_logout(self):
        resp = self.client.post("/login", data={
            "email": "demo@gnail.com",
            "password": "demo12345",
        }, follow_redirects=True)
        self.assertIn(b"Welcome back, Demo User!", resp.data)
        self.assertIn(b"Signed in", resp.data)

        # Profile shows the demo account
        resp = self.client.get("/profile")
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b"Demo User", resp.data)

        # Profile update allowed with the correct current password
        resp = self.client.post("/profile/update", data={
            "full_name": "Demo User",
            "email": "demo@gnail.com",
            "phone": "+1 555 0100",
            "current_password": "demo12345",
            "new_password": "",
            "confirm_password": "",
        }, follow_redirects=True)
        self.assertIn(b"Profile updated successfully.", resp.data)
        self.assertNotIn(b"demo12345", resp.data)

        # Wrong current password is rejected
        resp = self.client.post("/profile/update", data={
            "full_name": "Demo User",
            "email": "demo@gnail.com",
            "phone": "",
            "current_password": "wrongpass",
            "new_password": "",
            "confirm_password": "",
        }, follow_redirects=True)
        self.assertIn(b"Current password is incorrect.", resp.data)

        # Logout clears the session
        resp = self.client.get("/logout", follow_redirects=True)
        self.assertIn(b"You have been logged out.", resp.data)
        resp = self.client.get("/profile")
        self.assertIn(b"browsing as a guest", resp.data)

    def test_login_invalid(self):
        resp = self.client.post("/login", data={
            "email": "nobody@example.com",
            "password": "whatever",
        }, follow_redirects=True)
        self.assertIn(b"Invalid email or password.", resp.data)

    def test_demo_password_rejected_when_invalid(self):
        resp = self.client.post("/login", data={
            "email": "demo@gnail.com",
            "password": "wrong-pass",
        }, follow_redirects=True)
        self.assertIn(b"Invalid email or password.", resp.data)

    def test_guest_cannot_edit_profile(self):
        resp = self.client.post("/profile/update", data={
            "full_name": "Hacker",
            "email": "hacker@example.com",
            "phone": "",
            "current_password": "x",
            "new_password": "",
            "confirm_password": "",
        }, follow_redirects=True)
        self.assertIn(b"Please sign in to update your profile.", resp.data)
        # Redirected to the sign-in page (guest cannot edit).
        self.assertIn(b"Welcome back", resp.data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
