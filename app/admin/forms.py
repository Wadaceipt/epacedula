from flask_wtf import FlaskForm
from wtforms import BooleanField, EmailField, PasswordField, SelectField, SelectMultipleField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Email, Length, Optional, Regexp
from app.locations import BARANGAYS


class UserAccessForm(FlaskForm):
    roles = SelectMultipleField("Roles", coerce=int, validators=[DataRequired()])
    office_id = SelectField("Assigned issuing office", coerce=int, validators=[Optional()])
    is_active = BooleanField("Account active")
    submit = SubmitField("Update access")


class CreateUserForm(FlaskForm):
    first_name = StringField("First name", validators=[DataRequired(), Length(min=2, max=100)])
    last_name = StringField("Last name", validators=[DataRequired(), Length(min=2, max=100)])
    email = EmailField("Email", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Temporary password", validators=[DataRequired(), Length(min=12, max=128), Regexp(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).+$", message="Use upper/lowercase letters and a number.")])
    roles = SelectMultipleField("Roles", coerce=int, validators=[DataRequired()])
    office_id = SelectField("Assigned issuing office", coerce=int, validators=[Optional()])
    barangay = SelectField("Home barangay", choices=[("", "Select barangay (optional)")] + [(n, n) for n in BARANGAYS], validators=[Optional()])
    purok = StringField("Purok / sitio", validators=[Optional(), Length(max=120)])
    street = StringField("Street / road", validators=[Optional(), Length(max=120)])
    address_line = StringField("House number / additional address", validators=[Optional(), Length(max=255)])
    is_active = BooleanField("Account active", default=True)
    submit = SubmitField("Create system user")


class OfficeForm(FlaskForm):
    code = StringField("Office code", validators=[DataRequired(), Length(min=2, max=30), Regexp(r"^[A-Za-z0-9-]+$", message="Use letters, numbers, and hyphens only.")])
    name = StringField("Office name", validators=[DataRequired(), Length(min=3, max=160)])
    barangay = SelectField("Barangay jurisdiction", choices=[("", "Municipal oversight — all barangays")] + [(n, n) for n in BARANGAYS], validators=[Optional()])
    municipality = StringField("Municipality / City", validators=[DataRequired(), Length(max=100)])
    province = StringField("Province", validators=[DataRequired(), Length(max=100)], default="Palawan")
    address = TextAreaField("Office address", validators=[DataRequired(), Length(max=255)])
    contact_email = EmailField("Contact email", validators=[Optional(), Email(), Length(max=254)])
    is_active = BooleanField("Accepting applications", default=True)
    submit = SubmitField("Save office")


class SettingForm(FlaskForm):
    value = TextAreaField("Value", validators=[DataRequired(), Length(max=4000)])
    description = StringField("Description", validators=[Length(max=255)])
    submit = SubmitField("Save setting")


class LocationForm(FlaskForm):
    barangay = SelectField("Barangay", choices=[(n, n) for n in BARANGAYS], validators=[DataRequired()])
    kind = SelectField("Location type", choices=[("PUROK", "Purok"), ("SITIO", "Sitio"), ("STREET", "Street / road")], validators=[DataRequired()])
    name = StringField("Location name", validators=[DataRequired(), Length(min=2, max=120)])
    source = StringField("Source / barangay certification reference", validators=[DataRequired(), Length(max=500)])
    is_active = BooleanField("Available in registration", default=True)
    submit = SubmitField("Save location")
