from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid

import pytest
from app.extensions import db
from app.models import (CedulaApplication, MunicipalOffice, Payment, PresenceSession, Role,
    SupportMessage, User, utcnow)
from app.services.finance_service import FinanceService, MANILA
from app.services.presence_service import PresenceService
from app.services.report_service import ReportService
from conftest import sign_in


def users():
    return User.query.filter_by(email="client@demo.epacedula.ph").one(), User.query.filter_by(email="admin@demo.epacedula.ph").one()


def make_payment(amount="101.01", paid=None, confirmed=True):
    resident, admin = users()
    office = MunicipalOffice.query.filter_by(barangay="Poblacion").one()
    application = CedulaApplication(client=resident.client_profile, office=office, reference_number="FIN-"+uuid.uuid4().hex,
        purpose="Treasury test", status="APPROVED", assessed_amount=Decimal(amount))
    payment = Payment(application=application, amount=Decimal(paid or amount), transaction_reference="REC-"+uuid.uuid4().hex,
        status="CONFIRMED" if confirmed else "SUBMITTED", confirmed_at=utcnow() if confirmed else None)
    db.session.add(payment)
    db.session.commit()
    return payment, office, admin


def test_support_two_way_unread_privacy_and_retry(app, client):
    with app.app_context():
        resident, admin = users()
        uid = resident.id
        other = User.query.filter(User.id.notin_([uid, admin.id]), ~User.roles.any(Role.code == "ADMIN")).first().id
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    payload = {"body": "May problema sa payment <script>alert(1)</script>", "token": str(uuid.uuid4())}
    assert client.post(f"/support/threads/{uid}/messages", json=payload).status_code == 201
    assert client.post(f"/support/threads/{uid}/messages", json=payload).status_code == 200
    assert client.get(f"/support/threads/{other}").status_code == 403
    assert client.post(f"/support/threads/{other}/messages", json=payload).status_code == 403
    assert client.post(f"/support/threads/{other}/read", json={"ids": []}).status_code == 403
    assert client.get("/support/inbox").json["unread"] == 0
    client.post("/auth/logout")
    sign_in(client, "admin@demo.epacedula.ph", "AdminDemo2026!")
    assert client.get("/support/inbox").json["unread"] == 1
    data = client.get(f"/support/threads/{uid}").json
    assert len(data["messages"]) == 1 and "<script>" in data["messages"][0]["body"]
    assert client.post(f"/support/threads/{uid}/read", json={"ids":[data["messages"][0]["id"]]}).status_code == 200
    assert client.get("/support/inbox").json["unread"] == 0
    assert client.post(f"/support/threads/{uid}/messages", json={"body":"We will check your receipt.", "token":str(uuid.uuid4())}).status_code == 201
    client.post("/auth/logout")
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    assert client.get("/support/inbox").json["unread"] == 1
    data = client.get(f"/support/threads/{uid}").json
    assert len(data["messages"]) == 2 and data["messages"][0]["read"]


def test_support_validation_and_csrf(app, login_client):
    with app.app_context():
        uid = users()[0].id
    for body in (" ", "x"*2001, 1, None):
        assert login_client.post(f"/support/threads/{uid}/messages", json={"body":body,"token":str(uuid.uuid4())}).status_code == 422
    assert login_client.post(f"/support/threads/{uid}/read", json={"ids":["1"]}).status_code == 400
    for payload in ([], ["unexpected"], "message"):
        assert login_client.post(f"/support/threads/{uid}/messages", json=payload).status_code == 400
        assert login_client.post(f"/support/threads/{uid}/read", json=payload).status_code == 400
    app.config["WTF_CSRF_ENABLED"] = True
    assert login_client.post(f"/support/threads/{uid}/messages", json={"body":"hello", "token":str(uuid.uuid4())}).status_code == 400
    assert login_client.post("/support/heartbeat", json={}).status_code == 400


def test_presence_expiry_and_multiple_sessions(app, client):
    other = app.test_client()
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    with app.app_context():
        sign_in(other, "client@demo.epacedula.ph", "ClientDemo2026!")
    with app.app_context():
        uid = users()[0].id
        assert PresenceSession.query.filter_by(user_id=uid, ended_at=None).count() == 2
        assert uid in PresenceService.online_ids()
    client.post("/auth/logout")
    with app.app_context():
        assert uid in PresenceService.online_ids()
        PresenceSession.query.filter_by(user_id=uid).update({"last_seen_at":utcnow()-timedelta(seconds=90)})
        db.session.commit()
        assert uid not in PresenceService.online_ids()
    with app.app_context():
        assert other.post("/support/heartbeat", json={}).status_code == 200
    with app.app_context():
        assert uid in PresenceService.online_ids()
    with app.app_context():
        other.post("/auth/logout")
    with app.app_context():
        assert uid not in PresenceService.online_ids()


