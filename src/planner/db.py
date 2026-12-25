from flask import Flask, current_app, g
from sqlalchemy.orm import Session

from .vault import Vault


def get_vault() -> Vault:
    return current_app.extensions["vault"]


def get_db() -> Session:
    """The database session for this request. Views commit explicitly."""
    if "db" not in g:
        g.db = Session(get_vault().engine)
    return g.db


def init_app(app: Flask) -> None:
    @app.teardown_appcontext
    def close_db(_error):
        db = g.pop("db", None)
        if db is not None:
            db.close()
