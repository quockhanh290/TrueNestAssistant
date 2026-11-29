"""XRENTCONFIRM 29/11: broker A reports "rented" on broker B's listing -> the listing does NOT change until B taps
"Đúng, đã thuê". B's "Chưa thuê" keeps it open and tells A; only B can answer; A's own listing changes at once;
A's deal is recorded either way."""
import asyncio
import json
import os
import time
from contextlib import closing

import pytest

import db
from broker_clients import feat_match
from core import config
from db import renter as renter_db
from db import xbroker_rent
from db.core import connect
from listings import feat_xrent

A, B, C = 7101, 7102, 7103


class Q:
    def __init__(self, data, uid, text="q"):
        self.data = data
        self.from_user = type("U", (), {"id": uid})()
        self.message = type("M", (), {"text": text})()
        self.edited, self.answers = [], []

    async def answer(self, *args, **kwargs):
        self.answers.append((args, kwargs))

    async def edit_message_text(self, text, **kwargs):
        self.edited.append((text, kwargs))


class Ctx:
    def __init__(self):
        self.user_data, self.sent, self.bot = {}, [], self

    async def send_message(self, *args, **kwargs):
        self.sent.append(kwargs)


@pytest.fixture(autouse=True)
def _fresh(tmp_path, monkeypatch):
    path = os.path.join(str(tmp_path), "xrent.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    for uid in (A, B, C):
        db.get_or_create_broker(uid, f"b{uid}", f"Broker {uid}")


def _listing(owner):
    return db.create_listing(owner, raw_text="x", status="submitted",
                             parsed={"property_type": "apartment", "district": "Hai Chau", "bedrooms": 2,
                                     "price_vnd": 12_000_000})


def _status(lid):
    return db.get_listing(lid)["status"]


def _outbox(ntype):
    with closing(connect()) as conn:
        return [dict(r, p=json.loads(r["payload"])) for r in
                conn.execute("SELECT * FROM outbox_notifications WHERE ntype = ?", (ntype,))]


def _watch(lid):
    """A TrueNest renter looking at the home (RENTNOTIFY would queue a notice when it becomes rented)."""
    rid = renter_db.create_request(5551, "R", {}, "need a home", language="en")
    with closing(connect()) as conn:
        conn.execute("INSERT INTO renter_shortlist(request_id,broker_id,listing_id,created_at) VALUES (?,?,?,?)",
                     (rid, B, lid, time.time()))
        conn.commit()
    return rid


def _rented_notices(rid):
    with closing(connect()) as conn:
        return conn.execute("SELECT 1 FROM renter_message_queue WHERE kind='notice:listing_changed' AND request_id=?",
                            (rid,)).fetchall()


def _deal(broker, lid):
    cid = db.create_client(broker, name="Lan", requirements={"bedrooms": 2})
    return db.create_deal(broker, client_id=cid, client_name="Lan", listing_id=lid, commission_vnd=6_000_000,
                          return_result=True)


def _deals(broker):
    with closing(connect()) as conn:
        return conn.execute("SELECT COUNT(*) FROM deals WHERE broker_id = ?", (broker,)).fetchone()[0]


def _tap(data, uid):
    q = Q(data, uid)
    asyncio.run(feat_xrent.xrent_cb(type("U", (), {"callback_query": q})(), Ctx()))
    return q


def test_a_reports_b_listing_stays_open_and_b_is_asked():
    lid = _listing(B)
    rid = _watch(lid)
    res = _deal(A, lid)
    assert res["deal_id"] and _deals(A) == 1, "A's deal is recorded, not blocked"
    assert res["listing_rented"] is False
    assert _status(lid) == "submitted", "B's listing must not change on A's report"
    assert _rented_notices(rid) == [], "no renter notice before B confirms"
    rows = _outbox("xrent_confirm")
    assert len(rows) == 1 and rows[0]["p"]["broker_id"] == B and rows[0]["p"]["listing_id"] == lid
    ctx = Ctx()
    asyncio.run(feat_match.process_outbox_notifications(ctx))
    sent = [s for s in ctx.sent if s.get("chat_id") == B]
    assert len(sent) == 1
    text = sent[0]["text"]
    assert "Broker 7101" in text and "đã cho thuê" in text and "đúng không" in text
    labels = [b.text for row in sent[0]["reply_markup"].inline_keyboard for b in row]
    assert labels == ["✅ Đúng, đã thuê", "Chưa thuê"]
    assert not [s for s in ctx.sent if s.get("chat_id") == A], "A is told nothing yet"


def test_b_yes_marks_rented_and_queues_renter_notice():
    lid = _listing(B)
    rid = _watch(lid)
    _deal(A, lid)
    hexid = _outbox("xrent_confirm")[0]["p"]["confirm_id"].split(":", 1)[1]
    q = _tap(f"xrk:y:{hexid}", B)
    assert _status(lid) == "rented"
    assert len(_rented_notices(rid)) == 1, "RENTNOTIFY fires through the common status writer"
    assert q.edited and q.edited[0][1]["reply_markup"].inline_keyboard[0][0].callback_data == "noop:done"
    assert any("đã xác nhận" in r["p"]["text"] and r["p"]["broker_id"] == A for r in _outbox("broker_text"))
    again = _tap(f"xrk:y:{hexid}", B)
    assert len(_rented_notices(rid)) == 1 and again.edited, "a second tap writes nothing more"


def test_b_no_keeps_listing_open_and_tells_a():
    lid = _listing(B)
    rid = _watch(lid)
    _deal(A, lid)
    hexid = _outbox("xrent_confirm")[0]["p"]["confirm_id"].split(":", 1)[1]
    _tap(f"xrk:n:{hexid}", B)
    assert _status(lid) == "submitted" and _rented_notices(rid) == []
    told = [r for r in _outbox("broker_text") if r["p"]["broker_id"] == A]
    assert len(told) == 1 and "chưa cho thuê" in told[0]["p"]["text"]


def test_another_broker_cannot_answer():
    lid = _listing(B)
    _deal(A, lid)
    hexid = _outbox("xrent_confirm")[0]["p"]["confirm_id"].split(":", 1)[1]
    for who in (A, C):
        q = _tap(f"xrk:y:{hexid}", who)
        assert _status(lid) == "submitted" and not q.edited, "not the owner: nothing written"
    assert xbroker_rent.get("xrc:" + hexid)["status"] == "pending"
    _tap(f"xrk:y:{hexid}", B)
    assert _status(lid) == "rented", "the real owner can still answer afterwards"


def test_own_listing_changes_at_once_and_asks_nobody():
    lid = _listing(A)
    res = _deal(A, lid)
    assert res["listing_rented"] is True and _status(lid) == "rented"
    assert _outbox("xrent_confirm") == []


def test_repeat_report_asks_once():
    lid = _listing(B)
    first = xbroker_rent.report_rented(A, lid, "outcome")
    second = xbroker_rent.report_rented(A, lid, "outcome")
    assert first["kind"] == "asked" and second["kind"] == "pending"
    assert len(_outbox("xrent_confirm")) == 1 and _status(lid) == "submitted"
