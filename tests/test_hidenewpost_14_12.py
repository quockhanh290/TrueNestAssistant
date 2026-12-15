"""HIDENEWPOST (Khanh 14/12): AVAIL_NEW_POST_DAYS is gone from the admin settings (no code reads it since AVAILFWD).
A leftover row with that key in the settings table must not break describe(), reset() or the other keys.
Run: python -m pytest tests/test_hidenewpost_14_12.py -q --timeout=120
"""
import os
import sqlite3
import sys
from contextlib import closing

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import config  # noqa: E402
from db import settings  # noqa: E402
from db.settings import SettingError  # noqa: E402

KEY = "AVAIL_NEW_POST_DAYS"
ADMIN = 777


@pytest.fixture(autouse=True)
def _db(monkeypatch, tmp_path):
    import db
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "s.db"))
    db.init_db()
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == ADMIN)
    settings._cache.clear()
    yield
    settings._cache.clear()


def _old_row(path):
    with closing(sqlite3.connect(path)) as conn:
        conn.execute("INSERT OR REPLACE INTO settings (key, value, updated_at, updated_by) VALUES (?, ?, 0, 1)", (KEY, "9"))
        conn.commit()
    settings._cache.clear()


def test_key_not_listed_anywhere():
    assert KEY not in settings.REGISTRY
    assert KEY not in settings.AVAIL_KEYS
    assert KEY not in settings.MENU_OF
    assert KEY not in [i["key"] for i in settings.describe()]
    assert "AVAIL_ENABLED" in [i["key"] for i in settings.describe() if i["menu"] == "avail"]


def test_admin_api_list_has_no_key():
    from webapp import api_admin
    src = open(api_admin.__file__, encoding="utf-8").read()
    assert KEY not in src


def test_old_db_row_does_not_break_describe_or_other_keys():
    _old_row(config.DB_PATH)
    keys = [i["key"] for i in settings.describe()]
    assert KEY not in keys and "AVAIL_HIDE_DAYS" in keys
    assert settings.set("AVAIL_HIDE_DAYS", 30, ADMIN)["new"] == 30
    assert settings.reset("AVAIL_HIDE_DAYS", ADMIN)["changed"] is True
    assert KEY not in [i["key"] for i in settings.describe()]


def test_reset_or_get_of_removed_key_is_a_clean_refusal():
    _old_row(config.DB_PATH)
    for call in (lambda: settings.get(KEY), lambda: settings.reset(KEY, ADMIN), lambda: settings.set(KEY, 5, ADMIN)):
        with pytest.raises(SettingError) as e:
            call()
        assert "unknown_key" in str(e.value)
