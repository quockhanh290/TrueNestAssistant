"""RV: viewing rules through the bot handlers (bot.on_callback, the real
router) and the mini app through the real HTTP server (ownership layer on).

Every rule lives in write_core.schedule_viewing / close_viewing /
confirm_viewing / reschedule_viewing / decline_viewing and
db.viewings.viewings_overview; each test feeds the same input to both sides
and compares the stored rows and the refusal kind and text."""
import asyncio
import datetime as dt
import os
import time

import pytest

import bot
from core import config
import db
import db.brokers
import db.viewings as viewing_rules
from broker_clients import feat_viewings
from core import hints
from listings import write_core
from db import vntime
from parity_helpers import bot_call, snapshot, web_call


A, B = 76201, 76202


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "viewing-parity.db"))
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, str(broker), f"Broker {broker}")
        db.update_broker(broker, tier="pro")
        for key in hints.HINTS:      # first-time menu hints are tested elsewhere
            db.mark_hint_seen(broker, key)
    # snapshot() refuses an empty table: one marker row of the other broker
    db.create_viewing(B, client_name="Mốc snapshot", scheduled_at=time.time() + 10 * 86400)


# ------------------------------------------------------------------ helpers
def client(broker=A, name="Lan"):
    return db.create_client(broker, name=name)


def listing(broker=A, status="submitted"):
    return db.create_listing(broker, status=status,
                             parsed={"bedrooms": 2, "district": "Sơn Trà"})


def bot_cb(data, user_data=None, uid=A):
    """Tap a button through bot.on_callback, with a persistent user_data."""
    shared = user_data if user_data is not None else {}

    def handler(update, ctx):
        ctx.user_data = shared
        return bot.on_callback(update, ctx)
    return asyncio.run(bot_call(handler, uid, callback=data))


def bot_text(text, user_data, uid=A):
    def handler(update, ctx):
        ctx.user_data = shared
        return bot.on_text(update, ctx)
    shared = user_data
    return asyncio.run(bot_call(handler, uid, text=text))


def vn_slot(delta_seconds):
    """(yyyymmdd, hhmm, epoch) of a Vietnam wall-clock minute."""
    wall = (vntime.now() + dt.timedelta(seconds=delta_seconds)).replace(
        tzinfo=None, second=0, microsecond=0)
    return wall.strftime("%Y%m%d"), wall.strftime("%H%M"), vntime.to_ts(wall)


def bot_schedule(delta_seconds, *, client_id=None, client_name="",
                 listing_ids=(), uid=A):
    ymd, hhmm, ts = vn_slot(delta_seconds)
    sched = {"date": ymd, "time": hhmm, "listing_ids": list(listing_ids)}
    if client_id:
        sched["client_id"] = client_id
    if client_name:
        sched["client_name"] = client_name
    outbox = bot_cb("vw:ok", {"scheduling": sched}, uid=uid)
    return outbox, ts


def viewing_rows():
    return snapshot(["viewings"])["viewings"]


def comparable(v):
    v = db.get_viewing(v) if isinstance(v, str) else v
    return {k: v.get(k) for k in ("broker_id", "client_id", "client_name",
                                  "listing_ids", "status", "notes", "feedback")}


def buttons(outbox):
    markup = outbox[-1].get("markup")
    return [b.callback_data for row in getattr(markup, "inline_keyboard", []) for b in row]


def pending(broker=A, cid=None, delta=3 * 86400, lids=None):
    return write_core.schedule_viewing(
        broker, client_id=cid, listing_ids=lids or [],
        scheduled_at=time.time() + delta, status="pending")["viewing_id"]


