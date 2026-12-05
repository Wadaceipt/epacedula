import pytest

from app import create_app
from app.extensions import db
from seed import seed_database


@pytest.fixture()
def app(tmp_path):
    application = create_app("testing")
    application.config.update(UPLOAD_FOLDER=str(tmp_path / "uploads"), BASE_URL="http://localhost")
    (tmp_path / "uploads").mkdir()
    with application.app_context():
        db.create_all()
        seed_database()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def sign_in(client, email, password):
    return client.post("/auth/login", data={"email": email, "password": password}, follow_redirects=True)


@pytest.fixture()
def login_client(client):
    sign_in(client, "client@demo.epacedula.ph", "ClientDemo2026!")
    return client


@pytest.fixture()
def login_officer(client):
    sign_in(client, "officer@demo.epacedula.ph", "OfficerDemo2026!")
    return client


@pytest.fixture()
def login_admin(client):
    sign_in(client, "admin@demo.epacedula.ph", "AdminDemo2026!")
    return client