def test_finance_barangay_split_cost_overpayment_and_no_fake_receipt(app):
    with app.app_context():
        payment, office, admin = make_payment(paid="110.00")
        allocation = FinanceService.allocate(payment, office, "101.01", "1.00", "Official forms cost 001", admin)
        db.session.commit()
        assert allocation.barangay_amount == Decimal("50.01")
        assert allocation.municipal_amount == Decimal("50.00")
        assert allocation.national_amount == Decimal("1.00")
        totals = FinanceService.summary([payment])
        assert totals["confirmed"] == Decimal("110.00")
        assert totals["received"] == 0 and totals["balance"] == Decimal("101.01")
        assert totals["unallocated"] == Decimal("8.99")
        receipt = FinanceService.acknowledge(allocation, "MUNICIPAL", "20.00", "ACK-001", datetime.now(MANILA).date(), "Treasury Officer", admin)
        db.session.commit()
        shares = {s["recipient"]:s for s in FinanceService.shares(allocation)}
        assert shares["MUNICIPAL"]["status"] == "Partially received"
        assert shares["MUNICIPAL"]["balance"] == Decimal("30.00")
        assert shares["BARANGAY"]["received"] == 0
        FinanceService.void(receipt, "Incorrect receiving treasury", admin)
        db.session.commit()
        assert receipt.voided_at and FinanceService.summary([payment])["received"] == 0
        assert FinanceService.summary([payment])["balance"] == Decimal("101.01")


def test_finance_municipal_collection_ignores_resident_barangay(app):
    with app.app_context():
        payment, _, admin = make_payment("100.00")
        office = MunicipalOffice.query.filter_by(barangay=None, municipality="Aborlan").first()
        row = FinanceService.allocate(payment, office, "100.00", "0", "", admin)
        db.session.commit()
        assert row.barangay_amount == 0 and row.municipal_amount == Decimal("100.00")
        assert row.collecting_barangay is None
        receipt = FinanceService.acknowledge(row, "MUNICIPAL", "100", "DIRECT-ACK", datetime.now(MANILA).date(), "Municipal treasury", admin)
        db.session.commit()
        assert FinanceService.shares(row)[1]["status"] == "Received"
        assert FinanceService.summary([payment])["balance"] == 0


def test_finance_rejects_invalid_allocation_and_over_remittance(app):
    with app.app_context():
        payment, office, admin = make_payment("100.00")
        for tax, cost, reference in [("101", "0", ""), ("99", "0", ""), ("100", "2", ""), ("100", "101", "X"), ("NaN", "0", ""), ("100.001", "0", "")]:
            with pytest.raises(ValueError):
                FinanceService.allocate(payment, office, tax, cost, reference, admin)
        allocation = FinanceService.allocate(payment, office, "100", "0", "", admin)
        db.session.commit()
        with pytest.raises(ValueError):
            FinanceService.allocate(payment, office, "100", "0", "", admin)
        for amount in ("51", "0", "-1", "Infinity", "1.001"):
            with pytest.raises(ValueError):
                FinanceService.acknowledge(allocation,"BARANGAY",amount,"OVER",datetime.now(MANILA).date(),"Officer",admin)
            db.session.rollback()
        with pytest.raises(ValueError):
            FinanceService.acknowledge(allocation,"BARANGAY","1","FUTURE",datetime.now(MANILA).date()+timedelta(days=1),"Officer",admin)
        db.session.rollback()
        FinanceService.acknowledge(allocation,"BARANGAY","10","DUP",datetime.now(MANILA).date(),"Officer",admin)
        db.session.commit()
        with pytest.raises(ValueError):
            FinanceService.acknowledge(allocation,"BARANGAY","10","DUP",datetime.now(MANILA).date(),"Officer",admin)
        db.session.rollback()


