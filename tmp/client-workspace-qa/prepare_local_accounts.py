"""Back up the local database and retain fingerprints for preservation checks."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root))
from app import create_app
from app.extensions import db


def snapshot(connection):
    result = {}
    tables = connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
    for (name,) in tables:
        safe_name = '"' + name.replace('"', '""') + '"'
        rows = connection.execute(f'SELECT * FROM {safe_name}').fetchall()
        result[name] = sorted(hashlib.sha256(json.dumps(row, default=str).encode()).hexdigest() for row in rows)
    return result


if __name__ == '__main__':
    with create_app().app_context():
        if db.engine.url.get_backend_name() != 'sqlite':
            raise RuntimeError('Expected the explicitly identified local SQLite database.')
        database = Path(db.engine.url.database).resolve()
        if database != (root / 'instance' / 'epacedula.db').resolve():
            raise RuntimeError('Unexpected database path.')
        backup = root / 'instance' / 'backups' / ('before-barangay-demo-users-' + datetime.now().strftime('%Y%m%d-%H%M%S') + '.sqlite3')
        backup.parent.mkdir(exist_ok=True)
        with sqlite3.connect(database) as source, sqlite3.connect(backup) as target:
            source.backup(target)
            baseline = snapshot(source)
        (Path(__file__).parent / 'local-before.json').write_text(json.dumps(baseline), encoding='utf-8')
        print('Backup:', backup)
        print('Existing users:', len(baseline['users']))
        (root / 'deliverables' / 'demo-credentials').mkdir(exist_ok=True)
