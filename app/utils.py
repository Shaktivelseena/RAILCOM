from functools import wraps

from flask import abort
from flask_login import current_user, login_required


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*a, **kw):
        if not current_user.is_admin:
            abort(403)
        return view(*a, **kw)

    return wrapped


def resolve(obj, path):
    """Resolve dotted attribute paths like 'vendor.name'."""
    for part in path.split("."):
        obj = getattr(obj, part, None)
        if obj is None:
            return None
    return obj


def money(v):
    return "₹{:,.2f}".format(v or 0)
