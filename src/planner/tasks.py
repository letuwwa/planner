"""Ongoing tasks. Every route returns the whole section in its new state."""

from collections.abc import Sequence

from flask import Blueprint, render_template
from markupsafe import Markup
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from .db import get_db, next_position, save_order
from .forms import TaskForm
from .models import Task
from .skills import all_skills

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def all_tasks() -> Sequence[Task]:
    query = select(Task).order_by(Task.position, Task.id)
    return get_db().scalars(query.options(joinedload(Task.skill))).all()


@bp.get("/")
def section(form: TaskForm | None = None, editing: Task | None = None) -> Markup:
    """With a form the section is open: to edit a task, or else to add one."""
    return Markup(
        render_template("tasks.html", tasks=all_tasks(), form=form, editing=editing)
    )


def _changed():
    """The skills section reloads itself on this event: skills without tasks are dim."""
    return section(), {"HX-Trigger": "tasks-changed"}


@bp.route("/new", methods=["GET", "POST"])
def new():
    form = TaskForm(all_skills())
    if not form.validate_on_submit():
        return section(form)
    task = Task(position=next_position(all_tasks()))
    form.populate_obj(task)
    get_db().add(task)
    get_db().commit()
    return _changed()


@bp.route("/<int:task_id>", methods=["GET", "POST"])
def edit(task_id: int):
    task = get_db().get(Task, task_id)
    if task is None:  # Removed in another tab.
        return section()
    form = TaskForm(all_skills(), obj=task)
    if not form.validate_on_submit():
        return section(form, task)
    form.populate_obj(task)
    get_db().commit()
    return _changed()


@bp.post("/<int:task_id>/delete")
def delete(task_id: int):
    task = get_db().get(Task, task_id)
    if task is not None:
        get_db().delete(task)
        get_db().commit()
    return _changed()


@bp.post("/order")
def reorder():
    save_order(all_tasks())
    return section()
