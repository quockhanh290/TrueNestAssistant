"""KHO-RULE acceptance harness (22/11/2026). Spec: .coord/kho-rule/spec.md

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

Built on the KHOREVIEW world (temporary SQLite file per test, real schema, config.DB_PATH checked against the real DB).
Homes are built from photo hashes: neighbours in home() share two photos (rule F "sure"). A photo is never shared by
three brokers, because such a photo does not count (db.same_home.common_cross_broker).
Pure rule tests: nothing here is a photo-recognition test. Nothing here can send a Telegram message.
"""
import json
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

import pytest

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("khoreview",):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from khoreview_harness import (  # noqa: E402,F401
    A, ADMIN, B, C, D, DAY, H, NAMES, OTHER, PHONES, POST_PHONE, World, app, good_parsed, need,
)

M = 1_000_000
PHOTOS_EACH = 8                                          # above the bar of 5 (decision 10), so other rules are tested alone
INCOMPLETE = {"furnishing": None}                        # one of the 12 required fields is missing
LOW = dict(amenities=[], highlights=[], area_m2=None, floor_number=None, management_fee=None, balcony_direction=None,
           electricity_price=None, water_price=None, ward=None)                                    # quality <= 65


def copy(broker, price, **over):
    return dict(over, broker=broker, price_vnd=int(price))


def walk(value):
    """Every (key, scalar) of a JSON-like value."""
    stack = [(None, value)]
    while stack:
        key, item = stack.pop()
        if isinstance(item, dict):
            stack.extend(item.items())
        elif isinstance(item, (list, tuple)):
            stack.extend((key, child) for child in item)
        else:
            yield key, item


def exposes(value, number):
    return any(item == number for _key, item in walk(value) if not isinstance(item, bool))


def others(entry):
    """The other price levels of a card (spec 4.1: the key is absent when there is none).

    CUTFIELDS 06/12: the public web JSON no longer carries other_prices (no page reads it, anti-scrape), so a card that
    came from /api/kho is looked up by id in the same stock the API is built from; a card with the key (the bot door,
    public_stock) is read as is."""
    if "other_prices" in entry:
        return entry["other_prices"]
    if entry.get("id") is None:
        return []
    import kho_public
    full = next((e for e in kho_public._stock("vi") if e["id"] == entry["id"]), None)
    return (full or {}).get("other_prices", [])


