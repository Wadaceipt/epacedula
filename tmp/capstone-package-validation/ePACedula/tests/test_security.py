from app.models import AuditLog, User

from conftest import sign_in


def test_public_security_headers_and_service_identity(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "Content-Security-Policy" in response.headers
    assert b"Aborlan, Palawan" in response.data
    assert b"prototype" not in response.data.lower()


def test_client_cannot_open_municipal_or_admin_portals(login_client):
    assert login_client.get("/municipal/dashboard").status_code == 403
    assert login_client.get("/admin/users").status_code == 403


def test_failed_login_is_audited(app, client):
    response = client.post("/auth/login", data={"email": "client@demo.epacedula.ph", "password": "WrongPassword123"})
    assert response.status_code == 401
    with app.app_context():
        user = User.query.filter_by(email="client@demo.epacedula.ph").one()
        assert user.failed_login_attempts == 1
        assert AuditLog.query.filter_by(action="LOGIN_FAILED", user_id=user.id).count() == 1


def test_admin_access_is_role_protected(client):
    sign_in(client, "officer@demo.epacedula.ph", "OfficerDemo2026!")
    assert client.get("/admin/settings").status_code == 403
    client.post("/auth/logout")
    sign_in(client, "admin@demo.epacedula.ph", "AdminDemo2026!")
    assert client.get("/admin/settings").status_code == 200
