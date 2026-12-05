from flask import Blueprint, Response, abort, current_app, flash, redirect, render_template, request, send_from_directory, url_for
from flask_login import current_user

from app.client.forms import ApplicationForm, PaymentForm, ProfileForm
from app.extensions import db, limiter
from app.models import CedulaApplication, CedulaRecord, MunicipalOffice, Notification, UploadedDocument, ClientProfile, User, Payment
from app.repositories import ApplicationRepository
from app.security import roles_required
from app.services import AuditService, CedulaService, DocumentService, PaymentService, UploadService
from app.locations import eligible_offices
from app.services.view_service import live_limit_key, paginate_query, search_query, status_query, certificate_status_query
from app.services.finance_service import FinanceService


bp = Blueprint("client", __name__, url_prefix="/client")


def _application_or_404(application_id):
    item = db.session.get(CedulaApplication, application_id)
    if not item:
        abort(404)
    if item.client.user_id != current_user.id:
        abort(403)
    return item


@bp.route("/dashboard")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("CLIENT")
def dashboard():
    profile = current_user.client_profile
    applications = ApplicationRepository.for_client(profile.id).limit(5).all()
    issued = CedulaRecord.query.join(CedulaApplication).filter(CedulaApplication.client_id == profile.id).order_by(CedulaRecord.issue_date.desc()).all()
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(6).all()
    all_requests = ApplicationRepository.for_client(profile.id).all()
    counts = {"applications": len(all_requests), "progress": sum(a.status not in {"DRAFT", "ISSUED", "REJECTED", "CANCELLED", "REVOKED"} for a in all_requests),
              "issued": len(issued), "payment": sum(a.status == "FOR_PAYMENT" for a in all_requests)}
    return render_template("client/dashboard.html", applications=applications, issued=issued, notifications=notifications, counts=counts)


@bp.route("/applications")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("CLIENT")
def applications():
    query = ApplicationRepository.for_client(current_user.client_profile.id)
    query = status_query(search_query(query, CedulaApplication.reference_number, CedulaApplication.purpose, CedulaApplication.occupation), CedulaApplication.status)
    items = paginate_query(query, CedulaApplication, reference=CedulaApplication.reference_number, amount=CedulaApplication.assessed_amount)
    return render_template("client/applications.html", applications=items)


@bp.route("/applications/new", methods=["GET", "POST"])
@roles_required("CLIENT")
def new_application():
    form = ApplicationForm()
    offices = eligible_offices(current_user.client_profile)
    form.office_id.choices = [(0, "Select issuing office")] + [(o.id, f"{o.name} — {o.municipality}") for o in offices]
    if form.validate_on_submit():
        office = db.session.get(MunicipalOffice, form.office_id.data)
        if not office or not office.is_active:
            abort(400)
        item = CedulaService.create_application(current_user.client_profile, office, form.data)
        if form.supporting_document.data:
            UploadService.save(form.supporting_document.data, item, form.document_type.data, current_user)
        db.session.commit()
        flash("Draft saved. Review all information before submitting.", "success")
        return redirect(url_for("client.application_detail", application_id=item.id))
    return render_template("client/application_form.html", form=form, editing=False)


@bp.route("/applications/<int:application_id>/edit", methods=["GET", "POST"])
@roles_required("CLIENT")
def edit_application(application_id):
    item = _application_or_404(application_id)
    if item.status not in {"DRAFT", "CORRECTION_REQUIRED"}:
        abort(409)
    form = ApplicationForm(obj=item)
    offices = eligible_offices(current_user.client_profile)
    form.office_id.choices = [(0, "Select issuing office")] + [(o.id, f"{o.name} — {o.municipality}") for o in offices]
    if form.validate_on_submit():
        office = db.session.get(MunicipalOffice, form.office_id.data)
        if not office or not office.is_active:
            abort(400)
        item.office = office
        item.purpose = form.purpose.data.strip()
        item.occupation = (form.occupation.data or "").strip()
        item.gross_receipts = form.gross_receipts.data or 0
        item.salaries = form.salaries.data or 0
        item.income_other = form.income_other.data or 0
        item.assessed_amount = CedulaService.assessed_amount(item.gross_receipts, item.salaries, item.income_other)
        item.applicant_declaration = form.applicant_declaration.data
        item.version += 1
        if form.supporting_document.data:
            UploadService.save(form.supporting_document.data, item, form.document_type.data, current_user)
        AuditService.record("APPLICATION_UPDATED", "applications", item)
        db.session.commit()
        flash("Application changes saved. Review and submit when ready.", "success")
        return redirect(url_for("client.application_detail", application_id=item.id))
    return render_template("client/application_form.html", form=form, editing=True, application=item)


