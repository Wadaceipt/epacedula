from datetime import date
import re

from app.extensions import db
from app.models import CedulaApplication, ClientProfile, MunicipalOffice, Role, SystemSetting, User
from app.services import CedulaService, DocumentService, PaymentService
from app.locations import seed_locations
from app.locations import BARANGAYS, PSGC_CODES


DEMO_ACCOUNTS = (
    ("admin@demo.epacedula.ph", "System", "Administrator", "AdminDemo2026!", "ADMIN"),
    ("officer@demo.epacedula.ph", "Maria", "Santos", "OfficerDemo2026!", "OFFICER"),
    ("client@demo.epacedula.ph", "Juan", "Dela Cruz", "ClientDemo2026!", "CLIENT"),
    ("verifier@demo.epacedula.ph", "Ana", "Reyes", "VerifyDemo2026!", "VERIFIER"),
)


def seed_barangay_demo_users():
    """Stage one explicitly fictional, office-scoped account per barangay.

    The caller commits. Existing accounts and their passwords are never changed.
    Validate all assignments first so a conflicting account cannot get new rights.
    """
    role = Role.query.filter_by(code="OFFICER").one_or_none()
    if not role:
        raise ValueError("OFFICER role is missing. Initialize the system roles first.")
    assignments = []
    for barangay in BARANGAYS:
        code = f"ABO-BRG-{PSGC_CODES[barangay][-3:]}"
        office = MunicipalOffice.query.filter_by(code=code).one_or_none()
        if not office or not office.is_active or office.barangay != barangay or office.municipality != "Aborlan":
            raise ValueError(f"Active Aborlan issuing office missing or mismatched: {barangay}. Run sync-aborlan and review the assignment.")
        slug = re.sub(r"[^a-z0-9]+", "-", barangay.lower()).strip("-")
        email = f"barangay.{slug}@demo.epacedula.ph"
        user = User.query.filter_by(email=email).one_or_none()
        if user and (user.office_id != office.id or {r.code for r in user.roles} != {"OFFICER"}):
            raise ValueError(f"Existing account has a different office or role: {email}. No accounts were changed.")
        assignments.append((barangay, office, email, user))

    rows = []
    for barangay, office, email, user in assignments:
        password = f"Aborlan{PSGC_CODES[barangay][-3:]}Demo2026!"
        created = user is None
        if created:
            user = User(email=email, first_name=barangay, last_name="Issuing Officer", office=office,
                        barangay=barangay, roles=[role])
            user.set_password(password)
            db.session.add(user)
        password_matches = created or user.check_password(password)
        rows.append({"barangay": barangay, "office_code": office.code, "email": email,
                     "password": password if password_matches else "",
                     "role": "OFFICER", "status": "CREATED" if created else "EXISTING - unchanged",
                     "account_active": bool(created or user.is_active),
                     "password_note": "Demo password" if password_matches else "Existing password retained; use your current password"})
    db.session.flush()
    return rows


