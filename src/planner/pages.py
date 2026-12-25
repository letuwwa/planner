from calendar import Calendar

from flask import Blueprint, abort, render_template, request
from sqlalchemy import select

from .dates import parse_month, shift_month, today
from .db import get_db
from .events.routes import events_in_month
from .models import Task

bp = Blueprint("pages", __name__)


@bp.get("/")
def home():
    now = today()
    if "month" in request.args:
        month = parse_month(request.args["month"]) or abort(404)
    else:
        month = now.replace(day=1)

    events = events_in_month(month.year, month.month)
    by_day = {}
    for event in events:
        by_day.setdefault(event.day, []).append(event)

    return render_template(
        "home.html",
        tasks=get_db().scalars(select(Task).order_by(Task.id)).all(),
        month=month,
        previous=shift_month(month, -1),
        next=shift_month(month, 1),
        today=now,
        weeks=Calendar(firstweekday=0).monthdatescalendar(month.year, month.month),
        by_day=by_day,
    )
