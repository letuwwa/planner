from wtforms import StringField
from wtforms.validators import DataRequired, Length


def title_field() -> StringField:
    return StringField(
        "Title",
        filters=[lambda value: value.strip() if value else value],
        validators=[
            DataRequired("Enter a title."),
            Length(max=200, message="Use at most 200 characters."),
        ],
    )
