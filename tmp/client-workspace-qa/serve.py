from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import TestingConfig

TestingConfig.SQLALCHEMY_DATABASE_URI = 'sqlite:///' + (Path(__file__).resolve().parent / 'qa.db').as_posix()
TestingConfig.SERVER_NAME = None
TestingConfig.WTF_CSRF_ENABLED = True
TestingConfig.RATELIMIT_ENABLED = False
from app import create_app
from app.extensions import db
from seed import seed_database, seed_barangay_demo_users

app = create_app('testing')
app.config.update(TESTING=False, TEMPLATES_AUTO_RELOAD=True, BASE_URL='http://127.0.0.1:5006')
with app.app_context():
    db.create_all()
    seed_database()
    seed_barangay_demo_users()
    db.session.commit()
app.run(host='127.0.0.1', port=5006, debug=False, use_reloader=False, threaded=True)
