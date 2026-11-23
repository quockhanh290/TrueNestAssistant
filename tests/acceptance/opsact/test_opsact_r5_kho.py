"""OPSACT turn 5: a hidden home (hide_listing, status expired) leaves /api/kho and its old link shows no data.
Spec: .coord/opsact/spec-5.md section 3. Calls kho_public.list_stock / get_entry (the code behind GET /api/kho and
GET /api/kho/<id>; /kho/<id> is only a shell that loads the latter) against the temp DB of the r5 world."""
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_KHO = os.path.join(_HERE, "..", "kho_public")
for _p in (_KHO,):
    if _p not in sys.path:
        sys.path.append(_p)

from opsact_r5_harness import ADMIN, BROKER, need5, r5  # noqa: F401,E402
import json  # noqa: E402
import sqlite3  # noqa: E402
import time  # noqa: E402
from contextlib import closing  # noqa: E402

from kho_public_harness import good_parsed  # noqa: E402

import webapp.server  # noqa: F401,E402  (puts webapp/ on sys.path)
import kho_public  # noqa: E402

SECRETS = ("Secret Tower", "0909999999", "12 Bach Dang", "12000000")


@pytest.fixture
def kho(r5, monkeypatch):
    monkeypatch.setattr(kho_public, "DB_PATH", r5.w.path)
    kho_public.reset()
    yield r5
    kho_public.reset()


def _ids(path):
    kho_public.reset()
    body, status = kho_public.list_stock({}, "1.1.1.1", path=path)
    assert status == 200
    return [i["id"] for i in body["items"]]


def _entry(path, entry_id):
    kho_public.reset()
    return kho_public.get_entry(entry_id, {}, "1.1.1.2", path=path)


def _no_leak(body):
    text = repr(body)
    for s in SECRETS:
        assert s not in text, f"old link leaked {s!r}: {body}"


def _add(path, lid, broker, photos=6):
    """One card-eligible home under the KHO-RULE card bar (db.public_stock.card_eligible: >=5 distinct web_url
    photos, quality above the floor, no critical field missing). The kho_public harness add() stores photos with
    no web_url, so since KHO-RULE turn 1 its homes never reach the card; this seed builds its own rows."""
    entries = [{"id": f"p{lid}_{i}", "telegram_file_id": f"f{lid}_{i}", "web_url": f"/media/{lid}_{i}.jpg"}
               for i in range(photos)]
    now = time.time()
    with closing(sqlite3.connect(path)) as conn:
        conn.execute(
            "INSERT INTO tg_listings(id, broker_id, raw_text, photos, parsed, status, created_at, updated_at,"
            " photo_hashes) VALUES (?,?,?,?,?,?,?,?,?)",
            (lid, broker, "raw post 0909999999", json.dumps(entries),
             json.dumps(good_parsed(), ensure_ascii=False), "submitted", now, now, "{}"))
        conn.commit()
    return lid


def _seed(kho):
    lid = "kho5" + os.urandom(3).hex()
    _add(kho.w.path, lid, BROKER)
    assert lid in _ids(kho.w.path), "seeding: submitted home must be on /api/kho"
    return lid


def test_hide_listing_removes_home_from_api_kho(kho):
    hide = need5("account.ops_signals_data", "hide_listing")
    lid = _seed(kho)
    res = hide(lid, "submitted", ADMIN, now=kho.w.t, path=kho.w.path)
    assert res["ok"] and res["kind"] == "ok"
    assert kho.status(lid) == "expired"
    assert lid not in _ids(kho.w.path)


def test_hide_listing_old_link_shows_no_data(kho):
    hide = need5("account.ops_signals_data", "hide_listing")
    lid = _seed(kho)
    entry_id = _ids(kho.w.path)[0]
    assert _entry(kho.w.path, entry_id)[1] == 200
    assert hide(lid, "submitted", ADMIN, now=kho.w.t, path=kho.w.path)["ok"]
    body, status = _entry(kho.w.path, entry_id)
    assert status == 404, (status, body)
    _no_leak(body)


def test_control_status_expired_by_sql(kho):
    """Bypasses hide_listing: runs on today's code. Measures what the kho does with an expired home."""
    lid = _seed(kho)
    entry_id = _ids(kho.w.path)[0]
    kho.w.sql("UPDATE tg_listings SET status='expired' WHERE id=?", (lid,))
    assert lid not in _ids(kho.w.path)
    body, status = _entry(kho.w.path, entry_id)
    assert status == 404, (status, body)
    _no_leak(body)