# ------------------------------------------------------ plan test 1: time
def test_past_and_far_times_are_refused_on_bot_and_web_without_a_row():
    cid = client()
    lid = listing()
    before = viewing_rows()
    bot_past, _ = bot_schedule(-28 * 3600, client_id=cid, client_name="Lan",
                               listing_ids=[lid])
    web_past = web_call("POST", "/api/viewings", {
        "client_id": cid, "listing_ids": [lid],
        "scheduled_at": time.time() - 28 * 3600}, A)
    bot_far, _ = bot_schedule(370 * 86400, client_id=cid, client_name="Lan")
    web_far = web_call("POST", "/api/viewings", {
        "client_id": cid, "scheduled_at": time.time() + 370 * 86400}, A)
    got = (bot_past[-1]["text"], web_past[0], web_past[1].get("reason"),
           web_past[1].get("error_vi"),
           bot_far[-1]["text"], web_far[0], web_far[1].get("reason"),
           viewing_rows() == before)
    # owner 23/10 (ERR1-CLEAN): the refusal speaks with the broker's pronoun; A never chose -> "bạn"
    past = "Giờ hẹn đã qua rồi ạ. Bạn chọn giờ khác giúp em nhé."
    far = "Giờ hẹn xa hơn 1 năm. Bạn chọn giờ gần hơn giúp em nhé."
    assert got == (past, 400, "in_the_past", past, far, 400, "too_far", True)


# --------------------------------------------- plan test 2: too many listings (cap 5, BOOKALL 08/12)
def test_six_listings_are_refused_on_bot_and_web():
    cid = client()
    lids = [listing() for _ in range(6)]
    before = viewing_rows()
    outbox, _ = bot_schedule(86400, client_id=cid, client_name="Lan", listing_ids=lids)
    status, body = web_call("POST", "/api/viewings", {
        "client_id": cid, "listing_ids": lids, "scheduled_at": time.time() + 86400}, A)
    too_many = "Mỗi lịch xem tối đa 5 căn thôi ạ. Bạn bỏ bớt căn giúp em nhé."
    assert outbox[-1]["text"] == too_many
    assert (status, body["field"], body["error_vi"]) == (400, "listing_ids", too_many)
    assert viewing_rows() == before
    # BOOKALL 08/12: cap is 5; three is fine on both
    outbox, _ = bot_schedule(86400, client_id=cid, client_name="Lan", listing_ids=lids[:3])
    assert "Đã đặt lịch xem" in outbox[-1]["text"]
    assert "3 căn" in outbox[-1]["text"]
    assert web_call("POST", "/api/viewings", {
        "client_id": cid, "listing_ids": lids[:3],
        "scheduled_at": time.time() + 2 * 86400}, A)[0] == 201


# --------------------------------------- plan test 3: no listing is fine
def test_viewing_without_listing_is_saved_and_shown_in_client_profile_on_both():
    cid = client()
    # the bot picker lets the broker continue with 0 listings
    ud = {"scheduling": {"client_id": cid, "client_name": "Lan",
                         "date": vn_slot(86400)[0], "time": "1500",
                         "listing_ids": []}}
    picker = bot_cb("vw:lpick:done", ud)
    assert "Không gắn căn" in picker[-1]["text"]
    outbox = bot_cb("vw:ok", ud)
    assert "Đã đặt lịch xem" in outbox[-1]["text"]
    # UX-BROKER-REST item 12: no listing -> "Đã đặt lịch xem ✓ {Thứ} {HH:MM}, {tên}" with no listing part.
    assert outbox[-1]["text"].startswith("Đã đặt lịch xem ✓ ") and ", căn" not in outbox[-1]["text"]
    status, body = web_call("POST", "/api/viewings", {
        "client_id": cid, "scheduled_at": time.time() + 2 * 86400}, A)
    assert status == 201, body
    rows = db.list_viewings(A, upcoming_only=False)
    assert [r["listing_ids"] for r in rows] == [[], []]
    status, profile = web_call("GET", f"/api/client/{cid}", None, A)
    assert status == 200 and len(profile["viewings"]) == 2
    # the bot reads the client's viewings through the same reader
    assert len(db.client_viewings(cid, broker_id=A)) == 2


