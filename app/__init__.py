import os
import secrets
from datetime import date

import click
from flask import Flask, abort, render_template, request, session

from config import Config
from .extensions import db, login_manager
from .utils import money, resolve


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_class)
    os.makedirs(os.path.join(os.path.dirname(app.root_path), "instance"), exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)

    from . import admin, auth, modules
    app.register_blueprint(auth.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(modules.bp)

    @app.before_request
    def csrf_protect():
        if not app.config["CSRF_ENABLED"]:
            return
        if request.method == "POST":
            if not session.get("_csrf") or session["_csrf"] != request.form.get("_csrf"):
                abort(400)

    @app.context_processor
    def inject():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_hex(16)
        return dict(csrf_token=session["_csrf"], resolve=resolve, money=money, today=date.today())

    @app.template_filter("dmy")
    def dmy(v):
        return v.strftime("%d %b %Y") if v else "—"

    for code, msg in ((400, "Bad request or expired form — please go back and retry."),
                      (403, "You do not have permission to do that."),
                      (404, "That page could not be found."),
                      (413, "The uploaded file is too large (5 MB limit).")):
        app.register_error_handler(code, lambda e, c=code, m=msg: (render_template("error.html", code=c, message=m), c))

    with app.app_context():
        init_db(app)

    @app.cli.command("seed-demo")
    def seed_demo_cmd():
        """Load sample data for demonstrations."""
        from .seed import seed_demo
        seed_demo()
        click.echo("Demo data loaded.")

    return app


def init_db(app):
    from .models import User
    db.create_all()
    if not User.query.filter_by(role="admin").first():
        u = User(username=app.config["ADMIN_USERNAME"], full_name="System Administrator",
                 email="admin@railcom.local", role="admin", active=True)
        u.set_password(app.config["ADMIN_PASSWORD"])
        db.session.add(u)
        db.session.commit()
