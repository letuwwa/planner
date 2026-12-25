"""One-time events. Every route returns the whole section in its new state."""

from datetime import date, datetime
from itertools import groupby
from zoneinfo import ZoneInfo

from flask import Blueprint, render_template, request
from markupsafe import Markup
from sqlalchemy import select

from .db import get_db
from .forms import EventForm
from .models import Event

bp = Blueprint("events", __name__, url_prefix="/events")


def today() -> date:
    """Today where the user is. The container's own clock runs on UTC."""
    try:
        return datetime.now(ZoneInfo(request.cookies.get("timezone", ""))).date()
    except (ValueError, OSError, LookupError):
        return date.today()


@bp.get("/")
def section(form: EventForm | None = None, editing: Event | None = None) -> Markup:
    """With a form the section is open: to edit an event, or else to add one."""
    # Within a month, "any day" events come after the dated ones.
    query = select(Event).order_by(
        Event.year, Event.month, Event.day.is_(None), Event.day, Event.id
    )
    events = get_db().scalars(query).all()
    now = today()
    upcoming = [event for event in events if event.last_day >= now]
    months = groupby(upcoming, lambda event: date(event.year, event.month, 1))
    return Markup(
        render_template(
            "events.html",
            months=[(month, list(group)) for month, group in months],
            outdated=[event for event in events if event.last_day < now],
            form=form,
            editing=editing,
        )
    )


@bp.route("/new", methods=["GET", "POST"])
def new():
    now = today()
    form = EventForm(year=now.year, month=now.month)
    if not form.validate_on_submit():
        return section(form)
    event = Event()
    form.populate_obj(event)
    get_db().add(event)
    get_db().commit()
    return section()


@bp.route("/<int:event_id>", methods=["GET", "POST"])
def edit(event_id: int):
    event = get_db().get(Event, event_id)
    if event is None:  # Removed in another tab.
        return section()
    form = EventForm(obj=event)
    if not form.validate_on_submit():
        return section(form, event)
    form.populate_obj(event)
    get_db().commit()
    return section()


@bp.post("/<int:event_id>/delete")
def delete(event_id: int):
    event = get_db().get(Event, event_id)
    if event is not None:
        get_db().delete(event)
        get_db().commit()
    return section()
