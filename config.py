import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _database_url() -> str:
    value = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'instance' / 'epacedula.db'}")
    if value.startswith("postgres://"):
        value = value.replace("postgres://", "postgresql://", 1)
    return value


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-only-change-me")
    # Retained for migration of legacy token records from earlier versions.
    # Current certificates are verified by their printed serial number.
    TOKEN_ENCRYPTION_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "dev-only-document-token-key")
    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 5 * 1024 * 1024))
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    PERMANENT_SESSION_LIFETIME = timedelta(minutes=int(os.getenv("SESSION_TIMEOUT_MINUTES", "30")))
    WTF_CSRF_TIME_LIMIT = 3600
    RATELIMIT_STORAGE_URI = os.getenv("RATELIMIT_STORAGE_URI", "memory://")
    BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:5000")
    APP_NAME = "ePACedula"
    DOCUMENT_STORAGE = os.getenv("DOCUMENT_STORAGE", "generated")


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SERVER_NAME = "localhost"


class ProductionConfig(Config):
    SESSION_COOKIE_SECURE = True

    @classmethod
    def validate(cls):
        if cls.SECRET_KEY == "dev-only-change-me":
            raise RuntimeError("SECRET_KEY must be configured in production")
        if cls.TOKEN_ENCRYPTION_KEY == "dev-only-document-token-key":
            raise RuntimeError("TOKEN_ENCRYPTION_KEY must be configured in production")
        if cls.TOKEN_ENCRYPTION_KEY == cls.SECRET_KEY:
            raise RuntimeError("TOKEN_ENCRYPTION_KEY must be different from SECRET_KEY")


CONFIGS = {"development": Config, "testing": TestingConfig, "production": ProductionConfig}
