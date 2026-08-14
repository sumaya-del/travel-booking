"""Seed the database with 8 sample customers and their bookings/travelers.

This is an OPTIONAL helper for demonstrating / testing the application. The
application itself starts empty and never fabricates data; this script only
inserts the explicit records below when you choose to run it.

It works with the active storage backend (SQLite by default, Supabase when
configured via .env).

Run (from the project root):
    python seed.py            # refuses if the database already has bookings
    python seed.py --force    # seeds anyway (useful for a fresh Supabase schema)
"""

import argparse
import sys

from app import create_app
from models import Booking, Traveler


# Each entry is one customer with one booking made up of many travelers.
# (name, phone, passport/ID, date of birth)
SEED_DATA = [
    {
        "customer_name": "Ahmed Ali",
        "customer_phone": "+234 801 234 5678",
        "customer_email": "ahmed.ali@example.com",
        "destination": "Dubai",
        "departure_date": "2026-09-10",
        "return_date": "2026-09-20",
        "trip_type": "round-trip",
        "price_per_traveler": 250.00,
        "status": "pending",
        "travelers": [
            ("Ahmed Ali", "+234 801 234 5678", "P12345678", "1985-03-14"),
            ("Fatima Ali", "+234 801 234 5679", "P12345679", "1988-07-22"),
            ("Omar Ali", "+234 801 234 5680", "P12345680", "2015-11-02"),
        ],
    },
    {
        "customer_name": "Fatima Hassan",
        "customer_phone": "+234 802 345 6789",
        "customer_email": "fatima.hassan@example.com",
        "destination": "Istanbul",
        "departure_date": "2026-10-05",
        "return_date": "2026-10-15",
        "trip_type": "round-trip",
        "price_per_traveler": 320.00,
        "status": "confirmed",
        "travelers": [
            ("Fatima Hassan", "+234 802 345 6789", "P23456789", "1992-01-30"),
            ("Hassan Ibrahim", "+234 802 345 6790", "P23456790", "1968-09-12"),
        ],
    },
    {
        "customer_name": "Mohamed Omar",
        "customer_phone": "+20 100 555 1234",
        "customer_email": "mohamed.omar@example.com",
        "destination": "Cairo",
        "departure_date": "2026-11-01",
        "return_date": "",
        "trip_type": "one-way",
        "price_per_traveler": 140.00,
        "status": "pending",
        "travelers": [
            ("Mohamed Omar", "+20 100 555 1234", "E90123456", "1980-04-18"),
        ],
    },
    {
        "customer_name": "Aisha Abdullahi",
        "customer_phone": "+234 803 456 7890",
        "customer_email": "aisha.abdullahi@example.com",
        "destination": "London",
        "departure_date": "2026-12-12",
        "return_date": "2027-01-02",
        "trip_type": "round-trip",
        "price_per_traveler": 610.00,
        "status": "confirmed",
        "travelers": [
            ("Aisha Abdullahi", "+234 803 456 7890", "P34567890", "1995-06-25"),
            ("Bello Abdullahi", "+234 803 456 7891", "P34567891", "1990-02-11"),
            ("Maryam Abdullahi", "+234 803 456 7892", "P34567892", "2017-08-09"),
            ("Adam Abdullahi", "+234 803 456 7893", "P34567893", "2019-03-27"),
        ],
    },
    {
        "customer_name": "Yusuf Hassan",
        "customer_phone": "+966 50 123 4567",
        "customer_email": "yusuf.hassan@example.com",
        "destination": "Jeddah",
        "departure_date": "2027-01-20",
        "return_date": "",
        "trip_type": "one-way",
        "price_per_traveler": 180.00,
        "status": "cancelled",
        "travelers": [
            ("Yusuf Hassan", "+966 50 123 4567", "K98765432", "1975-10-05"),
            ("Amina Hassan", "+966 50 123 4568", "K98765433", "1978-12-19"),
        ],
    },
    {
        "customer_name": "Khadija Bello",
        "customer_phone": "+234 804 567 8901",
        "customer_email": "khadija.bello@example.com",
        "destination": "Paris",
        "departure_date": "2027-02-14",
        "return_date": "2027-02-24",
        "trip_type": "round-trip",
        "price_per_traveler": 540.00,
        "status": "pending",
        "travelers": [
            ("Khadija Bello", "+234 804 567 8901", "P45678901", "1987-05-08"),
            ("Sani Bello", "+234 804 567 8902", "P45678902", "1983-01-17"),
            ("Hauwa Bello", "+234 804 567 8903", "P45678903", "2012-09-04"),
            ("Musa Bello", "+234 804 567 8904", "P45678904", "2014-07-15"),
            ("Nana Bello", "+234 804 567 8905", "P45678905", "2018-11-30"),
        ],
    },
    {
        "customer_name": "Ibrahim Musa",
        "customer_phone": "+1 212 555 0199",
        "customer_email": "ibrahim.musa@example.com",
        "destination": "New York",
        "departure_date": "2027-03-08",
        "return_date": "2027-03-22",
        "trip_type": "round-trip",
        "price_per_traveler": 780.00,
        "status": "confirmed",
        "travelers": [
            ("Ibrahim Musa", "+1 212 555 0199", "A34567890", "1989-08-21"),
            ("Halima Musa", "+1 212 555 0200", "A34567891", "1991-04-16"),
            ("Suleiman Musa", "+1 212 555 0201", "A34567892", "2010-10-02"),
        ],
    },
    {
        "customer_name": "Zainab Abdullah",
        "customer_phone": "+234 805 678 9012",
        "customer_email": "zainab.abdullah@example.com",
        "destination": "Abuja",
        "departure_date": "2027-04-01",
        "return_date": "",
        "trip_type": "one-way",
        "price_per_traveler": 95.00,
        "status": "cancelled",
        "travelers": [
            ("Zainab Abdullah", "+234 805 678 9012", "P56789012", "1998-02-03"),
            ("Ali Abdullah", "+234 805 678 9013", "P56789013", "1994-06-28"),
        ],
    },
]


