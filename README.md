# Travel Booking Management System

A complete, professional travel booking management system built with **Flask** and **Bootstrap 5**.

Manage travel bookings, travelers, destinations, dates, and payments in one organized system. One booking can contain **one or many travelers**, and every traveler's information is created, read, updated, and deleted together with its booking.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue) ![Flask](https://img.shields.io/badge/Flask-3.0-green) ![Bootstrap](https://img.shields.io/badge/Bootstrap-5-purple)

---

## Features

- **Dashboard** with live statistics computed from real stored data:
  - Total bookings, total travelers, pending / confirmed / cancelled counts, total revenue
  - **Bookings by Status** — donut + bars that update from the real bookings
  - **Top Destinations** — automatically ranked from the actual booking records
  - Recent bookings table (booking ID, destination, travelers, dates, trip type, price, status)
  - Professional empty state when there is no data
- **Complete CRUD** for bookings:
  - Create, view, edit, delete
  - Delete removes the booking **and all of its travelers** (no orphans)
- **One booking, many travelers**:
  - Add / remove / edit any number of travelers (1, 2, 5, 10, 20, 50+…)
  - Traveler fields: full name, phone, passport/ID number, date of birth
  - Traveler count and **total price = price per traveler × travelers** update automatically
- **Search & filters**: destination, traveler name, booking ID, status, trip type, and departure date range — all against real stored data
- **Customers page**: contact/phone/email information derived from real bookings
- **User accounts**: exactly **one** login account — `demo@gnail.com` / `demo12345`
  (configured in `config.py`). Sign-up/registration is disabled and the app
  enforces the single account at startup. Signed-in users can edit their profile
  (name, email, phone, password) while guests see the standard read-only view
- **Demo data**: `python seed.py --reset` loads **12 customers and 16 bookings**
  (Dubai ×5, London ×4, Istanbul ×3, New York ×2, Maldives ×2)
- **Server-side and client-side validation** (dates, required fields, prices, traveler names)
- **Flash messages** for every success and error
- Trip types: **One-way** / **Round-trip**; statuses: **Pending** / **Confirmed** / **Cancelled** (new bookings start **Pending**)
- Professional, responsive Bootstrap 5 UI (desktop, tablet, mobile)

---

## Project structure

```
travel_booking/
│
├── app.py                    # Flask app factory + entry point
├── config.py                 # Configuration (secret key, DB path, currency)
├── requirements.txt          # Python dependencies
├── README.md
│
├── routes/                   # Blueprints
│   ├── __init__.py
│   ├── forms.py              # Server-side validation + form parsing
│   ├── dashboard.py          # Landing page, dashboard, logout
│   ├── bookings.py           # Booking CRUD + search
│   └── customers.py          # Customers + profile
│
├── models/                   # Domain models
│   ├── __init__.py
│   └── booking.py            # Booking & Traveler dataclasses
│
├── storage/                  # Storage layer (swappable)
│   ├── __init__.py           # build_storage() factory
│   ├── base.py               # BookingStorage interface
│   └── sqlite.py             # SQLite implementation (local, zero-setup)
│
├── instance/                 # Created at runtime; holds travel_booking.db
│
├── templates/                # Jinja2 templates
│   ├── base.html
│   ├── index.html            # Landing page
│   ├── dashboard.html
│   ├── bookings.html
│   ├── booking_form.html     # Add / Edit booking (multi-traveler)
│   ├── booking_detail.html
│   ├── _traveler_row.html    # Reusable traveler row partial
│   ├── search.html
│   ├── customers.html
│   ├── profile.html
│   ├── 404.html
│   └── 500.html
│
└── static/
    ├── css/style.css         # Custom styles
    ├── js/app.js             # Dynamic travelers, totals, validation, sidebar
    ├── img/travel-backdrop.svg  # Airplane/tropical scene behind the left menu
    ├── img/app-icon.svg/.png    # Installable-app icons (PWA)
    ├── manifest.json            # Web app manifest (installable on mobile)
    ├── sw.js                    # Service worker (offline shell, PWA)
    └── vendor/               # Locally vendored Bootstrap 5 + Bootstrap Icons
```

