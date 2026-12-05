from app.models import CedulaRecord, VerificationLog


def test_serial_verification_logs_activity(app, client):
    with app.app_context():
        record = CedulaRecord.query.first()
        reference = record.reference_number

    response = client.post("/verifier", data={"lookup_value": reference})
    assert response.status_code == 200
    assert b"Valid" in response.data

    response = client.post("/verifier", data={"lookup_value": "PAL-2026-999999"})
    assert response.status_code == 200
    assert b"Not Found" in response.data
    with app.app_context():
        assert VerificationLog.query.count() == 2
        assert {item.lookup_type for item in VerificationLog.query.all()} == {"SERIAL"}


def test_verification_api_reveals_minimum_information(app, client):
    with app.app_context():
        reference = CedulaRecord.query.first().reference_number
    response = client.post("/api/v1/verification", json={"value": reference})
    assert response.status_code == 200
    data = response.get_json()
    assert data["result"] == "VALID"
    assert set(data["record"]) == {"reference_number", "issue_date", "valid_until", "issuing_office", "status", "holder"}
    assert "mobile_number" not in data["record"]


def test_token_routes_and_non_serial_api_values_are_not_accepted(app, client):
    assert client.get("/verify/legacy-token-value").status_code == 404
    response = client.post("/api/v1/verification", json={"value": "legacy-token-value"})
    assert response.status_code == 400
