from datetime import date, datetime

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db, login_manager


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="staff", nullable=False)  # admin / staff
    active = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    @property
    def is_active(self):  # Flask-Login hook
        return self.active

    @property
    def is_admin(self):
        return self.role == "admin"


@login_manager.user_loader
def load_user(uid):
    return db.session.get(User, int(uid))


class Complaint(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ref_no = db.Column(db.String(20), unique=True)
    passenger_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    pnr = db.Column(db.String(12))
    train_no = db.Column(db.String(10))
    category = db.Column(db.String(40), nullable=False)
    priority = db.Column(db.String(10), default="Medium", nullable=False)
    description = db.Column(db.Text, nullable=False)
    status = db.Column(db.String(20), default="Open", nullable=False)
    resolution = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Parcel(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    booking_no = db.Column(db.String(20), unique=True)
    sender = db.Column(db.String(100), nullable=False)
    receiver = db.Column(db.String(100), nullable=False)
    origin = db.Column(db.String(60), nullable=False)
    destination = db.Column(db.String(60), nullable=False)
    train_no = db.Column(db.String(10))
    description = db.Column(db.String(200))
    weight_kg = db.Column(db.Float, nullable=False)
    rate_per_kg = db.Column(db.Float, nullable=False)
    charges = db.Column(db.Float, default=0)
    status = db.Column(db.String(20), default="Booked", nullable=False)
    booked_on = db.Column(db.Date, default=date.today)


class Vendor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(40), nullable=False)
    contact_person = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    address = db.Column(db.String(200))
    status = db.Column(db.String(20), default="Active", nullable=False)
    contracts = db.relationship("Contract", backref="vendor", cascade="all, delete-orphan")


class Contract(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contract_no = db.Column(db.String(20), unique=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey("vendor.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    station = db.Column(db.String(60))
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    annual_value = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(20), default="Active", nullable=False)
    notes = db.Column(db.Text)


class Revenue(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    entry_date = db.Column(db.Date, nullable=False, default=date.today)
    source = db.Column(db.String(40), nullable=False)
    station = db.Column(db.String(60))
    description = db.Column(db.String(200))
    amount = db.Column(db.Float, nullable=False)
    mode = db.Column(db.String(20), default="Online")


class Staff(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    emp_no = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    designation = db.Column(db.String(60), nullable=False)
    department = db.Column(db.String(60), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(120))
    joining_date = db.Column(db.Date)
    status = db.Column(db.String(20), default="Active", nullable=False)
    documents = db.relationship("Document", backref="staff", lazy=True)


class Document(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(40), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    original_name = db.Column(db.String(255), nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey("staff.id"))
    uploaded_by = db.Column(db.String(40))
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
