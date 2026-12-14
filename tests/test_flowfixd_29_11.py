"""FLOWFIX-D (Khanh 29/11): F15 xoa deal -> hoi mo lai can, F16 mini app bao da thue = bot, F17 lich xem im lang 96 gio
tu dong dong, F18 bai dan chu chua anh nhac ngay 4 + bao khi het han, F22 backlog khach da thue chua co deal.

Every test enters through the real path: the bot handler with a mock update, the HTTP route through the real
temporary server (parity_helpers.web_call), or the reminder runner."""
import asyncio
import re
import sqlite3
import time
from contextlib import closing
from types import SimpleNamespace

import pytest

import db
from core import config
from db import deal_outcome, listing_rules, paste_drafts, vntime
from broker_clients import feat_deals
from intake import feat_bridge
from listings import feat_rented_by
from parity_helpers import bot_call, web_call
from reminder_helpers import FakeBot, make_now
from reminders import feat_remind_backlog, feat_remind_viewings
from reminders.feat_reminders import ReminderSender
from test_flows import MockBot

A, B = 88301, 88302


@pytest.fixture(autouse=True)
def fresh_db():
    db.init_db()
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        conn.execute("PRAGMA foreign_keys = OFF")
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
            if name == "pair_events":      # append-only table: rows left by an earlier test in this worker block DELETE (T2FIX 13/12)
                conn.execute("DROP TRIGGER IF EXISTS pair_events_no_delete")
            conn.execute("DELETE FROM " + name)
    db.init_db()                       # put the append-only triggers back
    db.get_or_create_broker(A, "a", "Broker A")
    db.get_or_create_broker(B, "b", "Broker B")


def _listing(broker=A, status="submitted"):
    return db.create_listing(broker, status=status, photo_file_ids=["p1"], raw_text="x",
                             parsed={"district": "Sơn Trà", "ward": "Phước Mỹ", "bedrooms": 1.0, "bathrooms": 1.0,
                                     "area_m2": 40.0, "price_vnd": 9_000_000.0, "furnishing": "full",
                                     "pet_policy": "allowed", "primary_phone": "0911222333",
                                     "building_name": "FFD"}, missing_fields=[])


def _status(lid):
    return db.get_listing(lid)["status"]


def _sql(sql, *args):
    with closing(sqlite3.connect(config.DB_PATH)) as conn, conn:
        return conn.execute(sql, args).fetchall()


def _put_status(lid, status, broker=A):
    """PUT needs a replay key; web_call only adds it for POST, so go through POST-style helper below."""
    import http.client, json, os, sys, threading, uuid
    from unittest.mock import patch
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(root, "webapp"))
    import server
    with patch.object(server, "DEV_MODE", True):
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=15)
            conn.request("PUT", f"/api/listing/{lid}/status?demo=1&broker_id={broker}",
                         body=json.dumps({"status": status}).encode(),
                         headers={"Content-Type": "application/json", "Idempotency-Key": uuid.uuid4().hex})
            r = conn.getresponse()
            return r.status, json.loads(r.read().decode())
        finally:
            srv.shutdown(); srv.server_close(); t.join(timeout=5)


# ============================================================================ F15
def _deal_on(listing, broker=A):
    deal = db.create_deal(broker, client_name="Khách F15", listing_id=listing, commission_vnd=3_000_000)
    assert _status(listing) == "rented", "tien dieu kien: deal ep can sang da thue"
    return deal


def _delete_via_bot(deal, broker=A):
    return asyncio.run(bot_call(feat_deals.deal_delete_confirm, broker, callback="deal:delok:" + deal))


def _reopen_sends(outbox):
    return [o for o in outbox if o["kind"] == "send" and "về «Còn trống» không?" in o["text"]]


