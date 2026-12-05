from flask_wtf import FlaskForm
from wtforms import BooleanField, DateField, EmailField, PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Regexp
from app.locations import AddressForm


class LoginForm(FlaskForm):
    email = EmailField("Email address", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    remember = BooleanField("Keep me signed in on this device")
    submit = SubmitField("Sign in securely")


class RegistrationForm(AddressForm):
    first_name = StringField("First name", validators=[DataRequired(), Length(min=2, max=100)])
    last_name = StringField("Last name", validators=[DataRequired(), Length(min=2, max=100)])
    email = EmailField("Email address", validators=[DataRequired(), Email(), Length(max=254)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=12, max=128), Regexp(r"^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).+$", message="Use upper/lowercase letters and a number.")])
    confirm_password = PasswordField("Confirm password", validators=[DataRequired(), EqualTo("password")])
    birth_date = DateField("Birth date", validators=[DataRequired()])
    sex = SelectField("Sex", choices=[("Female", "Female"), ("Male", "Male"), ("Prefer not to say", "Prefer not to say")], validators=[DataRequired()])
    civil_status = SelectField("Civil status", choices=[("Single", "Single"), ("Married", "Married"), ("Widowed", "Widowed"), ("Separated", "Separated")], validators=[DataRequired()])
    occupation = StringField("Occupation", validators=[Length(max=120)])
    mobile_number = StringField("Mobile number", validators=[DataRequired(), Length(min=7, max=30)])
    accept_terms = BooleanField("I confirm that my information is accurate and consent to its use for my eCedula application.", validators=[DataRequired()])
    submit = SubmitField("Create account")
