from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from flask_login import UserMixin
from sqlalchemy import CheckConstraint, Index, UniqueConstraint
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db


def utcnow():
    return datetime.now(timezone.utc)


user_roles = db.Table(
    "user_roles",
    db.Column("user_id", db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    db.Column("role_id", db.Integer, db.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    db.Column("assigned_at", db.DateTime(timezone=True), nullable=False, default=utcnow),
)


class TimestampMixin:
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


class Role(db.Model):
    __tablename__ = "roles"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(40), nullable=False, unique=True, index=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(255))


class User(UserMixin, TimestampMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True, index=True)
    failed_login_attempts = db.Column(db.Integer, nullable=False, default=0)
    locked_until = db.Column(db.DateTime(timezone=True))
    last_login_at = db.Column(db.DateTime(timezone=True))
    office_id = db.Column(db.Integer, db.ForeignKey("municipal_offices.id", ondelete="SET NULL"), index=True)
    barangay = db.Column(db.String(120))
    purok = db.Column(db.String(120))
    street = db.Column(db.String(120))
    address_line = db.Column(db.String(255))
    office = db.relationship("MunicipalOffice", foreign_keys=[office_id])
    roles = db.relationship("Role", secondary=user_roles, lazy="selectin")
    client_profile = db.relationship("ClientProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password, method="scrypt")

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def has_role(self, *codes: str) -> bool:
        owned = {role.code for role in self.roles}
        return bool(owned.intersection(codes))

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class MunicipalOffice(TimestampMixin, db.Model):
    __tablename__ = "municipal_offices"
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(30), nullable=False, unique=True)
    name = db.Column(db.String(160), nullable=False)
    municipality = db.Column(db.String(100), nullable=False)
    province = db.Column(db.String(100), nullable=False, default="Palawan")
    address = db.Column(db.String(255), nullable=False)
    contact_email = db.Column(db.String(254))
    barangay = db.Column(db.String(120), index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


class ClientProfile(TimestampMixin, db.Model):
    __tablename__ = "client_profiles"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    birth_date = db.Column(db.Date, nullable=False)
    sex = db.Column(db.String(30), nullable=False)
    civil_status = db.Column(db.String(30), nullable=False)
    citizenship = db.Column(db.String(60), nullable=False, default="Filipino")
    occupation = db.Column(db.String(120))
    mobile_number = db.Column(db.String(30), nullable=False)
    address_line = db.Column(db.String(255), nullable=False)
    barangay = db.Column(db.String(120), nullable=False)
    purok = db.Column(db.String(120))
    street = db.Column(db.String(120))
    municipality = db.Column(db.String(120), nullable=False)
    province = db.Column(db.String(100), nullable=False, default="Palawan")
    postal_code = db.Column(db.String(10))
    user = db.relationship("User", back_populates="client_profile")
    applications = db.relationship("CedulaApplication", back_populates="client", lazy="dynamic")

    @property
    def full_address(self):
        return ", ".join(part for part in (self.address_line, self.purok, self.street, self.barangay, self.municipality, self.province) if part)


class AddressLocation(TimestampMixin, db.Model):
    __tablename__ = "address_locations"
    __table_args__ = (
        UniqueConstraint("barangay", "kind", "name", name="uq_address_location"),
        CheckConstraint("kind IN ('PUROK', 'SITIO', 'STREET')", name="address_location_kind"),
    )
    id = db.Column(db.Integer, primary_key=True)
    barangay = db.Column(db.String(120), nullable=False, index=True)
    kind = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    source = db.Column(db.String(500), nullable=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)


APPLICATION_STATUSES = (
    "DRAFT", "SUBMITTED", "UNDER_REVIEW", "CORRECTION_REQUIRED", "FOR_PAYMENT",
    "PAYMENT_SUBMITTED", "APPROVED", "REJECTED", "ISSUED", "CANCELLED", "REVOKED",
)


class CedulaApplication(TimestampMixin, db.Model):
    __tablename__ = "cedula_applications"
    __table_args__ = (
        CheckConstraint("assessed_amount >= 0", name="application_assessed_amount_nonnegative"),
        Index("ix_applications_status_submitted", "status", "submitted_at"),
    )
    id = db.Column(db.Integer, primary_key=True)
    reference_number = db.Column(db.String(40), nullable=False, unique=True, index=True)
    client_id = db.Column(db.Integer, db.ForeignKey("client_profiles.id", ondelete="RESTRICT"), nullable=False, index=True)
    office_id = db.Column(db.Integer, db.ForeignKey("municipal_offices.id", ondelete="RESTRICT"), nullable=False, index=True)
    assigned_officer_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    status = db.Column(db.String(30), nullable=False, default="DRAFT", index=True)
    purpose = db.Column(db.String(255), nullable=False)
    occupation = db.Column(db.String(120))
    community_tax_year = db.Column(db.Integer, nullable=False, default=lambda: date.today().year)
    gross_receipts = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    salaries = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    income_other = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    assessed_amount = db.Column(db.Numeric(14, 2), nullable=False, default=Decimal("0.00"))
    applicant_declaration = db.Column(db.Boolean, nullable=False, default=False)
    internal_notes = db.Column(db.Text)
    correction_notes = db.Column(db.Text)
    rejection_reason = db.Column(db.Text)
    submitted_at = db.Column(db.DateTime(timezone=True))
    reviewed_at = db.Column(db.DateTime(timezone=True))
    approved_at = db.Column(db.DateTime(timezone=True))
    version = db.Column(db.Integer, nullable=False, default=1)
    client = db.relationship("ClientProfile", back_populates="applications")
    office = db.relationship("MunicipalOffice")
    assigned_officer = db.relationship("User", foreign_keys=[assigned_officer_id])
    payments = db.relationship("Payment", back_populates="application", cascade="all, delete-orphan")
    status_history = db.relationship("ApplicationStatusHistory", back_populates="application", cascade="all, delete-orphan", order_by="ApplicationStatusHistory.created_at")
    uploaded_documents = db.relationship("UploadedDocument", back_populates="application", cascade="all, delete-orphan")
    cedula_record = db.relationship("CedulaRecord", back_populates="application", uselist=False)


class ApplicationStatusHistory(db.Model):
    __tablename__ = "application_status_history"
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("cedula_applications.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status = db.Column(db.String(30))
    to_status = db.Column(db.String(30), nullable=False)
    changed_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    application = db.relationship("CedulaApplication", back_populates="status_history")
    changed_by = db.relationship("User")


class Payment(TimestampMixin, db.Model):
    __tablename__ = "payments"
    __table_args__ = (CheckConstraint("amount >= 0", name="payment_amount_nonnegative"),)
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("cedula_applications.id", ondelete="RESTRICT"), nullable=False, index=True)
    transaction_reference = db.Column(db.String(64), nullable=False, unique=True, index=True)
    method = db.Column(db.String(40), nullable=False, default="OVER_THE_COUNTER")
    amount = db.Column(db.Numeric(14, 2), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="PENDING", index=True)
    submitted_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    confirmed_at = db.Column(db.DateTime(timezone=True))
    processed_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    notes = db.Column(db.Text)
    application = db.relationship("CedulaApplication", back_populates="payments")
    processed_by = db.relationship("User")
    allocation = db.relationship("PaymentAllocation", back_populates="payment", uselist=False, lazy="selectin")


class CedulaRecord(TimestampMixin, db.Model):
    __tablename__ = "cedula_records"
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("cedula_applications.id", ondelete="RESTRICT"), nullable=False, unique=True)
    reference_number = db.Column(db.String(40), nullable=False, unique=True, index=True)
    issue_date = db.Column(db.Date, nullable=False)
    valid_until = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="VALID", index=True)
    issuing_officer_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False)
    office_id = db.Column(db.Integer, db.ForeignKey("municipal_offices.id", ondelete="RESTRICT"), nullable=False)
    reissue_count = db.Column(db.Integer, nullable=False, default=0)
    revoked_at = db.Column(db.DateTime(timezone=True))
    revoked_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    revocation_reason = db.Column(db.Text)
    application = db.relationship("CedulaApplication", back_populates="cedula_record")
    issuing_officer = db.relationship("User", foreign_keys=[issuing_officer_id])
    office = db.relationship("MunicipalOffice")
    documents = db.relationship("CedulaDocument", back_populates="cedula_record", cascade="all, delete-orphan", order_by="CedulaDocument.version")
    verification_token = db.relationship("VerificationToken", back_populates="cedula_record", uselist=False, cascade="all, delete-orphan")
    verification_logs = db.relationship("VerificationLog", back_populates="cedula_record")

    @property
    def effective_status(self):
        if self.status == "VALID" and self.valid_until < date.today():
            return "EXPIRED"
        return self.status