def build_booking(record):
    travelers = [
        Traveler(
            full_name=name,
            phone=phone,
            passport_number=passport,
            date_of_birth=dob,
        )
        for name, phone, passport, dob in record["travelers"]
    ]
    booking = Booking(
        customer_name=record["customer_name"],
        customer_phone=record["customer_phone"],
        customer_email=record["customer_email"],
        destination=record["destination"],
        departure_date=record["departure_date"],
        return_date=record["return_date"],
        trip_type=record["trip_type"],
        price_per_traveler=record["price_per_traveler"],
        status=record["status"],
        travelers=travelers,
    )
    booking.total_price = booking.price_per_traveler * booking.number_of_travelers
    return booking


def main():
    parser = argparse.ArgumentParser(
        description="Seed the active storage backend with sample bookings."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Seed even if bookings already exist.",
    )
    args = parser.parse_args()

    app = create_app()
    storage = app.storage

    if not args.force:
        existing = storage.dashboard_stats()["total_bookings"]
        if existing > 0:
            sys.exit(
                "Database already contains bookings; refusing to seed twice.\n"
                "Delete instance/travel_booking.db first to reseed, or create "
                "more bookings through the UI, or pass --force."
            )

    created = 0
    travelers_created = 0
    for record in SEED_DATA:
        saved = storage.create_booking(build_booking(record))
        created += 1
        travelers_created += saved.number_of_travelers
        print(
            f"  {saved.booking_ref}  {saved.customer_name:<18} "
            f"{saved.destination:<12} {saved.number_of_travelers:>2} traveler(s) "
            f"[{saved.status}]"
        )

    stats = storage.dashboard_stats()
    print("\nDone.")
    print(f"  Customers: {created}")
    print(f"  Bookings:  {stats['total_bookings']}")
    print(f"  Travelers: {travelers_created}")
    print(f"  Revenue:   {stats['revenue']:,.2f}")


if __name__ == "__main__":
    main()