class RuleWorld(World):
    def __init__(self, monkeypatch, path):
        super().__init__(monkeypatch, path)
        self.now = time.time()
        self.mp = monkeypatch
        self.seq = 0
        self.sent = []
        self.send_ok = True
        from db import kho_review
        from tgkit import admin_notify

        def send(text, button_text, url):
            self.sent.append((text, button_text, url))
            return self.send_ok

        monkeypatch.setattr(kho_review, "send_via_ops", send)
        monkeypatch.setattr(admin_notify, "_try_post", lambda *a, **k: (False, "blocked in tests"))

    def sql(self, query, args=()):
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute(query, args)
            conn.commit()

    def put(self, broker, price, photos=(), lid=None, status="submitted", days=1, complete=None, **over):
        """One listing with public web photos. complete=True/False checks the fixture is (not) up to the kho bar."""
        self.seq += 1
        lid = lid or "tg:%012x" % self.seq
        names = list(photos) + ["own-%s-%d" % (lid, i) for i in range(max(1, PHOTOS_EACH - len(photos)))]
        for name in names:
            for known, other in self._hashes.items():
                assert known == name or (H(name) ^ other).bit_count() > 5, (name, known)
            self._hashes[name] = H(name)
        urls = ["https://cdn.truenest.test/p/%d-%d.jpg" % (self.seq, i) for i in range(len(names))]
        entries = [{"id": "p%d_%d" % (self.seq, i), "web_url": url} for i, url in enumerate(urls)]
        hashed = {url: "%016x" % H(name) for url, name in zip(urls, names)}
        parsed = good_parsed(price_vnd=int(price) if price is not None else None, **over)
        stamp = self.now - days * DAY
        self.sql("INSERT INTO tg_listings(id, broker_id, raw_text, photos, parsed, status, created_at, updated_at,"
                 " confirmed_at, photo_hashes) VALUES (?,?,?,?,?,?,?,?,?,?)",
                 (lid, broker, "raw post " + POST_PHONE, json.dumps(entries), json.dumps(parsed, ensure_ascii=False),
                  status, stamp, stamp, stamp, json.dumps(hashed)))
        if complete is not None:
            from db import public_stock
            assert public_stock.eligible(self.listing(lid)) is complete, "fixture %s" % lid
        return lid

    def home(self, *copies, tag=None):
        """One real home: copies of different brokers, each neighbour pair shares two photos. Returns ids in order."""
        self.seq += 1
        tag = tag or "h%d" % self.seq
        ids = []
        for i, spec in enumerate(copies):
            spec = dict(spec)
            names = ["%s-link%d-%d" % (tag, link, k) for link in (i - 1, i) for k in (0, 1)
                     if 0 <= link < len(copies) - 1]
            ids.append(self.put(spec.pop("broker"), spec.pop("price_vnd"), names, **spec))
        from db import same_unit
        groups = same_unit.same_unit_groups(ids, self.path)
        assert sorted(groups[0]) == sorted(ids), "fixture: the copies must be one home by rule F"
        return ids

    def pictures(self, lid, *names):
        """Exactly these photos, public and hashed. "name~1" is the photo `name` re-encoded (one bit away)."""
        self.seq += 1
        entries, hashed = [], {}
        for i, name in enumerate(names):
            base, _, flip = name.partition("~")
            url = "https://cdn.truenest.test/n/%d-%d.jpg" % (self.seq, i)
            entries.append({"id": "n%d_%d" % (self.seq, i), "web_url": url})
            hashed[url] = "%016x" % (H(base) ^ int(flip or 0))
        self.sql("UPDATE tg_listings SET photos=?, photo_hashes=? WHERE id=?",
                 (json.dumps(entries), json.dumps(hashed), lid))

    def maybe(self, first, second):
        """Two copies sharing one photo in different districts: rule F says only 'maybe'."""
        self.seq += 1
        shared = "maybe-%d" % self.seq
        ids = []
        for spec, district in ((first, "Hải Châu"), (second, "Sơn Trà")):
            spec = dict(spec)
            spec.setdefault("district", district)
            ids.append(self.put(spec.pop("broker"), spec.pop("price_vnd"), [shared], **spec))
        from db import same_unit
        assert len(same_unit.same_unit_groups(ids, self.path)) == 2, "fixture: the pair must be only 'maybe'"
        return ids

    def label(self, a, b, label="same"):
        lo, hi = sorted((a, b))
        self.sql("UPDATE kho_review_labels SET superseded_at=? WHERE a_id=? AND b_id=? AND superseded_at IS NULL",
                 (self.now, lo, hi))
        self.sql("INSERT INTO kho_review_labels(a_id, b_id, label, labeled_by, labeled_at, source) VALUES (?,?,?,?,?,?)",
                 (lo, hi, label, ADMIN, self.now, "rule"))

    def ban(self, broker):
        self.sql("INSERT INTO spam_strikes(broker_id, banned, created_at, updated_at) VALUES (?,1,?,?)",
                 (broker, self.now, self.now))

    def age(self, lid, days):
        stamp = self.now - days * DAY
        self.sql("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=? WHERE id=?",
                 (stamp, stamp, stamp, lid))

    def hide(self, lid):
        """A copy the age rules hid: old, asked, reminded, hidden."""
        from db import kho_age
        self.age(lid, 30)
        with closing(sqlite3.connect(self.path)) as conn:
            kho_age.migrate(conn)
            broker = conn.execute("SELECT broker_id FROM tg_listings WHERE id=?", (lid,)).fetchone()[0]
            conn.execute("INSERT OR REPLACE INTO kho_age_asks(listing_id, broker_id, asked_at, reminded_at, hidden_at)"
                         " VALUES (?,?,?,?,?)",
                         (lid, broker, self.now - 6 * DAY, self.now - 4 * DAY, self.now - DAY))
            conn.commit()

    def leave(self, lid, broker, how):
        """Take one copy out of the kho in one of the ways of rule C."""
        if how == "banned":
            self.ban(broker)
        elif how == "hidden":
            self.hide(lid)
        else:
            self.set_status(lid, how)

    def later(self, days):
        """The read happens `days` later: the kho hides by the age at the read (spec 2.K), not by what a job wrote."""
        moment = self.now + days * DAY
        self.mp.setattr(time, "time", lambda: moment)

    def tick(self, days=0):
        """The hourly job exactly as the timer calls it (deploy/vps/truenest-khoreview@.service)."""
        from db import kho_review
        return kho_review.tick(self.path, self.now + days * DAY)

    def report(self, days=(0, 4)):
        """The job now and again past three days, so a batched message would be out as well."""
        for day in days:
            self.tick(day)
        return self.sent

    def one(self):
        entries = self.stock()
        assert len(entries) == 1, [(e["id"], e["price_vnd"]) for e in entries]
        return entries[0]

    def fresh_cache(self):
        import kho_public
        kho_public.reset()


@pytest.fixture
def world(monkeypatch, tmp_path):
    return RuleWorld(monkeypatch, str(tmp_path / "kho_rule.db"))