class CedulaDocument(db.Model):
    __tablename__ = "cedula_documents"
    __table_args__ = (UniqueConstraint("cedula_record_id", "version", name="uq_cedula_document_version"),)
    id = db.Column(db.Integer, primary_key=True)
    cedula_record_id = db.Column(db.Integer, db.ForeignKey("cedula_records.id", ondelete="CASCADE"), nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)
    checksum_sha256 = db.Column(db.String(64), nullable=False)
    generated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    generated_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    is_current = db.Column(db.Boolean, nullable=False, default=True)
    cedula_record = db.relationship("CedulaRecord", back_populates="documents")


class VerificationToken(db.Model):
    __tablename__ = "verification_tokens"
    id = db.Column(db.Integer, primary_key=True)
    cedula_record_id = db.Column(db.Integer, db.ForeignKey("cedula_records.id", ondelete="CASCADE"), nullable=False, unique=True)
    token_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    token_ciphertext = db.Column(db.Text, nullable=False)
    token_hint = db.Column(db.String(12), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    rotated_at = db.Column(db.DateTime(timezone=True))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    cedula_record = db.relationship("CedulaRecord", back_populates="verification_token")


class VerificationLog(db.Model):
    __tablename__ = "verification_logs"
    id = db.Column(db.Integer, primary_key=True)
    cedula_record_id = db.Column(db.Integer, db.ForeignKey("cedula_records.id", ondelete="SET NULL"), index=True)
    verifier_user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    lookup_type = db.Column(db.String(20), nullable=False)
    lookup_fingerprint = db.Column(db.String(64), nullable=False, index=True)
    result = db.Column(db.String(20), nullable=False, index=True)
    ip_address = db.Column(db.String(64))
    user_agent = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    cedula_record = db.relationship("CedulaRecord", back_populates="verification_logs")
    verifier_user = db.relationship("User")


class UploadedDocument(TimestampMixin, db.Model):
    __tablename__ = "uploaded_documents"
    id = db.Column(db.Integer, primary_key=True)
    application_id = db.Column(db.Integer, db.ForeignKey("cedula_applications.id", ondelete="CASCADE"), nullable=False, index=True)
    document_type = db.Column(db.String(60), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    storage_key = db.Column(db.String(255), nullable=False, unique=True)
    mime_type = db.Column(db.String(100), nullable=False)
    size_bytes = db.Column(db.Integer, nullable=False)
    checksum_sha256 = db.Column(db.String(64), nullable=False)
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"))
    application = db.relationship("CedulaApplication", back_populates="uploaded_documents")


class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    message = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(30), nullable=False, default="INFO")
    action_url = db.Column(db.String(255))
    is_read = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    read_at = db.Column(db.DateTime(timezone=True))
    user = db.relationship("User")


class AuditLog(db.Model):
    __tablename__ = "audit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), index=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    module = db.Column(db.String(60), nullable=False, index=True)
    target_type = db.Column(db.String(60))
    target_id = db.Column(db.String(80))
    ip_address = db.Column(db.String(64))
    user_agent = db.Column(db.String(255))
    metadata_json = db.Column(db.JSON, nullable=False, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    user = db.relationship("User")


class SystemSetting(TimestampMixin, db.Model):
    __tablename__ = "system_settings"
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), nullable=False, unique=True, index=True)
    value = db.Column(db.Text, nullable=False)
    value_type = db.Column(db.String(20), nullable=False, default="string")
    description = db.Column(db.String(255))
    is_public = db.Column(db.Boolean, nullable=False, default=False)

# Register additive support and treasury tables with SQLAlchemy metadata.
from app.models.support_finance import PresenceSession, SupportConversation, SupportMessage, PaymentAllocation, RemittanceReceipt
