import re

from flask import Blueprint, abort, jsonify, request
from flask_login import current_user, login_required
from sqlalchemy import text

from app.extensions import csrf, db, limiter
from app.models import CedulaApplication, Notification, utcnow
from app.security import roles_required
from app.services import NotificationService, ReportService, VerificationService
from app.locations import directory, PSA_SOURCE, PSGC_CODES
from app.services.view_service import live_limit_key
from app.security.office_scope import check_office, office_scope


bp = Blueprint("api", __name__, url_prefix="/api/v1")


@bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
        return jsonify(status="ok", database="reachable", service="ePACedula")
    except Exception:
        return jsonify(status="degraded", database="unreachable"), 503


@bp.get("/notifications")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@login_required
def notifications():
    items = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).limit(50).all()
    return jsonify(items=[{
        "id": n.id,
        "title": n.title,
        "message": n.message,
        "category": n.category,
        "action_url": n.action_url,
        "is_read": n.is_read,
        "created_at": n.created_at.isoformat(),
    } for n in items])


@bp.post("/notifications/<int:notification_id>/read")
@login_required
def mark_notification_read(notification_id):
    item = db.session.get(Notification, notification_id)
    if not item:
        abort(404)
    try:
        NotificationService.mark_read(item, current_user.id)
    except PermissionError:
        abort(403)
    db.session.commit()
    return jsonify(ok=True)


@bp.post("/notifications/read-all")
@login_required
def mark_all_read():
    Notification.query.filter_by(user_id=current_user.id, is_read=False).update({"is_read": True, "read_at": utcnow()}, synchronize_session=False)
    db.session.commit()
    return jsonify(ok=True)


@bp.get("/applications/<int:application_id>")
@login_required
def application_status(application_id):
    if not current_user.is_active:
        abort(403)
    item = db.session.get(CedulaApplication, application_id)
    if not item:
        abort(404)
    if item.client.user_id != current_user.id and not current_user.has_role("OFFICER", "ADMIN"):
        abort(403)
    if item.client.user_id != current_user.id:
        check_office(item.office_id)
    return jsonify(reference=item.reference_number, status=item.status, updated_at=item.updated_at.isoformat(), version=item.version)


@bp.post("/verification")
@limiter.limit("20 per minute")
@csrf.exempt
def verify():
    data = request.get_json(silent=True) or {}
    value = str(data.get("value", "")).strip()
    if not re.fullmatch(r"PAL-\d{4}-\d{6}", value.upper()):
        return jsonify(error="A valid Cedula serial number in PAL-YYYY-000000 format is required"), 400
    actor = current_user if current_user.is_authenticated else None
    record, result = VerificationService.verify_serial(value, actor)
    response = {"result": result, "record": None}
    if record:
        response["record"] = {
            "reference_number": record.reference_number,
            "issue_date": record.issue_date.isoformat(),
            "valid_until": record.valid_until.isoformat(),
            "issuing_office": record.office.name,
            "status": record.status,
            "holder": f"{record.application.client.user.first_name[:1]}. {record.application.client.user.last_name}",
        }
    return jsonify(response)


@bp.get("/admin/summary")
@roles_required("ADMIN", "OFFICER")
def summary():
    data = ReportService.summary(office_scope())
    data["revenue"] = str(data["revenue"])
    return jsonify(data)


@bp.get("/locations")
def locations():
    return jsonify(municipality="Aborlan", province="Palawan", barangays=directory(), psgc_codes=PSGC_CODES, barangay_source=PSA_SOURCE)
