import secrets
from datetime import timedelta

from flask import session
from app.extensions import db
from app.models import PresenceSession, User, utcnow


class PresenceService:
    @staticmethod
    def touch(user):
        key = session.get("presence_key")
        row = PresenceSession.query.filter_by(session_key=key, user_id=user.id, ended_at=None).first() if key else None
        if row is None:
            key = secrets.token_hex(24)
            session["presence_key"] = key
            row = PresenceSession(user_id=user.id, session_key=key)
            db.session.add(row)
        row.last_seen_at = utcnow()

    @staticmethod
    def end(user):
        key = session.pop("presence_key", None)
        if key:
            PresenceSession.query.filter_by(session_key=key, user_id=user.id).update({"ended_at": utcnow()})

    @staticmethod
    def online_ids():
        return {user_id for (user_id,) in db.session.query(PresenceSession.user_id).join(User).filter(
            User.is_active.is_(True), PresenceSession.ended_at.is_(None),
            PresenceSession.last_seen_at >= utcnow() - timedelta(seconds=75)).distinct().all()}
