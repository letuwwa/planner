"""Skills to work on. Every route returns the whole section in its new state."""

from collections.abc import Sequence

from flask import Blueprint, render_template
from markupsafe import Markup
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from .db import get_db, next_position, save_order
from .forms import SkillForm
from .models import Skill

bp = Blueprint("skills", __name__, url_prefix="/skills")


def all_skills() -> Sequence[Skill]:
    query = select(Skill).order_by(Skill.position, Skill.id)
    return get_db().scalars(query.options(selectinload(Skill.tasks))).all()


@bp.get("/")
def section(form: SkillForm | None = None, editing: Skill | None = None) -> Markup:
    """With a form the section is open: to edit a skill, or else to add one."""
    return Markup(
        render_template("skills.html", skills=all_skills(), form=form, editing=editing)
    )


def _changed():
    """The tasks section reloads itself on this event: it shows the skill names."""
    return section(), {"HX-Trigger": "skills-changed"}


@bp.route("/new", methods=["GET", "POST"])
def new():
    form = SkillForm()
    if not form.validate_on_submit():
        return section(form)
    skill = Skill(position=next_position(all_skills()))
    form.populate_obj(skill)
    get_db().add(skill)
    get_db().commit()
    return _changed()


@bp.route("/<int:skill_id>", methods=["GET", "POST"])
def edit(skill_id: int):
    skill = get_db().get(Skill, skill_id)
    if skill is None:  # Removed in another tab.
        return section()
    form = SkillForm(obj=skill)
    if not form.validate_on_submit():
        return section(form, skill)
    form.populate_obj(skill)
    get_db().commit()
    return _changed()


@bp.post("/<int:skill_id>/delete")
def delete(skill_id: int):
    skill = get_db().get(Skill, skill_id)
    if skill is not None:
        get_db().delete(skill)
        get_db().commit()
    return _changed()


@bp.post("/order")
def reorder():
    save_order(all_skills())
    return section()
