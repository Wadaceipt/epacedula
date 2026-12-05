import re
from flask import Blueprint, abort, jsonify, render_template, request
from flask_login import current_user
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app.extensions import db, limiter
from app.models import Role, SupportConversation, SupportMessage, User, utcnow
from app.security import roles_required
from app.services.presence_service import PresenceService
from app.services.view_service import live_limit_key, search_query

bp = Blueprint("support", __name__, url_prefix="/support")
access = roles_required("CLIENT", "ADMIN", "OFFICER", "VERIFIER")


def participant(user_id):
    if not current_user.has_role("ADMIN") and user_id != current_user.id:
        abort(403)
    user = db.get_or_404(User, user_id)
    if user.has_role("ADMIN"):
        abort(400)
    return user


def message_data(message):
    return {"id": message.id, "body": message.body, "sender": message.sender.full_name,
            "from_admin": message.from_admin, "created_at": message.created_at.isoformat() + ("Z" if message.created_at.tzinfo is None else ""),
            "read": message.read_at is not None, "mine": message.sender_id == current_user.id}


@bp.get("")
@access
def index():
    return render_template("support/index.html")


@bp.post("/heartbeat")
@limiter.limit("10 per minute; 600 per hour", key_func=live_limit_key)
@access
def heartbeat():
    PresenceService.touch(current_user)
    db.session.commit()
    return jsonify(ok=True)


@bp.get("/inbox")
@limiter.limit("60 per minute; 1800 per hour", key_func=live_limit_key)
@access
def inbox():
    admin = current_user.has_role("ADMIN")
    unseen = db.session.query(SupportMessage.conversation_id, func.count(SupportMessage.id).label("unread")).filter(
        SupportMessage.read_at.is_(None), SupportMessage.from_admin.is_(not admin)).group_by(SupportMessage.conversation_id).subquery()
    query = db.session.query(User, SupportConversation, func.coalesce(unseen.c.unread, 0)).outerjoin(
        SupportConversation, SupportConversation.user_id == User.id).outerjoin(unseen, unseen.c.conversation_id == SupportConversation.id)
    if admin:
        query = search_query(query.filter(~User.roles.any(Role.code == "ADMIN")), User.first_name, User.last_name, User.email)
    else:
        query = query.filter(User.id == current_user.id)
    page = request.args.get("page", 1, type=int)
    if page is None or page < 1:
        abort(400)
    query = query.order_by(func.coalesce(unseen.c.unread, 0).desc(), SupportConversation.updated_at.desc(), User.first_name, User.id)
    rows = query.offset((page - 1) * 30).limit(31).all()
    online = PresenceService.online_ids()
    admin_online = bool(online.intersection({u.id for u in User.query.filter(User.roles.any(Role.code == "ADMIN")).all()}))
    count_query = SupportMessage.query.join(SupportConversation).filter(SupportMessage.read_at.is_(None), SupportMessage.from_admin.is_(not admin))
    if not admin:
        count_query = count_query.filter(SupportConversation.user_id == current_user.id)
    return jsonify(unread=count_query.count(), more=len(rows) > 30, page=page, contacts=[{
        "id": user.id, "name": user.full_name if admin else "Municipal support", "email": user.email if admin else "Chat with an administrator",
        "online": user.id in online if admin else admin_online, "unread": unread, "enabled": user.is_active,
    } for user, thread, unread in rows[:30]])


@bp.get("/threads/<int:user_id>")
@limiter.limit("60 per minute; 1800 per hour", key_func=live_limit_key)
@access
def messages(user_id):
    user = participant(user_id)
    thread = SupportConversation.query.filter_by(user_id=user_id).first()
    before = request.args.get("before", type=int)
    query = SupportMessage.query.filter_by(conversation_id=thread.id) if thread else SupportMessage.query.filter_by(id=-1)
    if before:
        query = query.filter(SupportMessage.id < before)
    rows = query.order_by(SupportMessage.id.desc()).limit(101).all()
    online = PresenceService.online_ids()
    admin = current_user.has_role("ADMIN")
    available = user.id in online if admin else bool(online.intersection({u.id for u in User.query.filter(User.roles.any(Role.code == "ADMIN")).all()}))
    return jsonify(messages=[message_data(m) for m in reversed(rows[:100])], more=len(rows) > 100,
        peer={"name": user.full_name if admin else "Municipal support", "online": available, "enabled": user.is_active})


@bp.post("/threads/<int:user_id>/messages")
@limiter.limit("20 per minute; 300 per hour", key_func=live_limit_key)
@access
def send(user_id):
    user = participant(user_id)
    if not user.is_active:
        return jsonify(error="This account is disabled."), 409
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify(error="Send a JSON object with message details."), 400
    body, token = payload.get("body"), payload.get("token")
    if not isinstance(body, str) or not 1 <= len(body.strip()) <= 2000:
        return jsonify(error="Enter a message of 1 to 2,000 characters."), 422
    if not isinstance(token, str) or not re.fullmatch(r"[a-zA-Z0-9-]{16,64}", token):
        return jsonify(error="Invalid message token. Reload and retry."), 422
    existing = SupportMessage.query.filter_by(sender_id=current_user.id, client_token=token).first()
    if existing:
        if existing.conversation.user_id != user_id:
            abort(409)
        return jsonify(message=message_data(existing))
    thread = SupportConversation.query.filter_by(user_id=user_id).first()
    if not thread:
        thread = SupportConversation(user_id=user_id)
        db.session.add(thread)
        try:
            db.session.flush()
        except IntegrityError:
            db.session.rollback()
            thread = SupportConversation.query.filter_by(user_id=user_id).one()
    thread.updated_at = utcnow()
    message = SupportMessage(conversation=thread, sender_id=current_user.id, from_admin=current_user.has_role("ADMIN"), body=body.strip(), client_token=token)
    db.session.add(message)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        message = SupportMessage.query.filter_by(sender_id=current_user.id, client_token=token).first()
        if not message or message.conversation.user_id != user_id:
            abort(409)
    return jsonify(message=message_data(message)), 201


@bp.post("/threads/<int:user_id>/read")
@limiter.limit("60 per minute; 1800 per hour", key_func=live_limit_key)
@access
def read(user_id):
    participant(user_id)
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        abort(400)
    ids = payload.get("ids", [])
    if not isinstance(ids, list) or len(ids) > 100 or any(type(i) is not int for i in ids):
        abort(400)
    thread = SupportConversation.query.filter_by(user_id=user_id).first()
    if thread and ids:
        SupportMessage.query.filter(SupportMessage.id.in_(ids), SupportMessage.conversation_id == thread.id,
            SupportMessage.from_admin.is_(not current_user.has_role("ADMIN")), SupportMessage.read_at.is_(None)).update({"read_at": utcnow()}, synchronize_session=False)
        db.session.commit()
    return jsonify(ok=True)
