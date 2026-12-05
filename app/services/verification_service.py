from datetime import date

from flask import has_request_context, request

from app.extensions import db
from app.models import CedulaRecord, VerificationLog
from app.services.audit_service import AuditService
from app.services.token_service import TokenService


class VerificationService:
    @staticmethod
    def _result_for(record):
        if record.status == "REVOKED":
            return "REVOKED"
        if record.valid_until < date.today():
            return "EXPIRED"
        if record.status != "VALID":
            return "INVALID"
        return "VALID"

    @classmethod
    def verify_serial(cls, serial_number, verifier=None):
        normalized = serial_number.strip().upper()
        record = CedulaRecord.query.filter_by(reference_number=normalized).first()
        result = "NOT_FOUND" if record is None else cls._result_for(record)
        cls._log(record, verifier, "SERIAL", TokenService.fingerprint(normalized), result)
        return record, result

    # Compatibility alias for internal integrations that previously called
    # this method by its older name. Public verification is serial-only.
    verify_reference = verify_serial

    @staticmethod
    def _log(record, verifier, lookup_type, fingerprint, result):
        log = VerificationLog(
            cedula_record=record,
            verifier_user_id=getattr(verifier, "id", None),
            lookup_type=lookup_type,
            lookup_fingerprint=fingerprint,
            result=result,
            ip_address=request.remote_addr if has_request_context() else None,
            user_agent=request.user_agent.string[:255] if has_request_context() else None,
        )
        db.session.add(log)
        AuditService.record("VERIFICATION_ATTEMPT", "verification", record, {"result": result, "lookup_type": lookup_type}, verifier)
        db.session.commit()