def seed_database():
    roles = {}
    definitions = {
        "ADMIN": ("System Administrator", "System-wide configuration, users, and audit oversight"),
        "OFFICER": ("Issuing Officer", "Barangay or municipal application, payment, and issuance processing"),
        "CLIENT": ("Client / Citizen", "Own profile, applications, payments, and documents"),
        "VERIFIER": ("Authorized Verifier", "Document authenticity verification"),
    }
    for code, (name, description) in definitions.items():
        role = Role.query.filter_by(code=code).first() or Role(code=code, name=name, description=description)
        db.session.add(role)
        roles[code] = role
    db.session.flush()

    users = {}
    for email, first, last, password, role_code in DEMO_ACCOUNTS:
        user = User.query.filter_by(email=email).first()
        if not user:
            user = User(email=email, first_name=first, last_name=last, roles=[roles[role_code]])
            user.set_password(password)
            db.session.add(user)
        users[role_code] = user
    db.session.flush()

    client = users["CLIENT"]
    if not client.client_profile:
        db.session.add(ClientProfile(
            user=client,
            birth_date=date(1992, 5, 18),
            sex="Male",
            civil_status="Single",
            citizenship="Filipino",
            occupation="Entrepreneur",
            mobile_number="09170000000",
            address_line="House 1",
            street="Arangao Street",
            barangay="Poblacion",
            municipality="Aborlan",
            province="Palawan",
            postal_code="5302",
        ))

    office = MunicipalOffice.query.filter_by(municipality="Aborlan", barangay=None).order_by(MunicipalOffice.id).first() or MunicipalOffice.query.filter_by(code="PPC-CTO-DEMO").first()
    if not office:
        office = MunicipalOffice(
            code="ABO-MTO",
            name="Aborlan Municipal Treasurer's Office",
            municipality="Aborlan",
            province="Palawan",
            address="Municipal Compound, Ramon Magsaysay, Aborlan, Palawan",
            contact_email="treasury@demo.epacedula.ph",
        )
        db.session.add(office)
    elif office.code == "PPC-CTO-DEMO":
        office.code = "ABO-MTO"
        office.name = "Aborlan Municipal Treasurer's Office"
        office.municipality = "Aborlan"
        office.address = "Municipal Compound, Ramon Magsaysay, Aborlan, Palawan"
    db.session.flush()
    if not users["OFFICER"].office_id:
        users["OFFICER"].office = office
    if client.client_profile.barangay == "San Pedro" and client.client_profile.municipality == "Puerto Princesa City":
        client.client_profile.barangay = "Poblacion"
        client.client_profile.municipality = "Aborlan"
        client.client_profile.address_line = "House 1"
        client.client_profile.street = "Arangao Street"
        client.client_profile.postal_code = "5302"
    seed_locations()

    settings = {
        "document.header": ("Aborlan, Palawan", "string", "Certificate service location"),
        "document.validity_rule": ("CALENDAR_YEAR", "string", "Illustrative validity rule; replace only after LGU approval"),
        "payment.currency": ("PHP", "string", "Display currency for demo assessments"),
        "security.session_timeout_minutes": ("30", "integer", "Expected authenticated session timeout"),
        "notification.email_enabled": ("false", "boolean", "Reserved integration flag; in-app notifications are active"),
    }
    for key, (value, value_type, description) in settings.items():
        if not SystemSetting.query.filter_by(key=key).first():
            db.session.add(SystemSetting(key=key, value=value, value_type=value_type, description=description))
    SystemSetting.query.filter(SystemSetting.key == "document.prototype_watermark").delete()
    db.session.commit()

    existing = client.client_profile.applications.filter(CedulaApplication.purpose.in_(["Seeded end-to-end demonstration", "Community Tax Certificate application"])).first()
    if not existing:
        application = CedulaService.create_application(client.client_profile, office, {
            "purpose": "Seeded end-to-end demonstration",
            "occupation": "Demo Entrepreneur",
            "gross_receipts": 25000,
            "salaries": 0,
            "income_other": 0,
            "applicant_declaration": True,
        })
        CedulaService.submit(application, client)
        CedulaService.transition(application, "UNDER_REVIEW", users["OFFICER"], "Seeded review")
        CedulaService.transition(application, "FOR_PAYMENT", users["OFFICER"], "Seeded assessment")
        payment = PaymentService.submit(application, application.assessed_amount, "OVER_THE_COUNTER", f"SEED-PAY-{application.id:06d}")
        CedulaService.transition(application, "PAYMENT_SUBMITTED", client, "Seeded payment")
        PaymentService.confirm(payment, users["OFFICER"])
        CedulaService.transition(application, "APPROVED", users["OFFICER"], "Seeded approval")
        record = CedulaService.issue(application, users["OFFICER"])
        db.session.flush()
        DocumentService.generate_pdf(record, users["OFFICER"], track=True)
        db.session.commit()
    else:
        record = existing.cedula_record

    return {
        "accounts": [{"email": row[0], "password": row[3], "role": row[4]} for row in DEMO_ACCOUNTS],
        "cedula_reference": record.reference_number if record else None,
    }
