"""Milestones 4-8: complaints, parcels, vendors/contracts, revenue, staff/documents."""
import csv
import io
import os
import uuid

from flask import (Blueprint, Response, current_app, flash, redirect, render_template,
                   request, send_from_directory, url_for)
from flask_login import current_user, login_required
from sqlalchemy import func
from werkzeug.utils import secure_filename

from .crud import make_crud
from .extensions import db
from .models import Complaint, Contract, Document, Parcel, Revenue, Staff, Vendor
from .utils import admin_required, money

bp = Blueprint("m", __name__)


def _refs(prefix):
    def hook(obj, is_new):
        return None

    def after(obj):
        if not getattr(obj, prefix[1]):
            setattr(obj, prefix[1], f"{prefix[0]}-{obj.id:05d}")
    hook.after_commit = after
    return hook


def opts(*items):
    return [(i, i) for i in items]


# ---------------- Milestone 4: Passenger complaints ----------------
COMPLAINT_CATS = ["Cleanliness", "Catering", "Staff Behaviour", "Ticketing / Refund", "Delay",
                  "Safety & Security", "Coach Amenities", "Station Facilities", "Other"]
COMPLAINT_STATUS = ["Open", "In Progress", "Resolved", "Closed"]

make_crud(
    bp, Complaint, "complaints", "Passenger Complaints",
    subtitle="Register, track and resolve passenger grievances.",
    fields=[
        dict(name="passenger_name", label="Passenger name", required=True),
        dict(name="phone", label="Phone"),
        dict(name="pnr", label="PNR"),
        dict(name="train_no", label="Train number"),
        dict(name="category", label="Category", type="select", choices=opts(*COMPLAINT_CATS), required=True),
        dict(name="priority", label="Priority", type="select", choices=opts("Low", "Medium", "High"), required=True),
        dict(name="status", label="Status", type="select", choices=opts(*COMPLAINT_STATUS), required=True),
        dict(name="description", label="Complaint details", type="textarea", required=True),
        dict(name="resolution", label="Resolution / action taken", type="textarea"),
    ],
    columns=[("ref_no", "Ref", "text"), ("passenger_name", "Passenger", "text"), ("category", "Category", "text"),
             ("train_no", "Train", "text"), ("priority", "Priority", "badge"), ("status", "Status", "badge"),
             ("created_at", "Registered", "date")],
    search=("passenger_name", "ref_no", "pnr", "train_no", "phone"),
    filter_field="status", filter_choices=COMPLAINT_STATUS,
    before_save=_refs(("CMP", "ref_no")),
)


# ---------------- Milestone 5: Parcel management ----------------
PARCEL_STATUS = ["Booked", "In Transit", "Delivered", "Returned"]


def parcel_hook(obj, is_new):
    if obj.weight_kg is None or obj.weight_kg <= 0:
        raise ValueError("Weight must be greater than zero.")
    obj.charges = round(obj.weight_kg * obj.rate_per_kg, 2)


parcel_hook.after_commit = _refs(("PRC", "booking_no")).after_commit

make_crud(
    bp, Parcel, "parcels", "Parcels",
    subtitle="Book parcels and follow them from origin to delivery. Charges = weight × rate.",
    fields=[
        dict(name="sender", label="Sender", required=True),
        dict(name="receiver", label="Receiver", required=True),
        dict(name="origin", label="Origin station", required=True),
        dict(name="destination", label="Destination station", required=True),
        dict(name="train_no", label="Train number"),
        dict(name="description", label="Contents"),
        dict(name="weight_kg", label="Weight (kg)", type="number", required=True),
        dict(name="rate_per_kg", label="Rate per kg (₹)", type="number", required=True),
        dict(name="status", label="Status", type="select", choices=opts(*PARCEL_STATUS), required=True),
        dict(name="booked_on", label="Booking date", type="date", required=True),
    ],
    columns=[("booking_no", "Booking", "text"), ("sender", "Sender", "text"), ("receiver", "Receiver", "text"),
             ("origin", "From", "text"), ("destination", "To", "text"), ("weight_kg", "Kg", "text"),
             ("charges", "Charges", "money"), ("status", "Status", "badge")],
    search=("sender", "receiver", "booking_no", "origin", "destination"),
    filter_field="status", filter_choices=PARCEL_STATUS, before_save=parcel_hook,
)


# ---------------- Milestone 6: Vendors and contracts ----------------
VENDOR_CATS = ["Catering", "Parking", "Advertising", "Cleaning", "Stalls / Kiosk", "Porter Services", "Other"]

