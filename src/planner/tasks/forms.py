from flask_wtf import FlaskForm

from ..fields import title_field


class TaskForm(FlaskForm):
    title = title_field()
