import csv
import io
from datetime import datetime

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_, cast, String

from app.admin.forms import CreateUserForm, LocationForm, OfficeForm, SettingForm, UserAccessForm
from app.extensions import db, limiter
from app.models import AddressLocation, AuditLog, CedulaApplication, CedulaRecord, ClientProfile, MunicipalOffice, Role, SystemSetting, User, VerificationLog
from app.locations import BARANGAYS
from app.security import roles_required
from app.services import AuditService, ReportService
from app.services.report_service import MUNICIPAL_GROUP, MANILA
from app.services.presence_service import PresenceService
from app.services.view_service import live_limit_key, paginate_query, search_query, status_query


bp = Blueprint("admin", __name__, url_prefix="/admin")


def _apply_office_form(office, form):
    office.code = form.code.data.strip().upper()
    office.name = form.name.data.strip()
    office.barangay = form.barangay.data or None
    office.municipality = form.municipality.data.strip()
    office.province = form.province.data.strip()
    office.address = form.address.data.strip()
    office.contact_email = (form.contact_email.data or "").strip() or None
    office.is_active = form.is_active.data


@bp.route("/dashboard")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("ADMIN")
def dashboard():
    year_value = request.args.get("year", "").strip()
    years = ReportService.analytics_years()
    if year_value and (len(year_value) != 4 or not year_value.isdigit() or int(year_value) not in years):
        abort(400)
    year = int(year_value) if year_value else None
    barangay = request.args.get("barangay", "").strip()
    if barangay and barangay not in (*BARANGAYS, MUNICIPAL_GROUP):
        abort(400)
    month_value = request.args.get("month", "").strip()
    if month_value and (not month_value.isdigit() or not 1 <= int(month_value) <= 12):
        abort(400)
    month = int(month_value) if month_value else None
    if month and year is None:
        year = years[0]
    analytics = ReportService.barangay_analytics(year, barangay, month)
    ranking = ReportService.monthly_request_ranking(year or datetime.now(MANILA).year)
    selected_ranking = ranking["months"][(month or datetime.now(MANILA).month)-1]
    chart_sort = request.args.get("chart_sort", "alphabetical")
    if chart_sort in {"applications", "issued"}:
        analytics["rows"] = sorted(analytics["rows"][:-1], key=lambda row: (-row[chart_sort], row["name"])) + analytics["rows"][-1:]
    metrics = ReportService.summary()
    metrics.update({"users": User.query.count(), "active_users": User.query.filter_by(is_active=True).count(), "audit_events": AuditLog.query.count()})
    recent = AuditLog.query.order_by(AuditLog.created_at.desc()).limit(12).all()
    offices = MunicipalOffice.query.filter_by(municipality="Aborlan").order_by(MunicipalOffice.barangay, MunicipalOffice.name).all()
    office_totals = [{"office": office, "applications": CedulaApplication.query.filter_by(office_id=office.id).count(),
        "issued": CedulaRecord.query.filter_by(office_id=office.id).count(),
        "officers": User.query.filter_by(office_id=office.id, is_active=True).filter(User.roles.any(Role.code == "OFFICER")).count()} for office in offices]
    return render_template("admin/dashboard.html", metrics=metrics, recent=recent, office_totals=office_totals,
        analytics=analytics, years=years, year=year, barangay=barangay, barangays=BARANGAYS, municipal_group=MUNICIPAL_GROUP, month=month, chart_sort=chart_sort,
        ranking=ranking, selected_ranking=selected_ranking)


@bp.route("/users")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("ADMIN")
def users():
    q = request.args.get("q", "").strip()
    barangay = request.args.get("barangay", "").strip()
    query = User.query.outerjoin(ClientProfile)
    query = search_query(query, User.email, User.first_name, User.last_name, (User.first_name + " " + User.last_name), ClientProfile.barangay, User.barangay)
    if barangay:
        query = query.filter(or_(ClientProfile.barangay == barangay, User.barangay == barangay))
    role = request.args.get("role", "")
    if role:
        query = query.filter(User.roles.any(Role.code == role))
    if request.args.get("status") in {"ACTIVE", "INACTIVE"}:
        query = query.filter(User.is_active == (request.args["status"] == "ACTIVE"))
    items = paginate_query(query, User, name=User.first_name, reference=User.email)
    return render_template("admin/users.html", users=items, q=q, barangay=barangay, barangays=BARANGAYS, roles=Role.query.order_by(Role.name).all(), online_ids=PresenceService.online_ids())


