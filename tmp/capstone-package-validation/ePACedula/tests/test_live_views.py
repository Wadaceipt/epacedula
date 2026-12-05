from datetime import datetime, date, timedelta
import pytest
from app.extensions import db
from app.models import CedulaApplication, CedulaRecord, MunicipalOffice, User, Role, Payment
from conftest import sign_in


@pytest.mark.parametrize("email,password,paths", [
    ("admin@demo.epacedula.ph", "AdminDemo2026!", ["/admin/dashboard", "/admin/users", "/admin/offices", "/admin/locations", "/admin/audit-logs", "/admin/settings", "/municipal/reports"]),
    ("client@demo.epacedula.ph", "ClientDemo2026!", ["/client/dashboard", "/client/applications", "/client/cedulas", "/client/payments"]),
    ("officer@demo.epacedula.ph", "OfficerDemo2026!", ["/municipal/dashboard", "/municipal/applications", "/municipal/cedulas", "/municipal/payments", "/municipal/verification-activity"]),
])
def test_live_pages_render_without_filter_submit_buttons(client, email, password, paths):
    sign_in(client, email, password)
    for path in paths:
        response = client.get(path, headers={"X-Live-Request": "1"})
        assert response.status_code == 200, path
        assert b"data-live-page" in response.data, path
        assert b">Filter</button>" not in response.data and b"Apply filters</button>" not in response.data
        assert b"js/live.js" in response.data


def test_search_sort_and_pagination_are_server_side_and_private(app, client):
    with app.app_context():
        profile = User.query.filter_by(email="client@demo.epacedula.ph").one().client_profile
        office = MunicipalOffice.query.filter_by(code="ABO-MTO").one()
        for i in range(35):
            db.session.add(CedulaApplication(client=profile, office=office, reference_number=f"LIVE-{i:03d}",
                purpose="Live needle", applicant_declaration=True, assessed_amount=i, created_at=datetime(2026,1,1,i%24)))
        db.session.commit()
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    page = client.get("/client/applications?q=Live+needle&sort=amount_desc")
    assert page.status_code == 200 and b"35 records" in page.data
    assert b"LIVE-034" in page.data and b"LIVE-000" not in page.data
    assert page.data.index(b"LIVE-034") < page.data.index(b"LIVE-033")
    next_page = client.get("/client/applications?q=Live+needle&sort=amount_desc&page=2")
    assert b"LIVE-000" in next_page.data and b"LIVE-034" not in next_page.data
    assert client.get("/client/applications?q=no-such-record").status_code == 200
    assert client.get("/client/applications?page=-1").status_code == 400
    client.post("/auth/logout")
    assert client.get("/client/applications", headers={"X-Live-Request":"1"}).status_code != 200


