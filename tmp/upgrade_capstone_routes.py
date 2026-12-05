from pathlib import Path

def update(filename, replacements):
    file=Path(filename)
    text=file.read_text(encoding='utf-8')
    for old,new in replacements:
        if text.count(old)!=1:
            raise RuntimeError(f'{filename}: expected one match for {old[:85]}, found {text.count(old)}')
        text=text.replace(old,new)
    file.write_text(text,encoding='utf-8')

update('app/admin/routes.py', [
 ('from app.services.report_service import MUNICIPAL_GROUP', 'from app.services.report_service import MUNICIPAL_GROUP\nfrom app.services.view_service import paginate_query, search_query, status_query'),
 ('analytics = ReportService.barangay_analytics(year, barangay)', '''month_value = request.args.get("month", "").strip()
    if month_value and (not month_value.isdigit() or not 1 <= int(month_value) <= 12):
        abort(400)
    month = int(month_value) if month_value else None
    if month and year is None:
        year = years[0]
    analytics = ReportService.barangay_analytics(year, barangay, month)
    chart_sort = request.args.get("chart_sort", "alphabetical")
    if chart_sort in {"applications", "issued"}:
        analytics["rows"] = sorted(analytics["rows"][:-1], key=lambda row: (-row[chart_sort], row["name"])) + analytics["rows"][-1:]'''),
 ('municipal_group=MUNICIPAL_GROUP)', 'municipal_group=MUNICIPAL_GROUP, month=month, chart_sort=chart_sort)'),
 ('return render_template("admin/users.html", users=query.order_by(User.created_at.desc()).all(), q=q, barangay=barangay, barangays=BARANGAYS)', '''role = request.args.get("role", "")
    if role:
        query = query.filter(User.roles.any(Role.code == role))
    if request.args.get("status") in {"ACTIVE", "INACTIVE"}:
        query = query.filter(User.is_active == (request.args["status"] == "ACTIVE"))
    items = paginate_query(query, User, name=User.first_name, reference=User.email)
    return render_template("admin/users.html", users=items, q=q, barangay=barangay, barangays=BARANGAYS, roles=Role.query.order_by(Role.name).all())'''),
 ('logs = query.order_by(AuditLog.created_at.desc()).limit(500).all()', 'logs = paginate_query(search_query(query, AuditLog.action, AuditLog.module, AuditLog.target_type, AuditLog.metadata_json), AuditLog, name=AuditLog.action)'),
 ('settings=SystemSetting.query.order_by(SystemSetting.key).all()', 'settings=paginate_query(search_query(SystemSetting.query, SystemSetting.key, SystemSetting.description), SystemSetting, name=SystemSetting.key)'),
 ('return render_template("admin/offices.html", offices=MunicipalOffice.query.order_by(MunicipalOffice.municipality, MunicipalOffice.name).all())', '''query = search_query(MunicipalOffice.query, MunicipalOffice.code, MunicipalOffice.name, MunicipalOffice.barangay, MunicipalOffice.address)
    if request.args.get("barangay"):
        query = query.filter_by(barangay=request.args["barangay"])
    if request.args.get("status") in {"ACTIVE", "INACTIVE"}:
        query = query.filter_by(is_active=request.args["status"] == "ACTIVE")
    return render_template("admin/offices.html", offices=paginate_query(query, MunicipalOffice, name=MunicipalOffice.name), barangays=BARANGAYS)'''),
 ('rows = query.order_by(AddressLocation.barangay, AddressLocation.kind, AddressLocation.name).all()', '''query = search_query(query, AddressLocation.name, AddressLocation.source, AddressLocation.barangay)
    if request.args.get("kind") in {"PUROK", "SITIO", "STREET"}:
        query = query.filter_by(kind=request.args["kind"])
    if request.args.get("status") in {"ACTIVE", "INACTIVE"}:
        query = query.filter_by(is_active=request.args["status"] == "ACTIVE")
    rows = paginate_query(query, AddressLocation, name=AddressLocation.name)'''),
])

