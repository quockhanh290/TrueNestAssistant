"""HUBPERF (15/11/2026): GET /api/renter/me must answer the same JSON with far less work.

Golden file golden_hub.json was written from the code BEFORE the speed change (commit b8b6a11c), by running this file
with HUBPERF_WRITE_GOLDEN=1. It must never be regenerated to make a red test green: a difference is a behaviour change.

Worlds come from the RENTERUI5 harness (temporary SQLite file, fixed clock 3/11/2026 08:00 Vietnam time, real threaded
HTTP server, brokers Linh/Tuan). Random values (request ids, opaque codes, photo-link signatures) are replaced by names
derived from the database, so the comparison covers every other byte of the JSON.

Work ceilings (fixed before the change, measured on the same world): one GET /api/renter/me builds the offer list
(renter_offers._broker_rows) exactly once, runs the renter DDL (db.renter.migrate, seen by an SQLite trace) not at all on an already migrated
database (unchanged schema), and opens at most MAX_CONNECTS database connections.
"""
import base64
import json
import os
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_R5 = str(_HERE.parent / "renterui5")
if _R5 not in sys.path:
    sys.path.insert(0, _R5)

from rui5_harness import L, RENTER_TG, T, answer, after, booked, end_closed, me_ok, prod, HOUR  # noqa: E402
from rui5_harness import app, rw  # noqa: E402,F401  (fixtures)

GOLDEN = _HERE / "golden_hub.json"
MAX_CONNECTS = 3           # real SQLite opens; before the change: 56 per call on a live request with offers (copy of prod DB)
TGPHOTO = re.compile(r"/api/renter/tgphoto/([A-Za-z0-9_-]+)\.([0-9a-f]{64})")


def _names(rw):
    with closing(sqlite3.connect(rw.path)) as conn:
        rids = [r[0] for r in conn.execute("SELECT id FROM renter_requests ORDER BY created_at, rowid")]
        listings = [r[0] for r in conn.execute("SELECT id FROM tg_listings ORDER BY rowid")]
        codes = conn.execute("SELECT request_id, kind, target, code FROM renter_offer_codes").fetchall()
    out = {rid: f"RID{i}" for i, rid in enumerate(rids)}
    out.update({str(lid): f"LST{i}" for i, lid in enumerate(listings) if len(str(lid)) >= 6})
    for request_id, kind, target, code in codes:
        out[code] = f"CODE[{out.get(request_id, request_id)}:{kind}:{out.get(str(target), target)}]"
    return out


def normalize(rw, body):
    names = _names(rw)
    text = json.dumps(body, ensure_ascii=False, sort_keys=True)

    def photo(match):
        raw = match.group(1)
        payload = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
        payload["r"] = names.get(payload.get("r"), payload.get("r"))
        return "/api/renter/tgphoto/" + json.dumps(payload, sort_keys=True).replace('"', "'")

    text = TGPHOTO.sub(photo, text)
    for real in sorted(names, key=len, reverse=True):
        text = text.replace(real, names[real])
    out = json.loads(text)
    kept = ((out.get("privacy") or {}).get("kept") or {}) if isinstance(out, dict) else {}
    if kept.get("homes"):
        # renter_kept orders ties by listing id, a random string: the order differs between two fresh worlds.
        kept["homes"] = sorted(kept["homes"], key=lambda h: json.dumps(h, sort_keys=True, ensure_ascii=False))
    return out


def _states(app, rw):
    """Every hub state the renter meets on one request, then a second request after it ended."""
    out = {}
    s = booked(app, rw, uids=(L, T))
    out["booked_upcoming"] = normalize(rw, me_ok(app))
    after(s, HOUR + 60)
    out["debrief_due"] = normalize(rw, me_ok(app))
    answer(app, s, ["liked", "liked"])          # same verdict: the page order of ties is random
    out["debrief_answered"] = normalize(rw, me_ok(app))
    status, body = app.call("GET", "/api/renter/me?request=" + s.rid, uid=RENTER_TG)
    assert status == 200, (status, body)
    out["chosen_by_param"] = normalize(rw, body)
    status, page = app.call("GET", "/api/renter/offers/" + s.rid, uid=RENTER_TG)
    assert status == 200, (status, page)
    free = [h for h in page["homes"] if not h["gone"] and not h["skipped"] and not h.get("in_shortlist")]
    assert free, "fixture: a live home outside the shortlist to skip"
    status, body = app.call("POST", "/api/renter/offers/" + s.rid + "/skip", uid=RENTER_TG, body={"key": free[0]["key"]})
    assert status == 200, (status, body)
    out["skipped_one"] = normalize(rw, me_ok(app))
    end_closed(rw, s.rid)
    out["ended_closed"] = normalize(rw, me_ok(app))
    rw.clock.t += 120
    rw.request()
    out["second_request"] = normalize(rw, me_ok(app))
    status, body = app.call("GET", "/api/renter/me", uid=RENTER_TG + 1)
    out["stranger"] = {"status": status, "body": normalize(rw, body)}
    return out