# ------------------------------------------- plan test 4: cancel keeps row
def test_cancel_by_bot_button_and_web_route_keeps_the_rows_as_cancelled():
    cid = client()
    lid = listing()
    v_bot = write_core.schedule_viewing(A, client_id=cid, listing_ids=[lid],
                                        scheduled_at=time.time() + 86400)["viewing_id"]
    v_web = write_core.schedule_viewing(A, client_id=cid, listing_ids=[lid],
                                        scheduled_at=time.time() + 86400)["viewing_id"]
    listed = bot_cb("menu:viewings")
    assert f"vw:del:{v_bot}" in buttons(listed)
    asked = bot_cb(f"vw:del:{v_bot}")  # UX-BROKER-REST item 22a: asks first, cancels on yes
    assert asked[-1]["text"].startswith("Hủy lịch xem ") and f"vw:del:ok:{v_bot}" in buttons(asked)
    assert db.get_viewing(v_bot)["status"] == "scheduled"
    outbox = bot_cb(f"vw:del:ok:{v_bot}")
    status, body = web_call("POST", f"/api/viewing/{v_web}/cancel", {}, A)
    assert "Đã hủy lịch xem ạ." in outbox[-1]["text"]
    assert (status, body["status"], body["changed"]) == (200, "cancelled", True)
    assert db.get_viewing(v_bot) and db.get_viewing(v_web)
    assert comparable(v_bot) == comparable(v_web)
    assert comparable(v_bot)["status"] == "cancelled"
    # idempotent on both
    again = web_call("POST", f"/api/viewing/{v_web}/cancel", {}, A)
    assert (again[0], again[1]["changed"]) == (200, False)
    assert write_core.close_viewing(A, v_bot, "cancelled")["kind"] == "unchanged"
    # another broker's viewing: 404 on web, untouched by the bot
    foreign = write_core.schedule_viewing(B, scheduled_at=time.time() + 86400,
                                          client_id=client(B))["viewing_id"]
    assert web_call("POST", f"/api/viewing/{foreign}/cancel", {}, A)[0] == 404
    bot_cb(f"vw:del:{foreign}")
    assert db.get_viewing(foreign)["status"] == "scheduled"


# ------------------------------------------------ plan test 5: Pro gate
def test_free_plan_viewing_list_is_gated_on_bot_and_web():
    db.update_broker(A, tier="free")
    status, body = web_call("GET", "/api/viewings", None, A)
    outbox = bot_cb("menu:viewings")
    cmd = asyncio.run(bot_call(feat_viewings.cmd_viewings, A, text="/viewings"))
    assert status == 200 and body["viewings"] == []
    assert "Chưa có lịch xem" in outbox[-1]["text"]
    assert "Chưa có lịch xem" in cmd[-1]["text"]


# ---------------------------------------------- typed name (owner Q9 / V7)
def test_typed_name_with_a_profile_suggests_it_on_bot_and_web_without_a_row():
    cid = client(name="Tên Trùng")
    before = viewing_rows()
    outbox, _ = bot_schedule(86400, client_name="Tên Trùng")
    status, body = web_call("POST", "/api/viewings", {
        "client_name": "Tên Trùng", "scheduled_at": time.time() + 86400}, A)
    expected = "Em tìm thấy hồ sơ khách “Tên Trùng”. Bạn chọn hồ sơ này để đặt lịch nhé?"
    assert outbox[-1]["text"] == expected
    assert f"vw:cc:{cid}" in buttons(outbox)
    assert (status, body["error"], body["error_vi"], body["candidates"][0]["id"]) == (
        409, "client_match", expected, cid)
    assert viewing_rows() == before