make_crud(
    bp, Vendor, "vendors", "Vendors",
    subtitle="Approved vendors and licensees working at stations.",
    fields=[
        dict(name="name", label="Vendor / firm name", required=True),
        dict(name="category", label="Category", type="select", choices=opts(*VENDOR_CATS), required=True),
        dict(name="contact_person", label="Contact person"),
        dict(name="phone", label="Phone"),
        dict(name="email", label="Email", type="email"),
        dict(name="address", label="Address"),
        dict(name="status", label="Status", type="select", choices=opts("Active", "Suspended", "Blacklisted"), required=True),
    ],
    columns=[("name", "Vendor", "text"), ("category", "Category", "text"), ("contact_person", "Contact", "text"),
             ("phone", "Phone", "text"), ("status", "Status", "badge")],
    search=("name", "contact_person", "phone"),
    filter_field="status", filter_choices=["Active", "Suspended", "Blacklisted"],
)


def contract_hook(obj, is_new):
    if obj.end_date < obj.start_date:
        raise ValueError("End date cannot be before the start date.")
    if obj.annual_value is None or obj.annual_value <= 0:
        raise ValueError("Contract value must be greater than zero.")


contract_hook.after_commit = _refs(("CON", "contract_no")).after_commit

make_crud(
    bp, Contract, "contracts", "Contracts",
    subtitle="Contract periods, values and renewal tracking.",
    fields=[
        dict(name="vendor_id", label="Vendor", type="fk", required=True,
             choices=lambda: [(v.id, v.name) for v in Vendor.query.order_by(Vendor.name)]),
        dict(name="title", label="Contract title", required=True),
        dict(name="station", label="Station"),
        dict(name="start_date", label="Start date", type="date", required=True),
        dict(name="end_date", label="End date", type="date", required=True),
        dict(name="annual_value", label="Annual value (₹)", type="number", required=True),
        dict(name="status", label="Status", type="select", choices=opts("Active", "Expired", "Terminated"), required=True),
        dict(name="notes", label="Notes", type="textarea"),
    ],
    columns=[("contract_no", "No.", "text"), ("vendor.name", "Vendor", "text"), ("title", "Title", "text"),
             ("end_date", "Ends", "date"), ("annual_value", "Value", "money"), ("status", "Status", "badge")],
    search=("title", "contract_no", "station"),
    filter_field="status", filter_choices=["Active", "Expired", "Terminated"], before_save=contract_hook,
)


# ---------------- Milestone 7: Revenue ----------------
REV_SOURCES = ["Parcel Booking", "Catering Licence", "Parking", "Advertising", "Stall Rent",
               "Platform Tickets", "Penalties / Fines", "Other"]


def revenue_hook(obj, is_new):
    if obj.amount is None or obj.amount <= 0:
        raise ValueError("Amount must be greater than zero.")


make_crud(
    bp, Revenue, "revenue", "Revenue Entries",
    subtitle="Record commercial income by source and station.",
    fields=[
        dict(name="entry_date", label="Date", type="date", required=True),
        dict(name="source", label="Source", type="select", choices=opts(*REV_SOURCES), required=True),
        dict(name="station", label="Station"),
        dict(name="description", label="Description"),
        dict(name="amount", label="Amount (₹)", type="number", required=True),
        dict(name="mode", label="Payment mode", type="select", choices=opts("Online", "Cash", "Cheque", "Bank Transfer")),
    ],
    columns=[("entry_date", "Date", "date"), ("source", "Source", "text"), ("station", "Station", "text"),
             ("description", "Description", "text"), ("amount", "Amount", "money"), ("mode", "Mode", "text")],
    search=("source", "station", "description"),
    filter_field="source", filter_choices=REV_SOURCES, before_save=revenue_hook,
)


@bp.route("/revenue/summary")
@login_required
def revenue_summary():
    from .admin import month_series
    from datetime import date, timedelta
    by_source = (db.session.query(Revenue.source, func.sum(Revenue.amount))
                 .group_by(Revenue.source).order_by(func.sum(Revenue.amount).desc()).all())
    by_station = (db.session.query(Revenue.station, func.sum(Revenue.amount))
                  .filter(Revenue.station != "", Revenue.station.isnot(None))
                  .group_by(Revenue.station).order_by(func.sum(Revenue.amount).desc()).limit(8).all())
    rows = db.session.query(Revenue.entry_date, Revenue.amount).filter(
        Revenue.entry_date >= date.today() - timedelta(days=400)).all()
    series = month_series(rows, 12)
    total = sum(a for _, a in by_source)
    return render_template("revenue/summary.html", by_source=by_source, by_station=by_station,
                           series=series, max_rev=max([v for _, v in series] + [1]), total=total,
                           max_source=max([a for _, a in by_source] + [1]),
                           max_station=max([a for _, a in by_station] + [1]))


