"""Ongoing tasks. Every route returns the whole section in its new state."""

from collections.abc import Sequence

from flask import Blueprint, render_template, request
from markupsafe import Markup
from sqlalchemy import select

from .db import get_db
from .forms import TaskForm
from .models import Task
from .skills import all_skills

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def all_tasks() -> Sequence[Task]:
    return get_db().scalars(select(Task).order_by(Task.position, Task.id)).all()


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
    tasks = all_tasks()
    task = Task(position=tasks[-1].position + 1 if tasks else 1)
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
    ids = request.form.getlist("id", type=int)
    order = {task_id: index for index, task_id in enumerate(ids)}
    # Tasks added in another tab are not in the list, and stay at the end.
    tasks = sorted(all_tasks(), key=lambda task: order.get(task.id, len(order)))
    for position, task in enumerate(tasks, start=1):
        task.position = position
    get_db().commit()
    return _changed()