def _office_choices(form, user=None):
    offices = MunicipalOffice.query.filter_by(is_active=True, municipality="Aborlan").order_by(MunicipalOffice.name).all()
    if user and user.office and user.office not in offices:
        offices.append(user.office)
    form.office_id.choices = [(0, "No office assignment")] + [(o.id, o.name + (" (inactive)" if not o.is_active else "")) for o in offices]


def _valid_assignment(form, roles):
    if any(r.code == "OFFICER" for r in roles) and not form.office_id.data:
        form.office_id.errors.append("Assign an issuing office to this officer.")
        return False
    if form.office_id.data:
        office = db.session.get(MunicipalOffice, form.office_id.data)
        if not office or not office.is_active or office.municipality != "Aborlan":
            form.office_id.errors.append("Choose an active issuing office in Aborlan.")
            return False
    return True


@bp.route("/users/new", methods=["GET", "POST"])
@roles_required("ADMIN")
def create_user():
    form = CreateUserForm()
    _office_choices(form)
    roles = Role.query.filter(Role.code != "CLIENT").order_by(Role.name).all()
    form.roles.choices = [(r.id, r.name) for r in roles]
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            form.email.errors.append("A user already has this email address.")
        else:
            selected = Role.query.filter(Role.id.in_(form.roles.data)).all()
            if not _valid_assignment(form, selected):
                return render_template("admin/create_user.html", form=form), 422
            user = User(email=email, first_name=form.first_name.data.strip(), last_name=form.last_name.data.strip(), roles=selected, is_active=form.is_active.data)
            user.office_id = form.office_id.data or None
            for name in ("barangay", "purok", "street", "address_line"):
                setattr(user, name, (getattr(form, name).data or "").strip() or None)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.flush()
            AuditService.record("USER_CREATED", "administration", user, {"roles": [r.code for r in selected], "office_id": user.office_id, "barangay": user.barangay})
            db.session.commit()
            flash("System user created. Share the temporary password through an approved secure channel.", "success")
            return redirect(url_for("admin.users"))
    return render_template("admin/create_user.html", form=form)


@bp.route("/users/<int:user_id>", methods=["GET", "POST"])
@roles_required("ADMIN")
def user_access(user_id):
    user = db.session.get(User, user_id)
    if not user:
        abort(404)
    form = UserAccessForm()
    _office_choices(form, user)
    roles_query = Role.query
    if not user.client_profile:
        roles_query = roles_query.filter(Role.code != "CLIENT")
    roles = roles_query.order_by(Role.name).all()
    form.roles.choices = [(r.id, r.name) for r in roles]
    if form.validate_on_submit():
        if user.id == current_user.id and not form.is_active.data:
            flash("You cannot deactivate your own administrator account.", "danger")
            return redirect(url_for("admin.user_access", user_id=user.id))
        selected = Role.query.filter(Role.id.in_(form.roles.data)).all()
        if not _valid_assignment(form, selected):
            return render_template("admin/user_access.html", user=user, form=form), 422
        if user.id == current_user.id and not any(r.code == "ADMIN" for r in selected):
            flash("You cannot remove your own administrator role.", "danger")
            return redirect(url_for("admin.user_access", user_id=user.id))
        before = [r.code for r in user.roles]
        user.roles = selected
        user.is_active = form.is_active.data
        old_office = user.office_id
        user.office_id = form.office_id.data or None
        AuditService.record("USER_ACCESS_UPDATED", "administration", user, {"before": before, "after": [r.code for r in selected], "active": user.is_active, "old_office_id": old_office, "office_id": user.office_id})
        db.session.commit()
        flash("User access updated.", "success")
        return redirect(url_for("admin.users"))
    if request.method == "GET":
        form.roles.data = [r.id for r in user.roles]
        form.is_active.data = user.is_active
        form.office_id.data = user.office_id or 0
    return render_template("admin/user_access.html", user=user, form=form)


