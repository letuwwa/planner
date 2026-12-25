from flask import Blueprint, abort, redirect, render_template, url_for

from ..db import get_db
from ..models import Task
from .forms import TaskForm

bp = Blueprint("tasks", __name__, url_prefix="/tasks")


def _get(task_id: int) -> Task:
    return get_db().get(Task, task_id) or abort(404)


@bp.route("/new", methods=["GET", "POST"])
def new():
    form = TaskForm()
    if form.validate_on_submit():
        task = Task()
        form.populate_obj(task)
        get_db().add(task)
        get_db().commit()
        return redirect(url_for("pages.home"))
    return render_template("tasks/form.html", form=form, task=None)


@bp.route("/<int:task_id>", methods=["GET", "POST"])
def edit(task_id: int):
    task = _get(task_id)
    form = TaskForm(obj=task)
    if form.validate_on_submit():
        form.populate_obj(task)
        get_db().commit()
        return redirect(url_for("pages.home"))
    return render_template("tasks/form.html", form=form, task=task)


@bp.post("/<int:task_id>/delete")
def delete(task_id: int):
    get_db().delete(_get(task_id))
    get_db().commit()
    return redirect(url_for("pages.home"))