@bp.route("/applications/<int:application_id>")
@roles_required("CLIENT")
def application_detail(application_id):
    item = _application_or_404(application_id)
    payment_form = PaymentForm()
    payment_form.amount.data = item.assessed_amount
    return render_template("client/application_detail.html", application=item, payment_form=payment_form)


@bp.post("/applications/<int:application_id>/submit")
@roles_required("CLIENT")
def submit_application(application_id):
    item = _application_or_404(application_id)
    try:
        CedulaService.submit(item, current_user)
        db.session.commit()
        flash("Application submitted to your issuing office.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("client.application_detail", application_id=item.id))


@bp.post("/applications/<int:application_id>/cancel")
@roles_required("CLIENT")
def cancel_application(application_id):
    item = _application_or_404(application_id)
    try:
        CedulaService.transition(item, "CANCELLED", current_user, "Cancelled by client")
        db.session.commit()
        flash("Application cancelled.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("client.application_detail", application_id=item.id))


@bp.post("/applications/<int:application_id>/payment")
@roles_required("CLIENT")
def submit_payment(application_id):
    item = _application_or_404(application_id)
    form = PaymentForm()
    if item.status != "FOR_PAYMENT":
        abort(409)
    if form.validate_on_submit():
        try:
            payment = PaymentService.submit(item, form.amount.data, form.method.data, form.transaction_reference.data or None)
            CedulaService.transition(item, "PAYMENT_SUBMITTED", current_user, f"Payment {payment.transaction_reference} submitted")
            AuditService.record("PAYMENT_SUBMITTED", "payments", payment)
            db.session.commit()
            flash("Payment details submitted for officer confirmation.", "success")
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
    else:
        flash("Please correct the payment form.", "danger")
    return redirect(url_for("client.application_detail", application_id=item.id))


@bp.route("/cedulas")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("CLIENT")
def cedulas():
    query = CedulaRecord.query.join(CedulaApplication).filter(CedulaApplication.client_id == current_user.client_profile.id)
    query = certificate_status_query(search_query(query, CedulaRecord.reference_number))
    records = paginate_query(query, CedulaRecord, reference=CedulaRecord.reference_number)
    return render_template("client/cedulas.html", records=records)


@bp.route("/cedulas/<int:record_id>/download")
@roles_required("CLIENT")
def download_cedula(record_id):
    record = db.session.get(CedulaRecord, record_id)
    if not record or record.application.client.user_id != current_user.id:
        abort(404)
    pdf = DocumentService.generate_pdf(record)
    AuditService.record("ECEDULA_DOWNLOADED", "documents", record)
    db.session.commit()
    return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": f'attachment; filename="{record.reference_number}.pdf"'})


@bp.route("/documents/<int:document_id>/download")
@roles_required("CLIENT")
def download_document(document_id):
    document = db.session.get(UploadedDocument, document_id)
    if not document or document.application.client.user_id != current_user.id:
        abort(404)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], document.storage_key, as_attachment=True, download_name=document.original_filename, mimetype=document.mime_type)


@bp.route("/payments")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("CLIENT")
def payments():
    query = Payment.query.join(CedulaApplication).filter(CedulaApplication.client_id == current_user.client_profile.id)
    totals = FinanceService.summary(query.all())
    query = status_query(search_query(query, Payment.transaction_reference, CedulaApplication.reference_number), Payment.status)
    items = paginate_query(query, Payment, reference=Payment.transaction_reference, amount=Payment.amount)
    return render_template("client/payments.html", payments=items, totals=totals)


@bp.route("/profile", methods=["GET", "POST"])
@roles_required("CLIENT")
def profile():
    profile = current_user.client_profile
    form = ProfileForm(obj=profile)
    form.configure_address(profile if request.method == "GET" else None)
    if form.validate_on_submit():
        profile.occupation = (form.occupation.data or "").strip()
        profile.mobile_number = form.mobile_number.data.strip()
        for name, value in form.address_values().items():
            setattr(profile, name, value)
        AuditService.record("PROFILE_UPDATED", "client", profile)
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("client.profile"))
    return render_template("client/profile.html", form=form, profile=profile)


@bp.route("/help")
@roles_required("CLIENT")
def help_page():
    return render_template("client/help.html")