def test_hub_json_is_unchanged_in_every_state(app, rw):
    got = _states(app, rw)
    if os.environ.get("HUBPERF_DUMP"):
        pathlib.Path(os.environ["HUBPERF_DUMP"]).write_text(
            json.dumps(got, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    if os.environ.get("HUBPERF_WRITE_GOLDEN") == "1":
        GOLDEN.write_text(json.dumps(got, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        pytest.skip("golden written")
    want = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert set(got) == set(want)
    assert got["booked_upcoming"]["offers_card"], "fixture: the first state has a live offers card"
    assert got["debrief_answered"]["privacy"]["history"]["count"] > 0, "fixture: history is not empty"
    assert got["ended_closed"]["privacy"]["kept"]["homes"], "fixture: kept homes are shown after the end"
    for name in want:
        assert got[name] == want[name], name


# ---------------------------------------------------------------- work ceilings

class _Count:
    def __init__(self):
        self.connects = 0
        self.borrows = 0
        self.statements = 0
        self.broker_rows = 0
        self.scripts = 0


def _counted(monkeypatch):
    """Count connections opened by every module that took db.core.connect, offer-list builds and renter DDL runs."""
    core = prod("db.core")
    offers = prod("renter.renter_offers")
    count = _Count()
    real_connect = core.connect

    class Conn:
        def __init__(self, conn):
            object.__setattr__(self, "_c", conn)

        def __getattr__(self, name):
            return getattr(self._c, name)

        def __setattr__(self, name, value):
            setattr(self._c, name, value)

        def __enter__(self):
            self._c.__enter__()
            return self

        def __exit__(self, *exc):
            return self._c.__exit__(*exc)

    def connect(path=None):
        count.borrows += 1
        return Conn(real_connect(path))

    real_open = sqlite3.connect

    def trace(sql):
        count.statements += 1
        if "CREATE TABLE IF NOT EXISTS renter_requests" in sql:   # first statement of the renter DDL script
            count.scripts += 1

    def sqlite_open(*args, **kwargs):
        count.connects += 1                      # a real new SQLite connection (schema parsed again)
        conn = real_open(*args, **kwargs)
        conn.set_trace_callback(trace)
        return conn

    monkeypatch.setattr(sqlite3, "connect", sqlite_open)

    for mod in list(sys.modules.values()):
        if mod is not None and getattr(mod, "connect", None) is real_connect:
            monkeypatch.setattr(mod, "connect", connect)
    real_rows = offers._broker_rows

    def broker_rows(*args, **kwargs):
        count.broker_rows += 1
        return real_rows(*args, **kwargs)

    monkeypatch.setattr(offers, "_broker_rows", broker_rows)
    return count


def _hub(rw, request_id=None):
    rw.bind()
    hub = prod("renter.renter_hub")
    return hub.hub_state(RENTER_TG, rw.clock.t, request_id=request_id, first_name="Hoa", photo_token="tok")


def test_one_hub_call_builds_offers_once_and_reuses_connections(app, rw, monkeypatch):
    s = booked(app, rw, uids=(L, T))
    assert _hub(rw)["offers_card"], "fixture: live offers"
    count = _counted(monkeypatch)
    body = _hub(rw)
    assert body["offers_card"] and body["rows"][0]["count"], "control: offers counted"
    assert count.broker_rows == 1, f"offer list built {count.broker_rows} times in one hub call"
    assert count.scripts == 0, f"renter DDL ran {count.scripts} times on an already migrated database"
    assert 0 < count.connects <= MAX_CONNECTS, f"{count.connects} connections opened in one hub call ({count.borrows} connect())"
    end_closed(rw, s.rid)
    count.connects = count.borrows = count.statements = count.broker_rows = count.scripts = 0
    assert _hub(rw)["request"]["ended"] is True
    assert count.scripts == 0 and 0 < count.connects <= MAX_CONNECTS, vars(count)


def test_migrate_still_runs_the_ddl_when_the_schema_changed(app, rw, monkeypatch):
    """The cheap skip must not hide a real schema change: a dropped renter column/table is rebuilt by the next call."""
    renter = prod("db.renter")
    renter.migrate()
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("DROP TABLE renter_page_seen")
        conn.commit()
    renter.migrate()
    with closing(sqlite3.connect(rw.path)) as conn:
        assert conn.execute("SELECT 1 FROM sqlite_master WHERE name='renter_page_seen'").fetchone(), \
            "migrate skipped the DDL after the schema changed"


def test_migrate_runs_the_ddl_on_a_new_database_file(app, rw, tmp_path):
    renter = prod("db.renter")
    core = prod("db.core")
    renter.migrate()
    fresh = str(tmp_path / "fresh.db")
    core.init_db(fresh)
    renter.migrate(fresh)
    with closing(sqlite3.connect(fresh)) as conn:
        assert conn.execute("SELECT 1 FROM sqlite_master WHERE name='renter_requests'").fetchone()
