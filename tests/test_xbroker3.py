"""XBROKER3 (Khanh 30/11): three rules on the cross-broker flow.

1. no broker has a matching listing -> the poster is told the truth (bot = web), request stays
   open, no Free posting trial is charged;
2. 24 h and nobody proposed -> ONE nudge with 3 buttons, held through the poster's quiet hours;
3. the poster's first board open stamps "seen" per responder; the responder sees "Chưa xem" /
   "Người đăng đã xem lúc HH:MM dd/mm" on his proposals list; no DM, no poster name.
Real paths: web = the real webapp/server.py Handler; bot = harness taps + outbox poller.
"""
import datetime as dt
import json
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from broker_clients import feat_match  # noqa: E402

MG = 7831
MG2 = 7832
NONE_TEXT = "Hiện chưa có môi giới nào có căn phù hợp. Yêu cầu vẫn được giữ mở, em sẽ báo khi có môi giới đề xuất căn."


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    monkeypatch.setattr(config, "BROKER_GROUP_ID", "")
    real = db.match.settings.get

    def relaxed(key, path=None):
        if key == "BROADCAST_COOLDOWN_HOURS":
            return 0
        if key in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT"):
            return 99
        return real(key, path)
    monkeypatch.setattr(db.match.settings, "get", relaxed)
    harness.broker(MG)
    harness.broker(MG2)
    yield harness
    harness.close()


def _age(h, rid, hours):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.execute("UPDATE match_requests SET created_at = ? WHERE id = ?",
                     (time.time() - hours * 3600, rid))
        conn.commit()


def _rows(h, sql, args=()):
    with closing(sqlite3.connect(h.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _free_owner(h):
    db.set_tier(OWNER, "free")


# -------------------------------------------------------------- rule 1: nobody eligible
def test_post_with_no_matching_broker_is_told_the_truth_on_web_and_bot(h):
    _free_owner(h)
    before = db.check_trial(OWNER, "xbroker_post")
    cid = h.client(OWNER)
    status, body = h.web("POST", f"/api/clients/{cid}/xbroker", {}, uid=OWNER)
    assert status == 200 and body["no_recipients"] is True and body["notified_count"] == 0
    assert body["message_vi"] == NONE_TEXT
    req = db.get_match_request(body["request_id"])
    assert req["status"] == "open"                                   # request stays open
    assert db.check_trial(OWNER, "xbroker_post") == before           # no Free trial charged
    # bot: same function, same sentence (a second client, so "already open" does not refuse)
    cid2 = h.client(OWNER, name="Khách Thử 02")
    out = h.tap(OWNER, f"client:xpostok:{cid2}")
    assert out and out[-1]["text"] == NONE_TEXT


def test_post_with_a_matching_broker_keeps_the_normal_success_text(h):
    h.listing(MG)
    cid = h.client(OWNER)
    status, body = h.web("POST", f"/api/clients/{cid}/xbroker", {}, uid=OWNER)
    assert status == 200 and body["no_recipients"] is False and "message_vi" not in body
    cid2 = h.client(OWNER, name="Khách Thử 02")
    out = h.tap(OWNER, f"client:xpostok:{cid2}")
    assert "đăng tìm liên môi giới" in out[-1]["text"] and out[-1]["text"] != NONE_TEXT


def test_late_listing_still_reaches_the_request_that_started_empty(h):
    cid = h.client(OWNER)
    res = db.post_xbroker_request(OWNER, cid, "web")
    assert res["ok"] and res["no_recipients"]
    h.flush_outbox()
    lid = h.listing(MG)
    assert db.xbroker.queue_late_leads(lid) == 1                     # the existing late-listing road


# -------------------------------------------------------------- rule 2: 24 h nudge
def _post(h, **kw):
    cid = h.client(OWNER, **kw)
    res = db.post_xbroker_request(OWNER, cid, "web")
    assert res["ok"], res
    return cid, res["request_id"]


def test_no_nudge_before_24h_one_nudge_after_and_never_twice(h):
    cid, rid = _post(h)
    _age(h, rid, 23)
    assert db.xbroker.queue_due_nudges() == 0
    _age(h, rid, 25)
    assert db.xbroker.queue_due_nudges() == 1
    assert db.xbroker.queue_due_nudges() == 0                         # once only
    rows = _rows(h, "SELECT * FROM outbox_notifications WHERE ntype = 'xbroker_nudge'")
    assert len(rows) == 1 and json.loads(rows[0]["payload"])["broker_id"] == OWNER


def test_nudge_message_has_three_buttons_and_is_sent_once_by_the_poller(h):
    cid, rid = _post(h, name="Lan")
    h.flush_outbox()                                                  # drain the lead row first
    _age(h, rid, 25)
    sent = [m for m in h.flush_outbox() if m["chat_id"] == OWNER]
    nudge = [m for m in sent if "24 giờ" in (m["text"] or "")]
    assert len(nudge) == 1
    kb = nudge[0]["markup"].inline_keyboard
    assert [row[0].text for row in kb] == ["Mở rộng tiêu chí", "Tiếp tục chờ", "Đóng yêu cầu"]
    assert f"/clients/{cid}/edit" in kb[0][0].web_app.url             # opens the client edit form
    assert kb[1][0].callback_data == f"xnudge:keep:{rid}"
    assert kb[2][0].callback_data == f"xnudge:close:{rid}"
    assert not [m for m in h.flush_outbox() if "24 giờ" in (m["text"] or "")]   # not again


def test_no_nudge_when_someone_already_proposed_or_request_closed(h):
    lid = h.listing(MG)
    cid, rid = _post(h)
    db.match.add_match_response(rid, MG, listing_ids=[lid])
    _age(h, rid, 30)
    assert db.xbroker.queue_due_nudges() == 0
    cid2, rid2 = _post(h, name="Khách Hai")
    _age(h, rid2, 30)
    db.xbroker_confirm.close_by_owner(rid2, OWNER)
    assert db.xbroker.queue_due_nudges() == 0


def test_nudge_waits_through_the_posters_quiet_hours(h):
    cid, rid = _post(h)
    h.flush_outbox()
    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=7)))
    start = (now - dt.timedelta(hours=1)).strftime("%H:%M")
    end = (now + dt.timedelta(hours=1)).strftime("%H:%M")
    db.set_quiet_hours(OWNER, {"mode": "custom", "start": start, "end": end})
    _age(h, rid, 25)
    assert not [m for m in h.flush_outbox() if "24 giờ" in (m["text"] or "")]
    row = _rows(h, "SELECT * FROM outbox_notifications WHERE ntype = 'xbroker_nudge'")[0]
    assert row["sent_at"] is None and row["not_before"] > time.time()   # held, kept
    db.set_quiet_hours(OWNER, {"mode": "off"})
    with closing(sqlite3.connect(h.db_path)) as conn:                   # quiet hours over
        conn.execute("UPDATE outbox_notifications SET not_before = NULL WHERE ntype = 'xbroker_nudge'")
        conn.commit()
    assert [m for m in h.flush_outbox() if "24 giờ" in (m["text"] or "")]


