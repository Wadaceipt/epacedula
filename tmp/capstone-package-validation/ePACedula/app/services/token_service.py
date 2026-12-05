import base64
import hashlib
import secrets
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken
from flask import current_app


class TokenService:
    @staticmethod
    def generate():
        return secrets.token_urlsafe(32)

    @staticmethod
    def digest(value):
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    @staticmethod
    def fingerprint(value):
        return hashlib.sha256(value.strip().upper().encode("utf-8")).hexdigest()

    @staticmethod
    def _fernet_for(secret):
        key = hashlib.sha256(secret.encode("utf-8")).digest()
        return Fernet(base64.urlsafe_b64encode(key))

    @classmethod
    def _fernet(cls):
        return cls._fernet_for(current_app.config["TOKEN_ENCRYPTION_KEY"])

    @classmethod
    def _legacy_fernet(cls):
        """Compatibility reader for tokens created before key separation."""
        return cls._fernet_for(current_app.config["SECRET_KEY"])

    @classmethod
    def encrypt(cls, token):
        return cls._fernet().encrypt(token.encode("utf-8")).decode("ascii")

    @classmethod
    def decrypt(cls, ciphertext):
        payload = ciphertext.encode("ascii")
        try:
            return cls._fernet().decrypt(payload).decode("utf-8")
        except InvalidToken:
            # Existing installations originally encrypted with SECRET_KEY.
            return cls._legacy_fernet().decrypt(payload).decode("utf-8")

    @classmethod
    def recover_or_rotate(cls, token_record):
        """Return the raw token and migrate/rotate unusable ciphertext safely.

        The hash is the source of truth for verification. If the former
        encryption key is no longer available, the only safe recovery is a new
        random token; any legacy token links then cease to verify.
        """
        try:
            payload = token_record.token_ciphertext.encode("ascii")
            raw_token = cls._fernet().decrypt(payload).decode("utf-8")
            return raw_token, False
        except (AttributeError, InvalidToken, ValueError, TypeError, UnicodeError):
            try:
                payload = token_record.token_ciphertext.encode("ascii")
                raw_token = cls._legacy_fernet().decrypt(payload).decode("utf-8")
            except (AttributeError, InvalidToken, ValueError, TypeError, UnicodeError):
                raw_token = cls.generate()

            token_record.token_hash = cls.digest(raw_token)
            token_record.token_ciphertext = cls.encrypt(raw_token)
            token_record.token_hint = raw_token[-8:]
            token_record.rotated_at = datetime.now(timezone.utc)
            return raw_token, True