@bp.route("/audit-logs")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("ADMIN")
def audit_logs():
    action = request.args.get("action", "").strip()
    module = request.args.get("module", "").strip()
    query = AuditLog.query
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action}%"))
    if module:
        query = query.filter(AuditLog.module == module)
    logs = paginate_query(search_query(query, AuditLog.action, AuditLog.module, AuditLog.target_type, cast(AuditLog.metadata_json, String)), AuditLog, name=AuditLog.action)
    return render_template("admin/audit_logs.html", logs=logs, action=action, module=module)


@bp.route("/settings")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("ADMIN")
def settings():
    return render_template("admin/settings.html", settings=paginate_query(search_query(SystemSetting.query, SystemSetting.key, SystemSetting.description), SystemSetting, name=SystemSetting.key))


@bp.route("/settings/<int:setting_id>", methods=["GET", "POST"])
@roles_required("ADMIN")
def edit_setting(setting_id):
    setting = db.session.get(SystemSetting, setting_id)
    if not setting:
        abort(404)
    form = SettingForm(obj=setting)
    if form.validate_on_submit():
        old = setting.value
        setting.value = form.value.data.strip()
        setting.description = form.description.data.strip()
        AuditService.record("SETTING_UPDATED", "administration", setting, {"key": setting.key, "old": old, "new": setting.value})
        db.session.commit()
        flash("Setting updated.", "success")
        return redirect(url_for("admin.settings"))
    return render_template("admin/edit_setting.html", setting=setting, form=form)


@bp.route("/offices")
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("ADMIN")
def offices():
    query = search_query(MunicipalOffice.query, MunicipalOffice.code, MunicipalOffice.name, MunicipalOffice.barangay, MunicipalOffice.address)
    if request.args.get("barangay"):
        query = query.filter_by(barangay=request.args["barangay"])
    if request.args.get("status") in {"ACTIVE", "INACTIVE"}:
        query = query.filter_by(is_active=request.args["status"] == "ACTIVE")
    return render_template("admin/offices.html", offices=paginate_query(query, MunicipalOffice, name=MunicipalOffice.name), barangays=BARANGAYS)


@bp.route("/offices/new", methods=["GET", "POST"])
@roles_required("ADMIN")
def create_office():
    form = OfficeForm()
    if form.validate_on_submit():
        code = form.code.data.strip().upper()
        if MunicipalOffice.query.filter_by(code=code).first():
            form.code.errors.append("This office code is already in use.")
        else:
            office = MunicipalOffice(code=code)
            _apply_office_form(office, form)
            db.session.add(office)
            db.session.flush()
            AuditService.record("OFFICE_CREATED", "administration", office)
            db.session.commit()
            flash("Municipal office created.", "success")
            return redirect(url_for("admin.offices"))
    return render_template("admin/office_form.html", form=form, office=None)


@bp.route("/offices/<int:office_id>", methods=["GET", "POST"])
@roles_required("ADMIN")
def edit_office(office_id):
    office = db.session.get(MunicipalOffice, office_id)
    if not office:
        abort(404)
    form = OfficeForm(obj=office)
    if form.validate_on_submit():
        code = form.code.data.strip().upper()
        duplicate = MunicipalOffice.query.filter(MunicipalOffice.code == code, MunicipalOffice.id != office.id).first()
        if duplicate:
            form.code.errors.append("This office code is already in use.")
        else:
            before = {"code": office.code, "name": office.name, "active": office.is_active}
            _apply_office_form(office, form)
            AuditService.record("OFFICE_UPDATED", "administration", office, {"before": before})
            db.session.commit()
            flash("Municipal office updated.", "success")
            return redirect(url_for("admin.offices"))
    return render_template("admin/office_form.html", form=form, office=office)