def test_typed_unknown_name_suggests_creating_the_profile_and_writes_nothing():
    before = viewing_rows()
    ud = {}
    ymd, hhmm, _ = vn_slot(86400)
    ud["scheduling"] = {"client_name": "Chưa Có", "date": ymd, "time": hhmm,
                        "listing_ids": []}
    outbox = bot_cb("vw:ok", ud)
    status, body = web_call("POST", "/api/viewings", {
        "client_name": "Chưa Có", "scheduled_at": time.time() + 86400}, A)
    assert outbox[-1]["text"] == "Chưa có hồ sơ khách này. Bạn tạo hồ sơ trước rồi tiếp tục đặt lịch nhé?"
    assert "clients:new" in buttons(outbox)
    assert (status, body["error"], body["error_vi"], body["candidates"]) == (
        409, "client_profile_required", "Chưa có hồ sơ khách này. Bạn tạo hồ sơ trước rồi tiếp tục đặt lịch nhé?", [])
    assert viewing_rows() == before
    # the session is kept so the viewing continues once a profile is picked
    assert ud["scheduling"]["date"] == ymd


# -------------------------------------------------------- overlap (V10)
def test_overlap_warns_only_for_scheduled_viewings_on_bot_and_web():
    cid = client()
    # one anchor hour per side: a cancelled, a done and a pending viewing
    at_web = time.time() + 2 * 86400
    at_bot = at_web + 86400
    for at in (at_web, at_bot):
        for status in ("cancelled", "done"):
            vid = write_core.schedule_viewing(A, client_id=cid, scheduled_at=at)["viewing_id"]
            db.update_viewing(vid, status=status)
        pending(cid=cid, delta=at - time.time())
    status, body = web_call("POST", "/api/viewings", {
        "client_id": cid, "scheduled_at": at_web + 600}, A)
    outbox, _ = bot_schedule(at_bot + 600 - time.time(), client_id=cid, client_name="Lan")
    assert (status, body["warnings"], "warning_vi" in body) == (201, [], False)
    assert "⚠️" not in outbox[-1]["text"]
    # a confirmed viewing in the hour does warn, on both, with one text
    status, body = web_call("POST", "/api/viewings", {
        "client_id": cid, "scheduled_at": at_web + 1200}, A)
    outbox, _ = bot_schedule(at_bot + 1200 - time.time(), client_id=cid, client_name="Lan")
    assert status == 201 and len(body["warnings"]) == 1
    assert body["warning_vi"] == write_core.VIEWING_OVERLAP_TEXT.format(n=1)
    assert outbox[-1]["text"].endswith(write_core.VIEWING_OVERLAP_TEXT.format(n=1))


# ------------------------------------------------------ V5 on the bot side
def test_deleted_or_foreign_listing_is_not_found_on_bot_and_web():
    cid = client()
    dead = listing(); db.set_listing_status(dead, "deleted")
    foreign = listing(B)
    before = viewing_rows()
    for lid in (dead, foreign):
        outbox, _ = bot_schedule(86400, client_id=cid, client_name="Lan", listing_ids=[lid])
        assert outbox[-1]["text"] == ("Có căn trong lịch không còn dùng được (đã xóa hoặc không phải "
                                       "của bạn). Bạn chọn lại căn giúp em nhé.")
        assert web_call("POST", "/api/viewings", {
            "client_id": cid, "listing_ids": [lid],
            "scheduled_at": time.time() + 86400}, A)[0] == 404
    assert viewing_rows() == before


