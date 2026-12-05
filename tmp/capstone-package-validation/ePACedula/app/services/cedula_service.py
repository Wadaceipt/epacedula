from datetime import date, datetime, timezone
from decimal import Decimal

from app.extensions import db
from app.models import (
    ApplicationStatusHistory,
    CedulaApplication,
    CedulaRecord,
    VerificationToken,
)
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService
from app.services.token_service import TokenService


class InvalidTransition(ValueError):
    pass


class CedulaService:
    TRANSITIONS = {
        "DRAFT": {"SUBMITTED", "CANCELLED"},
        "SUBMITTED": {"UNDER_REVIEW", "CANCELLED"},
        "UNDER_REVIEW": {"CORRECTION_REQUIRED", "FOR_PAYMENT", "APPROVED", "REJECTED"},
        "CORRECTION_REQUIRED": {"SUBMITTED", "CANCELLED"},
        "FOR_PAYMENT": {"PAYMENT_SUBMITTED", "REJECTED"},
        "PAYMENT_SUBMITTED": {"APPROVED", "FOR_PAYMENT", "REJECTED"},
        "APPROVED": {"ISSUED"},
        "ISSUED": {"REVOKED"},
        "REJECTED": set(),
        "CANCELLED": set(),
        "REVOKED": set(),
    }

    @staticmethod
    def assessed_amount(gross_receipts=0, salaries=0, income_other=0):
        # Demo-only configurable assessment; an LGU must replace this with approved rules.
        total = sum(Decimal(str(x or 0)) for x in (gross_receipts, salaries, income_other))
        return (Decimal("5.00") + min(total * Decimal("0.001"), Decimal("5000.00"))).quantize(Decimal("0.01"))

    @classmethod
    def create_application(cls, client, office, data):
        app = CedulaApplication(
            client=client,
            office=office,
            reference_number="PENDING",
            purpose=data["purpose"].strip(),
            occupation=(data.get("occupation") or client.occupation or "").strip(),
            community_tax_year=date.today().year,
            gross_receipts=Decimal(str(data.get("gross_receipts") or 0)),
            salaries=Decimal(str(data.get("salaries") or 0)),
            income_other=Decimal(str(data.get("income_other") or 0)),
            applicant_declaration=bool(data.get("applicant_declaration")),
        )
        if not app.applicant_declaration:
            raise ValueError("The applicant declaration must be accepted")
        app.assessed_amount = cls.assessed_amount(app.gross_receipts, app.salaries, app.income_other)
        db.session.add(app)
        db.session.flush()
        app.reference_number = f"PAL-APP-{date.today().year}-{app.id:06d}"
        AuditService.record("APPLICATION_CREATED", "applications", app)
        return app

    @classmethod
    def transition(cls, application, new_status, actor=None, notes=None):
        if new_status not in cls.TRANSITIONS.get(application.status, set()):
            raise InvalidTransition(f"Cannot change {application.status} to {new_status}")
        old = application.status
        application.status = new_status
        application.version += 1
        now = datetime.now(timezone.utc)
        if new_status == "SUBMITTED":
            application.submitted_at = now
        elif new_status == "UNDER_REVIEW":
            application.reviewed_at = now
            application.assigned_officer = actor
        elif new_status == "APPROVED":
            application.approved_at = now
        history = ApplicationStatusHistory(
            application=application,
            from_status=old,
            to_status=new_status,
            changed_by=actor,
            notes=notes,
        )
        db.session.add(history)
        AuditService.record(
            f"APPLICATION_{new_status}", "applications", application,
            {"from": old, "to": new_status, "notes": notes or ""}, actor,
        )
        category = "SUCCESS" if new_status in {"APPROVED", "ISSUED"} else "WARNING" if new_status in {"REJECTED", "CORRECTION_REQUIRED"} else "INFO"
        NotificationService.create(
            application.client.user_id,
            f"Application {new_status.replace('_', ' ').title()}",
            f"Your request {application.reference_number} is now {new_status.replace('_', ' ').lower()}.",
            category,
            f"/client/applications/{application.id}",
        )
        return application

    @classmethod
    def submit(cls, application, actor):
        return cls.transition(application, "SUBMITTED", actor)

    @classmethod
    def issue(cls, application, officer):
        if application.status != "APPROVED":
            raise InvalidTransition("Only an approved application can be issued")
        if application.cedula_record:
            raise ValueError("A Cedula record already exists for this application")
        if not application.office.is_active:
            raise ValueError("The issuing office is inactive")
        if sum(p.amount for p in application.payments if p.status == "CONFIRMED") < application.assessed_amount:
            raise ValueError("Confirmed payment must cover the assessment before issuance")
        record = CedulaRecord(
            application=application,
            reference_number="PENDING",
            issue_date=date.today(),
            valid_until=date(date.today().year, 12, 31),
            status="VALID",
            issuing_officer=officer,
            office=application.office,
        )
        db.session.add(record)
        db.session.flush()
        record.reference_number = f"PAL-{date.today().year}-{record.id:06d}"
        raw_token = TokenService.generate()
        token = VerificationToken(
            cedula_record=record,
            token_hash=TokenService.digest(raw_token),
            token_ciphertext=TokenService.encrypt(raw_token),
            token_hint=raw_token[-8:],
        )
        db.session.add(token)
        cls.transition(application, "ISSUED", officer)
        AuditService.record("ECEDULA_ISSUED", "cedulas", record, {"reference": record.reference_number}, officer)
        return record

    @classmethod
    def revoke(cls, record, officer, reason):
        if record.status != "VALID":
            raise ValueError("Only a valid eCedula may be revoked")
        if not reason or len(reason.strip()) < 5:
            raise ValueError("A revocation reason is required")
        record.status = "REVOKED"
        record.revoked_at = datetime.now(timezone.utc)
        record.revoked_by_id = officer.id
        record.revocation_reason = reason.strip()
        record.verification_token.is_active = False
        cls.transition(record.application, "REVOKED", officer, reason)
        AuditService.record("ECEDULA_REVOKED", "cedulas", record, {"reason": reason}, officer)
        return record

    @staticmethod
    def reissue(record, officer, reason):
        if record.status != "VALID":
            raise ValueError("Only a valid eCedula may be reissued")
        record.reissue_count += 1
        AuditService.record("ECEDULA_REISSUED", "cedulas", record, {"reason": reason, "version": record.reissue_count + 1}, officer)
        NotificationService.create(
            record.application.client.user_id,
            "eCedula reissued",
            f"A new copy of {record.reference_number} was generated by the issuing office.",
            "INFO",
            f"/client/applications/{record.application_id}",
        )
        return record
