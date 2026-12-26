from calendar import month_name, monthrange

from flask_wtf import FlaskForm
from wtforms import IntegerField, PasswordField, SelectField, StringField
from wtforms.fields import SelectChoice
from wtforms.validators import (
    DataRequired,
    EqualTo,
    InputRequired,
    Length,
    NumberRange,
    ValidationError,
)

MIN_YEAR = 1900
MAX_YEAR = 2200


class SetupForm(FlaskForm):
    password = PasswordField(
        "Password",
        validators=[
            DataRequired("Choose a password."),
            Length(min=8, message="Use at least 8 characters."),
        ],
    )
    confirm = PasswordField(
        "Repeat password",
        validators=[EqualTo("password", "The passwords don't match.")],
    )


class UnlockForm(FlaskForm):
    password = PasswordField(
        "Password", validators=[DataRequired("Enter your password.")]
    )


class TitleForm(FlaskForm):
    title = StringField(
        "Title",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired("Enter a title."),
            Length(max=200, message="Use at most 200 characters."),
        ],
    )


def _optional_int(value) -> int | None:
    return int(value) if value not in (None, "", "None") else None


class SkillForm(TitleForm):
    pass


class TaskForm(TitleForm):
    skill_id = SelectField("Skill", coerce=_optional_int)

    def __init__(self, skills, **kwargs):
        super().__init__(**kwargs)
        self.skill_id.choices = [SelectChoice("", "No skill")] + [
            SelectChoice(skill.id, skill.title) for skill in skills
        ]


class EventForm(TitleForm):
    day = SelectField(
        "Day",
        coerce=_optional_int,
        choices=[SelectChoice("", "Any day")]
        + [SelectChoice(day, str(day)) for day in range(1, 32)],
    )
    month = SelectField(
        "Month",
        coerce=int,
        choices=[SelectChoice(n, month_name[n]) for n in range(1, 13)],
    )
    year = IntegerField(
        "Year",
        validators=[
            InputRequired("Enter a year."),
            NumberRange(MIN_YEAR, MAX_YEAR, f"Use {MIN_YEAR} to {MAX_YEAR}."),
        ],
    )

    def validate_day(self, field):
        day, month, year = field.data, self.month.data, self.year.data
        if not day or not month or not year:
            return
        if 1 <= month <= 12 and MIN_YEAR <= year <= MAX_YEAR:
            last = monthrange(year, month)[1]
            if day > last:
                raise ValidationError(f"{month_name[month]} {year} has {last} days.")
