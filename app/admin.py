from datetime import date, timedelta

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from .extensions import db
from .models import Complaint, Contract, Parcel, Revenue, Staff, User
from .utils import admin_required

bp = Blueprint("admin", __name__)


def month_series(rows, months=6):
    """Return [(label, total)] for the last N months from (date, amount) rows."""
    today = date.today().replace(day=1)
    keys = []
    y, m = today.year, today.month
    for _ in range(months):
        keys.append((y, m))
        m -= 1
        if m == 0:
            y, m = y - 1, 12
    keys.reverse()
    totals = {k: 0.0 for k in keys}
    for d, amt in rows:
        if (d.year, d.month) in totals:
            totals[(d.year, d.month)] += amt
    return [(date(y, m, 1).strftime("%b %y"), totals[(y, m)]) for y, m in keys]


@bp.route("/")
@login_required
def dashboard():
    today = date.today()
    month_start = today.replace(day=1)
    rev_rows = db.session.query(Revenue.entry_date, Revenue.amount).filter(
        Revenue.entry_date >= month_start - timedelta(days=200)).all()
    series = month_series(rev_rows)
    stats = dict(
        open_complaints=Complaint.query.filter(Complaint.status.in_(["Open", "In Progress"])).count(),
        parcels_transit=Parcel.query.filter_by(status="In Transit").count(),
        active_contracts=Contract.query.filter_by(status="Active").count(),
        expiring=Contract.query.filter(Contract.status == "Active",
                                       Contract.end_date <= today + timedelta(days=30),
                                       Contract.end_date >= today).count(),
        month_revenue=sum(a for d, a in rev_rows if d >= month_start),
        staff=Staff.query.filter_by(status="Active").count(),
        pending_users=User.query.filter_by(active=False).count() if current_user.is_admin else 0,
    )
    status_counts = {s: Complaint.query.filter_by(status=s).count()
                     for s in ("Open", "In Progress", "Resolved", "Closed")}
    return render_template(
        "admin/dashboard.html", stats=stats, series=series,
        max_rev=max([v for _, v in series] + [1]), status_counts=status_counts,
        max_status=max(list(status_counts.values()) + [1]),
        recent_complaints=Complaint.query.order_by(Complaint.id.desc()).limit(5).all(),
        recent_parcels=Parcel.query.order_by(Parcel.id.desc()).limit(5).all())


@bp.route("/users")
@admin_required
def users():
    return render_template("admin/users.html", users=User.query.order_by(User.id).all())


@bp.route("/users/<int:id>/<action>", methods=["POST"])
@admin_required
def user_action(id, action):
    u = db.get_or_404(User, id)
    if u.id == current_user.id:
        flash("You cannot change your own account here.", "warning")
        return redirect(url_for("admin.users"))
    if action == "approve":
        u.active = True
    elif action == "deactivate":
        u.active = False
    elif action == "make_admin":
        u.role = "admin"
    elif action == "make_staff":
        u.role = "staff"
    elif action == "delete":
        db.session.delete(u)
    else:
        abort(404)
    db.session.commit()
    flash("User updated.", "success")
    return redirect(url_for("admin.users"))
