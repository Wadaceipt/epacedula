from pathlib import Path
from datetime import datetime
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from config import TestingConfig
qa=Path('tmp/capstone_qa').resolve();qa.mkdir(exist_ok=True)
TestingConfig.SQLALCHEMY_DATABASE_URI='sqlite:///'+(qa/'qa.db').as_posix()
TestingConfig.SERVER_NAME=None
TestingConfig.WTF_CSRF_ENABLED=True
TestingConfig.RATELIMIT_ENABLED=False
from app import create_app
from app.extensions import db
from app.models import User,Role,MunicipalOffice,CedulaApplication
from seed import seed_database
app=create_app('testing')
app.config.update(TESTING=False,TEMPLATES_AUTO_RELOAD=True,BASE_URL='http://127.0.0.1:5001',UPLOAD_FOLDER=str(qa/'uploads'),RATELIMIT_ENABLED=False)
with app.app_context():
    db.create_all();seed_database()
    role=Role.query.filter_by(code='OFFICER').one()
    for b,email in [('Poblacion','poblacion.qa@example.com'),('Apurawan','apurawan.qa@example.com')]:
        if not User.query.filter_by(email=email).first():
            u=User(email=email,first_name=b,last_name='Staff',office=MunicipalOffice.query.filter_by(barangay=b).one(),roles=[role]);u.set_password('StaffTesting2026!');db.session.add(u)
    if not CedulaApplication.query.filter_by(reference_number='QA-VIEW-000').first():
        profile=User.query.filter_by(email='client@demo.epacedula.ph').one().client_profile
        offices=MunicipalOffice.query.filter(MunicipalOffice.barangay.isnot(None)).all()
        for i in range(38):
            db.session.add(CedulaApplication(client=profile,office=offices[i%len(offices)],reference_number=f'QA-VIEW-{i:03d}',
                purpose=f'Browser validation {i:03d}',status='SUBMITTED',submitted_at=datetime(2026,1+i%10,1),
                applicant_declaration=True,assessed_amount=5+i))
    db.session.commit()
app.run(host='127.0.0.1',port=5001,debug=False,use_reloader=False,threaded=True)