def test_f15_bot_delete_asks_reopen_and_free_restores_prior_status():
    lid = _listing()
    deal = _deal_on(lid)
    out = _delete_via_bot(deal)
    asks = _reopen_sends(out)
    assert len(asks) == 1 and asks[0]["chat_id"] == A
    buttons = [(b.text, b.callback_data) for row in asks[0]["markup"].inline_keyboard for b in row]
    assert buttons == [("Chuyển về còn trống", f"deal:ro:free:{lid}"), ("Giữ trạng thái đã thuê", f"deal:ro:rented:{lid}")]
    assert _status(lid) == "rented", "chua chon thi chua doi"
    ans = asyncio.run(bot_call(feat_deals.deal_reopen_cb, A, callback=f"deal:ro:free:{lid}"))
    assert [o["text"] for o in ans if o["kind"] == "edit"] == ["Đã chuyển căn về «Còn trống» ✓"]
    assert _status(lid) == "submitted"
    # tap twice / old message: nothing written, stale sentence
    again = asyncio.run(bot_call(feat_deals.deal_reopen_cb, A, callback=f"deal:ro:free:{lid}"))
    assert [o["text"] for o in again if o["kind"] == "edit"] == [db.deals.REOPEN_STALE_VI]
    assert _status(lid) == "submitted"


def test_f15_free_restores_negotiating_not_submitted():
    lid = _listing(status="negotiating")
    deal = _deal_on(lid)
    _delete_via_bot(deal)
    asyncio.run(bot_call(feat_deals.deal_reopen_cb, A, callback=f"deal:ro:free:{lid}"))
    assert _status(lid) == "negotiating"


def test_f15_keep_rented_and_other_brokers_button_do_nothing():
    lid = _listing()
    _delete_via_bot(_deal_on(lid))
    other = asyncio.run(bot_call(feat_deals.deal_reopen_cb, B, callback=f"deal:ro:free:{lid}"))
    assert [o["text"] for o in other if o["kind"] == "edit"] == [db.deals.REOPEN_STALE_VI]
    assert _status(lid) == "rented"
    keep = asyncio.run(bot_call(feat_deals.deal_reopen_cb, A, callback=f"deal:ro:rented:{lid}"))
    assert [o["text"] for o in keep if o["kind"] == "edit"] == ["Đã giữ trạng thái «Đã thuê» ✓"]
    assert _status(lid) == "rented"


def test_f15_home_rented_before_the_deal_is_not_asked():
    lid = _listing()
    listing_rules.change_listing_status(A, lid, "rented", source="bot")
    deal = db.create_deal(A, client_name="Khách cũ", listing_id=lid, commission_vnd=2_000_000)
    out = _delete_via_bot(deal)
    assert _reopen_sends(out) == []
    assert _status(lid) == "rented"
    # and the callback cannot reopen it either (broker marked it rented himself)
    ans = asyncio.run(bot_call(feat_deals.deal_reopen_cb, A, callback=f"deal:ro:free:{lid}"))
    assert [o["text"] for o in ans if o["kind"] == "edit"] == [db.deals.REOPEN_STALE_VI]
    assert _status(lid) == "rented"


def test_f15_web_cancel_returns_same_question_and_reopen_route_works():
    lid = _listing()
    deal = _deal_on(lid)
    status, body = web_call("POST", f"/api/deal/{deal}/cancel", {}, A)
    assert status == 200
    bot_text = db.deals.reopen_text_vi(A, body["reopen"]["label"])
    assert body["reopen"]["listing_id"] == lid and body["reopen"]["text_vi"] == bot_text
    assert (body["reopen"]["free_vi"], body["reopen"]["keep_vi"]) == ("Chuyển về còn trống", "Giữ trạng thái đã thuê")
    assert web_call("POST", f"/api/listing/{lid}/reopen", {"choice": "bogus"}, A)[0] == 400
    assert web_call("POST", f"/api/listing/{lid}/reopen", {"choice": "free"}, B)[0] == 404
    assert _status(lid) == "rented"
    status, ok = web_call("POST", f"/api/listing/{lid}/reopen", {"choice": "free"}, A)
    assert (status, ok["kind"], ok["status"]) == (200, "reopened", "submitted")
    assert _status(lid) == "submitted"
    assert web_call("POST", f"/api/listing/{lid}/reopen", {"choice": "free"}, A)[0] == 409


