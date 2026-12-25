from flask import Blueprint, abort, redirect, render_template, request, url_for
from sqlalchemy import select

from ..dates import parse_month, today
from ..db import get_db
from ..models import Event
from .forms import EventForm

bp = Blueprint("events", __name__, url_prefix="/events")


def events_in_month(year: int, month: int) -> list[Event]:
    query = select(Event).where(Event.year == year, Event.month == month)
    return list(get_db().scalars(query.order_by(Event.day, Event.id)))


def _get(event_id: int) -> Event:
    return get_db().get(Event, event_id) or abort(404)


def _calendar(event: Event):
    return redirect(url_for("pages.home", month=f"{event.year:04}-{event.month:02}"))


@bp.route("/new", methods=["GET", "POST"])
def new():
    month = parse_month(request.args.get("month", "")) or today()
    day = request.args.get("day", type=int)
    form = EventForm(year=month.year, month=month.month, day=day)
    if form.validate_on_submit():
        event = Event()
        form.populate_obj(event)
        get_db().add(event)
        get_db().commit()
        return _calendar(event)
    return render_template("events/form.html", form=form, event=None)


@bp.route("/<int:event_id>", methods=["GET", "POST"])
def edit(event_id: int):
    event = _get(event_id)
    form = EventForm(obj=event)
    if form.validate_on_submit():
        form.populate_obj(event)
        get_db().commit()
        return _calendar(event)
    return render_template("events/form.html", form=form, event=event)


@bp.post("/<int:event_id>/delete")
def delete(event_id: int):
    event = _get(event_id)
    response = _calendar(event)
    get_db().delete(event)
    get_db().commit()
    return response
