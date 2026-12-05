from flask import has_request_context, request
from flask_login import current_user

from app.extensions import db
from app.models import AuditLog


class AuditService:
    @staticmethod
    def record(action, module, target=None, metadata=None, user=None):
        actor = user
        if actor is None and has_request_context() and current_user.is_authenticated:
            actor = current_user
        log = AuditLog(
            user_id=getattr(actor, "id", None),
            action=action,
            module=module,
            target_type=target.__class__.__name__ if target is not None else None,
            target_id=str(getattr(target, "id", "")) if target is not None else None,
            ip_address=request.remote_addr if has_request_context() else None,
            user_agent=request.user_agent.string[:255] if has_request_context() else None,
            metadata_json=metadata or {},
        )
        db.session.add(log)
        return log
