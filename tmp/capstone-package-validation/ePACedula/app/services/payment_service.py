import secrets
from decimal import Decimal

from app.extensions import db
from app.models import Payment, utcnow
from app.services.audit_service import AuditService
from app.services.notification_service import NotificationService


class PaymentService:
    @staticmethod
    def submit(application, amount, method, client_reference=None):
        amount = Decimal(str(amount)).quantize(Decimal("0.01"))
        if amount <= 0:
            raise ValueError("Payment amount must be greater than zero")
        if not amount.is_finite() or amount < application.assessed_amount:
            raise ValueError("Payment must cover the assessed amount")
        if application.status != "FOR_PAYMENT" or any(p.status in {"SUBMITTED", "PENDING", "CONFIRMED"} for p in application.payments):
            raise ValueError("This application already has payment details or is not awaiting payment")
        reference = (client_reference or f"PAY-{secrets.token_hex(6).upper()}").strip()
        if Payment.query.filter_by(transaction_reference=reference).first():
            raise ValueError("This receipt reference is already recorded")
        payment = Payment(
            application=application,
            transaction_reference=reference,
            method=method,
            amount=amount,
            status="SUBMITTED",
        )
        db.session.add(payment)
        return payment

    @staticmethod
    def confirm(payment, officer):
        if payment.status not in {"SUBMITTED", "PENDING"}:
            raise ValueError("Only submitted or pending payments can be confirmed")
        if payment.amount < payment.application.assessed_amount:
            raise ValueError("Payment must cover the assessed amount before confirmation")
        payment.status = "CONFIRMED"
        payment.confirmed_at = utcnow()
        payment.processed_by = officer
        AuditService.record("PAYMENT_CONFIRMED", "payments", payment, {"amount": str(payment.amount)})
        NotificationService.create(
            payment.application.client.user_id,
            "Payment confirmed",
            f"Payment for {payment.application.reference_number} has been confirmed.",
            "SUCCESS",
            f"/client/applications/{payment.application_id}",
        )
        return payment
