"""Shared, server-side controls for live record lists."""
from flask import abort, g, request, url_for
from sqlalchemy import or_
from math import ceil
from types import SimpleNamespace
from datetime import date
from app.models import CedulaRecord
from flask_login import current_user
from flask_limiter.util import get_remote_address


def live_limit_key():
    # Offices may share an IP; one resident's polling must not throttle coworkers.
    return f"live-user:{current_user.id}" if current_user.is_authenticated else f"live-ip:{get_remote_address()}"


def search_query(query, *columns, parameter="q"):
    term = request.args.get(parameter, "").strip()[:120]
    if term:
        # Search entered characters literally, including SQL wildcard characters.
        pattern = "%" + term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.filter(or_(*(column.ilike(pattern, escape="\\") for column in columns)))
    return query


def status_query(query, column):
    value = request.args.get("status", "").strip().upper()
    if value:
        query = query.filter(column == value)
    return query


def certificate_status_query(query):
    status = request.args.get("status", "").strip().upper()
    if status == "VALID":
        return query.filter(CedulaRecord.status == "VALID", CedulaRecord.valid_until >= date.today())
    if status == "EXPIRED":
        return query.filter(or_(CedulaRecord.status == "EXPIRED", (CedulaRecord.status == "VALID") & (CedulaRecord.valid_until < date.today())))
    return status_query(query, CedulaRecord.status)


def paginate_query(query, model, name=None, reference=None, amount=None):
    sorts = {"newest": getattr(model, "created_at", model.id).desc(),
             "oldest": getattr(model, "created_at", model.id).asc()}
    if name is not None:
        sorts.update(name_asc=name.asc(), name_desc=name.desc())
    if reference is not None:
        sorts["reference"] = reference.asc()
    if amount is not None:
        sorts.update(amount_desc=amount.desc(), amount_asc=amount.asc())
    ordering = sorts.get(request.args.get("sort", "newest"), sorts["newest"])
    page = request.args.get("page", 1, type=int)
    if page is None or page < 1:
        abort(400)
    result = query.order_by(None).order_by(ordering, model.id.asc()).paginate(page=page, per_page=25, error_out=False)
    g.table_page = result
    return result.items


def page_url(page):
    values = request.args.to_dict()
    values["page"] = page
    return url_for(request.endpoint, **(request.view_args or {}), **values)


def paginate_rows(rows):
    page = request.args.get("page", 1, type=int)
    if page is None or page < 1:
        abort(400)
    g.table_page = SimpleNamespace(total=len(rows), page=page, per_page=25, pages=ceil(len(rows)/25),
        has_prev=page > 1, prev_num=page - 1, has_next=page * 25 < len(rows), next_num=page + 1)
    return rows[(page - 1)*25:page*25]
