import os
import secrets
from pathlib import Path

import jinjax
from flask import Flask, flash, redirect, render_template, request, url_for
from flask_wtf.csrf import CSRFError, CSRFProtect

from . import auth, db, events, skills, tasks
from .migrate import migration_command
from .vault import Vault

PACKAGE = Path(__file__).parent


def create_app(config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(
        # New on every start: a restart locks the database, so old cookies are useless.
        SECRET_KEY=secrets.token_hex(32),
        SESSION_COOKIE_NAME="planner_session",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
        WTF_CSRF_TIME_LIMIT=None,
        # Stops other websites reaching the app through a DNS name they control.
        TRUSTED_HOSTS=["localhost", "127.0.0.1"],
        DATA_DIR=os.environ.get("PLANNER_DATA_DIR", "data"),
        IDLE_MINUTES=float(os.environ.get("PLANNER_IDLE_MINUTES", "15")),
    )
    app.config.update(config or {})

    app.extensions["vault"] = Vault(
        Path(app.config["DATA_DIR"]).resolve() / "planner.db",
        idle_seconds=app.config["IDLE_MINUTES"] * 60,
    )

    CSRFProtect(app)

    # Flask only escapes values in .html files by default, not in .jinja components.
    app.jinja_env.autoescape = True

    # Copies the template globals, so it goes after anything that adds some.
    catalog = jinjax.Catalog(jinja_env=app.jinja_env)
    catalog.add_folder(PACKAGE / "components")
    app.jinja_env.add_extension(jinjax.JinjaX)
    app.jinja_env.globals["catalog"] = catalog

    db.init_app(app)
    auth.init_app(app)
    app.register_blueprint(tasks.bp)
    app.register_blueprint(skills.bp)
    app.register_blueprint(events.bp)
    app.cli.add_command(migration_command)

    @app.get("/")
    def home():
        return render_template(
            "home.html",
            skills=skills.section(),
            tasks=tasks.section(),
            events=events.section(),
        )

    @app.errorhandler(CSRFError)
    def expired_form(_error):
        flash("That page had expired. Please try again.")
        target = url_for("home")
        if request.headers.get("HX-Request"):
            return "", 200, {"HX-Redirect": target}
        return redirect(target)

    @app.after_request
    def security_headers(response):
        if request.endpoint != "static":
            # Keeps private pages out of the browser cache after locking.
            response.headers["Cache-Control"] = "no-store"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
        )
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "same-origin"
        return response

    return app