def test_f15_web_cancel_of_pre_rented_home_has_no_question():
    lid = _listing()
    listing_rules.change_listing_status(A, lid, "rented", source="webapp")
    deal = db.create_deal(A, client_name="Khách cũ", listing_id=lid, commission_vnd=2_000_000)
    status, body = web_call("POST", f"/api/deal/{deal}/cancel", {}, A)
    assert status == 200 and body["reopen"] is None


# ============================================================================ F16
def _viewings_for(lid, broker=A):
    soon = time.time() + 2 * 86400
    v1 = db.create_viewing(broker, client_name="Lan", listing_ids=[lid], scheduled_at=soon)
    v2 = db.create_viewing(broker, client_name="Hùng", listing_ids=[lid], scheduled_at=soon + 3600, status="pending")
    gone = db.create_viewing(broker, client_name="Đã hủy", listing_ids=[lid], scheduled_at=soon)
    db.update_viewing(gone, status="cancelled")
    other = db.create_viewing(broker, client_name="Căn khác", listing_ids=[_listing(broker)], scheduled_at=soon)
    return v1, v2


def test_f16_bot_and_web_report_the_same_open_viewings_and_sentences():
    bot_lid, web_lid = _listing(), _listing()
    bv = _viewings_for(bot_lid)
    wv = _viewings_for(web_lid)
    # bot: the real post-rented hook
    assert listing_rules.change_listing_status(A, bot_lid, "rented", source="bot")["kind"] == "changed"
    outbox = []
    sent = asyncio.run(feat_rented_by.ask_after_rented(MockBot(outbox), A, bot_lid, "changed"))
    notice = [o for o in outbox if o["kind"] == "send"][0]
    bot_ids = [b.callback_data for row in notice["markup"].inline_keyboard for b in row
               if (b.callback_data or "").startswith("vw:del:")]
    assert bot_ids == ["vw:del:" + v for v in bv]
    # web: the real route
    status, body = _put_status(web_lid, "rented")
    assert status == 200
    assert [v["id"] for v in body["open_viewings"]] == list(wv)
    assert [v["client_name"] for v in body["open_viewings"]] == ["Lan", "Hùng"]
    lines = notice["text"].split("\n")
    assert body["viewings_head_vi"] == lines[0] == "⚠️ Căn này còn 2 lịch xem sắp tới:"
    assert body["viewings_ask_vi"] == lines[-1]
    assert body["ask_renter"] == [] and "offer_deal" in body


def test_f16_web_refresh_rented_returns_the_same_followup_as_set_status():
    a, b = _listing(), _listing()
    _viewings_for(a)
    _viewings_for(b)
    s1, via_status = _put_status(a, "rented")
    s2, via_refresh = web_call("POST", f"/api/listing/{b}/refresh", {"status": "rented"}, A)
    assert (s1, s2) == (200, 200)
    for key in ("offer_deal", "ask_renter", "viewings_head_vi", "viewings_ask_vi", "ask_renter_text_vi"):
        assert key in via_refresh, key
        assert via_refresh[key] == via_status[key], key
    assert len(via_refresh["open_viewings"]) == len(via_status["open_viewings"]) == 2
    # a second mark (status unchanged) asks nothing
    _, again = web_call("POST", f"/api/listing/{b}/refresh", {"status": "rented"}, A)
    assert again["open_viewings"] == [] and again["ask_renter"] == []


def test_f16_other_status_and_other_broker_viewings_not_reported():
    lid = _listing()
    _viewings_for(lid)
    status, body = _put_status(lid, "negotiating")
    assert status == 200 and body["open_viewings"] == []
    assert deal_outcome.open_viewings_of_listing(B, lid) == []


