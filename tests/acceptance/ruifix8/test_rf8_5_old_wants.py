"""RUIFIX8 item 5 - a request made before RUIFIX7 has a virtual client without the soft wants, move-in day and stay.
Default (spec): renter.migrate() - run at every start and by every renter screen - fills them from the request's own
fields, once, without the renter editing anything. Both matching paths then see them: the lead criteria
(match.request_criteria) and the broker ranking (matching.responder_candidates).  Meaning only (G10)."""
import datetime as dt
import sqlite3

import rf8_harness  # noqa: F401
from mc_harness import UID, fresh_db, listing  # noqa: F401

NOW = dt.datetime(2026, 11, 10, 9, 0).timestamp()
TEXT = "Need 2 bedrooms in Son Tra under 15m, with a swimming pool, sea view, move in 2026-12-01, stay 12 months"


def _old_request(text=TEXT, tg=70081):
    from core import config
    from renter import renter_rules
    from db import renter
    rid = renter.create_request(tg, "Lan", renter_rules.read_request(text, NOW)["parsed"], text,
                                language="en", now=NOW)
    conn = sqlite3.connect(config.DB_PATH)        # the row as RUIFIX7 found it on main
    conn.execute("UPDATE clients SET want_amenities='[]', want_views='[]', want_lease_type=NULL, needs_foreigner_ok=0,"
                 " needs_ev=0, lease_months=NULL, move_in_date=NULL WHERE id=?", (renter.VIRTUAL_CLIENT_PREFIX + rid,))
    conn.commit()
    conn.close()
    return rid


def _criteria(rid):
    from db import match, renter
    return match.request_criteria({"client_id": renter.VIRTUAL_CLIENT_PREFIX + rid})


def test_5_harness_old_row_has_no_wants(fresh_db):
    rid = _old_request()
    c = _criteria(rid)
    assert not (c.get("want_amenities") or []) and c.get("lease_months") is None, c


def test_5a_start_fills_the_old_wants(fresh_db):
    from db import renter
    rid = _old_request()
    renter.migrate()
    c = _criteria(rid)
    assert "pool" in (c.get("want_amenities") or []), c
    assert "sea" in (c.get("want_views") or []), c
    assert c.get("move_in_date") == "2026-12-01", c
    assert c.get("lease_months") == 12, c


def test_5b_broker_ranking_sees_the_old_pool_want(fresh_db):
    import db.matching as matching
    from db import renter
    plain = listing(photos=5)
    pool = listing(photos=3, amenities=["pool"])
    rid = _old_request("Need 2 bedrooms in Son Tra under 15m, with a swimming pool")
    renter.migrate()
    ids = [i["listing"]["id"] for i in matching.responder_candidates(UID, _criteria(rid), now=NOW)["items"]]
    assert ids.index(pool) < ids.index(plain), ids


def test_5c_guard_twice_is_the_same_and_no_wants_stays_empty(fresh_db):
    from db import renter
    rid = _old_request()
    bare = _old_request("Need 2 bedrooms in Son Tra under 15m", tg=70082)
    renter.migrate()
    once = _criteria(rid)
    renter.migrate()
    assert _criteria(rid) == once
    c = _criteria(bare)
    assert not (c.get("want_amenities") or []) and not (c.get("want_views") or []), c


# ---- gate 1 (11/11): the fill runs once, not on every screen; "chosen" requests are open too -----------------------

def _count_reader(monkeypatch):
    from broker_clients import client_request
    from renter import renter_rules
    calls = {"n": 0}
    for mod, name in ((client_request, "parse_client_request"), (renter_rules, "read_request")):
        real = getattr(mod, name)

        def counted(*a, _real=real, **k):
            calls["n"] += 1
            return _real(*a, **k)
        monkeypatch.setattr(mod, name, counted)
    return calls


def test_5d_second_migrate_reads_no_request_text_again(fresh_db, monkeypatch):
    from db import renter
    _old_request()
    _old_request("Need 2 bedrooms in Son Tra under 15m", tg=70083)          # open, no soft want at all
    _old_request("Need 1 bedroom in Hai Chau under 9m", tg=70084)
    renter.migrate()
    calls = _count_reader(monkeypatch)
    renter.migrate()
    renter.migrate()
    assert calls["n"] == 0, f"migrate re-reads request texts on every call ({calls['n']} reads in 2 calls)"


def test_5e_chosen_request_is_filled_too(fresh_db):
    from core import config
    from db import renter
    rid = _old_request()
    conn = sqlite3.connect(config.DB_PATH)
    conn.execute("UPDATE renter_requests SET status='chosen' WHERE id=?", (rid,))
    conn.commit()
    conn.close()
    renter.migrate()
    c = _criteria(rid)
    assert "pool" in (c.get("want_amenities") or []) and c.get("lease_months") == 12, c
