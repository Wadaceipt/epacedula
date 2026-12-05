from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from flask_wtf import FlaskForm
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm.exc import StaleDataError
from wtforms import DateField, DecimalField, SelectField, StringField
from wtforms.validators import InputRequired, Length, Optional

from app.extensions import db, limiter
from app.models import CedulaApplication, ClientProfile, MunicipalOffice, Payment, RemittanceReceipt, User
from app.security import roles_required
from app.services.finance_service import FinanceService, MANILA
from app.services.view_service import live_limit_key, paginate_query, search_query
from datetime import datetime

bp = Blueprint("finance", __name__)


class AllocationForm(FlaskForm):
    collecting_office_id = SelectField("Actual collecting treasury", coerce=int, validators=[InputRequired()])
    tax_amount = DecimalField("Community tax proceeds to allocate (PHP)", validators=[InputRequired()], places=None)
    national_amount = DecimalField("Documented national printing/distribution cost (PHP)", validators=[InputRequired()], places=None, default=0)
    cost_reference = StringField("Official cost basis / reference (required if cost is above zero)", validators=[Optional(), Length(max=160)])


class ReceiptForm(FlaskForm):
    recipient = SelectField("Receiving treasury", choices=[("BARANGAY", "Barangay"), ("MUNICIPAL", "Municipality"), ("NATIONAL", "National printing/distribution")])
    amount = DecimalField("Amount actually received / credited (PHP)", validators=[InputRequired()], places=None)
    reference = StringField("Acknowledgment / deposit reference", validators=[InputRequired(), Length(max=160)])
    received_on = DateField("Date received", validators=[InputRequired()], default=lambda: datetime.now(MANILA).date())
    received_by = StringField("Receiving officer / treasury", validators=[InputRequired(), Length(max=120)])


class VoidForm(FlaskForm):
    reason = StringField("Correction reason", validators=[InputRequired(), Length(max=500)])


@bp.get("/admin/finance")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("ADMIN")
def overview():
    month = request.args.get("period", "")
    query = Payment.query.join(CedulaApplication).join(ClientProfile).join(User).filter(Payment.status == "CONFIRMED")
    if month:
        try:
            start_local = datetime.strptime(month, "%Y-%m").replace(tzinfo=MANILA)
            if start_local.year < 1900 or start_local.year >= 9999:
                raise ValueError()
            end_local = start_local.replace(year=start_local.year+1, month=1) if start_local.month == 12 else start_local.replace(month=start_local.month+1)
            from datetime import timezone
            query = query.filter(Payment.confirmed_at >= start_local.astimezone(timezone.utc), Payment.confirmed_at < end_local.astimezone(timezone.utc))
        except ValueError:
            abort(400)
    query = search_query(query, Payment.transaction_reference, CedulaApplication.reference_number, User.first_name, User.last_name)
    totals = FinanceService.summary(query.all())
    items = paginate_query(query, Payment, reference=Payment.transaction_reference, amount=Payment.amount)
    return render_template("finance/overview.html", payments=items, totals=totals, period=month)


@bp.route("/admin/finance/payments/<int:payment_id>", methods=["GET", "POST"])
@roles_required("ADMIN")
def payment_detail(payment_id):
    payment = db.get_or_404(Payment, payment_id)
    allocation_form, receipt_form, void_form = AllocationForm(), ReceiptForm(), VoidForm()
    allocation_form.collecting_office_id.choices = [(0, "Select the actual collecting treasury")] + [(o.id, o.name) for o in MunicipalOffice.query.filter_by(is_active=True, municipality="Aborlan").order_by(MunicipalOffice.name).all()]
    if request.method == "POST":
        action = request.form.get("action")
        form = allocation_form if action == "allocate" else receipt_form if action == "acknowledge" else None
        if form is None:
            abort(400)
        if form.validate_on_submit():
            try:
                if action == "allocate":
                    office = db.get_or_404(MunicipalOffice, form.collecting_office_id.data)
                    FinanceService.allocate(payment, office, form.tax_amount.data, form.national_amount.data, form.cost_reference.data, current_user)
                else:
                    if not payment.allocation:
                        raise ValueError("Record the collection allocation first.")
                    FinanceService.acknowledge(payment.allocation, form.recipient.data, form.amount.data, form.reference.data, form.received_on.data, form.received_by.data, current_user)
                db.session.commit()
                flash("Treasury record saved.", "success")
                return redirect(url_for("finance.payment_detail", payment_id=payment_id))
            except ValueError as exc:
                db.session.rollback()
                flash(str(exc), "danger")
            except (IntegrityError, OperationalError, StaleDataError):
                db.session.rollback()
                flash("The record changed or the reference is already used. Refresh and check the remaining balance.", "danger")
        else:
            flash("Check the required fields and amounts.", "danger")
    elif not payment.allocation:
        allocation_form.tax_amount.data = min(payment.amount, payment.application.assessed_amount)
    return render_template("finance/payment_detail.html", payment=payment, shares=FinanceService.shares(payment.allocation), allocation_form=allocation_form, receipt_form=receipt_form, void_form=void_form)


@bp.post("/admin/finance/receipts/<int:receipt_id>/void")
@roles_required("ADMIN")
def void_receipt(receipt_id):
    receipt = db.get_or_404(RemittanceReceipt, receipt_id)
    payment_id = receipt.allocation.payment_id
    form = VoidForm()
    if form.validate_on_submit():
        try:
            FinanceService.void(receipt, form.reason.data, current_user)
            db.session.commit()
            flash("Acknowledgment voided; its history is retained and the balance restored.", "success")
        except (ValueError, StaleDataError, OperationalError):
            db.session.rollback()
            flash("The acknowledgment changed or the reason is missing. Refresh and try again.", "danger")
    else:
        flash("Enter a correction reason.", "danger")
    return redirect(url_for("finance.payment_detail", payment_id=payment_id))


@bp.get("/client/payments/<int:payment_id>/distribution")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("CLIENT")
def client_distribution(payment_id):
    payment = db.get_or_404(Payment, payment_id)
    if payment.application.client.user_id != current_user.id:
        abort(404)
    return render_template("finance/client_distribution.html", payment=payment, shares=FinanceService.shares(payment.allocation))
