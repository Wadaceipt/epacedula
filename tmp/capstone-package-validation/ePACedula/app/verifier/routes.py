from flask import Blueprint, render_template
from flask_login import current_user

from app.extensions import limiter
from app.services import VerificationService
from app.verifier.forms import VerificationForm


bp = Blueprint("verifier", __name__)


@bp.route("/verifier", methods=["GET", "POST"])
@limiter.limit("30 per minute")
def index():
    form = VerificationForm()
    record = result = None
    if form.validate_on_submit():
        actor = current_user if current_user.is_authenticated else None
        record, result = VerificationService.verify_serial(form.lookup_value.data, actor)
    return render_template("verifier/index.html", form=form, record=record, result=result)