@bp.route("/locations", methods=["GET", "POST"])
@limiter.limit("90 per minute; 1200 per hour", key_func=live_limit_key)
@roles_required("ADMIN")
def locations():
    form = LocationForm()
    if form.validate_on_submit():
        name = form.name.data.strip()
        row = AddressLocation.query.filter_by(barangay=form.barangay.data, kind=form.kind.data, name=name).first()
        if row:
            form.name.errors.append("This location is already in the directory.")
        else:
            row = AddressLocation(barangay=form.barangay.data, kind=form.kind.data, name=name, source=form.source.data.strip(), is_active=form.is_active.data)
            db.session.add(row)
            db.session.flush()
            AuditService.record("LOCATION_CREATED", "administration", row)
            db.session.commit()
            flash("Location added to the registration directory.", "success")
            return redirect(url_for("admin.locations", barangay=row.barangay))
    barangay = request.args.get("barangay", "")
    query = AddressLocation.query
    if barangay:
        query = query.filter_by(barangay=barangay)
    query = search_query(query, AddressLocation.name, AddressLocation.source, AddressLocation.barangay)
    if request.args.get("kind") in {"PUROK", "SITIO", "STREET"}:
        query = query.filter_by(kind=request.args["kind"])
    if request.args.get("status") in {"ACTIVE", "INACTIVE"}:
        query = query.filter_by(is_active=request.args["status"] == "ACTIVE")
    rows = paginate_query(query, AddressLocation, name=AddressLocation.name)
    return render_template("admin/locations.html", form=form, locations=rows, barangay=barangay, barangays=BARANGAYS)


@bp.post("/locations/<int:location_id>/toggle")
@roles_required("ADMIN")
def toggle_location(location_id):
    row = db.get_or_404(AddressLocation, location_id)
    row.is_active = not row.is_active
    AuditService.record("LOCATION_AVAILABILITY_UPDATED", "administration", row, {"active": row.is_active})
    db.session.commit()
    flash("Directory availability updated.", "success")
    return redirect(url_for("admin.locations", barangay=row.barangay))


@bp.post("/locations/import")
@roles_required("ADMIN")
def import_locations():
    upload = request.files.get("directory_file")
    if not upload or not upload.filename.lower().endswith(".csv"):
        flash("Choose a CSV with barangay, kind, name, and source columns.", "danger")
        return redirect(url_for("admin.locations"))
    try:
        raw = upload.read(1_000_001)
        if len(raw) > 1_000_000:
            raise ValueError("The directory CSV must be 1 MB or smaller.")
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        if not {"barangay", "kind", "name", "source"}.issubset(reader.fieldnames or []):
            raise ValueError("Required CSV columns: barangay, kind, name, source.")
        added = 0
        for number, entry in enumerate(reader, 2):
            values = {k: (entry.get(k) or "").strip() for k in ("barangay", "kind", "name", "source")}
            values["kind"] = values["kind"].upper()
            if values["barangay"] not in BARANGAYS or values["kind"] not in {"PUROK", "SITIO", "STREET"} or not 2 <= len(values["name"]) <= 120 or not 1 <= len(values["source"]) <= 500:
                raise ValueError(f"Invalid location on CSV row {number}. No rows were imported.")
            if not AddressLocation.query.filter_by(**{k: values[k] for k in ("barangay", "kind", "name")}).first():
                db.session.add(AddressLocation(**values))
                db.session.flush()
                added += 1
        AuditService.record("LOCATIONS_IMPORTED", "administration", metadata={"added": added})
        db.session.commit()
        flash(f"Imported {added} locations. Existing entries were retained.", "success")
    except (UnicodeError, ValueError, csv.Error) as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("admin.locations"))


@bp.get("/locations/template.csv")
@roles_required("ADMIN")
def location_template():
    return Response("barangay,kind,name,source\r\n", mimetype="text/csv", headers={"Content-Disposition": 'attachment; filename="aborlan-address-directory.csv"'})
