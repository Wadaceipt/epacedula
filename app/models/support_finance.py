"""Additive records for support, session presence and treasury reconciliation."""
from app.extensions import db
from app.models import TimestampMixin, utcnow
from sqlalchemy import CheckConstraint, UniqueConstraint


class PresenceSession(db.Model):
    __tablename__ = "presence_sessions"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_key = db.Column(db.String(64), unique=True, nullable=False)
    last_seen_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    ended_at = db.Column(db.DateTime(timezone=True))


class SupportConversation(TimestampMixin, db.Model):
    __tablename__ = "support_conversations"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False)
    user = db.relationship("User")


class SupportMessage(db.Model):
    __tablename__ = "support_messages"
    __table_args__ = (UniqueConstraint("sender_id", "client_token", name="uq_support_message_retry"),)
    id = db.Column(db.Integer, primary_key=True)
    conversation_id = db.Column(db.Integer, db.ForeignKey("support_conversations.id", ondelete="RESTRICT"), nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    from_admin = db.Column(db.Boolean, nullable=False)
    body = db.Column(db.String(2000), nullable=False)
    client_token = db.Column(db.String(64), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    read_at = db.Column(db.DateTime(timezone=True))
    sender = db.relationship("User")
    conversation = db.relationship("SupportConversation")


class PaymentAllocation(db.Model):
    __tablename__ = "payment_allocations"
    __table_args__ = (
        CheckConstraint("tax_amount > 0 AND national_amount >= 0 AND barangay_amount >= 0 AND municipal_amount >= 0", name="allocation_amounts_positive"),
        CheckConstraint("round(tax_amount * 100) = round(national_amount * 100) + round(barangay_amount * 100) + round(municipal_amount * 100)", name="allocation_balanced"),
    )
    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    __mapper_args__ = {"version_id_col": version}
    payment_id = db.Column(db.Integer, db.ForeignKey("payments.id", ondelete="RESTRICT"), unique=True, nullable=False)
    collecting_office_id = db.Column(db.Integer, db.ForeignKey("municipal_offices.id", ondelete="RESTRICT"), nullable=False)
    collecting_barangay = db.Column(db.String(120))
    tax_amount = db.Column(db.Numeric(14, 2), nullable=False)
    national_amount = db.Column(db.Numeric(14, 2), nullable=False)
    barangay_amount = db.Column(db.Numeric(14, 2), nullable=False)
    municipal_amount = db.Column(db.Numeric(14, 2), nullable=False)
    cost_reference = db.Column(db.String(160))
    recorded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    payment = db.relationship("Payment", back_populates="allocation")
    collecting_office = db.relationship("MunicipalOffice")
    receipts = db.relationship("RemittanceReceipt", back_populates="allocation", lazy="selectin", order_by="RemittanceReceipt.id")


class RemittanceReceipt(db.Model):
    __tablename__ = "remittance_receipts"
    __table_args__ = (
        CheckConstraint("amount > 0", name="remittance_positive"),
        CheckConstraint("recipient IN ('BARANGAY', 'MUNICIPAL', 'NATIONAL')", name="remittance_recipient"),
        UniqueConstraint("allocation_id", "recipient", "reference", name="uq_remittance_reference"),
    )
    id = db.Column(db.Integer, primary_key=True)
    allocation_id = db.Column(db.Integer, db.ForeignKey("payment_allocations.id", ondelete="RESTRICT"), nullable=False, index=True)
    recipient = db.Column(db.String(20), nullable=False)
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    reference = db.Column(db.String(160), nullable=False)
    received_on = db.Column(db.Date, nullable=False)
    received_by = db.Column(db.String(120), nullable=False)
    recorded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    voided_at = db.Column(db.DateTime(timezone=True))
    void_reason = db.Column(db.String(500))
    voided_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"))
    allocation = db.relationship("PaymentAllocation", back_populates="receipts")
