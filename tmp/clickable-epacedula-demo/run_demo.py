from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app
from app.extensions import limiter

app = create_app()
# This server binds to localhost and uses only the isolated fictional demo DB.
# Allow role switching during the in-person walkthrough without lockout friction.
limiter.enabled = False

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)