def test_barangay_live_search_and_receipt_actions_respect_scope(app, client):
    with app.app_context():
        profile = User.query.filter_by(email="client@demo.epacedula.ph").one().client_profile
        office = MunicipalOffice.query.filter_by(barangay="Poblacion").one()
        other = MunicipalOffice.query.filter_by(barangay="Apurawan").one()
        role = Role.query.filter_by(code="OFFICER").one()
        staff = User(email="live.staff@example.com", first_name="Live",last_name="Staff",roles=[role],office=office)
        staff.set_password("LiveStaff2026!")
        db.session.add(staff)
        item = CedulaApplication(client=profile,office=office,reference_number="LIVE-OFFICE-1",purpose="Office receipt",status="FOR_PAYMENT",assessed_amount=125,applicant_declaration=True)
        outside = CedulaApplication(client=profile,office=other,reference_number="LIVE-OUTSIDE",purpose="Private other-office request",status="FOR_PAYMENT",assessed_amount=125,applicant_declaration=True)
        db.session.add_all([item,outside]);db.session.commit();item_id,outside_id=item.id,outside.id
    sign_in(client,"live.staff@example.com","LiveStaff2026!")
    response=client.get("/municipal/applications?q=LIVE-&sort=oldest",headers={"X-Live-Request":"1"})
    assert b"LIVE-OFFICE-1" in response.data and b"LIVE-OUTSIDE" not in response.data
    assert client.post(f"/municipal/applications/{outside_id}/payment",data={"method":"OVER_THE_COUNTER","amount":"125"}).status_code==403
    client.post(f"/municipal/applications/{item_id}/payment",data={"method":"OVER_THE_COUNTER","amount":"25","transaction_reference":"LIVE-RECEIPT"})
    with app.app_context():
        assert Payment.query.filter_by(application_id=item_id).count()==0
    data={"method":"OVER_THE_COUNTER","amount":"125","transaction_reference":"LIVE-RECEIPT"}
    assert client.post(f"/municipal/applications/{item_id}/payment",data=data).status_code==302
    client.post(f"/municipal/applications/{item_id}/payment",data=data)
    with app.app_context():
        assert Payment.query.filter_by(application_id=item_id).count()==1
        assert db.session.get(CedulaApplication,item_id).status=="PAYMENT_SUBMITTED"
    client.post(f"/municipal/applications/{item_id}/action",data={"action":"save_note","notes":"Private staff note"})
    with app.app_context():
        assert db.session.get(CedulaApplication,item_id).internal_notes=="Private staff note"
    client.post(f"/municipal/applications/{item_id}/action",data={"action":"confirm_payment"})
    client.post(f"/municipal/applications/{item_id}/action",data={"action":"approve","notes":"Private staff decision context"})
    client.post("/auth/logout")
    sign_in(client,"client@demo.epacedula.ph","ClientDemo2026!")
    detail=client.get(f"/client/applications/{item_id}")
    assert b"Private staff note" not in detail.data
    assert b"Private staff decision context" not in detail.data


def test_month_and_chart_sort_controls_and_invalid_dates(app, login_admin):
    response=login_admin.get("/admin/dashboard?year=2026&month=10&chart_sort=issued")
    assert response.status_code==200 and b'name="month"' in response.data and b'name="chart_sort"' in response.data
    assert login_admin.get("/admin/dashboard?month=13").status_code==400
    assert login_admin.get("/municipal/reports?date_from=2026-10-09&date_to=2026-10-01").status_code==400
    assert login_admin.get("/municipal/reports?date_from=invalid").status_code==400


def test_full_name_search_and_expiration_match_registry_status(app, login_admin):
    with app.app_context():
        resident = User.query.filter_by(email="client@demo.epacedula.ph").one()
        name = resident.full_name
        record = CedulaRecord.query.join(CedulaApplication).filter(CedulaApplication.client_id == resident.client_profile.id).first()
        serial = record.reference_number.encode()
        record.valid_until = date.today() - timedelta(days=1)
        db.session.commit()
    for path in ["/admin/users", "/municipal/applications", "/municipal/cedulas", "/municipal/payments"]:
        response = login_admin.get(path, query_string={"q": name})
        assert response.status_code == 200 and name.encode() in response.data
        literal = login_admin.get(path, query_string={"q": "%"})
        assert name.encode() not in literal.data
    expired = login_admin.get("/municipal/cedulas", query_string={"status":"EXPIRED"})
    assert serial in expired.data and b"status-expired" in expired.data
    assert serial not in login_admin.get("/municipal/cedulas?status=VALID").data
    login_admin.post("/auth/logout")
    sign_in(login_admin, "client@demo.epacedula.ph", "ClientDemo2026!")
    assert serial in login_admin.get("/client/cedulas?status=EXPIRED").data


def test_polling_limit_does_not_block_other_users_on_same_office_ip(app, login_admin):
    for _ in range(90):
        assert login_admin.get("/api/v1/notifications").status_code == 200
    assert login_admin.get("/api/v1/notifications").status_code == 429
    login_admin.post("/auth/logout")
    resident = app.test_client()
    sign_in(resident, "client@demo.epacedula.ph", "ClientDemo2026!")
    assert resident.get("/api/v1/notifications").status_code == 200
