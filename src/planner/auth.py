"""Setup, unlock and lock. Every other page requires an unlocked vault."""

from flask import (
    Blueprint,
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_wtf import FlaskForm
from wtforms import PasswordField
from wtforms.validators import DataRequired, EqualTo, Length

from .db import get_vault
from .vault import TooManyAttempts, VaultExists, WrongPassword

bp = Blueprint("auth", __name__)

PUBLIC = {"static", "auth.setup", "auth.unlock", "auth.heartbeat", "auth.health"}


class SetupForm(FlaskForm):
    password = PasswordField(
        "Password",
        validators=[
            DataRequired("Choose a password."),
            Length(min=8, message="Use at least 8 characters."),
        ],
    )
    confirm = PasswordField(
        "Repeat password",
        validators=[EqualTo("password", "The passwords don't match.")],
    )


class UnlockForm(FlaskForm):
    password = PasswordField(
        "Password", validators=[DataRequired("Enter your password.")]
    )


def is_unlocked() -> bool:
    return get_vault().accepts(session.get("token"))


def _start_session(token: str):
    session.clear()
    session["token"] = token
    return redirect(url_for("pages.home"))


@bp.route("/setup", methods=["GET", "POST"])
def setup():
    if get_vault().exists:
        return redirect(url_for("auth.unlock"))
    form = SetupForm()
    if form.validate_on_submit():
        try:
            return _start_session(get_vault().create(form.password.data))
        except VaultExists:
            return redirect(url_for("auth.unlock"))
    return render_template("setup.html", form=form)


@bp.route("/unlock", methods=["GET", "POST"])
def unlock():
    if not get_vault().exists:
        return redirect(url_for("auth.setup"))
    if is_unlocked():
        return redirect(url_for("pages.home"))
    form = UnlockForm()
    status = 200
    if form.validate_on_submit():
        try:
            return _start_session(get_vault().unlock(form.password.data))
        except WrongPassword:
            form.password.errors = ["Wrong password."]
            status = 401
        except TooManyAttempts as error:
            form.password.errors = [
                f"Too many attempts. Try again in {error.retry_after} seconds."
            ]
            status = 429
    return render_template("unlock.html", form=form), status


@bp.post("/lock")
def lock():
    get_vault().lock()
    session.clear()
    flash("Locked.")
    return redirect(url_for("auth.unlock"))


@bp.post("/heartbeat")
def heartbeat():
    """Lets an open page report activity, and find out that it has been locked."""
    if not is_unlocked():
        return "", 401
    if request.form.get("active") == "1":
        get_vault().touch()
    return "", 204


@bp.get("/health")
def health():
    return "ok"


def init_app(app: Flask) -> None:
    app.register_blueprint(bp)

    @app.before_request
    def require_unlocked():
        if request.endpoint in PUBLIC or request.routing_exception:
            return None  # Unknown pages and untrusted hosts get their own error.
        if is_unlocked():
            get_vault().touch()
            return None
        target = url_for("auth.unlock" if get_vault().exists else "auth.setup")
        if request.headers.get("HX-Request"):
            # A plain redirect would load the unlock page inside a fragment.
            return "", 200, {"HX-Redirect": target}
        return redirect(target)
