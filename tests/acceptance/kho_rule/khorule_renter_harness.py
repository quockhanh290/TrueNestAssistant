"""KHO-RULE harness for the client bot: the real KHO/CB3 world (clock, fake bot, HTTP server). Spec 2.I, 2.J.

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
"""
import json
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

import pytest

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("kho", "khoreview", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from kho_harness import (  # noqa: E402,F401
    H, L, OFFERS, RENTER_TG, STOCK, T, app, ask, need, prod, responses, rw, stock_ok, walk_dicts,
)
from kho_harness import M as THIRD  # noqa: E402,F401
from khoreview_harness import H as hashed, good_parsed  # noqa: E402
from khorule_harness import LOW, PHOTOS_EACH  # noqa: E402

M = 1_000_000
INCOMPLETE = {"furnishing": None}


@pytest.fixture(autouse=True)
def no_ops_send(monkeypatch):
    from tgkit import admin_notify
    monkeypatch.setattr(admin_notify, "_try_post", lambda *a, **k: (False, "blocked in tests"))


def sql(rw, query, args=()):
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute(query, args)
        conn.commit()


def _photos(rw, lid):
    with closing(sqlite3.connect(rw.path)) as conn:
        return [conn.execute("SELECT photos FROM tg_listings WHERE id=?", (lid,)).fetchone()[0]]


def put(rw, uid, price, names=(), **over):
    """A live listing at the kho bar (unless `over` empties a field), made by the product create_listing."""
    made = rw.home(uid, int(price), 2, "Hải Châu")
    sql(rw, "UPDATE tg_listings SET parsed=? WHERE id=?",
        (json.dumps(good_parsed(price_vnd=int(price), **over), ensure_ascii=False), made))
    names = list(names) + ["own-%s-%d" % (made, i) for i in range(max(1, PHOTOS_EACH - len(names)))]
    urls = ["https://img.test/%s/%d.jpg" % (made.replace(":", "-"), i) for i in range(len(names))]
    kept = json.loads(next(iter(_photos(rw, made))) or "[]")
    for i, url in enumerate(urls):                           # visible on /kho (web_url) and in the bot (file id)
        if i < len(kept) and isinstance(kept[i], dict):
            kept[i]["web_url"] = url
        else:
            kept.append({"id": "kr%d" % i, "web_url": url})
    sql(rw, "UPDATE tg_listings SET photos=?, photo_hashes=? WHERE id=?",
        (json.dumps(kept), json.dumps({url: "%016x" % hashed(n) for url, n in zip(urls, names)}), made))
    if not set(over) & {"furnishing", "bedrooms", *LOW}:
        from db import public_stock
        assert public_stock.eligible(rw.db.get_listing(made)), "fixture must be up to the kho bar"
    return made


def only_photos(rw, lid, names):
    """Exactly these photos, visible on /kho and in the bot."""
    kept = json.loads(next(iter(_photos(rw, lid))))[:len(names)]
    urls = ["https://img.test/n/%s/%d.jpg" % (lid.replace(":", "-"), i) for i in range(len(names))]
    for i, url in enumerate(urls):
        if i < len(kept):
            kept[i]["web_url"] = url
        else:
            kept.append({"id": "kn%d" % i, "web_url": url})
    sql(rw, "UPDATE tg_listings SET photos=?, photo_hashes=? WHERE id=?",
        (json.dumps(kept), json.dumps({u: "%016x" % hashed(n) for u, n in zip(urls, names)}), lid))


def pair(rw, low=11 * M, high=12 * M, low_over=None, high_over=None):
    """One home of two brokers: L the dear copy, T the cheap one. Returns (dear, cheap)."""
    dear = put(rw, L, high, ["pair-1", "pair-2"], **(high_over or {}))
    cheap = put(rw, T, low, ["pair-1", "pair-2"], **(low_over or {}))
    return dear, cheap


def label(rw, a, b, value="same"):
    lo, hi = sorted((a, b))
    sql(rw, "INSERT INTO kho_review_labels(a_id, b_id, label, labeled_by, labeled_at, source) VALUES (?,?,?,?,?,?)",
        (lo, hi, value, 7101, time.time(), "rule"))


def aged(rw, lid, days):
    """Last confirmed `days` ago on the world's fixed clock (cb3 patches time.time)."""
    stamp = time.time() - days * 86400.0
    sql(rw, "UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=? WHERE id=?", (stamp, stamp, stamp, lid))


def age_ask(rw, lid, days=20, hidden=True):
    from db import kho_age
    aged(rw, lid, days)
    now = time.time()
    with closing(sqlite3.connect(rw.path)) as conn:
        kho_age.migrate(conn)
        broker = conn.execute("SELECT broker_id FROM tg_listings WHERE id=?", (lid,)).fetchone()[0]
        conn.execute("INSERT OR REPLACE INTO kho_age_asks(listing_id, broker_id, asked_at, reminded_at, hidden_at)"
                     " VALUES (?,?,?,?,?)", (lid, broker, now - 6 * 86400 if hidden else now - (days - 14) * 86400,
                                             now - 4 * 86400 if hidden else None,
                                             now - 86400 if hidden else None))
        conn.commit()


def hold(rw, *ids):
    from db import kho_age
    with closing(sqlite3.connect(rw.path)) as conn:
        kho_age.migrate(conn)
        conn.execute("INSERT INTO kho_age_holds(id, listing_ids, rented_ids, available_ids, created_at) VALUES (?,?,?,?,?)",
                     ("h_test", json.dumps(sorted(ids)), "[]", json.dumps(sorted(ids)), time.time()))
        conn.commit()


def ban(rw, broker):
    sql(rw, "INSERT INTO spam_strikes(broker_id, banned, created_at, updated_at) VALUES (?,1,?,?)",
        (broker, time.time(), time.time()))


def kho(rw):
    rw.bind()
    from db import public_stock
    return public_stock.public_stock(rw.path)


def offered(app, rid):
    status, body = app.call("GET", OFFERS + rid, uid=RENTER_TG)
    assert status == 200, (status, body)
    # OFFERBAL 07/12: one home = one shown copy; the other agents' copies sit nested in public.copies, not offered.
    nested = {id(c) for d in walk_dicts(body) if isinstance(d.get("copies"), list) for c in d["copies"]}
    return list({d["key"]: d for d in walk_dicts(body)
                 if "key" in d and "price_vnd" in d and id(d) not in nested}.values())


def one_home_that_fails_the_filter(rw, rid, other, lid):
    """Fixture of 74: `lid` does not match this renter by itself, and is still one home with `other`."""
    from db import renter as renter_store, same_unit
    from renter import renter_stock
    request = renter_store.get_request(rid)
    alone = [found["id"] for _broker, found in renter_stock.matching_listings(request)]
    assert alone and lid not in alone, "fixture: the copy must fail the renter's filter by itself"
    assert len(same_unit.same_unit_groups([other, lid], rw.path)) == 1, "fixture: the two are one home"
