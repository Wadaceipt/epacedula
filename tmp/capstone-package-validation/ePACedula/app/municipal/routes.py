from datetime import date, datetime, time, timedelta
from io import BytesIO
from collections import Counter

from flask import Blueprint, Response, abort, current_app, flash, redirect, render_template, request, send_file, send_from_directory, url_for
from flask_login import current_user
from reportlab.lib.pagesizes import A4
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table
from reportlab.lib.styles import getSampleStyleSheet

from sqlalchemy import or_

from app.extensions import db, limiter
from app.models import CedulaApplication, CedulaRecord, MunicipalOffice, Payment, UploadedDocument, VerificationLog, ClientProfile, User, utcnow
from app.municipal.forms import ApplicationActionForm, ReissueForm, ReportFilterForm, RevokeForm
from app.repositories import ApplicationRepository
from app.security import roles_required
from app.security.office_scope import check_office, office_scope, scoped_query
from app.services import AuditService, CedulaService, DocumentService, PaymentService, ReportService
from app.services.view_service import live_limit_key, paginate_query, paginate_rows, search_query, status_query, certificate_status_query
from app.client.forms import PaymentForm


bp = Blueprint("municipal", __name__, url_prefix="/municipal")


@bp.route("/dashboard")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("OFFICER", "ADMIN")
def dashboard():
    scope = office_scope()
    summary = ReportService.summary(scope)
    today_start = datetime.combine(date.today(), time.min)
    today_apps = scoped_query(CedulaApplication.query, CedulaApplication.office_id).filter(CedulaApplication.created_at >= today_start).count()
    today_transactions = scoped_query(Payment.query.join(CedulaApplication), CedulaApplication.office_id).filter(Payment.created_at >= today_start).count()
    month_start = date.today().replace(day=1)
    monthly_issuance = scoped_query(CedulaRecord.query, CedulaRecord.office_id).filter(CedulaRecord.issue_date >= month_start).count()
    issuance_trend = ReportService.issuance_trend(office_id=scope)
    recent = scoped_query(CedulaApplication.query, CedulaApplication.office_id).order_by(CedulaApplication.created_at.desc()).limit(8).all()
    return render_template("municipal/dashboard.html", summary=summary, today_apps=today_apps, today_transactions=today_transactions, monthly_issuance=monthly_issuance, issuance_trend=issuance_trend, recent=recent)


@bp.route("/applications")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("OFFICER", "ADMIN")
def applications():
    status = request.args.get("status", "").strip().upper()
    q = request.args.get("q", "").strip()
    office_filter = request.args.get("office_id", type=int)
    scope = office_scope()
    query = ApplicationRepository.search(status=status or None, term=q or None, office_id=scope or office_filter)
    items = paginate_query(query, CedulaApplication, reference=CedulaApplication.reference_number, amount=CedulaApplication.assessed_amount)
    offices = scoped_query(MunicipalOffice.query.filter_by(municipality="Aborlan"), MunicipalOffice.id).order_by(MunicipalOffice.name).all()
    return render_template("municipal/applications.html", applications=items, status=status, q=q, offices=offices, office_id=scope or office_filter)


@bp.route("/applications/<int:application_id>")
@roles_required("OFFICER", "ADMIN")
def application_detail(application_id):
    item = db.session.get(CedulaApplication, application_id)
    if not item:
        abort(404)
    check_office(item.office_id)
    return render_template("municipal/application_detail.html", application=item, action_form=ApplicationActionForm(), payment_form=PaymentForm(amount=item.assessed_amount))


