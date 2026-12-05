from pathlib import Path
import sys
from datetime import datetime, timezone
from decimal import Decimal
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import TestingConfig
qa = Path('tmp/support-finance-qa').resolve()
qa.mkdir(exist_ok=True)
TestingConfig.SQLALCHEMY_DATABASE_URI = 'sqlite:///' + (qa/'qa.db').as_posix()
TestingConfig.SERVER_NAME = None
TestingConfig.WTF_CSRF_ENABLED = True
TestingConfig.RATELIMIT_ENABLED = False
from app import create_app
from app.extensions import db
from app.models import User, MunicipalOffice, CedulaApplication, Payment, utcnow
from seed import seed_database
app = create_app('testing')
app.config.update(TESTING=False, TEMPLATES_AUTO_RELOAD=True, BASE_URL='http://127.0.0.1:5002')
with app.app_context():
    db.create_all()
    seed_database()
    if not Payment.query.filter_by(transaction_reference='BROWSER-001').first():
        resident = User.query.filter_by(email='client@demo.epacedula.ph').one()
        office = MunicipalOffice.query.filter_by(barangay='Poblacion').one()
        application = CedulaApplication(client=resident.client_profile, office=office, reference_number='BROWSER-REQ-001',
            purpose='Browser validation', status='APPROVED', assessed_amount=Decimal('100.00'), submitted_at=utcnow())
        db.session.add(Payment(application=application, transaction_reference='BROWSER-001', amount=Decimal('100.00'), status='CONFIRMED', confirmed_at=utcnow()))
        db.session.commit()
app.run(host='127.0.0.1',port=5002,debug=False,use_reloader=False,threaded=True)
