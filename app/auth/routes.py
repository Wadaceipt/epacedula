from datetime import datetime, timezone
from urllib.parse import urljoin, urlparse

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user

from app.auth.forms import LoginForm, RegistrationForm
from app.extensions import db, limiter
from app.models import ClientProfile, Role, User, utcnow
from app.services import AuditService
from app.locations import BARANGAYS


bp = Blueprint("auth", __name__)


def _safe_target(target):
    base = urlparse(request.host_url)
    candidate = urlparse(urljoin(request.host_url, target or ""))
    return candidate.scheme in {"http", "https"} and base.netloc == candidate.netloc


def _role_home(user):
    if user.has_role("ADMIN"):
        return url_for("admin.dashboard")
    if user.has_role("OFFICER"):
        return url_for("municipal.dashboard")
    if user.has_role("VERIFIER") and not user.has_role("CLIENT"):
        return url_for("verifier.index")
    return url_for("client.dashboard")


@bp.route("/")
def landing():
    return render_template("landing.html", barangays=BARANGAYS)


@bp.route("/auth/login", methods=["GET", "POST"])
@limiter.limit("8 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(_role_home(current_user))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()
        now = datetime.now(timezone.utc)
        locked_until = user.locked_until if user else None
        if locked_until and locked_until.tzinfo is None:
            locked_until = locked_until.replace(tzinfo=timezone.utc)
        if user and locked_until and locked_until > now:
            AuditService.record("LOGIN_BLOCKED", "authentication", user, {"reason": "temporary_lock"}, user)
            db.session.commit()
            flash("Account temporarily locked. Please try again later.", "danger")
            return render_template("auth/login.html", form=form), 429
        if not user or not user.is_active or not user.check_password(form.password.data):
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= 5:
                    from datetime import timedelta
                    user.locked_until = now + timedelta(minutes=15)
                AuditService.record("LOGIN_FAILED", "authentication", user, {"attempts": user.failed_login_attempts}, user)
                db.session.commit()
            flash("Invalid email or password.", "danger")
            return render_template("auth/login.html", form=form), 401
        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = utcnow()
        login_user(user, remember=form.remember.data)
        from app.services.presence_service import PresenceService
        PresenceService.end(user)
        PresenceService.touch(user)
        session.permanent = True
        AuditService.record("LOGIN_SUCCESS", "authentication", user)
        db.session.commit()
        target = request.args.get("next")
        return redirect(target if target and _safe_target(target) else _role_home(user))
    return render_template("auth/login.html", form=form)


@bp.route("/auth/register", methods=["GET", "POST"])
@limiter.limit("5 per hour")
def register():
    if current_user.is_authenticated:
        return redirect(_role_home(current_user))
    form = RegistrationForm()
    form.configure_address()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        if User.query.filter_by(email=email).first():
            form.email.errors.append("An account already uses this email address.")
            return render_template("auth/register.html", form=form), 409
        role = Role.query.filter_by(code="CLIENT").first()
        if not role:
            flash("System roles are not initialized. Run the seed command.", "danger")
            return render_template("auth/register.html", form=form), 503
        user = User(email=email, first_name=form.first_name.data.strip(), last_name=form.last_name.data.strip(), roles=[role])
        user.set_password(form.password.data)
        profile = ClientProfile(
            user=user,
            birth_date=form.birth_date.data,
            sex=form.sex.data,
            civil_status=form.civil_status.data,
            occupation=form.occupation.data.strip(),
            mobile_number=form.mobile_number.data.strip(),
            **form.address_values(),
        )
        db.session.add_all([user, profile])
        db.session.flush()
        AuditService.record("CLIENT_REGISTERED", "authentication", user, user=user)
        db.session.commit()
        flash("Your account has been created. You may now sign in.", "success")
        return redirect(url_for("auth.login"))
    return render_template("auth/register.html", form=form)


@bp.post("/auth/logout")
def logout():
    if current_user.is_authenticated:
        from app.services.presence_service import PresenceService
        PresenceService.end(current_user)
        AuditService.record("LOGOUT", "authentication", current_user)
        db.session.commit()
        logout_user()
    return redirect(url_for("auth.landing"))
