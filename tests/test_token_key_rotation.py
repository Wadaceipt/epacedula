from cryptography.fernet import InvalidToken

from app.extensions import db
from app.models import AuditLog, CedulaRecord
from app.services.token_service import TokenService


def test_session_secret_rotation_does_not_break_document_tokens(app):
    with app.app_context():
        raw_token = TokenService.generate()
        ciphertext = TokenService.encrypt(raw_token)
        app.config["SECRET_KEY"] = "a-new-session-secret-that-is-not-the-token-key"

        assert TokenService.decrypt(ciphertext) == raw_token


def test_pdf_download_does_not_depend_on_token_encryption(app, login_client):
    with app.app_context():
        record = CedulaRecord.query.first()
        record_id = record.id
        original_ciphertext = record.verification_token.token_ciphertext
        app.config["TOKEN_ENCRYPTION_KEY"] = "replacement-persistent-token-key"

    response = login_client.get(f"/client/cedulas/{record_id}/download")

    assert response.status_code == 200
    assert response.data.startswith(b"%PDF")
    with app.app_context():
        record = db.session.get(CedulaRecord, record_id)
        assert record.verification_token.token_ciphertext == original_ciphertext
        assert AuditLog.query.filter_by(action="VERIFICATION_TOKEN_ROTATED", target_id=str(record_id)).count() == 0


def test_direct_decrypt_still_rejects_unknown_ciphertext(app):
    with app.app_context():
        try:
            TokenService.decrypt("not-a-valid-fernet-token")
            assert False, "Unknown ciphertext must not decrypt"
        except (InvalidToken, ValueError):
            pass


def test_recovery_never_reactivates_a_disabled_token(app):
    with app.app_context():
        record = CedulaRecord.query.first()
        token_record = record.verification_token
        token_record.is_active = False
        app.config["TOKEN_ENCRYPTION_KEY"] = "another-replacement-token-key"

        _, rotated = TokenService.recover_or_rotate(token_record)

        assert rotated is True
        assert token_record.is_active is False
