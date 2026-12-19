import io
import pytest

from app import create_app
from app.extensions import db
from app.models import Complaint, Contract, Parcel, Revenue, User
from config import TestConfig


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, user="admin", pw="Admin@123"):
    return client.post("/login", data={"username": user, "password": pw}, follow_redirects=True)


# --- Milestone 2: auth ---
def test_login_required_redirect(client):
    r = client.get("/")
    assert r.status_code == 302 and "/login" in r.headers["Location"]


def test_admin_login_and_logout(client):
    r = login(client)
    assert b"Dashboard" in r.data
    r = client.post("/logout", follow_redirects=True)
    assert b"signed out" in r.data


def test_bad_login(client):
    assert b"Invalid username" in login(client, pw="wrong").data


def test_registration_needs_approval(client, app):
    r = client.post("/register", data={"full_name": "Test User", "username": "tuser", "email": "t@x.com",
                                       "password": "Passw0rdX", "confirm": "Passw0rdX"}, follow_redirects=True)
    assert b"approve" in r.data
    assert b"awaiting administrator approval" in login(client, "tuser", "Passw0rdX").data
    login(client)
    with app.app_context():
        uid = User.query.filter_by(username="tuser").first().id
    client.post(f"/users/{uid}/approve")
    client.post("/logout")
    assert b"Dashboard" in login(client, "tuser", "Passw0rdX").data


def test_weak_password_rejected(client):
    r = client.post("/register", data={"full_name": "A", "username": "abc", "email": "a@b.co",
                                       "password": "short", "confirm": "short"})
    assert b"Password needs" in r.data


def test_staff_cannot_open_admin_pages(client, app):
    with app.app_context():
        u = User(username="s1", full_name="S", email="s@x.com", role="staff", active=True)
        u.set_password("Passw0rdX"); db.session.add(u); db.session.commit()
    login(client, "s1", "Passw0rdX")
    assert client.get("/users").status_code == 403


# --- Milestones 3-8 ---
def test_dashboard_pages_load(client):
    login(client)
    for url in ["/", "/complaints/", "/parcels/", "/vendors/", "/contracts/", "/revenue/",
                "/revenue/summary", "/staff/", "/documents/", "/users", "/complaints/new", "/password"]:
        assert client.get(url).status_code == 200, url


def test_complaint_lifecycle(client, app):
    login(client)
    client.post("/complaints/new", data={"passenger_name": "Asha", "category": "Delay", "priority": "High",
                                         "status": "Open", "description": "Train late 3 hrs"})
    with app.app_context():
        c = Complaint.query.first()
        assert c.ref_no == f"CMP-{c.id:05d}"
        cid = c.id
    client.post(f"/complaints/{cid}/edit", data={"passenger_name": "Asha", "category": "Delay", "priority": "High",
                                                 "status": "Resolved", "description": "x", "resolution": "Informed"})
    with app.app_context():
        assert db.session.get(Complaint, cid).status == "Resolved"
    assert b"Asha" in client.get("/complaints/?q=asha").data


def test_complaint_validation(client, app):
    login(client)
    r = client.post("/complaints/new", data={"passenger_name": "", "category": "Delay"})
    assert b"is required" in r.data
    with app.app_context():
        assert Complaint.query.count() == 0


def test_parcel_charge_calculation(client, app):
    login(client)
    client.post("/parcels/new", data={"sender": "A", "receiver": "B", "origin": "X", "destination": "Y",
                                      "weight_kg": "20", "rate_per_kg": "12.5", "status": "Booked", "booked_on": "2026-01-05"})
    with app.app_context():
        p = Parcel.query.first()
        assert p.charges == 250.0 and p.booking_no.startswith("PRC-")


def test_parcel_rejects_zero_weight(client, app):
    login(client)
    client.post("/parcels/new", data={"sender": "A", "receiver": "B", "origin": "X", "destination": "Y",
                                      "weight_kg": "0", "rate_per_kg": "12", "status": "Booked", "booked_on": "2026-01-05"})
    with app.app_context():
        assert Parcel.query.count() == 0


def test_vendor_contract_flow_and_date_validation(client, app):
    login(client)
    client.post("/vendors/new", data={"name": "V1", "category": "Catering", "status": "Active"})
    with app.app_context():
        vid = db.session.query(__import__("app.models", fromlist=["Vendor"]).Vendor).first().id
    bad = {"vendor_id": vid, "title": "T", "start_date": "2026-05-01", "end_date": "2026-01-01",
           "annual_value": "1000", "status": "Active"}
    assert b"End date cannot" in client.post("/contracts/new", data=bad).data
    ok = dict(bad, end_date="2027-05-01")
    client.post("/contracts/new", data=ok)
    with app.app_context():
        assert Contract.query.count() == 1
        assert Contract.query.first().contract_no.startswith("CON-")


def test_revenue_entry_summary_export(client, app):
    login(client)
    client.post("/revenue/new", data={"entry_date": "2026-03-01", "source": "Parking", "station": "Central", "amount": "5000"})
    with app.app_context():
        assert Revenue.query.count() == 1
    assert b"5,000.00" in client.get("/revenue/summary").data
    r = client.get("/revenue/export.csv")
    assert r.mimetype == "text/csv" and b"Parking" in r.data


def test_staff_unique_emp_no(client):
    login(client)
    d = {"emp_no": "E1", "name": "N", "designation": "D", "department": "Commercial", "status": "Active"}
    client.post("/staff/new", data=d)
    assert b"already exists" in client.post("/staff/new", data=d).data


def test_document_upload_download_and_block_bad_type(client):
    login(client)
    r = client.post("/documents/upload", data={"title": "Circular", "category": "Circular / Order",
                    "file": (io.BytesIO(b"hello"), "c.txt")}, content_type="multipart/form-data", follow_redirects=True)
    assert b"Document uploaded" in r.data
    assert client.get("/documents/1/download").data == b"hello"
    r = client.post("/documents/upload", data={"title": "Bad", "file": (io.BytesIO(b"x"), "evil.exe")},
                    content_type="multipart/form-data")
    assert b"not allowed" in r.data


def test_staff_user_cannot_delete(client, app):
    with app.app_context():
        u = User(username="s2", full_name="S", email="s2@x.com", role="staff", active=True)
        u.set_password("Passw0rdX"); db.session.add(u); db.session.commit()
    login(client)
    client.post("/revenue/new", data={"entry_date": "2026-03-01", "source": "Parking", "amount": "10"})
    client.post("/logout")
    login(client, "s2", "Passw0rdX")
    assert client.post("/revenue/1/delete").status_code == 403


def test_csrf_enforced():
    from config import Config
    class C(TestConfig):
        CSRF_ENABLED = True
    app = create_app(C)
    c = app.test_client()
    assert c.post("/login", data={"username": "admin", "password": "Admin@123"}).status_code == 400


def test_demo_seed(app):
    from app.seed import seed_demo
    with app.app_context():
        seed_demo()
        assert Complaint.query.count() == 3 and Revenue.query.count() == 24