update('app/municipal/routes.py', [
 ('from app.extensions import db', 'from sqlalchemy import or_\n\nfrom app.extensions import db'),
 ('Payment, UploadedDocument, VerificationLog, utcnow', 'Payment, UploadedDocument, VerificationLog, ClientProfile, User, utcnow'),
 ('from app.services import AuditService, CedulaService, DocumentService, PaymentService, ReportService', 'from app.services import AuditService, CedulaService, DocumentService, PaymentService, ReportService\nfrom app.services.view_service import paginate_query, search_query, status_query\nfrom app.client.forms import PaymentForm'),
 ('items = query.order_by(CedulaApplication.created_at.desc()).all()', 'items = paginate_query(query, CedulaApplication, reference=CedulaApplication.reference_number, amount=CedulaApplication.assessed_amount)'),
 ('application=item, action_form=ApplicationActionForm())', 'application=item, action_form=ApplicationActionForm(), payment_form=PaymentForm(amount=item.assessed_amount))'),
 ('elif action == "for_payment":', '''elif action == "save_note":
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
        elif action == "for_payment":'''),
 ('if item.assessed_amount > 0 and not any(p.status == "CONFIRMED" for p in item.payments):', 'if item.assessed_amount > 0 and sum(p.amount for p in item.payments if p.status == "CONFIRMED") < item.assessed_amount:'),
 ('''q = request.args.get("q", "").strip().upper()
    query = scoped_query(CedulaRecord.query, CedulaRecord.office_id)
    if q:
        query = query.filter(CedulaRecord.reference_number.ilike(f"%{q}%"))
    records = query.order_by(CedulaRecord.issue_date.desc()).all()''', '''q = request.args.get("q", "").strip()
    query = scoped_query(CedulaRecord.query.join(CedulaApplication).join(ClientProfile).join(User), CedulaRecord.office_id)
    query = status_query(search_query(query, CedulaRecord.reference_number, User.first_name, User.last_name, ClientProfile.barangay), CedulaRecord.status)
    records = paginate_query(query, CedulaRecord, name=User.first_name, reference=CedulaRecord.reference_number)'''),
 ('items = scoped_query(Payment.query.join(CedulaApplication), CedulaApplication.office_id).order_by(Payment.created_at.desc()).all()', '''query = scoped_query(Payment.query.join(CedulaApplication).join(ClientProfile).join(User), CedulaApplication.office_id)
    query = status_query(search_query(query, Payment.transaction_reference, CedulaApplication.reference_number, User.first_name, User.last_name), Payment.status)
    items = paginate_query(query, Payment, name=User.first_name, reference=Payment.transaction_reference, amount=Payment.amount)'''),
 ('logs = query.order_by(VerificationLog.created_at.desc()).limit(250).all()', '''if office_scope() is None:
        query = query.outerjoin(CedulaRecord)
    query = status_query(search_query(query, CedulaRecord.reference_number, VerificationLog.lookup_type, VerificationLog.result), VerificationLog.result)
    logs = paginate_query(query, VerificationLog, reference=CedulaRecord.reference_number)'''),
])

update('app/client/routes.py', [
 ('MunicipalOffice, Notification, UploadedDocument', 'MunicipalOffice, Notification, UploadedDocument, ClientProfile, User, Payment'),
 ('from app.locations import eligible_offices', 'from app.locations import eligible_offices\nfrom app.services.view_service import paginate_query, search_query, status_query'),
 ('items = ApplicationRepository.for_client(current_user.client_profile.id).all()', '''query = ApplicationRepository.for_client(current_user.client_profile.id)
    query = status_query(search_query(query, CedulaApplication.reference_number, CedulaApplication.purpose, CedulaApplication.occupation), CedulaApplication.status)
    items = paginate_query(query, CedulaApplication, reference=CedulaApplication.reference_number, amount=CedulaApplication.assessed_amount)'''),
 ('records = CedulaRecord.query.join(CedulaApplication).filter(CedulaApplication.client_id == current_user.client_profile.id).order_by(CedulaRecord.issue_date.desc()).all()', '''query = CedulaRecord.query.join(CedulaApplication).filter(CedulaApplication.client_id == current_user.client_profile.id)
    query = status_query(search_query(query, CedulaRecord.reference_number), CedulaRecord.status)
    records = paginate_query(query, CedulaRecord, reference=CedulaRecord.reference_number)'''),
 ('''items = []
    for application in ApplicationRepository.for_client(current_user.client_profile.id).all():
        items.extend(application.payments)
    return render_template("client/payments.html", payments=sorted(items, key=lambda p: p.created_at, reverse=True))''', '''query = Payment.query.join(CedulaApplication).filter(CedulaApplication.client_id == current_user.client_profile.id)
    query = status_query(search_query(query, Payment.transaction_reference, CedulaApplication.reference_number), Payment.status)
    items = paginate_query(query, Payment, reference=Payment.transaction_reference, amount=Payment.amount)
    return render_template("client/payments.html", payments=items)'''),
 ('''payment = PaymentService.submit(item, form.amount.data, form.method.data, form.transaction_reference.data or None)
        CedulaService.transition(item, "PAYMENT_SUBMITTED", current_user, f"Payment {payment.transaction_reference} submitted")
        AuditService.record("PAYMENT_SUBMITTED", "payments", payment)
        db.session.commit()
        flash("Payment details submitted for officer confirmation.", "success")''', '''try:
            payment = PaymentService.submit(item, form.amount.data, form.method.data, form.transaction_reference.data or None)
            CedulaService.transition(item, "PAYMENT_SUBMITTED", current_user, f"Payment {payment.transaction_reference} submitted")
            AuditService.record("PAYMENT_SUBMITTED", "payments", payment)
            db.session.commit()
            flash("Payment details submitted for officer confirmation.", "success")
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")'''),
])