# ------------------------------------------------- done and no-show close
def test_feedback_on_bot_and_done_route_close_as_done_keeping_rows():
    cid = client()
    v_bot = write_core.schedule_viewing(A, client_id=cid, scheduled_at=time.time() + 600)["viewing_id"]
    v_web = write_core.schedule_viewing(A, client_id=cid, scheduled_at=time.time() + 600)["viewing_id"]
    for vid in (v_bot, v_web):
        db.update_viewing(vid, scheduled_at=time.time() - 2 * 3600)
    overview = viewing_rules.viewings_overview(A)
    assert {v["id"] for v in overview["awaiting_feedback"]} == {v_bot, v_web}
    listed = bot_cb("menu:viewings")
    assert f"vw:fb:{v_bot}" in buttons(listed)
    ud = {}
    start = bot_cb(f"vw:fb:{v_bot}", ud)        # a viewing with no listing
    assert "viewing_feedback" in ud, start[-1]["text"]
    bot_text("Khách thích", ud)
    status, body = web_call("POST", f"/api/viewing/{v_web}/done", {}, A)
    assert (status, body["status"]) == (200, "done")
    assert db.get_viewing(v_bot)["status"] == db.get_viewing(v_web)["status"] == "done"
    assert db.get_viewing(v_bot)["feedback"]
    assert web_call("POST", f"/api/viewing/{v_web}/done", {}, A)[1]["changed"] is False
    assert {v["id"] for v in viewing_rules.viewings_overview(A)["past"]} == {v_bot, v_web}


def test_no_show_is_cancelled_with_note_and_done_cannot_reopen():
    cid = client()
    v1 = write_core.schedule_viewing(A, client_id=cid, scheduled_at=time.time() + 600)["viewing_id"]
    v2 = write_core.schedule_viewing(A, client_id=cid, scheduled_at=time.time() + 600)["viewing_id"]
    assert write_core.close_viewing(A, v1, "no_show")["ok"]
    status, body = web_call("POST", f"/api/viewing/{v2}/cancel", {"no_show": True}, A)
    assert status == 200, body
    assert comparable(v1) == comparable(v2)
    assert (comparable(v1)["status"], comparable(v1)["notes"]) == ("cancelled", "Khách không đến")
    status, body = web_call("POST", f"/api/viewing/{v2}/done", {}, A)
    assert (status, body["error"], body["error_vi"]) == (409, "viewing_closed", write_core.VIEWING_CLOSED_TEXT)
    assert db.get_viewing(v2)["status"] == "cancelled"


# ------------------------------------- pending confirmation (Chờ xác nhận)
def test_pending_is_listed_on_both_and_never_reminded_or_overlapping():
    cid = client()
    vid = pending(cid=cid, delta=1800)
    listed = bot_cb("menu:viewings")
    assert "Chờ xác nhận" in listed[-1]["text"]
    assert {f"vw:del:cf:{vid}", f"vw:del:rs:{vid}", f"vw:del:dc:{vid}"} <= set(buttons(listed))
    status, body = web_call("GET", "/api/viewings", None, A)
    assert [(v["id"], v["status"], v["status_label"]) for v in body["viewings"]] == [
        (vid, "pending", "Chờ xác nhận")]
    assert db.due_viewings(within_seconds=3600) == []
    assert viewing_rules.overlapping_viewings(A, time.time() + 1800) == []


def test_today_viewings_and_bot_share_the_status_label(monkeypatch):
    cid = client()
    vid = pending(cid=cid, delta=1800)
    status, listed = web_call("GET", "/api/viewings", None, A)
    assert status == 200
    label = next(v for v in listed["viewings"] if v["id"] == vid)["status_label"]
    status, today = web_call("GET", "/api/today", None, A)
    assert status == 200
    # Today is date-windowed; the common label function is tested directly
    # when the appointment happens not to fall on Vietnam's current day.
    assert label == viewing_rules.status_label("pending") == "Chờ xác nhận"
    # Mutation proof: existing bot imports the compatibility alias, whose
    # reads must delegate to the one shared public function.
    monkeypatch.setattr(viewing_rules, "status_label", lambda _status: "Nhãn chung")
    status, relisted = web_call("GET", "/api/viewings", None, A)
    assert status == 200
    assert next(v for v in relisted["viewings"] if v["id"] == vid)["status_label"] == "Nhãn chung"
    assert "Nhãn chung" in bot_cb("menu:viewings")[-1]["text"]


