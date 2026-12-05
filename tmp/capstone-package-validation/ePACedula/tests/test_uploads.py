from io import BytesIO

import pytest
from werkzeug.datastructures import FileStorage

from app.extensions import db
from app.models import CedulaApplication, UploadedDocument, User
from app.services import UploadService


def test_upload_signature_validation_and_private_metadata(app):
    with app.app_context():
        application = CedulaApplication.query.first()
        user = User.query.filter_by(email="client@demo.epacedula.ph").one()
        fake = FileStorage(stream=BytesIO(b"not really a PDF"), filename="evidence.pdf", content_type="application/pdf")
        with pytest.raises(ValueError):
            UploadService.save(fake, application, "SUPPORTING_RECORD", user)

        valid = FileStorage(stream=BytesIO(b"%PDF-1.4\n%demo\n"), filename="../sample evidence.pdf", content_type="application/pdf")
        document = UploadService.save(valid, application, "SUPPORTING_RECORD", user)
        db.session.commit()
        assert UploadedDocument.query.count() == 1
        assert document.original_filename == "sample_evidence.pdf"
        assert "sample" not in document.storage_key
        assert document.checksum_sha256