update('app/repositories/application_repository.py', [
 ('from app.models import CedulaApplication, ClientProfile, User', 'from app.models import CedulaApplication, ClientProfile, User, MunicipalOffice'),
 ('User.email.ilike(wildcard),', '''User.email.ilike(wildcard),
                    ClientProfile.barangay.ilike(wildcard),
                    ClientProfile.purok.ilike(wildcard),
                    ClientProfile.street.ilike(wildcard),
                    CedulaApplication.purpose.ilike(wildcard),'''),
])

update('app/services/report_service.py', [
 ('def barangay_analytics(year=None, barangay=""):', 'def barangay_analytics(year=None, barangay="", month=None):'),
 ('start = datetime(year, 1, 1, tzinfo=MANILA).astimezone(timezone.utc)\n            end = datetime(year + 1, 1, 1, tzinfo=MANILA).astimezone(timezone.utc)', '''start_month = month or 1
            end_year, end_month = (year + 1, 1) if not month or month == 12 else (year, month + 1)
            start = datetime(year, start_month, 1, tzinfo=MANILA).astimezone(timezone.utc)
            end = datetime(end_year, end_month, 1, tzinfo=MANILA).astimezone(timezone.utc)'''),
 ('records = records.filter(CedulaRecord.issue_date >= date(year, 1, 1), CedulaRecord.issue_date < date(year + 1, 1, 1))', 'records = records.filter(CedulaRecord.issue_date >= date(year, start_month, 1), CedulaRecord.issue_date < date(end_year, end_month, 1))'),
 ('"applications": total_applications, "applicants":', '"review": statuses.get("SUBMITTED", 0) + statuses.get("UNDER_REVIEW", 0) + statuses.get("CORRECTION_REQUIRED", 0), "processing": statuses.get("FOR_PAYMENT", 0) + statuses.get("PAYMENT_SUBMITTED", 0) + statuses.get("APPROVED", 0), "applications": total_applications, "applicants":'),
])

update('app/services/payment_service.py', [
 ('reference = client_reference or f"PAY-{secrets.token_hex(6).upper()}"', '''if not amount.is_finite() or amount < application.assessed_amount:
            raise ValueError("Payment must cover the assessed amount")
        if application.status != "FOR_PAYMENT" or any(p.status in {"SUBMITTED", "PENDING", "CONFIRMED"} for p in application.payments):
            raise ValueError("This application already has payment details or is not awaiting payment")
        reference = (client_reference or f"PAY-{secrets.token_hex(6).upper()}").strip()
        if Payment.query.filter_by(transaction_reference=reference).first():
            raise ValueError("This receipt reference is already recorded")'''),
 ('payment.status = "CONFIRMED"', '''if payment.amount < payment.application.assessed_amount:
            raise ValueError("Payment must cover the assessed amount before confirmation")
        payment.status = "CONFIRMED"'''),
])
