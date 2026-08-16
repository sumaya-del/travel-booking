"""Seed the database with 12 sample customers and 16 bookings (with travelers).

This is an OPTIONAL helper for demonstrating / testing the application. The
application itself starts empty and never fabricates data; this script only
inserts the explicit records below when you choose to run it.

The system allows exactly ONE login account — the demo account — which the app
creates at startup (see app.py). Nobody else can register.

It works with the active storage backend (SQLite by default, Supabase when
configured via .env).

Run (from the project root):
    python seed.py            # refuses if the database already has bookings
    python seed.py --reset    # wipes existing bookings/travelers, then seeds
    python seed.py --force    # seeds anyway (useful for a fresh Supabase schema)
"""

import argparse
import sys

from app import create_app
from models import Booking, Traveler


# 16 bookings across 12 customers. Destination + status distribution is chosen
# so the dashboard's "Top Destinations" and "Bookings by Status" sections show
# meaningful, live-computed data:
#   Dubai x5  |  London x4  |  Istanbul x3  |  New York x2  |  Maldives x2
#   Pending 5 | Confirmed 8 | Cancelled 3
# Each entry is one booking made up of one or many travelers:
# (name, phone, passport/ID, date of birth)
SEED_DATA = [
    {
        "customer_name": "Ahmed Ali",
        "customer_phone": "+971 50 111 1001",
        "customer_email": "ahmed.ali@example.com",
        "destination": "Dubai",
        "departure_date": "2026-09-10",
        "return_date": "2026-09-20",
        "trip_type": "round-trip",
        "price_per_traveler": 420.00,
        "status": "pending",
        "travelers": [
            ("Ahmed Ali", "+971 50 111 1001", "P12345678", "1985-03-14"),
            ("Fatima Ali", "+971 50 111 1002", "P12345679", "1988-07-22"),
            ("Omar Ali", "+971 50 111 1003", "P12345680", "2015-11-02"),
        ],
    },
    {
        "customer_name": "Fatima Hassan",
        "customer_phone": "+971 50 111 2002",
        "customer_email": "fatima.hassan@example.com",
        "destination": "Dubai",
        "departure_date": "2026-09-22",
        "return_date": "2026-10-02",
        "trip_type": "round-trip",
        "price_per_traveler": 390.00,
        "status": "confirmed",
        "travelers": [
            ("Fatima Hassan", "+971 50 111 2002", "P23456789", "1992-01-30"),
            ("Hassan Ibrahim", "+971 50 111 2003", "P23456790", "1968-09-12"),
        ],
    },
    {
        "customer_name": "Mohamed Omar",
        "customer_phone": "+20 100 555 1234",
        "customer_email": "mohamed.omar@example.com",
        "destination": "Dubai",
        "departure_date": "2026-10-05",
        "return_date": "",
        "trip_type": "one-way",
        "price_per_traveler": 355.00,
        "status": "pending",
        "travelers": [
            ("Mohamed Omar", "+20 100 555 1234", "E90123456", "1980-04-18"),
        ],
    },
    {
        "customer_name": "Aisha Abdullahi",
        "customer_phone": "+234 803 456 7890",
        "customer_email": "aisha.abdullahi@example.com",
        "destination": "Dubai",
        "departure_date": "2026-10-14",
        "return_date": "2026-10-28",
        "trip_type": "round-trip",
        "price_per_traveler": 445.00,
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
        "destination": "Dubai",
        "departure_date": "2026-11-02",
        "return_date": "2026-11-12",
        "trip_type": "round-trip",
        "price_per_traveler": 410.00,
        "status": "cancelled",
        "travelers": [
            ("Yusuf Hassan", "+966 50 123 4567", "K98765432", "1975-10-05"),
            ("Amina Hassan", "+966 50 123 4568", "K98765433", "1978-12-19"),
        ],
    },
    {
        "customer_name": "Zainab Abdullah",
        "customer_phone": "+234 805 678 9012",
        "customer_email": "zainab.abdullah@example.com",
        "destination": "London",
        "departure_date": "2026-11-08",
        "return_date": "2026-11-22",
        "trip_type": "round-trip",
        "price_per_traveler": 650.00,
        "status": "confirmed",
        "travelers": [
            ("Zainab Abdullah", "+234 805 678 9012", "P56789012", "1998-02-03"),
            ("Ali Abdullah", "+234 805 678 9013", "P56789013", "1994-06-28"),
        ],
    },
    {
        "customer_name": "Khadija Bello",
        "customer_phone": "+234 804 567 8901",
        "customer_email": "khadija.bello@example.com",
        "destination": "London",
        "departure_date": "2026-11-18",
        "return_date": "2026-12-02",
        "trip_type": "round-trip",
        "price_per_traveler": 620.00,
        "status": "pending",
        "travelers": [
            ("Khadija Bello", "+234 804 567 8901", "P45678901", "1987-05-08"),
            ("Sani Bello", "+234 804 567 8902", "P45678902", "1983-01-17"),
            ("Hauwa Bello", "+234 804 567 8903", "P45678903", "2012-09-04"),
        ],
    },
    {
        "customer_name": "Ibrahim Musa",
        "customer_phone": "+1 212 555 0199",
        "customer_email": "ibrahim.musa@example.com",
        "destination": "London",
        "departure_date": "2026-12-03",
        "return_date": "",
        "trip_type": "one-way",
        "price_per_traveler": 585.00,
        "status": "confirmed",
        "travelers": [
            ("Ibrahim Musa", "+1 212 555 0199", "A34567890", "1989-08-21"),
        ],
    },
    {
        "customer_name": "Layla Haddad",
        "customer_phone": "+961 70 555 112",
        "customer_email": "layla.haddad@example.com",
        "destination": "London",
        "departure_date": "2026-12-10",
        "return_date": "2026-12-24",
        "trip_type": "round-trip",
        "price_per_traveler": 670.00,
        "status": "cancelled",
        "travelers": [
            ("Layla Haddad", "+961 70 555 112", "L55223344", "1990-11-14"),
            ("Karim Haddad", "+961 70 555 113", "L55223345", "1987-03-09"),
        ],
    },
    {
        "customer_name": "Nour El-Din",
        "customer_phone": "+90 532 555 2211",
        "customer_email": "nour.elding@example.com",
        "destination": "Istanbul",
        "departure_date": "2026-12-16",
        "return_date": "2026-12-26",
        "trip_type": "round-trip",
        "price_per_traveler": 320.00,
        "status": "pending",
        "travelers": [
            ("Nour El-Din", "+90 532 555 2211", "T11223344", "1988-04-05"),
            ("Hana El-Din", "+90 532 555 2212", "T11223345", "1991-09-17"),
            ("Ali El-Din", "+90 532 555 2213", "T11223346", "2016-02-08"),
        ],
    },
    {
        "customer_name": "Sara Khalid",
        "customer_phone": "+90 533 555 3322",
        "customer_email": "sara.khalid@example.com",
        "destination": "Istanbul",
        "departure_date": "2027-01-06",
        "return_date": "2027-01-16",
        "trip_type": "round-trip",
        "price_per_traveler": 340.00,
        "status": "confirmed",
        "travelers": [
            ("Sara Khalid", "+90 533 555 3322", "T55443322", "1993-12-01"),
            ("Malik Khalid", "+90 533 555 3323", "T55443323", "1989-05-20"),
        ],
    },
    {
        "customer_name": "Omar Farouk",
        "customer_phone": "+20 101 222 3344",
        "customer_email": "omar.farouk@example.com",
        "destination": "Istanbul",
        "departure_date": "2027-01-12",
        "return_date": "",
        "trip_type": "one-way",
        "price_per_traveler": 300.00,
        "status": "cancelled",
        "travelers": [
            ("Omar Farouk", "+20 101 222 3344", "E11223344", "1983-07-26"),
        ],
    },
    {
        "customer_name": "Ahmed Ali",
        "customer_phone": "+971 50 111 1001",
        "customer_email": "ahmed.ali@example.com",
        "destination": "New York",
        "departure_date": "2027-01-20",
        "return_date": "2027-02-03",
        "trip_type": "round-trip",
        "price_per_traveler": 780.00,
        "status": "confirmed",
        "travelers": [
            ("Ahmed Ali", "+971 50 111 1001", "P12345678", "1985-03-14"),
            ("Fatima Ali", "+971 50 111 1002", "P12345679", "1988-07-22"),
        ],
    },
    {
        "customer_name": "Fatima Hassan",
        "customer_phone": "+971 50 111 2002",
        "customer_email": "fatima.hassan@example.com",
        "destination": "New York",
        "departure_date": "2027-02-08",
        "return_date": "",
        "trip_type": "one-way",
        "price_per_traveler": 760.00,
        "status": "confirmed",
        "travelers": [
            ("Fatima Hassan", "+971 50 111 2002", "P23456789", "1992-01-30"),
        ],
    },
    {
        "customer_name": "Aisha Abdullahi",
        "customer_phone": "+234 803 456 7890",
        "customer_email": "aisha.abdullahi@example.com",
        "destination": "Maldives",
        "departure_date": "2027-02-15",
        "return_date": "2027-02-25",
        "trip_type": "round-trip",
        "price_per_traveler": 980.00,
        "status": "pending",
        "travelers": [
            ("Aisha Abdullahi", "+234 803 456 7890", "P34567890", "1995-06-25"),
            ("Bello Abdullahi", "+234 803 456 7891", "P34567891", "1990-02-11"),
        ],
    },
    {
        "customer_name": "Zainab Abdullah",
        "customer_phone": "+234 805 678 9012",
        "customer_email": "zainab.abdullah@example.com",
        "destination": "Maldives",
        "departure_date": "2027-03-01",
        "return_date": "2027-03-11",
        "trip_type": "round-trip",
        "price_per_traveler": 1020.00,
        "status": "confirmed",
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
        "--reset",
        action="store_true",
        help="Delete every existing booking/traveler before seeding.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Seed even if bookings already exist.",
    )
    args = parser.parse_args()

    app = create_app()
    storage = app.storage

    if args.reset:
        existing = storage.get_all_bookings()
        for booking in existing:
            storage.delete_booking(booking.id)
        print(f"Cleared {len(existing)} existing booking(s).")

    if not args.force and not args.reset:
        existing = storage.dashboard_stats()["total_bookings"]
        if existing > 0:
            sys.exit(
                "Database already contains bookings; refusing to seed twice.\n"
                "Delete instance/travel_booking.db first to reseed, or create "
                "more bookings through the UI, or pass --force / --reset."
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
    customers = storage.get_customers()
    print("\nDone.")
    print(f"  Customers: {len(customers)}")
    print(f"  Bookings:  {stats['total_bookings']}")
    print(f"  Travelers: {travelers_created}")
    print(f"  Revenue:   {stats['revenue']:,.2f}")


if __name__ == "__main__":
    main()