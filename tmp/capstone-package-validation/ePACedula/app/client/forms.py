from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import BooleanField, DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional
from app.locations import AddressForm


class ApplicationForm(FlaskForm):
    office_id = SelectField("Issuing office", coerce=int, validators=[DataRequired()])
    purpose = StringField("Purpose", validators=[DataRequired(), Length(min=3, max=255)])
    occupation = StringField("Occupation", validators=[Optional(), Length(max=120)])
    gross_receipts = DecimalField("Gross receipts", places=2, validators=[Optional(), NumberRange(min=0, max=999999999)])
    salaries = DecimalField("Salaries / compensation", places=2, validators=[Optional(), NumberRange(min=0, max=999999999)])
    income_other = DecimalField("Other income", places=2, validators=[Optional(), NumberRange(min=0, max=999999999)])
    document_type = SelectField("Supporting document type", choices=[("VALID_ID", "Valid ID"), ("SUPPORTING_RECORD", "Other supporting record")], validators=[Optional()])
    supporting_document = FileField("Supporting document", validators=[FileAllowed(["pdf", "png", "jpg", "jpeg"], "PDF, PNG, or JPEG files only")])
    applicant_declaration = BooleanField("I certify that the submitted information is complete and accurate.", validators=[DataRequired()])
    submit = SubmitField("Save and review")


class PaymentForm(FlaskForm):
    method = SelectField("Payment method", choices=[("OVER_THE_COUNTER", "Over the counter")], validators=[DataRequired()])
    amount = DecimalField("Amount", places=2, validators=[DataRequired(), NumberRange(min=0.01, max=999999)])
    transaction_reference = StringField("Transaction reference (optional)", validators=[Optional(), Length(max=64)])
    submit = SubmitField("Submit payment details")


class ProfileForm(AddressForm):
    occupation = StringField("Occupation", validators=[Optional(), Length(max=120)])
    mobile_number = StringField("Mobile number", validators=[DataRequired(), Length(min=7, max=30)])
    submit = SubmitField("Save profile")
