"""Generic list / create / edit / delete views used by every module."""
from datetime import datetime

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .utils import admin_required


def make_crud(bp, model, slug, title, fields, columns, search=(), filter_field=None,
              filter_choices=(), before_save=None, subtitle="", can_delete="admin"):
    """Register CRUD routes for `model` on blueprint `bp`.

    fields  : list of dicts (name, label, type, choices, required, help)
    columns : list of (attr, label, kind)   kind = text|badge|money|date
    """
    prefix = f"{bp.name}.{slug}"

    def choices_of(f):
        c = f.get("choices", [])
        return c() if callable(c) else c

    def parse(form):
        data, errors = {}, []
        for f in fields:
            name, label, t = f["name"], f["label"], f.get("type", "text")
            raw = (form.get(name) or "").strip()
            if not raw:
                if f.get("required"):
                    errors.append(f"{label} is required.")
                data[name] = None if t in ("date", "number", "fk") else ""
                continue
            try:
                if t == "date":
                    data[name] = datetime.strptime(raw, "%Y-%m-%d").date()
                elif t == "number":
                    val = float(raw)
                    if val < 0:
                        raise ValueError
                    data[name] = val
                elif t == "fk":
                    data[name] = int(raw)
                else:
                    data[name] = raw
            except ValueError:
                errors.append(f"{label} has an invalid value.")
        return data, errors

    def initial(obj):
        out = {}
        for f in fields:
            v = getattr(obj, f["name"], None)
            out[f["name"]] = "" if v is None else (v.isoformat() if hasattr(v, "isoformat") else v)
        return out

    def ctx(**extra):
        base = dict(title=title, slug=slug, prefix=prefix, fields=fields, columns=columns,
                    choices_of=choices_of, subtitle=subtitle, can_delete=can_delete)
        base.update(extra)
        return base

    def save(obj, form, is_new):
        data, errors = parse(form)
        if not errors:
            for k, v in data.items():
                setattr(obj, k, v)
            try:
                if before_save:
                    before_save(obj, is_new)
            except ValueError as e:
                errors.append(str(e))
        if errors:
            db.session.rollback()
            for e in errors:
                flash(e, "danger")
            return False
        try:
            if is_new:
                db.session.add(obj)
            db.session.commit()
            if before_save and is_new and hasattr(before_save, "after_commit"):
                before_save.after_commit(obj)
                db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("A record with the same unique value already exists.", "danger")
            return False
        return True

    @login_required
    def list_view():
        q = request.args.get("q", "").strip()
        flt = request.args.get("filter", "").strip()
        page = request.args.get("page", 1, type=int)
        query = model.query
        if q and search:
            query = query.filter(db.or_(*[getattr(model, s).ilike(f"%{q}%") for s in search]))
        if flt and filter_field:
            query = query.filter(getattr(model, filter_field) == flt)
        pag = query.order_by(model.id.desc()).paginate(
            page=page, per_page=10, error_out=False)
        return render_template("crud/list.html", **ctx(
            pag=pag, q=q, flt=flt, filter_choices=filter_choices))

    @login_required
    def new_view():
        obj = model()
        if request.method == "POST":
            if save(obj, request.form, True):
                flash(f"{title[:-1] if title.endswith('s') else title} saved.", "success")
                return redirect(url_for(f"{prefix}_list"))
            return render_template("crud/form.html", **ctx(values=request.form, editing=False))
        return render_template("crud/form.html", **ctx(values={}, editing=False))

    @login_required
    def edit_view(id):
        obj = db.get_or_404(model, id)
        if request.method == "POST":
            if save(obj, request.form, False):
                flash("Changes saved.", "success")
                return redirect(url_for(f"{prefix}_list"))
            return render_template("crud/form.html", **ctx(values=request.form, editing=True, obj=obj))
        return render_template("crud/form.html", **ctx(values=initial(obj), editing=True, obj=obj))

    def delete_view(id):
        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))
        if can_delete == "admin" and not current_user.is_admin:
            abort(403)
        obj = db.get_or_404(model, id)
        db.session.delete(obj)
        db.session.commit()
        flash("Record deleted.", "info")
        return redirect(url_for(f"{prefix}_list"))

    bp.add_url_rule(f"/{slug}/", f"{slug}_list", list_view)
    bp.add_url_rule(f"/{slug}/new", f"{slug}_new", new_view, methods=["GET", "POST"])
    bp.add_url_rule(f"/{slug}/<int:id>/edit", f"{slug}_edit", edit_view, methods=["GET", "POST"])
    bp.add_url_rule(f"/{slug}/<int:id>/delete", f"{slug}_delete", delete_view, methods=["POST"])
