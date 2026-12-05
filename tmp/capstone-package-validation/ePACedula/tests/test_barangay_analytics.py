from datetime import date, datetime, timezone

from app.extensions import db
from app.models import CedulaApplication, CedulaRecord, MunicipalOffice, User
from app.services import ReportService
from app.services.report_service import MUNICIPAL_GROUP
from conftest import sign_in


def add_application(profile, office, status, submitted_at):
    row = CedulaApplication(client=profile, office=office, status=status, submitted_at=submitted_at,
        reference_number=f"CHART-{CedulaApplication.query.count() + 1}", purpose="Analytics regression fixture",
        applicant_declaration=True)
    db.session.add(row)
    db.session.flush()
    return row


def test_charts_group_by_issuing_barangay_and_separate_requests_from_people(app, login_admin):
    with app.app_context():
        resident = User.query.filter_by(email="client@demo.epacedula.ph").one().client_profile
        officer = User.query.filter_by(email="officer@demo.epacedula.ph").one()
        poblacion = MunicipalOffice.query.filter_by(barangay="Poblacion").one()
        jose = MunicipalOffice.query.filter_by(barangay="Jose Rizal").one()
        extra = MunicipalOffice(code="POB-ALT", name="Poblacion additional desk", barangay="Poblacion",
            municipality="Aborlan", province="Palawan", address="Poblacion")
        db.session.add(extra)
        db.session.flush()
        issued = add_application(resident, poblacion, "ISSUED", datetime(2025, 7, 10))
        db.session.add(CedulaRecord(application=issued, office=poblacion, issuing_officer=officer,
            reference_number="CHART-ISSUED", issue_date=date(2026, 2, 10), valid_until=date(2026, 12, 31), status="VALID"))
        add_application(resident, extra, "UNDER_REVIEW", datetime(2026, 1, 10))
        add_application(resident, poblacion, "CANCELLED", datetime(2026, 1, 12))
        add_application(resident, poblacion, "DRAFT", None)
        add_application(resident, jose, "SUBMITTED", datetime(2026, 2, 12))
        db.session.commit()

        data = ReportService.barangay_analytics(barangay="Poblacion")
        rows = {row["name"]: row for row in data["rows"]}
        assert len(rows) == 20
        assert rows["Poblacion"]["applications"] == 3
        assert rows["Jose Rizal"]["applications"] == 1  # Issuing jurisdiction, despite resident's home address.
        assert rows["Tigman"]["applications"] == rows["Tigman"]["issued"] == 0
        assert data["applicants"] == 1 and data["applications"] == 3 and data["issued"] == 1
        assert {group["key"]: group["count"] for group in data["status_groups"]} == {"processing": 1, "issued": 1, "closed": 1, "revoked": 0}

        yearly = ReportService.barangay_analytics(year=2026, barangay="Poblacion")
        assert yearly["applications"] == 2 and yearly["issued"] == 1
        assert yearly["trend"]["series"][1]["value"] == 1
        assert sum(point["value"] for point in yearly["trend"]["series"]) == 1
        assert sum(group["count"] for group in yearly["status_groups"]) == 2
        assert ReportService.barangay_analytics(barangay=MUNICIPAL_GROUP)["applications"] == 1

    page = login_admin.get("/admin/dashboard?barangay=Poblacion&year=2026")
    assert page.status_code == 200
    assert b"Poblacion: 2 submitted applications, 1 issued certificates" in page.data
    assert b"Application status" in page.data and b"Monthly issuance" in page.data


def test_year_filter_uses_manila_submission_dates(app):
    with app.app_context():
        resident = User.query.filter_by(email="client@demo.epacedula.ph").one().client_profile
        office = MunicipalOffice.query.filter_by(barangay="Tigman").one()
        add_application(resident, office, "SUBMITTED", datetime(2025, 12, 31, 15, 59, tzinfo=timezone.utc))
        add_application(resident, office, "SUBMITTED", datetime(2025, 12, 31, 16, 0, tzinfo=timezone.utc))
        db.session.commit()
        assert ReportService.barangay_analytics(year=2025, barangay="Tigman")["applications"] == 1
        assert ReportService.barangay_analytics(year=2026, barangay="Tigman")["applications"] == 1


def test_chart_empty_states_and_admin_access(login_admin):
    response = login_admin.get("/admin/dashboard?barangay=Tigman")
    assert response.status_code == 200
    assert b"No submitted applications" in response.data and b"No certificates issued" in response.data
    for query in ("year=invalid", "year=0", "year=9999", "barangay=Unknown"):
        assert login_admin.get(f"/admin/dashboard?{query}").status_code == 400
    for email, password in (("client@demo.epacedula.ph", "ClientDemo2026!"), ("officer@demo.epacedula.ph", "OfficerDemo2026!")):
        login_admin.post("/auth/logout")
        sign_in(login_admin, email, password)
        assert login_admin.get("/admin/dashboard?barangay=Tigman").status_code == 403


def test_authenticated_unknown_paths_render_the_shared_navigation(client):
    for email, password in (("admin@demo.epacedula.ph", "AdminDemo2026!"), ("client@demo.epacedula.ph", "ClientDemo2026!")):
        client.post("/auth/logout")
        sign_in(client, email, password)
        assert client.get("/favicon.ico").status_code == 404
