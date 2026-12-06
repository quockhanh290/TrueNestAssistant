"""Round-13 T checks (Hôm nay, bản tin, nhắc việc, đồng hồ giả).

Each code builds its own state, moves the fake clock, drives the real
five-minute dispatcher (feat_reminders.reminder_tick), the real outbox poller
and the real bot/web entry points, and has its own assertions.  Helpers only
BUILD state, MOVE the clock or CALL an entry point.  Plan expectations the
product does not meet are collected as "THIẾU SẢN PHẨM: ..." after every real
check passed.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import datetime
import re
import sqlite3
from pathlib import Path

import bot as bot_module
import db
from broker_clients import feat_match
from reminders import feat_notify
from reminders import feat_reminders
from db import today as today_db
from scripts.e2e import rid_data
from scripts.e2e.fake_clock import VN
from scripts.e2e.scenario_support import (check, counters, periodic_messages, pub, result,
                                           run_server, stop_server)
from scripts.e2e.scenarios.e import api, finish, gap
from scripts.e2e.scenarios.s import TOKEN_RE, make_broker, public_base

ROOT = Path(__file__).resolve().parents[3]
START = datetime.datetime(2026, 10, 26, 0, 0, tzinfo=VN)
MARKS = [("morning", "Chào buổi sáng"), ("midday", "Nghỉ trưa"), ("evening", "Tổng kết hôm nay"),
         ("pre", "nữa là lịch xem nhà"), ("feedback", "Khách phản ứng thế nào"),
         ("booking", "đặt lịch"), ("trial", "lượt dùng thử"), ("quality", "đang có điểm")]
DEAD_WORD = re.compile(r"(?<!\w)[Aa]nh(?!\w)")
AGE_COLUMNS = ("created_at", "updated_at", "confirmed_at", "last_contact_at", "last_seen_at", "scheduled_at", "closed_at")
OWNER_COLUMN = {"tg_listings": "broker_id", "clients": "broker_id", "viewings": "broker_id",
                "deals": "broker_id", "brokers": "user_id"}


# ---------------------------------------------------------------- builders / callers
def set_clock(sim, hour, minute=0, day=0):
    sim.clock.current = START + datetime.timedelta(days=day, hours=hour, minutes=minute)


def ts_at(hour, minute=0, day=0):
    return (START + datetime.timedelta(days=day, hours=hour, minutes=minute)).timestamp()


def age_rows(sim, uid, days):
    """Move every stored time of one broker back, so the seed becomes older events."""
    with sqlite3.connect(sim.db_path) as conn:
        for table, owner in OWNER_COLUMN.items():
            have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
            for column in [c for c in AGE_COLUMNS if c in have]:
                conn.execute(f"UPDATE {table} SET {column} = {column} - ? WHERE {owner} = ? AND {column} IS NOT NULL",
                             (days * 86400, uid))


def age_one(sim, table, row_id, days):
    with sqlite3.connect(sim.db_path) as conn:
        have = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
        for column in [c for c in AGE_COLUMNS if c in have]:
            conn.execute(f"UPDATE {table} SET {column} = {column} - ? WHERE id = ? AND {column} IS NOT NULL",
                         (days * 86400, row_id))


def kind_of(text):
    return next((kind for kind, marker in MARKS if marker in text), "other")


def keyboard(item):
    return [b for row in getattr(item.get("markup"), "inline_keyboard", None) or [] for b in row]


def auto(sim, uid, start=0):
    """Messages the bot sent by itself to one broker since outbox position ``start``."""
    rows = []
    for item in sim.bot.outbox[start:]:
        if item.get("kind") == "send" and item.get("chat_id") == uid:
            text = item.get("text") or ""
            rows.append({"text": text, "kind": kind_of(text), "labels": [b.text for b in keyboard(item)],
                         "data": [b.callback_data or "" for b in keyboard(item)],
                         "lines": len([l for l in text.split("\n") if l.strip()])})
    return rows


def tick(sim, hour, minute=0, day=0):
    set_clock(sim, hour, minute, day)
    sim.bot.run(feat_reminders.reminder_tick(sim.bot.ctx(0), now=sim.clock.now()))


def poll(sim):
    sim.bot.run(feat_match.process_outbox_notifications(sim.bot.ctx(0)))


def minutes(step, first=(7, 50), last=(22, 30)):
    out, t = [], first[0] * 60 + first[1]
    while t <= last[0] * 60 + last[1]:
        out.append((t // 60, t % 60))
        t += step
    return out


def run_ticks(sim, uid, times, day=0):
    """Tick at each time; return [(HH:MM, message)] of what the broker received."""
    out = []
    for hour, minute in times:
        before = len(sim.bot.outbox)
        tick(sim, hour, minute, day)
        out.extend((f"{hour:02d}:{minute:02d}", m) for m in auto(sim, uid, before))
    return out


def add_viewing(sim, uid, hour, minute, day, cid, lid, name):
    return db.create_viewing(uid, client_id=cid, client_name=name, listing_id=lid,
                             scheduled_at=ts_at(hour, minute, day))


def renter_books(sim, uid, lid, serial, ip):
    """A renter opens a real /s/ page of the broker and books the next day."""
    with public_base():
        status, shared = api(sim, "POST", "/api/share", {"listing_ids": [lid], "lang": "vi"}, uid=uid)
    token = TOKEN_RE.search(shared["message"]).group(1)
    date = (sim.clock.now() + datetime.timedelta(days=1)).strftime("%Y-%m-%d")
    srv, thread, base = run_server()
    try:
        code, _, raw = pub(base, "POST", f"/s/{token}/book",
                           {"listing_id": lid, "name": f"Khach SIM-{serial}", "phone": f"0900{serial:06d}",
                            "preferred_date": date, "note": ""}, ip=ip)
    finally:
        stop_server(srv, thread)
    return code, raw


def set_pref(sim, uid, pref, enabled):
    return api(sim, "PUT", "/api/notify/prefs", {"pref": pref, "enabled": enabled}, uid=uid)


def week(sim, uid, days):
    """Working days: events at 07:00, ticks every 10 minutes, the broker does half of what is asked."""
    ledger, replies = [], []
    k1, lid = sim.seed["clients"]["K1"], sim.seed["listings"][0]
    for day in range(days):
        set_clock(sim, 7, 0, day)
        vid = add_viewing(sim, uid, 16, 0, day, k1, lid, "Khách Thử 01")
        db.create_client(uid, name=f"Khách Mới {day}", status="new", requirements_raw="x", requirements={"bedrooms": 2.0})
        for hour, minute in minutes(10):
            before = len(sim.bot.outbox)
            tick(sim, hour, minute, day)
            for m in auto(sim, uid, before):
                ledger.append((day, f"{hour:02d}:{minute:02d}", m))
                mark = len(sim.bot.outbox)
                if day % 2 == 1 and "vw:seen:" + vid in m["data"]:
                    sim.bot.tap(uid, "vw:seen:" + vid)
                if m["kind"] == "evening" and day % 2 == 1:
                    sim.bot.tap(uid, "eve:now")
                    sim.bot.tap(uid, "eve:done")
                elif m["kind"] == "evening":
                    sim.bot.tap(uid, "eve:later")
                replies.extend(i.get("text") or "" for i in sim.bot.outbox[mark:] if i.get("chat_id") == uid)
    return ledger, replies


def norm_items(text):
    """Lines that name one piece of work, with numbers masked, so repeats can be counted."""
    items = []
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("•") or re.match(r"^\d+\.", line):
            items.append(re.sub(r"\d+", "#", re.sub(r"^(•|\d+\.)\s*", "", line)))
    return items


def longest_run(sequence_of_sets):
    best, run = 0, {}
    for items in sequence_of_sets:
        run = {i: run.get(i, 0) + 1 for i in set(items)}
        best = max([best] + list(run.values()))
    return best


# ---------------------------------------------------------------- T1 .. T9
def T1(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 7, 0)
    age_rows(sim, uid, 1)
    got = run_ticks(sim, uid, [(7, 30), (8, 5), (8, 10), (9, 0), (10, 55), (12, 5), (13, 0), (15, 0), (18, 0), (21, 5), (22, 0)])
    kinds = [m["kind"] for _, m in got]
    check(kinds == ["morning"], "T1 chỉ 1 tin tự gửi", f"nhận {kinds} lúc {[t for t, _ in got]}")
    when, brief = got[0]
    check(when == "08:05", "T1 tin sáng ra ở lần kiểm đầu sau 08:00", f"ra lúc {when}")
    check("Chào buổi sáng anh!" in brief["text"] and "3 căn thiếu thông tin" in brief["text"],
          "T1 tin sáng gọi anh và nêu 3 căn thiếu thông tin", brief["text"][:300])
    check(len(brief["labels"]) <= 6, "T1 tin sáng không quá 6 nút", repr(brief["labels"]))
    with sqlite3.connect(sim.db_path) as conn:
        sent = conn.execute("SELECT COUNT(*) FROM reminder_log WHERE broker_id = ? AND kind = 'morning_brief' AND status = 'sent'", (uid,)).fetchone()[0]
    check(sent == 1, "T1 sổ nhắc có đúng 1 dòng morning_brief đã gửi", f"{sent}")
    print(f"T1 đo: giờ {when} · {brief['lines']} dòng · {len(brief['labels'])} nút · {len(brief['text'])} ký tự")
    gap(gaps, brief["lines"] <= 12, "T1 tin sáng <= 12 dòng (bảng 8.2)", f"{brief['lines']} dòng")
    finish(gaps)
    return result("T1", ["ngày không sự kiện mới: 1 tin"], sim, start)


def T2(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 7, 0)
    age_rows(sim, uid, 1)
    k1 = sim.seed["clients"]["K1"]
    silent = db.create_client(uid, name="Khách Thử 05", status="new", requirements_raw="x", requirements={"bedrooms": 2.0})
    age_one(sim, "clients", silent, 6)
    log = run_ticks(sim, uid, minutes(5, (7, 50), (8, 15)))
    set_clock(sim, 8, 20)
    vid = add_viewing(sim, uid, 15, 0, 0, k1, sim.seed["listings"][0], "Khách Thử 01")
    log += run_ticks(sim, uid, minutes(5, (8, 25), (9, 55)))
    set_clock(sim, 10, 0)
    before = len(sim.bot.outbox)
    code, raw = renter_books(sim, uid, sim.seed["listings"][1], 21, "198.51.100.21")
    poll(sim); poll(sim)
    booking = auto(sim, uid, before)
    check(code == 200 and len(booking) == 1 and booking[0]["kind"] == "booking" and "vw:cf:" in " ".join(booking[0]["data"]),
          "T2 khách đặt lịch từ /s/ báo đúng 1 tin có nút Xác nhận", f"HTTP {code} {raw[:80]} tin {[(m['kind'], m['labels']) for m in booking]}")
    log += run_ticks(sim, uid, minutes(5, (10, 5), (10, 55)))
    set_clock(sim, 11, 0)
    before = len(sim.bot.outbox)
    listing_body = {"fields": {
        "building_name": "SIM-T2-MATCH", "district": sim.seed["district"], "bedrooms": 2, "bathrooms": 1, "area_m2": 60,
        "price_vnd": 11_000_000, "primary_phone": "0900000002", "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-11-01", "min_lease_months": 3, "deposit_months": 1, "pet_policy": "not_allowed",
        "photo_add_urls": ["https://example.com/e2e-t2.jpg"]}}
    from listings import write_core
    submit_returns = []
    submit_original = write_core.submit_listing

    def traced_submit(*args, **kwargs):
        returned = submit_original(*args, **kwargs)
        submit_returns.append(returned)
        return returned

    write_core.submit_listing = traced_submit
    try:
        status, created = api(sim, "POST", "/api/listings", listing_body, uid=uid)
    finally:
        write_core.submit_listing = submit_original
    if submit_returns and submit_returns[-1].get("kind") == "possible_duplicate":
        submit_original = write_core.submit_listing
        write_core.submit_listing = traced_submit
        try:
            status, created = api(sim, "POST", "/api/listings",
                                  dict(listing_body, duplicate_action="new"), uid=uid)
        finally:
            write_core.submit_listing = submit_original
    check(status == 201, "T2 tạo căn mới khớp K1", f"HTTP {status}: {created}")
    poll(sim)
    after_listing = auto(sim, uid, before)
    with sqlite3.connect(sim.db_path) as conn:
        outbox_rows = conn.execute("SELECT ntype, payload FROM outbox_notifications").fetchall()
        remind_rows = conn.execute("SELECT kind, ref_id, status FROM reminder_log WHERE broker_id=?", (uid,)).fetchall()
    from db import matching
    gate_auto = db.gate.feature_refusal(uid, "auto_match")
    created_id = (created.get("id") or created.get("listing_id")) if isinstance(created, dict) else None
    submit_kind = submit_returns[-1].get("kind") if submit_returns else None
    duplicate_rows = db.find_potential_duplicates(
        uid, (db.get_listing(created_id) or {}).get("parsed") or {}, exclude_id=created_id) if created_id else []
    match_result = matching.listing_clients(uid, db.get_listing(created_id), limit=None) if created_id else {}
    match_trace = [{"client": (x.get("client") or {}).get("id"), "score": x.get("score"),
                    "threshold": x.get("threshold"), "accepted": x.get("matched")}
                   for x in match_result.get("items", [])]
    print(f"T2 trace: POST status={status} response_kind={created.get('kind') if isinstance(created, dict) else None}; "
          f"submit_return_kind={submit_kind}; find_potential_duplicates={[r.get('id') for r in duplicate_rows]}; "
          f"listing_id={created_id}; "
          f"write_core queue expected=listing_match; outbox={outbox_rows}; "
          f"feat_match dispatch ntype={[r[0] for r in outbox_rows]}; "
          f"gate auto_match={gate_auto}; notify_match={db.get_notify_prefs(uid).get('notify_match')}; "
          f"listing_clients={match_trace}; remindlog={remind_rows}")
    if not any(r[0] == "listing_match" for r in outbox_rows):
        print("T2 dừng tại write_core.py:134-135: không queue listing_match; giá trị ntype="
              f"{[r[0] for r in outbox_rows]}")
    matched = [row.get("listing", {}).get("id") for row in matching.client_matches(uid, db.get_client(k1)).get("items", [])]
    print(f"T2 dò: match K1={matched} prefs={db.get_notify_prefs(uid)} outbox={outbox_rows} remindlog={remind_rows}")
    log += run_ticks(sim, uid, minutes(5, (11, 5), (22, 30)))
    kinds = [m["kind"] for _, m in log]
    check(kinds.count("morning") == 1 and kinds.count("pre") == 1 and kinds.count("feedback") == 1,
          "T2 tin sáng, nhắc trước giờ xem, hỏi kết quả: mỗi loại đúng 1 lần", f"{kinds}")
    pre_time = next(t for t, m in log if m["kind"] == "pre")
    fb_time = next(t for t, m in log if m["kind"] == "feedback")
    check("13:55" <= pre_time <= "14:50" and "17:00" <= fb_time <= "17:10", "T2 giờ nhắc đúng cửa sổ", f"pre {pre_time}, feedback {fb_time}")
    with sqlite3.connect(sim.db_path) as conn:
        dup = conn.execute("SELECT COUNT(*) FROM reminder_log WHERE broker_id = ? AND ref_id = ?", (uid, vid)).fetchone()[0]
    check(dup == 2, "T2 sổ nhắc: lịch xem có đúng 2 dòng (trước giờ, hỏi kết quả)", f"{dup}")
    periodic = periodic_messages([m for _, m in log])
    day_total = len(periodic)
    print(f"T2 count: periodic={len(periodic)} booking={len(booking)} listing_match={len(after_listing)} periodic_total={day_total}")
    morning = next(m for _, m in log if m["kind"] == "morning")
    late = [m["text"] for _, m in log if m["kind"] in ["midday", "evening"]]
    repeats = sum(1 for t in [morning["text"]] + late if "Khách Thử 05" in t or "khách cần gọi" in t)
    gap(gaps, len(after_listing) == 1, "T2 căn mới khớp khách báo 1 tin ngay lúc đó", f"{len(after_listing)} tin (S8: bot không đẩy tin khớp)")
    gap(gaps, repeats <= 1, "T2 tin trưa/tối không nhắc lại việc đã báo buổi sáng", f"Khách Thử 05 xuất hiện ở {repeats} tin")
    gap(gaps, day_total <= 3, "T2 ngày bận <= 3 tin tự gửi", f"{day_total} tin: {kinds + ['booking'] * len(booking)}")
    finish(gaps)
    return result("T2", ["ngày bận, mỗi việc báo một lần"], sim, start)


def T3(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 7, 0)
    age_rows(sim, uid, 1)
    ledger, replies = week(sim, uid, 7)
    cap_ledger = [(d, t, m) for d, t, m in ledger if periodic_messages([m])]
    per_day = [sum(1 for d, _, _ in cap_ledger if d == day) for day in range(7)]
    kinds = [m["kind"] for _, _, m in ledger]
    check(kinds.count("morning") == 7 and kinds.count("pre") == 7 and kinds.count("feedback") == 7,
          "T3 7 ngày: 7 tin sáng, 7 nhắc trước giờ, 7 hỏi kết quả (mỗi cái đúng 1 lần)", f"{ {k: kinds.count(k) for k in set(kinds)} }")
    with sqlite3.connect(sim.db_path) as conn:
        sent = conn.execute("SELECT COUNT(*) FROM reminder_log WHERE broker_id = ? AND status = 'sent' "
                            "AND kind NOT IN ('client_backlog', 'digest_morning_cleanup')", (uid,)).fetchone()[0]
        backlog_rows = conn.execute("SELECT COUNT(*) FROM reminder_log WHERE broker_id = ? AND kind = 'client_backlog'", (uid,)).fetchone()[0]
    check(sent == len(ledger) and backlog_rows >= 7, "T3 số dòng sổ nhắc có tin riêng = số tin bot đã gửi; việc tồn ghi sổ trong tin sáng",
          f"sổ {sent}, hộp thư {len(ledger)}, việc tồn {backlog_rows}")
    check(any("Ngủ ngon" in r for r in replies) and any("mai 8h em nhắc" in r for r in replies),
          "T3 môi giới đã bấm cả 'Làm luôn → Xong' và 'Để mai'", f"{len(replies)} câu trả lời")
    run = longest_run([set(norm_items(m["text"])) for _, _, m in cap_ledger])
    total = len(cap_ledger)
    print(f"T3 đo: tin/ngày {per_day} · tuần {total} · việc lặp dài nhất {run} tin liên tiếp")
    gap(gaps, max(per_day) <= 3, "T3 mỗi ngày <= 3 tin tự gửi", f"tin/ngày {per_day}")
    gap(gaps, total <= 21, "T3 khoảng 20 tin/tuần", f"{total} tin")
    gap(gaps, run <= 3, "T3 nhắc tối đa 3 lần rồi gộp", f"một việc ở {run} tin liên tiếp")
    finish(gaps)
    return result("T3", ["7 ngày liên tục, làm một nửa"], sim, start)


def T4(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 7, 0)
    age_rows(sim, uid, 1)
    k1, lid = sim.seed["clients"]["K1"], sim.seed["listings"][0]
    silent = db.create_client(uid, name="Khách Thử 05", status="new", requirements_raw="x", requirements={"bedrooms": 2.0})
    age_one(sim, "clients", silent, 6)
    # --- nhắc lịch xem: tắt bằng nút của tin, bật lại bằng mini app
    set_clock(sim, 8, 20)
    add_viewing(sim, uid, 9, 30, 0, k1, lid, "Khách Thử 01")
    sim.bot.tap(uid, "notify:off:notify_viewing")
    check(db.get_notify_prefs(uid)["notify_viewing"] is False, "T4 nút 'Tắt thông báo này' tắt notify_viewing", repr(db.get_notify_prefs(uid)))
    off = run_ticks(sim, uid, minutes(10, (8, 30), (11, 40)))
    seen = [(t, m["kind"]) for t, m in off if m["kind"] in ["pre", "feedback"]]
    check(seen == [], "T4 notify_viewing tắt: 0 nhắc trước giờ, 0 hỏi kết quả", f"{seen}")
    status, body = set_pref(sim, uid, "notify_viewing", True)
    check(status == 200 and body["enabled"] is True and db.get_notify_prefs(uid)["notify_viewing"] is True, "T4 mini app bật lại notify_viewing", f"HTTP {status}: {body}")
    set_clock(sim, 12, 20)
    add_viewing(sim, uid, 13, 30, 0, k1, lid, "Khách Thử 01")
    on = run_ticks(sim, uid, minutes(10, (12, 30), (15, 40)))
    seen = [m["kind"] for _, m in on if m["kind"] in ["pre", "feedback"]]
    check(seen == ["pre", "feedback"], "T4 notify_viewing bật lại: lịch xem mới có đủ nhắc trước giờ + hỏi kết quả", f"{[(t, m['kind']) for t, m in on]}")
    # --- bản tin sáng/trưa/tối (notify_digest)
    set_pref(sim, uid, "notify_digest", False)
    set_clock(sim, 7, 0, 1)
    add_viewing(sim, uid, 15, 0, 1, k1, lid, "Khách Thử 01")
    off = run_ticks(sim, uid, minutes(10), 1)
    check(sorted(m["kind"] for _, m in off) == ["feedback", "morning", "pre"], "T4 notify_digest tắt: không tin trưa, không tin tối", f"{[(t, m['kind']) for t, m in off]}")
    brief = next(m for _, m in off if m["kind"] == "morning")
    check("📌 Hôm nay" not in brief["text"] and "Tắt bản tin sáng" not in brief["labels"],
          "T4 notify_digest tắt: tin sáng không còn mục Hôm nay và nút Tắt bản tin sáng", brief["text"][:300])
    set_pref(sim, uid, "notify_digest", True)
    set_clock(sim, 7, 0, 2)
    add_viewing(sim, uid, 15, 0, 2, k1, lid, "Khách Thử 01")
    on = run_ticks(sim, uid, minutes(10), 2)
    brief = next(m for _, m in on if m["kind"] == "morning")
    check(sorted(m["kind"] for _, m in on) == ["evening", "feedback", "morning", "pre"] and "📌 Hôm nay" in brief["text"],
          "T4 notify_digest bật lại: chỉ digest có việc mới và mục Hôm nay trở lại", f"{[(t, m['kind']) for t, m in on]}")
    # --- nhắc việc tồn (notify_followup)
    set_pref(sim, uid, "notify_followup", False)
    off = run_ticks(sim, uid, minutes(10, (8, 0), (10, 30)), 3)
    brief = next(m for _, m in off if m["kind"] == "morning")
    check("📌 Việc khách hàng" not in brief["text"] and "Tắt nhắc follow-up" not in brief["labels"],
          "T4 notify_followup tắt: tin sáng không còn mục Việc khách hàng", brief["text"][:300])
    set_pref(sim, uid, "notify_followup", True)
    fresh = db.create_client(uid, name="Khách Thử 06", status="new", requirements_raw="x", requirements={"bedrooms": 2.0})
    age_one(sim, "clients", fresh, 6)
    on = run_ticks(sim, uid, minutes(10, (8, 0), (10, 30)), 4)
    brief = next(m for _, m in on if m["kind"] == "morning")
    check("📌 Việc khách hàng" in brief["text"] and "Khách Thử 06" in brief["text"],
          "T4 notify_followup bật lại: mục Việc khách hàng nêu Khách Thử 06", brief["text"][:300])
    # --- khách đặt lịch (notify_booking)
    set_clock(sim, 10, 0, 5)
    set_pref(sim, uid, "notify_booking", False)
    before = len(sim.bot.outbox)
    code, raw = renter_books(sim, uid, sim.seed["listings"][1], 41, "198.51.100.41")
    poll(sim)
    check(code == 200 and auto(sim, uid, before) == [], "T4 notify_booking tắt: khách đặt lịch, 0 tin", f"HTTP {code} {[m['kind'] for m in auto(sim, uid, before)]}")
    set_pref(sim, uid, "notify_booking", True)
    before = len(sim.bot.outbox)
    code, raw = renter_books(sim, uid, sim.seed["listings"][1], 42, "198.51.100.42")
    poll(sim)
    check(code == 200 and [m["kind"] for m in auto(sim, uid, before)] == ["booking"], "T4 notify_booking bật lại: lần đặt kế có 1 tin", f"HTTP {code} {[m['kind'] for m in auto(sim, uid, before)]}")
    # --- lượt dùng thử (notify_trial) qua hàng đợi thật
    set_pref(sim, uid, "notify_trial", False)
    before = len(sim.bot.outbox)
    db.queue_notification("trial_expiring", payload={"broker_id": uid, "feature": "send2client", "remaining": 1})
    poll(sim)
    check(auto(sim, uid, before) == [], "T4 notify_trial tắt: 0 tin", repr([m["kind"] for m in auto(sim, uid, before)]))
    set_pref(sim, uid, "notify_trial", True)
    before = len(sim.bot.outbox)
    db.queue_notification("trial_expiring", payload={"broker_id": uid, "feature": "send2client", "remaining": 1})
    poll(sim)
    check([m["kind"] for m in auto(sim, uid, before)] == ["trial"], "T4 notify_trial bật lại: 1 tin", repr([m["kind"] for m in auto(sim, uid, before)]))
    # --- chất lượng tin (notify_quality)
    set_pref(sim, uid, "notify_quality", False)
    before = len(sim.bot.outbox)
    sim.bot.run(feat_notify.notify_quality_drop(sim.bot.ctx(uid), uid, lid, 80, 40, ["Thiếu ảnh"]))
    check(auto(sim, uid, before) == [], "T4 notify_quality tắt: 0 tin", repr(auto(sim, uid, before)))
    set_pref(sim, uid, "notify_quality", True)
    sim.bot.run(feat_notify.notify_quality_drop(sim.bot.ctx(uid), uid, lid, 80, 40, ["Thiếu ảnh"]))
    check([m["kind"] for m in auto(sim, uid, before)] == ["quality"], "T4 notify_quality bật lại: 1 tin", repr([m["kind"] for m in auto(sim, uid, before)]))
    with sqlite3.connect(sim.db_path) as conn:
        skipped = conn.execute("SELECT COUNT(*) FROM reminder_log WHERE broker_id = ? AND status = 'skipped_pref'", (uid,)).fetchone()[0]
    print(f"T4 đo: {skipped} dòng sổ 'skipped_pref' (tin bỏ qua lúc tắt, không bù khi bật lại)")
    # owner 25/10: switching back on never re-sends what was skipped while off; the ledger keeps the skip, and the re-enabled run above carried only the new viewing
    check(skipped >= 1, "T4 bật lại không gửi bù: tin bỏ qua lúc tắt vẫn nằm trong sổ skipped_pref (quyết định 25/10)", f"{skipped} dòng skipped_pref")
    finish(gaps)
    return result("T4", ["tắt/bật từng công tắc"], sim, start)


def T5(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 17, 0, -1)
    age_rows(sim, uid, 1)
    k1, lid = sim.seed["clients"]["K1"], sim.seed["listings"][0]
    add_viewing(sim, uid, 6, 45, 0, k1, lid, "Khách Thử 01")
    add_viewing(sim, uid, 19, 0, -1, k1, lid, "Khách Thử 01")
    evening = run_ticks(sim, uid, [(21, 5), (21, 35), (22, 5)], -1)
    night = run_ticks(sim, uid, minutes(30, (22, 35), (23, 59)), -1) + run_ticks(sim, uid, minutes(30, (0, 5), (7, 55)), 0)
    morning = run_ticks(sim, uid, [(8, 5), (8, 10), (8, 15), (8, 30)], 0)
    night_kinds = [m["kind"] for _, m in night]
    check([k for k in night_kinds if k != "pre"] == [], "T5 đêm 22:35–07:55: không bản tin, không hỏi kết quả, không nhắc tồn", f"{[(t, m['kind']) for t, m in night]}")
    check([m["kind"] for _, m in morning].count("morning") == 1, "T5 08:05–08:30: đúng 1 tin sáng", f"{[(t, m['kind']) for t, m in morning]}")
    check(any(m["kind"] == "feedback" for _, m in morning), "T5 hỏi kết quả của buổi xem 19:00 chỉ tới sau 08:00", f"{[(t, m['kind']) for t, m in morning]}")
    check(night_kinds.count("pre") <= 1, "T5 lịch 06:45 nhắc tối đa 1 lần", f"{night_kinds}")
    pre_times = [t for t, m in night if m["kind"] == "pre"]
    print(f"T5 đo: nhắc trước giờ trong đêm lúc {pre_times}; tin lúc 21–22:30: {[(t, m['kind']) for t, m in evening]}")
    check(len(pre_times) == 1, "T5 nhắc lịch luôn gửi kể cả giờ yên lặng", f"gửi lúc {pre_times}")
    gap(gaps, evening == [], "T5 tin tối 21:00–22:30 nằm trong giờ yên lặng (feat_reminders.in_quiet_hours = trước 8 giờ hoặc từ 21 giờ)", f"{[(t, m['kind']) for t, m in evening]}")
    check(sum(1 for _, m in morning if m["kind"] == "morning") == 1, "T5 chỉ một digest sáng", f"{len(morning)} tin: {[m['kind'] for _, m in morning]}")
    finish(gaps)
    return result("T5", ["giờ yên lặng"], sim, start)


def T6(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 7, 0)
    k1, k2, lids = sim.seed["clients"]["K1"], sim.seed["clients"]["K2"], sim.seed["listings"]
    age_one(sim, "tg_listings", lids[2], 20)
    set_clock(sim, 9, 0)
    vid = add_viewing(sim, uid, 11, 0, 0, k1, lids[0], "Khách Thử 01")
    db.update_client(k2, broker_id=uid, urgency="urgent")
    set_clock(sim, 10, 0)

    def bot_lines():
        before = len(sim.bot.outbox)
        sim.bot.run(bot_module.cmd_menu(sim.bot.update(uid, "/menu"), sim.bot.ctx(uid)))
        text = [i["text"] for i in sim.bot.outbox[before:] if i.get("chat_id") == uid][-1]
        return text.split("\n")[1:], text

    status, app = api(sim, "GET", "/api/today")
    check(status == 200, "T6 GET /api/today", f"HTTP {status}")
    expected = [f"• {i['label']}" + (f" — {i['sub']}" if i["sub"] else "") for i in app["today_items"]]
    lines, text = bot_lines()
    check([i["kind"] for i in app["today_items"]] == ["viewing", "stale", "missing_info"], "T6 thứ tự app: lịch xem → tin cần làm mới → thiếu thông tin", repr(app["today_items"]))
    check(len(lines) == 3 and all(i["label"] in " ".join(lines) for i in app["today_items"]), "T6 /menu cùng 3 ý với app", f"bot {lines} app {expected}")
    check(app["today_items"][0]["label"] == "Khách Thử 01" and app["today_items"][0]["sub"].startswith("11:00"), "T6 dòng đầu là buổi xem 11:00 của Khách Thử 01", repr(app["today_items"][0]))
    tick(sim, 10, 5)
    brief = next(m for m in auto(sim, uid) if m["kind"] == "morning")
    section = brief["text"].split("📌 Hôm nay:\n")[1].split("\n\n")[0].split("\n")
    check(len(section) >= 3 and all(line.split(" — ")[0] in "\n".join(section[:3]) for line in lines), "T6 bản tin sáng cùng 3 ý /menu", f"brief {section[:4]} menu {lines}")
    hub = (ROOT / "webapp" / "static" / "v2" / "pages-hub.js").read_text(encoding="utf-8")
    check("today_items" in hub, "T6 trang chính mini app đọc today_items (không tự chọn việc)", "pages-hub.js không dùng today_items")
    db.update_viewing(vid, status="done")
    status, app2 = api(sim, "GET", "/api/today")
    expected2 = [f"• {i['label']}" + (f" — {i['sub']}" if i["sub"] else "") for i in app2["today_items"]]
    lines2, _ = bot_lines()
    check(len(lines2) == 3 and [i["kind"] for i in app2["today_items"]] == ["stale", "missing_info", "followup"] and app2["today_items"][2]["label"] == "Khách Thử 02",
          "T6 buổi xem xong: cả hai bề mặt bỏ buổi xem và hiện khách gấp Khách Thử 02", f"bot {lines2} app {expected2}")
    gap(gaps, [c["name"] for c in app2["followups"]][:1] == [app2["today_items"][2]["label"]], "T6 danh sách followups của app cùng khách đầu với dòng Hôm nay", repr([c["name"] for c in app2["followups"]]))
    finish(gaps)
    return result("T6", ["Hôm nay bot = app"], sim, start)


def T7(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 7, 0)
    age_rows(sim, uid, 1)
    k1, lid = sim.seed["clients"]["K1"], sim.seed["listings"][0]
    set_clock(sim, 6, 0)
    missed = add_viewing(sim, uid, 9, 10, 0, k1, lid, "Khách Thử 01")
    soon = add_viewing(sim, uid, 9, 50, 0, k1, lid, "Khách Thử 01")
    before_down = run_ticks(sim, uid, [(7, 0), (7, 5), (7, 10), (7, 15), (7, 20), (7, 25), (7, 30)])
    check(before_down == [], "T7 trước khi bot dừng (07:00–07:30) không có tin nào", f"{[(t, m['kind']) for t, m in before_down]}")
    back = run_ticks(sim, uid, [(9, 30), (9, 35), (9, 40), (9, 45), (10, 0), (10, 30)])
    kinds = [m["kind"] for _, m in back]
    check(kinds.count("morning") == 1, "T7 chạy lại 09:30: tin sáng ra đúng 1 lần", f"{[(t, m['kind']) for t, m in back]}")
    first_two = sorted((t, m["kind"]) for t, m in back[:2])
    check(first_two == [("09:30", "morning"), ("09:30", "pre")], "T7 tin sáng và nhắc lịch 09:50 cùng ra ở lần kiểm đầu sau khi chạy lại", f"{[(t, m['kind']) for t, m in back]}")
    check(kinds.count("pre") == 1 and next(t for t, m in back if m["kind"] == "pre") == "09:30", "T7 lịch 09:50 vẫn nhắc đúng 1 lần ở lần kiểm 09:30", f"{[(t, m['kind']) for t, m in back]}")
    with sqlite3.connect(sim.db_path) as conn:
        rows = dict(conn.execute("SELECT ref_id, COUNT(*) FROM reminder_log WHERE kind = 'viewing_pre' GROUP BY ref_id").fetchall())
    check(rows.get(missed, 0) == 0 and rows.get(soon, 0) == 1, "T7 lịch 09:10 đã qua lúc chạy lại: không nhắc bù; lịch 09:50: 1 dòng sổ", f"sổ {rows}")
    check(kinds.count("feedback") == 0, "T7 không hỏi kết quả buổi 09:10 trước 2 giờ sau giờ hẹn", f"{kinds}")
    finish(gaps)
    return result("T7", ["bot dừng 07:30–09:30"], sim, start)


def T8(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 7, 0)
    busy = make_broker(sim, 880022, "pro")
    db.create_client(busy, name="Khách Thử 22", status="new", requirements_raw="x", requirements={"bedrooms": 2.0})
    db.create_listing(busy, status="submitted", photo_file_ids=["sim-t8"], raw_text=rid_data.text(151),
                      parsed={"district": sim.seed["district"], "bedrooms": 2.0, "price_vnd": 9_000_000, "building_name": "SIM-T8"}, missing_fields=[])
    age_rows(sim, uid, 31)
    age_rows(sim, busy, 28)
    day0 = run_ticks(sim, uid, minutes(30), 0)
    both = []
    for hour, minute in minutes(30):
        n = len(sim.bot.outbox)
        tick(sim, hour, minute, 1)
        both.append((auto(sim, uid, n), auto(sim, busy, n)))
    quiet_msgs = [m for q, _ in both for m in q]
    busy_msgs = [m for _, b in both for m in b]
    check(day0 == [] and quiet_msgs == [], "T8 môi giới 31 ngày không dùng: 0 tin trong 2 ngày", f"{[m['kind'] for m in quiet_msgs]}")
    check([m["kind"] for m in busy_msgs].count("morning") == 1, "T8 môi giới 28 ngày không dùng (cùng hệ thống): vẫn nhận tin sáng", f"{[m['kind'] for m in busy_msgs]}")
    backlog = today_db.followup_clients_for(uid, limit=None, now=sim.clock.now().timestamp())
    check(len(backlog) >= 3, "T8 môi giới im vẫn có việc tồn (im vì không hoạt động, không vì hết việc)", f"{len(backlog)} khách cần theo dõi")
    finish(gaps)
    return result("T8", ["31 ngày không dùng"], sim, start)


def T9(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    db.update_broker(uid, pronoun="chị")
    check(db.brokers.broker_pronoun(uid) == "chị", "T9 tiền điều kiện: MG xưng chị", repr(db.brokers.broker_pronoun(uid)))
    set_clock(sim, 7, 0)
    age_rows(sim, uid, 1)
    ledger, replies = week(sim, uid, 7)
    set_clock(sim, 10, 0, 6)
    before = len(sim.bot.outbox)
    code, raw = renter_books(sim, uid, sim.seed["listings"][1], 91, "198.51.100.91")
    poll(sim)
    booking = auto(sim, uid, before)
    sim.bot.run(feat_notify.cmd_thongbao(sim.bot.update(uid, "/thongbao"), sim.bot.ctx(uid)))
    prefs_text = sim.bot.outbox[-1]["text"]
    texts = [m["text"] for _, _, m in ledger] + [m["text"] for m in booking] + replies + [prefs_text]
    kinds = {m["kind"] for _, _, m in ledger} | {m["kind"] for m in booking}
    check(kinds >= {"morning", "pre", "feedback", "booking"}, "T9 các loại tin có việc mới", repr(sorted(kinds)))
    check(code == 200 and len(booking) == 1, "T9 khách đặt lịch báo 1 tin", f"HTTP {code} {len(booking)}")
    check(sum(1 for t in texts if "chị" in t) >= 8 and "Thông báo của chị" in prefs_text, "T9 tin có gọi 'chị' (bộ kiểm không chạy rỗng)", f"{len(texts)} tin; /thongbao: {prefs_text[:60]}")
    bad = []
    for t in texts:
        hit = DEAD_WORD.search(t)
        if hit:
            bad.append(t[max(0, hit.start() - 30):hit.end() + 30].replace("\n", " "))
    check(bad == [], "T9 0 chữ 'anh' gọi môi giới trong mọi tin tự gửi, trả lời nút và /thongbao", f"{len(bad)} tin: {bad[:3]}")
    finish(gaps)
    return result("T9", ["tuần của MG xưng chị"], sim, start)


RUNNERS = {f"T{i}": globals()[f"T{i}"] for i in range(1, 10)}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return T1(sim)
