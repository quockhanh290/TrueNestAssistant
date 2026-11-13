"""Second process for the ADMINCFG cross-process tests. Not a test file.

    python _child.py set|get|broadcast KEY VALUE_JSON

BOT_DB_PATH and ADMIN_TELEGRAM_ID come from the environment the test passes (a temp DB, never broker_bot.db).
Prints one JSON line.
"""
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
assert "broker_bot.db" not in os.environ.get("BOT_DB_PATH", "broker_bot.db"), "refusing to run without a temp DB"

from core import config  # noqa: E402

action, key, raw = sys.argv[1], sys.argv[2], sys.argv[3]
from db import settings  # noqa: E402

if action == "set":
    res = settings.set(key, json.loads(raw), config.ADMIN_TELEGRAM_ID, source="bot")
    print(json.dumps({"changed": res.get("changed"), "new": res.get("new")}))
elif action == "get":
    print(json.dumps({"value": settings.get(key)}))
else:
    raise SystemExit("unknown action " + action)