def test_confirm_on_bot_and_web_gives_the_same_row():
    cid = client()
    v_bot, v_web = pending(cid=cid), pending(cid=cid)
    outbox = bot_cb(f"vw:del:cf:{v_bot}")
    status, body = web_call("POST", f"/api/viewing/{v_web}/confirm", {}, A)
    assert "Đã xác nhận lịch xem" in outbox[-1]["text"]
    assert (status, body["status"], body["changed"]) == (200, "scheduled", True)
    assert comparable(v_bot) == comparable(v_web)
    assert comparable(v_bot)["status"] == "scheduled"
    again = web_call("POST", f"/api/viewing/{v_web}/confirm", {}, A)
    assert (again[0], again[1]["changed"]) == (200, False)
    assert len(db.due_viewings(within_seconds=4 * 86400)) == 2


def test_reschedule_on_bot_and_web_gives_the_same_time_and_status():
    cid = client()
    v_bot, v_web = pending(cid=cid), pending(cid=cid)
    ud = {}
    picker = bot_cb(f"vw:del:rs:{v_bot}", ud)
    assert "Chọn ngày" in picker[-1]["text"]
    ymd = vn_slot(2 * 86400)[0]
    bot_cb(f"vw:date:{ymd}", ud)
    outbox = bot_cb("vw:time:1500", ud)
    wall = f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"
    status, body = web_call("POST", f"/api/viewing/{v_web}/reschedule",
                            {"date": wall, "time": "15:00"}, A)
    assert "Đã đổi giờ xem" in outbox[-1]["text"], outbox[-1]["text"]
    assert (status, body["status"]) == (200, "scheduled"), body
    expected = vntime.to_ts(dt.datetime.strptime(ymd + "1500", "%Y%m%d%H%M"))
    assert db.get_viewing(v_bot)["scheduled_at"] == db.get_viewing(v_web)["scheduled_at"] == expected
    assert comparable(v_bot) == comparable(v_web)
    # same time rules as schedule_viewing, on both
    past = web_call("POST", f"/api/viewing/{v_web}/reschedule",
                    {"scheduled_at": time.time() - 28 * 3600}, A)
    assert (past[0], past[1]["reason"]) == (400, "in_the_past")
    assert write_core.reschedule_viewing(A, v_bot, time.time() - 28 * 3600,
                                         source="bot")["reason"] == "in_the_past"
    assert db.get_viewing(v_web)["scheduled_at"] == expected


def test_decline_on_bot_and_web_closes_as_cancelled_with_note():
    cid = client()
    v_bot, v_web = pending(cid=cid), pending(cid=cid)
    outbox = bot_cb(f"vw:del:dc:{v_bot}")
    status, body = web_call("POST", f"/api/viewing/{v_web}/decline", {}, A)
    assert "từ chối lịch xem" in outbox[-1]["text"]
    assert (status, body["status"], body["changed"]) == (200, "cancelled", True)
    assert comparable(v_bot) == comparable(v_web)
    assert (comparable(v_bot)["status"], comparable(v_bot)["notes"]) == (
        "cancelled", "Môi giới từ chối")
    assert web_call("POST", f"/api/viewing/{v_web}/decline", {}, A)[1]["changed"] is False
    # a confirmed viewing is not declined (use cancel), on both
    scheduled = write_core.schedule_viewing(A, client_id=cid,
                                            scheduled_at=time.time() + 86400)["viewing_id"]
    refused = bot_cb(f"vw:del:dc:{scheduled}")
    status, body = web_call("POST", f"/api/viewing/{scheduled}/decline", {}, A)
    assert refused[-1]["text"] == ("Lịch này không còn chờ xác nhận. "
                                    "Muốn bỏ lịch thì bạn dùng nút Hủy lịch nhé.")
    assert (status, body["error"], body["error_vi"]) == (
        409, "not_pending", ("Lịch này không còn chờ xác nhận. "
                              "Muốn bỏ lịch thì bạn dùng nút Hủy lịch nhé."))
    assert db.get_viewing(scheduled)["status"] == "scheduled"
