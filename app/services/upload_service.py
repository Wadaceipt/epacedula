import hashlib
import secrets
from pathlib import Path

from flask import current_app
from werkzeug.utils import secure_filename

from app.extensions import db
from app.models import UploadedDocument
from app.services.audit_service import AuditService


class UploadService:
    ALLOWED = {
        "pdf": ("application/pdf", lambda b: b.startswith(b"%PDF-")),
        "png": ("image/png", lambda b: b.startswith(b"\x89PNG\r\n\x1a\n")),
        "jpg": ("image/jpeg", lambda b: b.startswith(b"\xff\xd8\xff")),
        "jpeg": ("image/jpeg", lambda b: b.startswith(b"\xff\xd8\xff")),
    }

    @classmethod
    def save(cls, file_storage, application, document_type, uploader):
        if not file_storage or not file_storage.filename:
            return None
        safe_name = secure_filename(file_storage.filename)
        extension = safe_name.rsplit(".", 1)[-1].lower() if "." in safe_name else ""
        if extension not in cls.ALLOWED:
            raise ValueError("Unsupported document type")
        payload = file_storage.read()
        if not payload or len(payload) > current_app.config["MAX_CONTENT_LENGTH"]:
            raise ValueError("The document is empty or exceeds the upload limit")
        expected_mime, signature_check = cls.ALLOWED[extension]
        if not signature_check(payload):
            raise ValueError("File contents do not match the selected file type")
        storage_key = f"{secrets.token_hex(18)}.{extension}"
        destination = Path(current_app.config["UPLOAD_FOLDER"]) / storage_key
        destination.write_bytes(payload)
        item = UploadedDocument(
            application=application,
            document_type=document_type or "SUPPORTING_RECORD",
            original_filename=safe_name,
            storage_key=storage_key,
            mime_type=expected_mime,
            size_bytes=len(payload),
            checksum_sha256=hashlib.sha256(payload).hexdigest(),
            uploaded_by_id=uploader.id,
        )
        db.session.add(item)
        AuditService.record("DOCUMENT_UPLOADED", "documents", application, {"type": item.document_type, "size": item.size_bytes})
        return item
