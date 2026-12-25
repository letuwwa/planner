import calendar

from flask_wtf import FlaskForm
from wtforms import IntegerField, SelectField
from wtforms.fields import SelectChoice
from wtforms.validators import InputRequired, NumberRange, ValidationError

from ..dates import MAX_YEAR, MIN_YEAR
from ..fields import title_field


def _day(value) -> int | None:
    return int(value) if value not in (None, "", "None") else None


class EventForm(FlaskForm):
    title = title_field()
    day = SelectField(
        "Day",
        coerce=_day,
        choices=[SelectChoice("", "Any day")]
        + [SelectChoice(day, str(day)) for day in range(1, 32)],
    )
    month = SelectField(
        "Month",
        coerce=int,
        choices=[SelectChoice(n, calendar.month_name[n]) for n in range(1, 13)],
    )
    year = IntegerField(
        "Year",
        validators=[
            InputRequired("Enter a year."),
            NumberRange(MIN_YEAR, MAX_YEAR, f"Use {MIN_YEAR} to {MAX_YEAR}."),
        ],
    )

    def validate_day(self, field):
        year, month = self.year.data, self.month.data
        if not field.data or not month or not year:
            return
        if 1 <= month <= 12 and MIN_YEAR <= year <= MAX_YEAR:
            last = calendar.monthrange(year, month)[1]
            if field.data > last:
                name = calendar.month_name[month]
                raise ValidationError(f"{name} {year} has {last} days.")