# ============================================================================ F18
def _text_draft(broker=A, age_days=4.1, photos=(), text="Cho thuê căn 2PN An Thượng giá 9 triệu gần biển"):
    row, _ = paste_drafts.create_paste_draft(broker, broker, raw_text=text, photo_file_ids=photos,
                                             now=time.time() - age_days * 86400)
    return row


def _day(hour=10):
    return vntime.to_ts(make_now(2026, 11, 29, hour, 0))


def _job(now, bot=None):
    bot = bot or FakeBot()
    asyncio.run(feat_bridge.paste_expiry_job(SimpleNamespace(bot=bot), now=now))
    return bot


def test_f18_reminder_text_and_once():
    day = _day(10)
    row, _ = paste_drafts.create_paste_draft(A, A, raw_text="Cho thuê căn 2PN An Thượng giá 9 triệu gần biển",
                                             now=day - 4.1 * 86400)
    db.set_notify_pref(A, "notify_digest", False)
    bot = _job(day)
    assert len(bot.calls) == 1
    chat, text = bot.calls[0][0], bot.calls[0][1]
    assert chat == A
    assert text == ("Các tin dưới đây chưa có ảnh và sẽ hết hạn trong vòng 24 giờ:\n"
                    "• «Cho thuê căn 2PN An Thượng giá 9 triệu gần biển»\n"
                    "Bạn có thể gửi thêm ảnh cho em hoặc mở mục Cần xem trong ứng dụng để hoàn tất.")
    _job(day + 1800, bot)
    assert len(bot.calls) == 1, "chi nhac mot lan"
    assert paste_drafts.get_paste_draft(row["id"], now=day) is not None, "nhac khong xoa bai"


def test_f18_not_reminded_when_fresh_or_has_photo_or_night():
    day = _day(10)
    paste_drafts.create_paste_draft(A, A, raw_text="bài mới", now=day - 2 * 86400)
    paste_drafts.create_paste_draft(A, A, raw_text="bài có ảnh", photo_file_ids=["f1"], now=day - 4.1 * 86400)
    assert _job(day).calls == []
    paste_drafts.create_paste_draft(A, A, raw_text="bài ngày 4", now=day - 4.1 * 86400)
    assert _job(_day(2)).calls == [], "khong gui ban dem (gio Viet Nam)"
    assert len(_job(day).calls) == 1


def test_f18_expired_is_told_with_summary_before_delete():
    day = _day(10)
    row, _ = paste_drafts.create_paste_draft(A, A, raw_text="Nhà nguyên căn Ngũ Hành Sơn 3PN\nxem ngay",
                                             now=day - 5.2 * 86400)
    bot = _job(day)
    assert len(bot.calls) == 1
    assert bot.calls[0][1] == ("Các tin dưới đây đã được xóa vì chưa được bổ sung ảnh sau 5 ngày:\n"
                               "• «Nhà nguyên căn Ngũ Hành Sơn 3PN xem ngay»\n"
                               "Nếu vẫn muốn đăng, bạn vui lòng gửi lại tin kèm ảnh nhé.")
    assert _sql("SELECT COUNT(*) FROM paste_drafts WHERE id = ?", row["id"]) == [(0,)]
    assert len(_job(day + 1800, bot).calls) == 1


def test_f18_failed_send_keeps_the_post():
    day = _day(10)
    row, _ = paste_drafts.create_paste_draft(A, A, raw_text="Căn cần giữ", now=day - 5.2 * 86400)
    _job(day, FakeBot(failures={A: RuntimeError("blocked")}))
    assert _sql("SELECT COUNT(*) FROM paste_drafts WHERE id = ?", row["id"]) == [(1,)]


# ============================================================================ F22
F22_NOW = make_now(2026, 11, 29, 8, 0)


def _rented_client(broker=A, name="Khách thuê", age_s=3 * 86400, cid_prefix=""):
    # Age is counted back from the fixed clock the test passes to morning_parts, not from the wall clock: with
    # time.time() the "3 days old" client slid under the 1-day cut-off once the real date passed 29/11 + 1 day.
    cid = db.create_client(broker, name=name)
    _sql("UPDATE clients SET status='rented', updated_at=? WHERE id=?", vntime.to_ts(F22_NOW) - age_s, cid)
    return cid


