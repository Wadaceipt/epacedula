from io import BytesIO

import pytest

from app.extensions import db
from app.locations import BARANGAYS, PSGC_CODES, initialize_aborlan
from app.models import AddressLocation, CedulaApplication, ClientProfile, MunicipalOffice, Role, User
from app.services import CedulaService
from conftest import sign_in


def registration_data(**overrides):
    return {"first_name": "New", "last_name": "Resident", "email": "resident@example.com",
        "password": "ResidentSecure2026!", "confirm_password": "ResidentSecure2026!",
        "birth_date": "1995-04-12", "sex": "Female", "civil_status": "Single",
        "occupation": "Teacher", "mobile_number": "09171234567", "address_line": "House 8",
        "barangay": "Jose Rizal", "municipality": "Aborlan", "purok": "Purok Maagap",
        "street": "Mabini Street (Line 10)", "accept_terms": "y", **overrides}


def test_psa_directory_and_offices_are_idempotent(app, client):
    data = client.get("/api/v1/locations").get_json()
    assert set(data["barangays"]) == set(BARANGAYS)
    assert len(data["barangays"]) == len(data["psgc_codes"]) == 19
    assert data["psgc_codes"]["Apurawan"] == "1705301003"
    assert "psa.gov.ph" in data["barangay_source"]
    with app.app_context():
        count = AddressLocation.query.count()
        initialize_aborlan()
        initialize_aborlan()
        db.session.commit()
        assert AddressLocation.query.count() == count
        assert MunicipalOffice.query.filter(MunicipalOffice.barangay.isnot(None)).count() == 19


def test_registration_persists_selected_address(app, client):
    response = client.post("/auth/register", data=registration_data())
    assert response.status_code == 302
    with app.app_context():
        profile = User.query.filter_by(email="resident@example.com").one().client_profile
        assert (profile.barangay, profile.purok, profile.street, profile.municipality) == ("Jose Rizal", "Purok Maagap", "Mabini Street (Line 10)", "Aborlan")
    sign_in(client, "resident@example.com", "ResidentSecure2026!")
    page = client.get("/client/applications/new")
    assert b"Barangay Jose Rizal Issuing Office" in page.data
    assert b"Barangay Tigman Issuing Office" not in page.data
    with app.app_context():
        other_office_id = MunicipalOffice.query.filter_by(barangay="Tigman").one().id
    client.post("/client/applications/new", data={"office_id": other_office_id, "purpose": "Wrong jurisdiction", "applicant_declaration": "y"})
    with app.app_context():
        assert not CedulaApplication.query.filter_by(purpose="Wrong jurisdiction").first()


@pytest.mark.parametrize("overrides", [
    {"barangay": "Unknown barangay"}, {"municipality": "Narra"},
    {"street": "Arangao Street"}, {"purok": "__other__", "purok_other": ""},
])
def test_registration_rejects_invalid_address(app, client, overrides):
    response = client.post("/auth/register", data=registration_data(**overrides))
    assert response.status_code == 200
    assert b"field-error" in response.data
    with app.app_context():
        assert not User.query.filter_by(email="resident@example.com").first()


def test_unlisted_address_is_saved_without_changing_directory(app, client):
    response = client.post("/auth/register", data=registration_data(purok="__other__", purok_other="Resident entered purok", street=""))
    assert response.status_code == 302
    with app.app_context():
        assert User.query.filter_by(email="resident@example.com").one().client_profile.purok == "Resident entered purok"
        assert not AddressLocation.query.filter_by(name="Resident entered purok").first()


def create_barangay_officer(app):
    with app.app_context():
        office = MunicipalOffice.query.filter_by(barangay="Poblacion").one()
        officer = User(email="barangay@example.com", first_name="Barangay", last_name="Officer", office=office,
            roles=[Role.query.filter_by(code="OFFICER").one()])
        officer.set_password("BarangaySecure2026!")
        resident = User.query.filter_by(email="client@demo.epacedula.ph").one()
        application = CedulaService.create_application(resident.client_profile, office, {"purpose": "Barangay application", "applicant_declaration": True})
        db.session.add(officer)
        CedulaService.submit(application, resident)
        db.session.commit()
        return application.id, officer.id


def test_barangay_officer_cannot_access_other_office_or_exports(app, client):
    own_id, officer_id = create_barangay_officer(app)
    with app.app_context():
        other = CedulaApplication.query.filter(CedulaApplication.id != own_id).first()
        other_id, record_id, office_id = other.id, other.cedula_record.id, other.office_id
        other_reference = other.reference_number.encode()
    sign_in(client, "barangay@example.com", "BarangaySecure2026!")
    assert client.get(f"/municipal/applications/{own_id}").status_code == 200
    for url in [f"/municipal/applications/{other_id}", f"/municipal/cedulas/{record_id}/download", f"/api/v1/applications/{other_id}"]:
        assert client.get(url).status_code == 403
    for url, data in [(f"/municipal/applications/{other_id}/action", {"action": "reject", "notes": "Wrong office"}),
        (f"/municipal/cedulas/{record_id}/revoke", {"reason": "Wrong office"}),
        (f"/municipal/cedulas/{record_id}/reissue", {"reason": "Wrong office"})]:
        assert client.post(url, data=data).status_code == 403
    assert other_reference not in client.get(f"/municipal/applications?office_id={office_id}").data
    assert other_reference not in client.get(f"/municipal/reports/applications.csv?office_id={office_id}").data
    assert other_reference not in client.get("/municipal/payments").data
    assert other_reference not in client.get("/municipal/cedulas").data
    summary = client.get("/api/v1/admin/summary").get_json()
    assert summary["applications"] == 1 and summary["issued"] == 0
    with app.app_context():
        officer = db.session.get(User, officer_id)
        officer.office = None
        db.session.commit()
    db.session.expire_all()
    assert client.get("/municipal/dashboard").status_code == 403


