"""Ongoing tasks. Every route returns the whole section in its new state."""

from flask import Blueprint, render_template
from markupsafe import Markup
from sqlalchemy import select

from .db import get_db
from .forms import TaskForm
from .models import Task

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


@bp.get("/")
def section(form: TaskForm | None = None, editing: Task | None = None) -> Markup:
    """With a form the section is open: to edit a task, or else to add one."""
    tasks = get_db().scalars(select(Task).order_by(Task.id)).all()
    return Markup(
        render_template("tasks.html", tasks=tasks, form=form, editing=editing)
    )


@bp.route("/new", methods=["GET", "POST"])
def new():
    form = TaskForm()
    if not form.validate_on_submit():
        return section(form)
    task = Task()
    form.populate_obj(task)
    get_db().add(task)
    get_db().commit()
    return section()


@bp.route("/<int:task_id>", methods=["GET", "POST"])
def edit(task_id: int):
    task = get_db().get(Task, task_id)
    if task is None:  # Deleted in another tab.
        return section()
    form = TaskForm(obj=task)
    if not form.validate_on_submit():
        return section(form, task)
    form.populate_obj(task)
    get_db().commit()
    return section()


@bp.post("/<int:task_id>/delete")
def delete(task_id: int):
    task = get_db().get(Task, task_id)
    if task is not None:
        get_db().delete(task)
        get_db().commit()
    return section()