def test_f22_rented_client_without_deal_in_morning_backlog_with_deal_button():
    cid = _rented_client(name="Mai")
    now = make_now(2026, 11, 29, 8, 0)
    sections, buttons, keys = feat_remind_backlog.morning_parts(A, F22_NOW)
    lines = [l for _, ls in sections for l in ls]
    assert lines == ["1. Khách Mai đã thuê nhà nhưng chưa có giao dịch được ghi nhận."], lines
    assert [(b.text, b.callback_data) for b in buttons] == [("1. Ghi deal", "deal:new")]
    assert keys[0][1] == "rented:" + cid


def test_f22_not_listed_with_deal_or_fresh_change():
    cid = _rented_client(name="Mai")
    db.create_deal(A, client_id=cid, client_name="Mai", commission_vnd=1_000_000)
    _rented_client(name="Mới", age_s=3600)
    assert feat_remind_backlog.morning_parts(A, make_now(2026, 11, 29, 8, 0))[0] == []


# ============================================================================ F17
def _silent_viewing(first_ask_hours, scheduled_days_ago=5):
    db.set_notify_pref(A, "notify_viewing", True)
    lid = _listing()
    now = make_now(2026, 11, 29, 10, 0)
    vid = db.create_viewing(A, client_name="Lan", listing_ids=[lid],
                            scheduled_at=vntime.to_ts(now) - scheduled_days_ago * 86400)
    _sql("INSERT INTO deal_viewing_state (viewing_id, broker_id, first_ask_at) VALUES (?,?,?)",
         vid, A, vntime.to_ts(now) - first_ask_hours * 3600)
    return vid, now


def _run_viewings(bot, now):
    return asyncio.run(feat_remind_viewings.run(ReminderSender(bot), now))


def _closed_texts(bot):
    return [c for c in bot.calls if "Không rõ kết quả" in c[1]]


def test_f17_silence_closes_viewing_and_tells_broker_once():
    vid, now = _silent_viewing(first_ask_hours=97)
    bot = FakeBot()
    _run_viewings(bot, now)
    v = db.get_viewing(vid)
    assert v["status"] == "done" and "Không rõ kết quả" in v["notes"].splitlines()
    told = _closed_texts(bot)
    assert len(told) == 1 and told[0][0] == A
    assert told[0][1] == ("Em đã hỏi kết quả buổi xem nhà với Lan ngày 24/11 nhưng sau 4 ngày vẫn chưa nhận được phản hồi.\n\n"
                          "Em đã đóng lịch với trạng thái «Không rõ kết quả».\n\n"
                          "Bạn vẫn có thể cập nhật kết quả bằng nút bên dưới.")
    assert told[0][2].inline_keyboard, "co nut ghi ket qua"
    assert len(deal_outcome.silence_events(A, 0)) == 1, "co admin van ghi nhu cu"
    _run_viewings(bot, make_now(2026, 11, 29, 11, 0))
    assert len(_closed_texts(bot)) == 1, "bao dung mot lan"


def test_f17_not_closed_before_96_hours():
    vid, now = _silent_viewing(first_ask_hours=50)
    _run_viewings(FakeBot(), now)
    assert db.get_viewing(vid)["status"] == "scheduled"


def test_f17_old_silence_closed_without_message():
    vid, now = _silent_viewing(first_ask_hours=97 + 10 * 24)
    _sql("INSERT INTO deal_silence (viewing_id, broker_id, at, answered_late) VALUES (?,?,?,0)",
         vid, A, vntime.to_ts(now) - 9 * 86400)
    bot = FakeBot()
    _run_viewings(bot, now)
    assert db.get_viewing(vid)["status"] == "done"
    assert _closed_texts(bot) == []