@bp.route("/revenue/export.csv")
@login_required
def revenue_export():
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Date", "Source", "Station", "Description", "Amount", "Mode"])
    for r in Revenue.query.order_by(Revenue.entry_date.desc()).all():
        w.writerow([r.entry_date, r.source, r.station or "", r.description or "", f"{r.amount:.2f}", r.mode or ""])
    return Response(buf.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=railcom_revenue.csv"})


# ---------------- Milestone 8: Staff and documents ----------------
make_crud(
    bp, Staff, "staff", "Staff",
    subtitle="Commercial department employee records.",
    fields=[
        dict(name="emp_no", label="Employee number", required=True),
        dict(name="name", label="Full name", required=True),
        dict(name="designation", label="Designation", required=True),
        dict(name="department", label="Department", type="select", required=True,
             choices=opts("Commercial", "Parcel Office", "Booking Office", "Enquiry", "Accounts", "Administration")),
        dict(name="phone", label="Phone"),
        dict(name="email", label="Email", type="email"),
        dict(name="joining_date", label="Joining date", type="date"),
        dict(name="status", label="Status", type="select", choices=opts("Active", "On Leave", "Retired", "Transferred"), required=True),
    ],
    columns=[("emp_no", "Emp No.", "text"), ("name", "Name", "text"), ("designation", "Designation", "text"),
             ("department", "Department", "text"), ("phone", "Phone", "text"), ("status", "Status", "badge")],
    search=("name", "emp_no", "designation", "department"),
    filter_field="status", filter_choices=["Active", "On Leave", "Retired", "Transferred"],
)

DOC_CATS = ["Service Record", "Circular / Order", "Contract Copy", "Audit Report", "Certificate", "Other"]
ALLOWED = {"pdf", "doc", "docx", "xls", "xlsx", "png", "jpg", "jpeg", "txt", "csv"}


@bp.route("/documents/")
@login_required
def documents_list():
    q = request.args.get("q", "").strip()
    query = Document.query
    if q:
        query = query.filter(db.or_(Document.title.ilike(f"%{q}%"), Document.category.ilike(f"%{q}%")))
    pag = query.order_by(Document.id.desc()).paginate(
        page=request.args.get("page", 1, type=int), per_page=10, error_out=False)
    return render_template("documents/list.html", pag=pag, q=q)


@bp.route("/documents/upload", methods=["GET", "POST"])
@login_required
def documents_upload():
    staff = Staff.query.order_by(Staff.name).all()
    if request.method == "POST":
        f = request.files.get("file")
        title = request.form.get("title", "").strip()
        ext = f.filename.rsplit(".", 1)[-1].lower() if f and "." in f.filename else ""
        if not title or not f or not f.filename:
            flash("Title and file are required.", "danger")
        elif ext not in ALLOWED:
            flash("File type not allowed. Allowed: " + ", ".join(sorted(ALLOWED)), "danger")
        else:
            os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
            stored = f"{uuid.uuid4().hex}.{ext}"
            f.save(os.path.join(current_app.config["UPLOAD_FOLDER"], stored))
            sid = request.form.get("staff_id", type=int)
            db.session.add(Document(title=title, category=request.form.get("category", "Other"),
                                    filename=stored, original_name=secure_filename(f.filename),
                                    staff_id=sid or None, uploaded_by=current_user.username))
            db.session.commit()
            flash("Document uploaded.", "success")
            return redirect(url_for("m.documents_list"))
    return render_template("documents/upload.html", staff=staff, cats=DOC_CATS)


@bp.route("/documents/<int:id>/download")
@login_required
def documents_download(id):
    d = db.get_or_404(Document, id)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], d.filename,
                               as_attachment=True, download_name=d.original_name)


@bp.route("/documents/<int:id>/delete", methods=["POST"])
@admin_required
def documents_delete(id):
    d = db.get_or_404(Document, id)
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], d.filename)
    if os.path.exists(path):
        os.remove(path)
    db.session.delete(d)
    db.session.commit()
    flash("Document deleted.", "info")
    return redirect(url_for("m.documents_list"))