---

## Installation

### 1. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

- Windows (PowerShell): `venv\Scripts\Activate`
- Windows (cmd): `venv\Scripts\activate.bat`
- macOS / Linux: `source venv/bin/activate`

### 2. Install requirements

```bash
pip install -r requirements.txt
```

### 3. Run the application (local development)

```bash
python app.py
```

Open <http://127.0.0.1:5000> in your browser.

Sign in with the single demo account (`demo@gnail.com` / `demo12345`), which the
application creates automatically on first run. No other account can be created.
On a fresh SQLite database the booking data starts empty until you run
`python seed.py --reset` (loads 12 customers + 16 bookings) or create bookings
through the UI.

### Deployment with gunicorn

```bash
gunicorn app:app
```

> On Render.com gunicorn must bind to the port Render provides:
> `gunicorn app:app --bind 0.0.0.0:$PORT` (already configured in `Procfile` and `render.yaml`).

---

## How booking & multiple-traveler functionality works

1. **Add Booking** — fill in the booking details (destination, departure/return dates, trip type, price per traveler, contact person). One traveler form is shown by default.
2. Click **+ Add Traveler** to add more traveler forms (each with full name, phone, passport/ID, date of birth). Click **Remove Traveler** to remove one.
3. The **Number of Travelers** badge and the **Total Price** (price per traveler × travelers) update automatically as forms are added/removed.
4. Submitting saves the booking and all travelers **as one unit**. Both frontend (JavaScript) and backend (Flask) validation run, so invalid bookings are never saved.
5. **Edit** replaces the travelers list for that booking, keeping it in sync.
6. **Delete** removes the booking and every traveler that belongs to it.

---

## Supabase (PostgreSQL) setup

The storage layer already ships with a Supabase backend (`storage/supabase.py`) that
talks to your project through the same `BookingStorage` interface — zero changes to
routes or templates.

1. **Create the tables** (one-time): open your Supabase Dashboard → **SQL Editor**,
   paste the whole `supabase/schema.sql` file, and click **Run**. It creates
   `bookings`, `travelers`, and `users` with permissive anon policies.
2. **Configure**: copy `.env.example` to `.env` and set:
   ```
   SUPABASE_URL=https://<project-ref>.supabase.co
   SUPABASE_ANON_KEY=<your anon key>   # Project Settings > API
   ```
   `.env` is gitignored — never commit real keys.
3. **Run** the app (`python app.py` or `gunicorn app:app`). The backend auto-switches:
   - `STORAGE_BACKEND=auto` → Supabase when URL + key are set, otherwise SQLite
   - `STORAGE_BACKEND=sqlite` / `STORAGE_BACKEND=supabase` → force a backend
4. **(Optional)** Push the sample data: `python seed.py --force`

### Swapping to a different Supabase setup
The current local sign-in (`routes/auth.py`) can be replaced with **Supabase Auth**
without touching templates — the session flow stays identical.

---

## Deploying to GitHub + Render.com

1. **Create the GitHub repository** (e.g. `travel-booking`) and push this project:
   ```bash
   git init
   git add .
   git commit -m "first commit"
   git branch -M main
   git remote add origin https://github.com/<your-user>/travel-booking.git
   git push -u origin main
   ```
   `.env` and `instance/` are gitignored — **never commit real keys**.

2. **Create a Render web service**:
   - Dashboard → **New** → **Web Service** → connect the GitHub repo.
   - Render auto-detects `render.yaml` (or set manually):
     - Build command: `pip install -r requirements.txt`
     - Start command: `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
   - Set environment variables (secrets):
     - `SUPABASE_URL=https://<project-ref>.supabase.co`
     - `SUPABASE_ANON_KEY=<your anon key>` (Project Settings > API)
     - `SECRET_KEY=<long random string>`
     - `STORAGE_BACKEND=auto`
   - Deploy. Health check path is `/`.

3. Supabase tables are created once (see **Supabase setup** above); the app
   reads/writes them from Render via PostgREST — no local database on Render.

No template or frontend changes are required — the UI already renders whatever the storage returns.

---

## License

For demonstration and internal business use.