def test_keep_button_edits_the_message_and_does_nothing_else(h):
    cid, rid = _post(h)
    out = h.tap(OWNER, f"xnudge:keep:{rid}")
    assert out[-1]["text"] == "Em vẫn giữ yêu cầu mở với tiêu chí hiện tại và sẽ báo khi có môi giới đề xuất căn."
    assert db.get_match_request(rid)["status"] == "open"


def test_close_button_uses_the_existing_close_and_stranger_cannot(h):
    cid, rid = _post(h)
    h.tap(MG, f"xnudge:close:{rid}")                                   # not the owner
    assert db.get_match_request(rid)["status"] == "open"
    out = h.tap(OWNER, f"xnudge:close:{rid}")
    assert db.get_match_request(rid)["status"] == "closed"
    assert "đóng yêu cầu" in out[-1]["text"].lower()


# -------------------------------------------------------------- rule 3: seen
def _propose(h, mg, rid, ids):
    body = {"listing_ids": ids, "availability": {x: "available" for x in ids}}
    return h.web("POST", f"/api/propose/{rid}", body, uid=mg)


def _incoming(h, mg):
    status, d = h.web("GET", "/api/xbroker", uid=mg)
    assert status == 200
    return {r["id"]: r for r in d["requests"]}


def test_seen_is_stamped_once_on_first_board_open_and_shown_to_the_responder(h):
    a1, b1 = h.listing(MG), h.listing(MG2)
    cid, rid = _post(h)
    assert _propose(h, MG, rid, [a1])[0] == 200
    assert _propose(h, MG2, rid, [b1])[0] == 200
    before = _incoming(h, MG)[rid]
    assert before["seen_at"] is None and before["seen_label"] == "Chưa xem"
    assert h.web("GET", f"/api/xbroker/{rid}/board", uid=OWNER)[0] == 200
    first = _rows(h, "SELECT * FROM xbroker_seen ORDER BY responder_id")
    assert [r["responder_id"] for r in first] == [MG, MG2]
    assert h.web("GET", f"/api/xbroker/{rid}/board", uid=OWNER)[0] == 200     # second open: no new stamp
    assert _rows(h, "SELECT * FROM xbroker_seen ORDER BY responder_id") == first
    after = _incoming(h, MG)[rid]
    assert after["seen_at"] == first[0]["seen_at"]
    when = dt.datetime.fromtimestamp(after["seen_at"], dt.timezone(dt.timedelta(hours=7)))
    assert after["seen_label"] == "Đã xem lúc " + when.strftime("%H:%M %d/%m")


def test_responder_who_proposes_after_the_first_open_is_stamped_on_the_next_open(h):
    a1, b1 = h.listing(MG), h.listing(MG2)
    cid, rid = _post(h)
    assert _propose(h, MG, rid, [a1])[0] == 200
    h.web("GET", f"/api/xbroker/{rid}/board", uid=OWNER)
    assert _incoming(h, MG2)[rid]["my_count"] == 0                     # MG2 has not proposed yet
    assert _propose(h, MG2, rid, [b1])[0] == 200
    assert _incoming(h, MG2)[rid]["seen_label"] == "Chưa xem"
    h.web("GET", f"/api/xbroker/{rid}/board", uid=OWNER)
    assert _incoming(h, MG2)[rid]["seen_at"] is not None


def test_seen_sends_no_message_and_reveals_no_poster_name(h):
    a1 = h.listing(MG)
    cid, rid = _post(h, name="Khách Bí Mật")
    _propose(h, MG, rid, [a1])
    h.flush_outbox()
    h.web("GET", f"/api/xbroker/{rid}/board", uid=OWNER)
    to_mg = [m for m in h.flush_outbox() if m["chat_id"] == MG]
    assert to_mg == []                                                  # no DM to B
    raw = json.dumps(_incoming(h, MG)[rid], ensure_ascii=False)
    for secret in ("Khách Bí Mật", f"user{OWNER}", f"User {OWNER}", "0905123456"):
        assert secret not in raw


def test_stranger_opening_a_board_stamps_nothing(h):
    a1 = h.listing(MG)
    cid, rid = _post(h)
    _propose(h, MG, rid, [a1])
    assert h.web("GET", f"/api/xbroker/{rid}/board", uid=MG2)[0] == 404
    assert _rows(h, "SELECT * FROM xbroker_seen") == []
