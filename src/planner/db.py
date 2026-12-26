from collections.abc import Sequence

from flask import Flask, current_app, g, request
from sqlalchemy.orm import Session

from .vault import Vault


def get_vault() -> Vault:
    return current_app.extensions["vault"]


def get_db() -> Session:
    """The database session for this request. Views commit explicitly."""
    if "db" not in g:
        g.db = Session(get_vault().engine)
    return g.db


def next_position(items: Sequence) -> int:
    return items[-1].position + 1 if items else 1


def save_order(items: Sequence) -> None:
    """Put the items in the order of the ids sent by drag and drop."""
    ids = request.form.getlist("id", type=int)
    order = {item_id: index for index, item_id in enumerate(ids)}
    # Items added in another tab are not in the list, and stay at the end.
    items = sorted(items, key=lambda item: order.get(item.id, len(order)))
    for position, item in enumerate(items, start=1):
        item.position = position
    get_db().commit()


def init_app(app: Flask) -> None:
    @app.teardown_appcontext
    def close_db(_error):
        db = g.pop("db", None)
        if db is not None:
            db.close()