@bp.post("/applications/<int:application_id>/action")
@roles_required("OFFICER", "ADMIN")
def application_action(application_id):
    item = db.session.get(CedulaApplication, application_id)
    if not item:
        abort(404)
    check_office(item.office_id)
    form = ApplicationActionForm()
    if not form.validate_on_submit():
        flash("Invalid action request.", "danger")
        return redirect(url_for("municipal.application_detail", application_id=item.id))
    action, notes = request.form.get("action", ""), (form.notes.data or "").strip()
    try:
        if action == "start_review":
            CedulaService.transition(item, "UNDER_REVIEW", current_user, notes)
        elif action == "request_correction":
            if len(notes) < 5:
                raise ValueError("Correction instructions are required")
            item.correction_notes = notes
            CedulaService.transition(item, "CORRECTION_REQUIRED", current_user, notes)
        elif action == "save_note":
            if not notes:
                raise ValueError("Enter an internal note before saving")
            item.internal_notes = notes
            AuditService.record("APPLICATION_NOTE_UPDATED", "applications", item)
        elif action == "reject_payment":
            payment = next((p for p in reversed(item.payments) if p.status == "SUBMITTED"), None)
            if not payment or len(notes) < 5:
                raise ValueError("A submitted payment and correction reason are required")
            payment.status = "REJECTED"
            item.correction_notes = notes
            CedulaService.transition(item, "FOR_PAYMENT", current_user, notes)
            AuditService.record("PAYMENT_REJECTED", "payments", payment, {"reason": notes})
        elif action == "for_payment":
            CedulaService.transition(item, "FOR_PAYMENT", current_user, notes)
        elif action == "confirm_payment":
            payment = next((p for p in reversed(item.payments) if p.status == "SUBMITTED"), None)
            if not payment:
                raise ValueError("No submitted payment was found")
            PaymentService.confirm(payment, current_user)
        elif action == "approve":
            if item.assessed_amount > 0 and sum(p.amount for p in item.payments if p.status == "CONFIRMED") < item.assessed_amount:
                raise ValueError("Confirm the payment before approval")
            CedulaService.transition(item, "APPROVED", current_user, notes)
        elif action == "reject":
            if len(notes) < 5:
                raise ValueError("A rejection reason is required")
            item.rejection_reason = notes
            CedulaService.transition(item, "REJECTED", current_user, notes)
        elif action == "issue":
            record = CedulaService.issue(item, current_user)
            db.session.flush()
            DocumentService.generate_pdf(record, current_user, track=True)
        else:
            abort(400)
        db.session.commit()
        flash("Application workflow updated.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("municipal.application_detail", application_id=item.id))


@bp.route("/cedulas")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("OFFICER", "ADMIN")
def cedulas():
    q = request.args.get("q", "").strip()
    query = scoped_query(CedulaRecord.query.join(CedulaApplication).join(ClientProfile).join(User), CedulaRecord.office_id)
    query = certificate_status_query(search_query(query, CedulaRecord.reference_number, User.first_name, User.last_name, (User.first_name + " " + User.last_name), ClientProfile.barangay))
    records = paginate_query(query, CedulaRecord, name=User.first_name, reference=CedulaRecord.reference_number)
    return render_template("municipal/cedulas.html", records=records, q=q, revoke_form=RevokeForm(), reissue_form=ReissueForm())


@bp.post("/applications/<int:application_id>/payment")
@roles_required("OFFICER", "ADMIN")
def record_payment(application_id):
    item = db.get_or_404(CedulaApplication, application_id)
    check_office(item.office_id)
    form = PaymentForm()
    if form.validate_on_submit():
        try:
            payment = PaymentService.submit(item, form.amount.data, form.method.data, form.transaction_reference.data or None)
            CedulaService.transition(item, "PAYMENT_SUBMITTED", current_user, "Office receipt recorded; awaiting confirmation")
            AuditService.record("OFFICE_PAYMENT_RECORDED", "payments", payment)
            db.session.commit()
            flash("Receipt recorded. Review and confirm it before approval.", "success")
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
    else:
        flash("Enter a valid receipt, amount and payment method.", "danger")
    return redirect(url_for("municipal.application_detail", application_id=item.id))


@bp.route("/cedulas/<int:record_id>/download")
@roles_required("OFFICER", "ADMIN")
def download_cedula(record_id):
    record = db.session.get(CedulaRecord, record_id)
    if not record:
        abort(404)
    check_office(record.office_id)
    pdf = DocumentService.generate_pdf(record, current_user)
    AuditService.record("ECEDULA_DOWNLOADED", "documents", record)
    db.session.commit()
    return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": f'attachment; filename="{record.reference_number}.pdf"'})


@bp.route("/documents/<int:document_id>/download")
@roles_required("OFFICER", "ADMIN")
def download_document(document_id):
    document = db.session.get(UploadedDocument, document_id)
    if not document:
        abort(404)
    check_office(document.application.office_id)
    return send_from_directory(current_app.config["UPLOAD_FOLDER"], document.storage_key, as_attachment=True, download_name=document.original_filename, mimetype=document.mime_type)


@bp.post("/cedulas/<int:record_id>/revoke")
@roles_required("OFFICER", "ADMIN")
def revoke(record_id):
    record = db.session.get(CedulaRecord, record_id)
    if not record:
        abort(404)
    check_office(record.office_id)
    form = RevokeForm()
    if form.validate_on_submit():
        try:
            CedulaService.revoke(record, current_user, form.reason.data)
            db.session.commit()
            flash("The eCedula has been revoked and its serial registry status updated.", "success")
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
    return redirect(url_for("municipal.cedulas"))


@bp.post("/cedulas/<int:record_id>/reissue")
@roles_required("OFFICER", "ADMIN")
def reissue(record_id):
    record = db.session.get(CedulaRecord, record_id)
    if not record:
        abort(404)
    check_office(record.office_id)
    form = ReissueForm()
    if form.validate_on_submit():
        try:
            CedulaService.reissue(record, current_user, form.reason.data)
            pdf = DocumentService.generate_pdf(record, current_user, track=True)
            db.session.commit()
            return Response(pdf, mimetype="application/pdf", headers={"Content-Disposition": f'attachment; filename="{record.reference_number}-reissue-{record.reissue_count}.pdf"'})
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
    return redirect(url_for("municipal.cedulas"))


@bp.route("/payments")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("OFFICER", "ADMIN")
def payments():
    query = scoped_query(Payment.query.join(CedulaApplication).join(ClientProfile).join(User), CedulaApplication.office_id)
    query = status_query(search_query(query, Payment.transaction_reference, CedulaApplication.reference_number, User.first_name, User.last_name, (User.first_name + " " + User.last_name)), Payment.status)
    items = paginate_query(query, Payment, name=User.first_name, reference=Payment.transaction_reference, amount=Payment.amount)
    return render_template("municipal/payments.html", payments=items)


@bp.route("/verification-activity")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("OFFICER", "ADMIN")
def verification_activity():
    query = VerificationLog.query
    if office_scope() is not None:
        query = scoped_query(query.join(CedulaRecord), CedulaRecord.office_id)
    if office_scope() is None:
        query = query.outerjoin(CedulaRecord)
    query = status_query(search_query(query, CedulaRecord.reference_number, VerificationLog.lookup_type, VerificationLog.result), VerificationLog.result)
    logs = paginate_query(query, VerificationLog, reference=CedulaRecord.reference_number)
    return render_template("municipal/verification_activity.html", logs=logs)


@bp.route("/reports")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("OFFICER", "ADMIN")
def reports():
    form = ReportFilterForm(request.args)
    offices = scoped_query(MunicipalOffice.query.filter_by(is_active=True, municipality="Aborlan"), MunicipalOffice.id).order_by(MunicipalOffice.name).all()
    form.office_id.choices = [(0, "All offices")] + [(o.id, o.name) for o in offices]
    transaction_type, rows = _filtered_report(form)
    rows = _sort_report(rows, form.sort.data)
    statuses = Counter(row.result if transaction_type == "verifications" else row.status for row in rows)
    return render_template("municipal/reports.html", summary=ReportService.summary(office_scope()), form=form, transaction_type=transaction_type,
        filtered_count=len(rows), report_statuses=statuses, rows=paginate_rows(rows))


def _sort_report(rows, sort):
    if sort in {"amount_asc", "amount_desc"}:
        return sorted(rows, key=lambda row: (getattr(row, "amount", getattr(row, "assessed_amount", 0)), row.id), reverse=sort == "amount_desc")
    return sorted(rows, key=lambda row: (row.created_at, row.id), reverse=sort != "oldest")


def _filtered_report(form):
    for field in (form.date_from, form.date_to):
        if field.raw_data and field.raw_data[0] and field.data is None:
            abort(400)
    if form.date_from.data and form.date_to.data and form.date_from.data > form.date_to.data:
        abort(400)
    transaction_type = form.transaction_type.data or "applications"
    start = datetime.combine(form.date_from.data, time.min) if form.date_from.data else None
    end = datetime.combine(form.date_to.data + timedelta(days=1), time.min) if form.date_to.data else None
    office_id = office_scope() or form.office_id.data or None
    status = form.status.data or None
    q = form.q.data or None
    if transaction_type == "payments":
        query = Payment.query.join(CedulaApplication)
        if office_id:
            query = query.filter(CedulaApplication.office_id == office_id)
        if status in {"SUBMITTED", "PENDING", "CONFIRMED", "REJECTED"}:
            query = query.filter(Payment.status == status)
        if start:
            query = query.filter(Payment.created_at >= start)
        if end:
            query = query.filter(Payment.created_at < end)
        if q:
            query = query.filter(Payment.transaction_reference.ilike(f"%{q}%"))
        return transaction_type, query.order_by(Payment.created_at.desc()).all()
    if transaction_type == "verifications":
        query = VerificationLog.query.outerjoin(CedulaRecord)
        if office_id:
            query = query.filter(CedulaRecord.office_id == office_id)
        if status in {"VALID", "INVALID", "REVOKED", "EXPIRED", "NOT_FOUND"}:
            query = query.filter(VerificationLog.result == status)
        if start:
            query = query.filter(VerificationLog.created_at >= start)
        if end:
            query = query.filter(VerificationLog.created_at < end)
        if q:
            query = query.filter(CedulaRecord.reference_number.ilike(f"%{q}%"))
        return transaction_type, query.order_by(VerificationLog.created_at.desc()).all()
    query = ApplicationRepository.search(status=status, term=q, office_id=office_id, date_from=start, date_to=end)
    return "applications", query.order_by(CedulaApplication.created_at.desc()).all()


@bp.route("/reports/applications.csv")
@roles_required("OFFICER", "ADMIN")
def report_csv():
    office_scope()
    form = ReportFilterForm(request.args)
    form.office_id.choices = [(0, "All offices")] + [(o.id, o.name) for o in MunicipalOffice.query.filter_by(is_active=True).all()]
    transaction_type, rows = _filtered_report(form)
    rows = _sort_report(rows, form.sort.data)
    import csv
    import io
    stream = io.StringIO()
    writer = csv.writer(stream)
    if transaction_type == "payments":
        writer.writerow(["Transaction", "Application", "Office", "Method", "Amount", "Status", "Created"])
        for p in rows:
            writer.writerow([ReportService.csv_safe(v) for v in [p.transaction_reference, p.application.reference_number, p.application.office.name, p.method, p.amount, p.status, p.created_at.isoformat()]])
    elif transaction_type == "verifications":
        writer.writerow(["Timestamp", "Reference", "Lookup type", "Result", "Verifier", "Source IP"])
        for log in rows:
            writer.writerow([ReportService.csv_safe(v) for v in [log.created_at.isoformat(), log.cedula_record.reference_number if log.cedula_record else "", log.lookup_type, log.result, log.verifier_user.email if log.verifier_user else "Public", log.ip_address or ""]])
    else:
        writer.writerow(["Reference", "Applicant", "Office", "Status", "Submitted", "Assessment"])
        for item in rows:
            writer.writerow([ReportService.csv_safe(v) for v in [item.reference_number, item.client.user.full_name, item.office.name, item.status, item.submitted_at.isoformat() if item.submitted_at else "", item.assessed_amount]])
    return Response(stream.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename=epacedula-{transaction_type}.csv"})


@bp.route("/reports/summary.pdf")
@roles_required("OFFICER", "ADMIN")
def report_pdf():
    summary = ReportService.summary(office_scope())
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=A4)
    styles = getSampleStyleSheet()
    data = [["Metric", "Value"], ["Applications", summary["applications"]], ["Issued", summary["issued"]], ["Valid", summary["valid"]], ["Revoked", summary["revoked"]], ["Verification attempts", summary["verifications"]], ["Confirmed payments", f"PHP {summary['revenue']:,.2f}"]]
    doc.build([Paragraph("ePACedula Summary Report", styles["Title"]), Paragraph("Aborlan, Palawan", styles["BodyText"]), Spacer(1, 16), Table(data)])
    output.seek(0)
    return send_file(output, mimetype="application/pdf", as_attachment=True, download_name="epacedula-summary.pdf")