def test_finance_routes_and_client_ownership(app, client):
    with app.app_context():
        payment, office, admin = make_payment("100.00")
        pid = payment.id
        office_id = office.id
    sign_in(client,"admin@demo.epacedula.ph","AdminDemo2026!")
    assert client.get("/admin/finance").status_code == 200
    assert client.get(f"/admin/finance/payments/{pid}").status_code == 200
    response = client.post(f"/admin/finance/payments/{pid}", data={"action":"allocate", "collecting_office_id":office_id,"tax_amount":"100.00","national_amount":"0.00"})
    assert response.status_code == 302
    response = client.post(f"/admin/finance/payments/{pid}", data={"action":"acknowledge","recipient":"BARANGAY","amount":"50.00","reference":"ACK-PAGE","received_on":datetime.now(MANILA).date().isoformat(),"received_by":"Barangay treasury"})
    assert response.status_code == 302
    assert b"Received" in client.get(f"/admin/finance/payments/{pid}").data
    client.post("/auth/logout")
    sign_in(client,"client@demo.epacedula.ph","ClientDemo2026!")
    assert client.get("/admin/finance").status_code == 403
    assert client.post(f"/admin/finance/payments/{pid}",data={"action":"allocate"}).status_code == 403
    assert client.get(f"/client/payments/{pid}/distribution").status_code == 200
    assert b"ACK-PAGE" in client.get(f"/client/payments/{pid}/distribution").data
    assert client.get("/client/payments").status_code == 200
    with app.app_context():
        db.session.get(Payment, pid).application.client.user_id = User.query.filter_by(email="officer@demo.epacedula.ph").one().id
        db.session.commit()
    with app.app_context():
        assert client.get(f"/client/payments/{pid}/distribution").status_code == 404


def test_ranking_ties_empty_and_manila_month_boundaries(app):
    with app.app_context():
        resident, _ = users()
        for barangay, timestamp in [("Tigman",datetime(2025,12,31,15,59,tzinfo=timezone.utc)),("Poblacion",datetime(2025,12,31,16,0,tzinfo=timezone.utc)),("Tigman",datetime(2026,1,10,tzinfo=timezone.utc))]:
            db.session.add(CedulaApplication(client=resident.client_profile, office=MunicipalOffice.query.filter_by(barangay=barangay).one(),
                reference_number=uuid.uuid4().hex, status="SUBMITTED", purpose="Ranking", submitted_at=timestamp))
        db.session.commit()
        ranking = ReportService.monthly_request_ranking(2026)
        assert ranking["months"][0]["leaders"] == ["Poblacion", "Tigman"]
        assert ranking["months"][0]["highest"] == 1 and ranking["months"][0]["total"] == 2
        assert ranking["months"][2]["leaders"] == []
        assert ReportService.monthly_request_ranking(2025)["months"][11]["leaders"] == ["Tigman"]


def test_concurrent_acknowledgment_rejects_stale_balance(app):
    from app.models import PaymentAllocation
    from sqlalchemy.orm.exc import StaleDataError
    with app.app_context():
        payment, office, admin = make_payment("100.00")
        allocation = FinanceService.allocate(payment, office, "100", "0", "", admin)
        db.session.commit()
        allocation_id = allocation.id
        # First administrator has already loaded this allocation and its balance.
        assert FinanceService.shares(allocation)[0]["balance"] == Decimal("50")
        with app.app_context():
            second = db.session.get(PaymentAllocation, allocation_id)
            FinanceService.acknowledge(second, "BARANGAY", "40", "CONCURRENT-A", datetime.now(MANILA).date(), "Treasury", users()[1])
            db.session.commit()
        # A second stale receipt would exceed the 50-peso share; the version check blocks it.
        with pytest.raises(StaleDataError):
            FinanceService.acknowledge(allocation, "BARANGAY", "40", "CONCURRENT-B", datetime.now(MANILA).date(), "Treasury", admin)
        db.session.rollback()
        db.session.expire_all()
        assert FinanceService.shares(db.session.get(PaymentAllocation, allocation_id))[0]["balance"] == Decimal("10")


def test_support_older_history_and_disabled_account(app, login_admin):
    from app.models import SupportConversation
    with app.app_context():
        resident, admin = users()
        uid = resident.id
        thread = SupportConversation(user_id=uid)
        db.session.add(thread)
        db.session.flush()
        for i in range(105):
            db.session.add(SupportMessage(conversation=thread, sender_id=uid, from_admin=False, body=f"History {i}", client_token=str(uuid.uuid4())))
        db.session.commit()
    recent = login_admin.get(f"/support/threads/{uid}").json
    assert len(recent["messages"]) == 100 and recent["more"]
    older = login_admin.get(f"/support/threads/{uid}?before={recent['messages'][0]['id']}").json
    assert len(older["messages"]) == 5 and not older["more"]
    with app.app_context():
        db.session.get(User,uid).is_active = False
        db.session.commit()
    with app.app_context():
        assert login_admin.post(f"/support/threads/{uid}/messages",json={"body":"hello","token":str(uuid.uuid4())}).status_code == 409
