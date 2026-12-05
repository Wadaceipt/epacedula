from pathlib import Path
import sys, sqlite3
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from config import TestingConfig
target=Path(__file__).resolve().parent/'paper-qa.db'
source=ROOT/'tmp/support-finance-qa/qa.db'
if not target.exists():
    with sqlite3.connect(source) as original, sqlite3.connect(target) as copy:
        original.backup(copy)
        copy.execute("UPDATE support_messages SET body=CASE WHEN from_admin=1 THEN 'The municipality has acknowledged part of the payment. You can view the reference and remaining balance under Payments.' ELSE 'Good afternoon. May I ask about the remaining balance for my cedula payment?' END")
TestingConfig.SQLALCHEMY_DATABASE_URI='sqlite:///'+target.as_posix()
TestingConfig.SERVER_NAME=None
TestingConfig.WTF_CSRF_ENABLED=True
TestingConfig.RATELIMIT_ENABLED=False
from app import create_app
app=create_app('testing')
app.config.update(TESTING=False,TEMPLATES_AUTO_RELOAD=True)
app.run(host='127.0.0.1',port=5004,debug=False,use_reloader=False)
