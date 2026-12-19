import re
import secrets

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .extensions import db
from .models import User

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))
    if request.method == "POST":
        user = User.query.filter_by(username=request.form.get("username", "").strip().lower()).first()
        if not user or not user.check_password(request.form.get("password", "")):
            flash("Invalid username or password.", "danger")
        elif not user.active:
            flash("Your account is awaiting administrator approval.", "warning")
        else:
            login_user(user)
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("admin.dashboard"))
    return render_template("auth/login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        f = request.form
        username = f.get("username", "").strip().lower()
        email = f.get("email", "").strip().lower()
        name = f.get("full_name", "").strip()
        pw, pw2 = f.get("password", ""), f.get("confirm", "")
        errors = []
        if not name:
            errors.append("Full name is required.")
        if not re.fullmatch(r"[a-z0-9_.]{3,30}", username):
            errors.append("Username must be 3-30 characters: letters, digits, _ or .")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errors.append("Enter a valid email address.")
        if len(pw) < 8 or not re.search(r"\d", pw) or not re.search(r"[A-Za-z]", pw):
            errors.append("Password needs 8+ characters with letters and digits.")
        if pw != pw2:
            errors.append("Passwords do not match.")
        if User.query.filter_by(username=username).first():
            errors.append("That username is taken.")
        if User.query.filter_by(email=email).first():
            errors.append("That email is already registered.")
        if errors:
            for e in errors:
                flash(e, "danger")
            return render_template("auth/register.html", values=f)
        u = User(username=username, email=email, full_name=name, role="staff", active=True)
        u.set_password(pw)
        db.session.add(u)
        db.session.commit()
        flash("Registration received. An administrator must approve your account before you sign in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", values={})


@bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/password", methods=["GET", "POST"])
@login_required
def change_password():
    if request.method == "POST":
        old, new, conf = (request.form.get(k, "") for k in ("old", "new", "confirm"))
        if not current_user.check_password(old):
            flash("Current password is incorrect.", "danger")
        elif len(new) < 8 or not re.search(r"\d", new) or not re.search(r"[A-Za-z]", new):
            flash("New password needs 8+ characters with letters and digits.", "danger")
        elif new != conf:
            flash("New passwords do not match.", "danger")
        else:
            current_user.set_password(new)
            db.session.commit()
            flash("Password updated.", "success")
            return redirect(url_for("admin.dashboard"))
    return render_template("auth/password.html")
