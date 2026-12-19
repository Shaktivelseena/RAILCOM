# RAILCOM — Railway Commercial Department System

A Flask web application with a classic white-and-blue interface for running a railway
commercial department: passenger complaints, parcels, vendors and contracts, revenue,
staff records and documents.

## Quick start

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

Open http://127.0.0.1:5000

**First login:** username `admin`, password `Admin@123`.
Change it immediately from *Change password* (or set `RAILCOM_ADMIN_PASSWORD` before the first run).

Optional sample data: `flask --app wsgi seed-demo`

## Milestones delivered

| # | Milestone | Where |
|---|-----------|-------|
| 1 | Project setup and premium UI | `app/__init__.py`, `app/static/css/style.css`, `templates/base.html` |
| 2 | Login, registration, authentication | `app/auth.py` — hashed passwords, admin approval of new accounts, CSRF protection |
| 3 | Admin dashboard | `app/admin.py` — KPIs, revenue and complaint charts, user management |
| 4 | Passenger complaints | Register, search, filter, status workflow, auto reference `CMP-00001` |
| 5 | Parcel management | Booking, automatic charges (weight × rate), tracking status, `PRC-00001` |
| 6 | Vendors and contracts | Vendor register, contracts with date and value validation, expiry alerts |
| 7 | Revenue management | Entries by source/station, monthly trends, CSV export |
| 8 | Staff and documents | Staff records, secure document upload/download (type + size limited) |
| 9 | Database integration and testing | SQLAlchemy models (SQLite default, PostgreSQL via `DATABASE_URL`), 18 automated tests |
| 10 | Deployment and documentation | Dockerfile, Procfile, gunicorn, `docs/DEPLOYMENT.md`, `docs/USER_GUIDE.md` |

## Roles

* **admin** — everything, including deleting records and approving user accounts.
* **staff** — create and edit records; cannot delete or manage users.

## Testing

```bash
python -m pytest -q
```

## Project layout

```
app/            application package (blueprints, models, templates, static)
tests/          pytest suite
docs/           deployment guide and user guide
config.py       configuration (environment-driven)
run.py          development server
wsgi.py         production entry point
```
