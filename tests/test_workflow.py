from app.models import CedulaApplication, CedulaRecord, VerificationLog
from conftest import sign_in


def test_complete_client_to_verifier_workflow(app, client):
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    with app.app_context():
        from app.models import MunicipalOffice
        office_id = MunicipalOffice.query.filter_by(code="ABO-MTO").one().id

    response = client.post("/client/applications/new", data={
        "office_id": office_id,
        "purpose": "Full automated workflow test",
        "occupation": "Tester",
        "gross_receipts": "10000.00",
        "salaries": "0",
        "income_other": "0",
        "applicant_declaration": "y",
    })
    assert response.status_code == 302
    with app.app_context():
        application = CedulaApplication.query.filter_by(purpose="Full automated workflow test").one()
        application_id = application.id
        amount = str(application.assessed_amount)

    assert client.post(f"/client/applications/{application_id}/submit").status_code == 302
    client.post("/auth/logout")
    sign_in(client, "officer@demo.epacedula.ph", "OfficerDemo2026!")
    assert client.post(f"/municipal/applications/{application_id}/action", data={"action": "start_review", "notes": "Identity reviewed"}).status_code == 302
    assert client.post(f"/municipal/applications/{application_id}/action", data={"action": "for_payment", "notes": "Assessment ready"}).status_code == 302

    client.post("/auth/logout")
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    assert client.post(f"/client/applications/{application_id}/payment", data={"method": "OVER_THE_COUNTER", "amount": amount, "transaction_reference": "TEST-PAY-0001"}).status_code == 302

    client.post("/auth/logout")
    sign_in(client, "officer@demo.epacedula.ph", "OfficerDemo2026!")
    client.post(f"/municipal/applications/{application_id}/action", data={"action": "confirm_payment", "notes": "Receipt confirmed"})
    client.post(f"/municipal/applications/{application_id}/action", data={"action": "approve", "notes": "Approved after payment"})
    client.post(f"/municipal/applications/{application_id}/action", data={"action": "issue", "notes": "Issued"})

    with app.app_context():
        from app.extensions import db
        application = db.session.get(CedulaApplication, application_id)
        assert application.status == "ISSUED"
        assert application.cedula_record is not None
        record_id = application.cedula_record.id
        reference = application.cedula_record.reference_number

    client.post("/auth/logout")
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    pdf = client.get(f"/client/cedulas/{record_id}/download")
    assert pdf.status_code == 200
    assert pdf.data.startswith(b"%PDF")
    assert pdf.headers["Content-Type"].startswith("application/pdf")

    client.post("/auth/logout")
    result = client.post("/verifier", data={"lookup_value": reference})
    assert result.status_code == 200
    assert b"Valid" in result.data
    assert reference.encode() in result.data
    assert b"09170000000" not in result.data
    with app.app_context():
        assert VerificationLog.query.filter_by(result="VALID").count() >= 1


def test_invalid_transition_does_not_issue_document(app):
    with app.app_context():
        from app.models import MunicipalOffice, User
        from app.services import CedulaService
        client_user = User.query.filter_by(email="client@demo.epacedula.ph").one()
        officer = User.query.filter_by(email="officer@demo.epacedula.ph").one()
        office = MunicipalOffice.query.first()
        application = CedulaService.create_application(client_user.client_profile, office, {
            "purpose": "Invalid transition check", "applicant_declaration": True,
        })
        from app.extensions import db
        db.session.commit()
        try:
            CedulaService.issue(application, officer)
            assert False, "Draft application should not be issuable"
        except ValueError:
            db.session.rollback()
        assert CedulaRecord.query.filter_by(application_id=application.id).count() == 0