def test_barangay_officer_can_complete_issuance_and_admin_has_oversight(app, client):
    application_id, _ = create_barangay_officer(app)
    sign_in(client, "barangay@example.com", "BarangaySecure2026!")
    for action in ("start_review", "for_payment"):
        assert client.post(f"/municipal/applications/{application_id}/action", data={"action": action}).status_code == 302
    client.post("/auth/logout")
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    client.post(f"/client/applications/{application_id}/payment", data={"method": "OVER_THE_COUNTER", "amount": "5.00", "transaction_reference": "BRGY-RECEIPT-001"})
    client.post("/auth/logout")
    sign_in(client, "barangay@example.com", "BarangaySecure2026!")
    for action in ("confirm_payment", "approve", "issue"):
        assert client.post(f"/municipal/applications/{application_id}/action", data={"action": action}).status_code == 302
    with app.app_context():
        application = db.session.get(CedulaApplication, application_id)
        assert application.status == "ISSUED"
        assert application.cedula_record.office.barangay == "Poblacion"
        assert application.cedula_record.issuing_officer.email == "barangay@example.com"
    client.post("/auth/logout")
    sign_in(client, "admin@demo.epacedula.ph", "AdminDemo2026!")
    assert client.get(f"/municipal/applications/{application_id}").status_code == 200
    assert b"Barangay issuance overview" in client.get("/admin/dashboard").data
    assert client.get("/api/v1/admin/summary").get_json()["issued"] == 2


def test_staff_office_assignment_is_required_and_saved(app, login_admin):
    with app.app_context():
        role_id = Role.query.filter_by(code="OFFICER").one().id
        office_id = MunicipalOffice.query.filter_by(barangay="Tigman").one().id
    data = {"first_name": "New", "last_name": "Officer", "email": "new-officer@example.com", "password": "OfficerSecure2026!",
        "roles": [role_id], "office_id": 0, "barangay": "Tigman", "purok": "Address supplied by staff", "is_active": "y"}
    assert login_admin.post("/admin/users/new", data=data).status_code == 422
    data["office_id"] = office_id
    assert login_admin.post("/admin/users/new", data=data).status_code == 302
    with app.app_context():
        user = User.query.filter_by(email="new-officer@example.com").one()
        assert user.office_id == office_id and user.barangay == "Tigman"
    page = login_admin.get("/admin/users?barangay=Tigman")
    assert b"new-officer@example.com" in page.data
    assert b"client@demo.epacedula.ph" not in page.data


def test_directory_import_is_atomic_and_idempotent(app, login_admin):
    valid = b"barangay,kind,name,source\r\nTigman,PUROK,Purok Test,Barangay register QA\r\n"
    invalid = valid + b"Unknown,STREET,Invalid Street,QA\r\n"
    response = login_admin.post("/admin/locations/import", data={"directory_file": (BytesIO(invalid), "directory.csv")}, content_type="multipart/form-data", follow_redirects=True)
    assert b"No rows were imported" in response.data
    with app.app_context():
        assert not AddressLocation.query.filter_by(name="Purok Test").first()
    for _ in range(2):
        assert login_admin.post("/admin/locations/import", data={"directory_file": (BytesIO(valid), "directory.csv")}, content_type="multipart/form-data").status_code == 302
    with app.app_context():
        row = AddressLocation.query.filter_by(name="Purok Test").one()
        location_id = row.id
    assert "Purok Test" in login_admin.get("/api/v1/locations").get_json()["barangays"]["Tigman"]["puroks"]
    login_admin.post(f"/admin/locations/{location_id}/toggle")
    assert "Purok Test" not in login_admin.get("/api/v1/locations").get_json()["barangays"]["Tigman"]["puroks"]


def test_all_role_pages_render_without_removed_labels(app, client):
    groups = [
        (None, None, ["/", "/auth/login", "/auth/register", "/verifier"]),
        ("admin@demo.epacedula.ph", "AdminDemo2026!", ["/admin/dashboard", "/admin/users", "/admin/users/new", "/admin/offices", "/admin/offices/new", "/admin/locations", "/admin/settings", "/admin/audit-logs"]),
        ("officer@demo.epacedula.ph", "OfficerDemo2026!", ["/municipal/dashboard", "/municipal/applications", "/municipal/cedulas", "/municipal/payments", "/municipal/reports", "/municipal/verification-activity"]),
        ("client@demo.epacedula.ph", "ClientDemo2026!", ["/client/dashboard", "/client/profile", "/client/applications", "/client/applications/new", "/client/cedulas", "/client/payments", "/client/help"]),
        ("verifier@demo.epacedula.ph", "VerifyDemo2026!", ["/verifier"]),
    ]
    for email, password, pages in groups:
        client.post("/auth/logout")
        if email:
            sign_in(client, email, password)
        for url in pages:
            response = client.get(url)
            assert response.status_code == 200, url
            assert b"prototype" not in response.data.lower(), url
