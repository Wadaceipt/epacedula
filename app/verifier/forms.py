from flask_wtf import FlaskForm
from wtforms import StringField, SubmitField
from wtforms.validators import DataRequired, Length, Regexp


class VerificationForm(FlaskForm):
    lookup_value = StringField("Cedula serial number", validators=[
        DataRequired(),
        Length(min=10, max=40),
        Regexp(r"^PAL-\d{4}-\d{6}$", message="Use the format PAL-YYYY-000000."),
    ])
    submit = SubmitField("Verify serial number")
