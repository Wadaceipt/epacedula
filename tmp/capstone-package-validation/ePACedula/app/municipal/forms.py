from flask_wtf import FlaskForm
from wtforms import DateField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, Optional


class ApplicationActionForm(FlaskForm):
    notes = TextAreaField("Notes / reason", validators=[Optional(), Length(max=2000)])
    submit = SubmitField("Apply action")


class RevokeForm(FlaskForm):
    reason = TextAreaField("Revocation reason", validators=[DataRequired(), Length(min=5, max=2000)])
    submit = SubmitField("Revoke eCedula")


class ReissueForm(FlaskForm):
    reason = TextAreaField("Reissuance reason", validators=[DataRequired(), Length(min=5, max=2000)])
    submit = SubmitField("Generate reissued copy")


class ReportFilterForm(FlaskForm):
    transaction_type = SelectField("Record type", choices=[("applications", "Applications"), ("payments", "Payments"), ("verifications", "Verifications")])
    status = SelectField("Status / result", choices=[("", "All statuses"), ("SUBMITTED", "Submitted"), ("UNDER_REVIEW", "Under review"), ("FOR_PAYMENT", "For payment"), ("PAYMENT_SUBMITTED", "Payment submitted"), ("APPROVED", "Approved"), ("ISSUED", "Issued"), ("REJECTED", "Rejected"), ("CONFIRMED", "Confirmed"), ("VALID", "Valid"), ("REVOKED", "Revoked"), ("NOT_FOUND", "Not found")], validators=[Optional()])
    office_id = SelectField("Office", coerce=int, validators=[Optional()])
    date_from = DateField("From", validators=[Optional()])
    date_to = DateField("To", validators=[Optional()])
    q = StringField("Search", validators=[Optional(), Length(max=100)])
    sort = SelectField("Sort by", choices=[("newest", "Newest first"), ("oldest", "Oldest first"), ("amount_desc", "Amount: high to low"), ("amount_asc", "Amount: low to high")])
