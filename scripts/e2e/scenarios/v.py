"""V family (viewing schedule and deals): one real check body per code.

Same contract as r.py: build state, act through the bot handlers / local
webapp server, assert the values docs/e2e-checks/R_V.md names.  Findings use
hard() / missing() ("THIẾU SẢN PHẨM:") / soft() / qs() of r.Checks.
Chưa kiểm (cần Chromium): chạm bấm trong /v2/, sheet đổi giờ, danh sách hiển thị trên trình duyệt.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import json
import time
import uuid
from datetime import datetime
from unittest.mock import patch

import db
from scripts.e2e.scenario_support import call, counters
from scripts.e2e.scenarios.r import (Checks, Env, VN, epoch_vn, items_of, hget)

NOW = lambda: datetime.now(VN)  # noqa: E731  (only used for labels)


def goto(sim, y, m, d, h, mi=0):
    sim.clock.current = datetime(y, m, d, h, mi, tzinfo=VN)


def tick(sim, e):
    """Run the real viewing reminder handler once at the fake now; return new bot messages."""
    from reminders import feat_remind_viewings
    from reminders import feat_reminders
    from db import vntime
    ctx = sim.bot.ctx(e.uid)
    start = len(sim.bot.outbox)
    call(feat_remind_viewings.run(feat_reminders.ReminderSender(ctx.bot), vntime.now()))
    return [m for m in sim.bot.outbox[start:] if m["chat_id"] == e.uid]


def mk_viewing(e, cid, lids, date, hhmm, expect=201):
    st, hdr, body = e.api("POST", "/api/viewings", {"client_id": cid, "listing_ids": lids, "date": date, "time": hhmm})
    return st, body if isinstance(body, dict) else {}


def vrow(e, vid):
    r = e.rows("SELECT * FROM viewings WHERE id=?", (vid,))
    return r[0] if r else {}


def labels(msg):
    return [b for row in Env.buttons(msg) for b in row]


# ============================================================================ V1
def V1(sim):
    """Broker schedules a viewing from a client card in the bot (listing -> date -> time, saved at the time tap)."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        la = e.listing("SIM-TOA-A", 10_000_000, beds=1)
        lb = e.listing("SIM-TOA-B", 12_000_000, beds=2)
        cid = e.client("SIM-KHACH-V1", "new", bedrooms=1.0)  # B4PICK: bộ chọn đưa căn khớp khách lên trước; khách cần có tiêu chí thì mới có căn "hợp nhất"
        before = e.snap()
        t0 = len(sim.bot.taps)
        # Real flow (feat_viewings.py:89-102, 304-326, 219-221; decision 25/10 group C): client card ->
        # pick ONE listing -> date -> time; the viewing is SAVED at the time tap, with Huỷ lịch / Đổi giờ
        # on the result and no confirm screen.
        sim.bot.tap(uid, f"vw:c:{cid}")
        picker = sim.bot.outbox[-1]
        c.hard("chọn căn" in picker["text"], f"bước chọn căn: {picker['text']!r}")
        cands = [(b.text, b.callback_data) for r in (getattr(picker.get("markup"), "inline_keyboard", None) or []) for b in r
                 if (b.callback_data or "").startswith("vw:lpick:toggle:") and not b.callback_data.endswith(":_none")]
        c.qs("thứ tự căn trong bộ chọn", [t for t, _ in cands])
        c.soft(bool(cands) and "SIM-TOA-A" in cands[0][0],
               f"Căn 1 không phải căn hợp nhất SIM-TOA-A (luật B4PICK: đã xem/gửi > khớp khách > mới nhất; khách cần 1PN; Căn 1 = {cands[:1]})")
        # The picker offers at most 3 listings (rest via "Chọn nhiều căn trong app"); take the first offered.
        c.hard(bool(cands), f"bộ chọn không có nút chọn căn nào: {picker['text']!r}")
        chosen = cands[0][1].rsplit("vw:lpick:toggle:", 1)[1]
        sim.bot.tap(uid, f"vw:lpick:toggle:{chosen}")
        c.hard("Chọn ngày xem" in sim.bot.outbox[-1]["text"] or "ngày" in sim.bot.outbox[-1]["text"].lower(),
               f"bước ngày: {sim.bot.outbox[-1]['text']!r}")
        c.hard(not e.added(before, e.snap(), "viewings"), "đã lưu lịch trước khi chọn giờ")
        sim.bot.tap(uid, "vw:date:20261027")
        c.hard("chọn giờ" in sim.bot.outbox[-1]["text"], f"bước giờ: {sim.bot.outbox[-1]['text']!r}")
        c.hard(not e.added(before, e.snap(), "viewings"), "đã lưu lịch trước khi chọn giờ")
        sim.bot.tap(uid, "vw:time:1000")
        final = sim.bot.outbox[-1]
        taps = len(sim.bot.taps) - t0
        c.hard("Xác nhận lịch xem" not in final["text"], f"còn màn xác nhận: {final['text']!r}")
        c.hard(final["text"].startswith("Đã đặt lịch xem 1 căn ✓") and "Thứ 3, 27/10 lúc 10:00" in final["text"],
               f"tin cuối: {final['text']!r}")
        fb = {b.text: (b.callback_data or "") for r in (getattr(final.get("markup"), "inline_keyboard", None) or []) for b in r}
        c.hard("❌ Hủy lịch" in fb and "🕙 Đổi giờ" in fb, f"thiếu nút Huỷ lịch / Đổi giờ sau khi lưu: {fb}")
        after = e.snap()
        vw = e.added(before, after, "viewings")
        v = vw[0] if len(vw) == 1 else {}
        c.hard(len(vw) == 1 and v.get("status") == "scheduled" and v.get("client_id") == cid
               and json.loads(v.get("listing_ids") or "[]") == [chosen] and v.get("scheduled_at") == epoch_vn(2026, 10, 27, 10, 0),
               f"viewings +{len(vw)}: {v.get('status')} {v.get('scheduled_at')} {v.get('listing_ids')}")
        c.hard(after["tg_listings"] == before["tg_listings"] and after["deals"] == before["deals"], "đặt lịch đã đổi tin/deal")
        lc = e.rows("SELECT last_contact_at FROM clients WHERE id=?", (cid,))[0]["last_contact_at"]
        c.hard(lc is not None, "last_contact_at của khách không được ghi")
        c.hard(len(e.rows("SELECT id FROM viewings WHERE client_id=?", (cid,))) == 1, "tạo trùng lịch")
        c.missing(taps <= 6, f"quyết định MULTI: tối đa 6 chạm; mã cần {taps} chạm (khách, căn, ngày, giờ)")
    return c.finish("V1", ["thẻ khách", "căn", "ngày", "giờ", "lịch trong DB"], sim, start)


# ============================================================================ V2
def V2(sim):
    """Create a viewing on the web: valid shapes and every refusal, with row counts."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        l1, l2, l3, l4 = (e.listing(f"SIM-TOA-{x}") for x in "ABCD")
        cid = e.client("SIM-KHACH-V2")
        n0 = len(e.rows("SELECT id FROM viewings"))
        st, body = mk_viewing(e, cid, [l1], "2026-10-27", "10:00")
        v = vrow(e, body.get("id"))
        c.hard(st == 201 and v.get("status") == "scheduled" and v.get("scheduled_at") == epoch_vn(2026, 10, 27, 10, 0)
               and body.get("scheduled_at") == v.get("scheduled_at") and body.get("warnings") == [], f"tạo 1 căn: {st} {body}")
        st3, b3 = mk_viewing(e, cid, [l1, l2, l3], "2026-10-28", "09:00")
        c.hard(st3 == 201 and len(json.loads(vrow(e, b3.get("id")).get("listing_ids") or "[]")) == 3, f"3 căn: {st3} {b3}")
        st0, b0 = mk_viewing(e, cid, [], "2026-10-29", "09:00")
        c.hard(st0 == 201, f"không gắn căn: {st0} {b0}")
        n1 = len(e.rows("SELECT id FROM viewings"))
        c.hard(n1 - n0 == 3, f"3 lịch hợp lệ tạo {n1 - n0} hàng")
        s4, b4 = mk_viewing(e, cid, [l1, l2, l3, l4], "2026-10-30", "09:00")
        c.hard(s4 == 400 and b4.get("error") == "bad_field" and b4.get("field") == "listing_ids" and b4.get("reason") == "out_of_range"
               and bool(b4.get("error_vi")), f"4 căn: {s4} {b4}")
        sp, bp = mk_viewing(e, cid, [l1], "2026-10-26", "06:00")
        c.hard(sp == 400 and bp.get("error") == "bad_field" and bp.get("reason") == "in_the_past" and bool(bp.get("error_vi")), f"quá khứ: {sp} {bp}")
        sf, bf = mk_viewing(e, cid, [l1], "2027-11-05", "09:00")
        c.hard(sf == 400 and bf.get("reason") == "too_far", f"quá xa: {sf} {bf}")
        goto(sim, 2026, 10, 26, 9, 0)
        sg1, _ = e.api("POST", "/api/viewings", {"client_id": cid, "listing_ids": [], "scheduled_at": epoch_vn(2026, 10, 26, 8, 56)})[0::2]
        sg2, bg2 = e.api("POST", "/api/viewings", {"client_id": cid, "listing_ids": [], "scheduled_at": epoch_vn(2026, 10, 26, 8, 54)})[0::2]
        c.hard(sg1 == 201, f"now-240s (trong hạn 300s): {sg1}")
        c.hard(sg2 == 400, f"now-360s (quá hạn 300s): {sg2}")
        sn, bn = e.api("POST", "/api/viewings", {"client_id": "cli:khong-co", "listing_ids": [], "date": "2026-11-01", "time": "09:00"})[0::2]
        c.hard(sn == 404 and bn.get("error") == "not_found", f"khách không tồn tại: {sn} {bn}")
        sname, bname = e.api("POST", "/api/viewings", {"client_name": "Khach Go Tay SIM", "listing_ids": [], "date": "2026-11-01", "time": "09:00"})[0::2]
        c.hard(sname == 409 and (bname.get("error") == "client_profile_required" or bname.get("error") == "client_match") and bool(bname.get("error_vi")),
               f"chỉ gõ tên: {sname} {bname}")
        sforeign, bforeign = mk_viewing(e, cid, ["tg:khong-phai-cua-ban"], "2026-11-01", "09:00")
        c.hard(sforeign == 404, f"căn lạ: {sforeign}")
        n2 = len(e.rows("SELECT id FROM viewings"))
        c.hard(n2 - n1 == 1, f"các ca bị từ chối đã tạo thêm {n2 - n1 - 1} hàng (chỉ ca now-240s được tạo)")
        sx, bx = e.api("POST", "/api/viewings", {"client_id": cid, "listing_ids": [], "date": "2026-11-01", "time": "09:00", "evil": 1})[0::2]
        c.hard(sx == 400, f"trường lạ: {sx}")
        c.qs("số chạm form /v2/", "chưa kiểm (Chromium)")
    return c.finish("V2", ["tạo hợp lệ", "4 căn", "quá khứ", "quá xa", "khách lạ", "trường lạ"], sim, start)


# ============================================================================ V3
def V3(sim):
    """Time-overlap warning: only scheduled viewings within one hour count."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        la, lb = e.listing("SIM-TOA-A"), e.listing("SIM-TOA-B")
        c1, c2, c3 = e.client("SIM-KHACH-V3A"), e.client("SIM-KHACH-V3B"), e.client("SIM-KHACH-V3C")
        st, base = mk_viewing(e, c1, [la], "2026-10-27", "10:00")
        c.hard(st == 201 and base.get("warnings") == [], f"lịch gốc 10:00: {st} {base}")
        base_id = base.get("id")
        s11, b11 = mk_viewing(e, c2, [lb], "2026-10-27", "11:00")
        c.hard(s11 == 201 and b11.get("warnings") == [{"code": "time_overlap", "viewing_id": base_id}]
               and b11.get("warning_vi") == "⚠️ Giờ này trùng với 1 lịch khác trong vòng 1 tiếng.", f"11:00 (biên 1 giờ): {s11} {b11}")
        s1030, b1030 = mk_viewing(e, c3, [], "2026-10-27", "10:30")
        ids = sorted(w["viewing_id"] for w in b1030.get("warnings", []))
        c.hard(s1030 == 201 and ids == sorted([base_id, b11.get("id")]) and b1030.get("warning_vi", "").startswith("⚠️ Giờ này trùng với 2 lịch"),
               f"10:30 trùng 2 lịch: {s1030} {b1030}")
        s12, b12 = mk_viewing(e, c1, [], "2026-10-27", "12:00")
        c.hard(s12 == 201 and ids == sorted([base_id, b11.get("id")]) and base_id not in [w["viewing_id"] for w in b12.get("warnings", [])],
               f"12:00 cách lịch 10:00 đúng 2 giờ, không được báo trùng với nó: {b12}")
        s14, b14 = mk_viewing(e, c1, [], "2026-10-27", "14:00")
        s8, b8 = mk_viewing(e, c1, [], "2026-10-27", "08:00")
        c.hard(s14 == 201 and b14.get("warnings") == [], f"14:00 cách xa: {b14}")
        c.hard(s8 == 201 and b8.get("warnings") == [], f"08:00 (cách 2 giờ): {b8}")
        # only scheduled counts: cancel the base, then a viewing at 10:20 must not warn about it
        n = e.api("POST", f"/api/viewing/{base_id}/cancel", {})
        c.hard(n[0] == 200 and n[2].get("changed") is True, f"huỷ lịch gốc: {n[0]} {n[2]}")
        s_after, b_after = mk_viewing(e, c3, [], "2026-10-27", "09:30")
        c.hard(s_after == 201 and base_id not in [w["viewing_id"] for w in b_after.get("warnings", [])], f"lịch đã huỷ vẫn gây cảnh báo: {b_after}")
        # pending (renter booking) does not count
        t = e.share([la])
        r = e.pubj(f"/s/{t}/book", {"listing_id": la, "name": "SIM-KHACH-V3P", "phone": "0911222333", "preferred_date": "2026-10-28", "note": ""})
        pend = e.rows("SELECT id FROM viewings WHERE status='pending'")
        s_p, b_p = mk_viewing(e, c2, [], "2026-10-28", "10:30")
        c.hard(len(pend) == 1 and r[0] == 200 and s_p == 201 and b_p.get("warnings") == [],
               f"lịch pending không được gây cảnh báo: pending={len(pend)} {b_p}")
        # the warning is shown, the viewing is still created (not a refusal)
        c.hard(len(e.rows("SELECT id FROM viewings WHERE client_id=?", (c2,))) >= 2, "lịch cảnh báo không được tạo")
    return c.finish("V3", ["cảnh báo 11:00", "10:30", "12:00/08:00", "đã huỷ", "pending"], sim, start)


# ============================================================================ V4
def V4(sim):
    """One reminder ~1 hour before a scheduled viewing; created-at gate; pending gets none."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        la = e.listing("SIM-TOA-A")
        cid = e.client("SIM-KHACH-V4")
        goto(sim, 2026, 10, 26, 7, 0)
        st, body = mk_viewing(e, cid, [la], "2026-10-26", "10:00")
        vid = body.get("id")
        t = e.share([la])
        e.pubj(f"/s/{t}/book", {"listing_id": la, "name": "SIM-KHACH-V4P", "phone": "0911222444", "preferred_date": "2026-10-26", "note": ""})
        pend = e.rows("SELECT id, scheduled_at FROM viewings WHERE status='pending'")
        goto(sim, 2026, 10, 26, 8, 40)
        early = tick(sim, e)
        c.hard(len([m for m in early if "nữa là lịch xem nhà" in m["text"]]) == 0, f"08:40 (còn 80 phút) đã có nhắc: {[m['text'] for m in early]}")
        goto(sim, 2026, 10, 26, 9, 0)
        msgs = [m for m in tick(sim, e) if "nữa là lịch xem nhà" in m["text"]]
        c.hard(len(msgs) == 1, f"09:00 có {len(msgs)} tin nhắc, cần 1")
        if msgs:
            m = msgs[0]
            import re
            lines = m["text"].split("\n")
            c.hard(re.fullmatch(r"⏰ (Anh|Chị|Bạn) ơi, còn khoảng 1 tiếng nữa là lịch xem nhà\.", lines[0]) is not None, f"dòng đầu: {lines[0]!r}")
            c.hard("Khách: SIM-KHACH-V4" in m["text"] and "Thời gian: 10:00, 26/10/2026" in m["text"] and "Căn xem:" in m["text"]
                   and "SIM-TOA-A" in m["text"], f"nội dung nhắc: {m['text']!r}")
            lb = labels(m)
            c.hard("📅 Xem lịch" in lb and "Tắt thông báo này" in lb, f"nút nhắc: {lb}")
        again = [m for m in tick(sim, e) if "nữa là lịch xem nhà" in m["text"]]
        goto(sim, 2026, 10, 26, 9, 5)
        again += [m for m in tick(sim, e) if "nữa là lịch xem nhà" in m["text"]]
        c.hard(not again, f"nhắc lặp lại {len(again)} lần cho cùng lịch")
        log = [r for r in e.rows("SELECT * FROM reminder_log") if "viewing_pre" in json.dumps(r)]
        c.hard(len(log) == 1 and vid in json.dumps(log[0]), f"reminder_log viewing_pre: {log}")
        # created-at gate: made 15 minutes before it starts -> no reminder
        goto(sim, 2026, 10, 26, 9, 55)
        st2, b2 = mk_viewing(e, cid, [], "2026-10-26", "10:10")
        goto(sim, 2026, 10, 26, 9, 56)
        late = [m for m in tick(sim, e) if "nữa là lịch xem nhà" in m["text"]]
        c.hard(st2 == 201 and not late, f"lịch tạo sát giờ (<20 phút) vẫn có nhắc: {st2} {len(late)}")
        # pending booking in the window gets none
        c.hard(all(r.get("ref_id") != (pend[0]["id"] if pend else None) for r in e.rows("SELECT * FROM reminder_log")), "lịch pending có nhắc")
        c.hard(not any("SIM-KHACH-V4P" in m["text"] for m in sim.bot.outbox if "nữa là lịch xem nhà" in m.get("text", "")), "pending nhận nhắc")
    return c.finish("V4", ["ngoài cửa sổ", "nhắc 1 giờ", "không lặp", "cổng created_at", "pending"], sim, start)


# ============================================================================ V5
def V5(sim):
    """Feedback nudge after the viewing; completing it closes the viewing and moves the client to viewed."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        la = e.listing("SIM-TOA-A")
        cid = e.client("SIM-KHACH-V5", "new")
        goto(sim, 2026, 10, 26, 7, 0)
        st, body = mk_viewing(e, cid, [la], "2026-10-26", "15:00")
        vid = body.get("id")
        goto(sim, 2026, 10, 26, 16, 55)
        early = [m for m in tick(sim, e) if "Khách phản ứng thế nào" in m["text"]]
        c.hard(not early, "16:55 (mới 1h55) đã gửi nhắc feedback")
        goto(sim, 2026, 10, 26, 17, 5)
        msgs = [m for m in tick(sim, e) if "Khách phản ứng thế nào" in m["text"]]
        c.hard(len(msgs) == 1, f"17:05 có {len(msgs)} tin feedback, cần 1")
        again = [m for m in tick(sim, e) if "Khách phản ứng thế nào" in m["text"]]
        c.hard(not again, "tin feedback gửi lặp")
        if msgs:
            m = msgs[0]
            c.hard(m["text"].startswith("💬 Chiều nay") and "SIM-TOA-A" in m["text"], f"nội dung: {m['text']!r}")
            # SẢN PHẨM: commit 4653277 replaced the client name by the word "khách" in
            # feat_remind_viewings._feedback_text, so the broker cannot tell which client.
            c.missing("SIM-KHACH-V5" in m["text"], f"tin hỏi kết quả không nêu tên khách (4653277 đổi tên khách thành 'khách'): {m['text']!r}")
            lb = labels(m)
            c.hard({"✅ Đã xem", "🚫 Khách không đến", "❌ Hủy lịch", "Tắt thông báo này"} <= set(lb), f"nút feedback: {lb}")
            taps0 = len(sim.bot.taps)
            btn = next(b for row in m["markup"].inline_keyboard for b in row if (b.callback_data or "").startswith("vw:liked:"))
            sim.bot.tap(uid, btn.callback_data)
            prompt = sim.bot.outbox[-1]["text"]
            c.hard("Hôm qua" not in prompt, f"buổi xem HÔM NAY nhưng tin hỏi in 'Hôm qua': {prompt!r}")
            c.qs("số chạm tới khi lịch đóng bằng 'Đã xem'", len(sim.bot.taps) - taps0)
            c.missing(vrow(e, vid).get("status") == "done",
                      "kế hoạch: một chạm 'Đã xem, khách thích' đóng lịch; mã mở luồng gõ nên sau 1 chạm lịch còn mở (status=" + str(vrow(e, vid).get("status")) + ")")
            # one tap on "Đã xem, khách thích" already closes the viewing (write_core.close_viewing_liked)
            v = vrow(e, vid)
            c.hard(v.get("status") == "done" and "Khách thích" in json.dumps(json.loads(v.get("feedback") or "{}"), ensure_ascii=False),
                   f"sau 1 chạm: status={v.get('status')} feedback={v.get('feedback')}")
            c.hard(e.rows("SELECT status FROM clients WHERE id=?", (cid,))[0]["status"] == "viewed", "khách chưa sang 'viewed'")
        sim.clock.advance(minutes=30)
        after = [m for m in tick(sim, e) if "Khách phản ứng thế nào" in m["text"]]
        c.hard(not after, "lịch đã done vẫn nhận nhắc feedback")
        st_done, _, bd = e.api("POST", f"/api/viewing/{vid}/done", {"feedback": {la: "x"}})
        c.hard(st_done == 200 and bd.get("changed") is False, f"done lần 2 phải changed=false: {st_done} {bd.get('changed') if isinstance(bd, dict) else bd}")
        # quiet hours: a viewing finished in the evening is not nudged after 21:00
        goto(sim, 2026, 10, 27, 7, 0)
        st2, b2 = mk_viewing(e, cid, [], "2026-10-27", "18:00")
        goto(sim, 2026, 10, 27, 21, 30)
        quiet = [m for m in tick(sim, e) if "Khách phản ứng thế nào" in m["text"]]
        c.hard(not quiet, "nhắc feedback gửi sau 21:00")
    return c.finish("V5", ["17:05", "nút", "Hôm qua", "đóng lịch + feedback", "giờ yên tĩnh"], sim, start)


# ============================================================================ V6
def V6(sim):
    """No-show: bot button and web body both close the viewing as 'Khách không đến'."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        la = e.listing("SIM-TOA-A")
        c1, c2 = e.client("SIM-KHACH-V6A", "new"), e.client("SIM-KHACH-V6B", "new")
        goto(sim, 2026, 10, 26, 7, 0)
        _, b1 = mk_viewing(e, c1, [la], "2026-10-26", "10:00")
        _, b2 = mk_viewing(e, c2, [la], "2026-10-26", "10:30")
        goto(sim, 2026, 10, 26, 12, 30)
        msgs = [m for m in tick(sim, e) if "Khách phản ứng thế nào" in m["text"]]
        # The reminder text names listings, not the client: the viewing id in the real
        # button callback is what ties a feedback message to client A's viewing.
        target = next((m for m in msgs if any(b.callback_data == f"vw:noshow:{b1['id']}"
                                              for row in m["markup"].inline_keyboard for b in row)), None)
        c.hard(target is not None, "không có tin feedback cho lịch của khách A (nút vw:noshow:<id lịch A>)")
        if target:
            idx = len(sim.bot.outbox)
            btn = next(b for row in target["markup"].inline_keyboard for b in row if b.text == "🚫 Khách không đến")
            c.hard(btn.callback_data == f"vw:noshow:{b1['id']}", f"nút không đến trỏ sai lịch: {btn.callback_data}")
            sim.bot.tap(uid, btn.callback_data)
            # Real flow: the first tap only opens a confirm screen (feat_viewings.py:665-667);
            # nothing is closed until the broker taps the "y" button on it.
            confirm = sim.bot.outbox[idx:]
            ybtn = next((b for m in confirm for row in (m.get("markup").inline_keyboard if m.get("markup") else [])
                         for b in row if b.callback_data == f"vw:noshow:y:{b1['id']}"), None)
            c.hard(ybtn is not None and vrow(e, b1["id"]).get("status") == "scheduled",
                   f"chạm Không đến phải mở màn xác nhận, chưa đóng lịch: {[m['text'] for m in confirm]} status={vrow(e, b1['id']).get('status')}")
            idx = len(sim.bot.outbox)
            if ybtn:
                sim.bot.tap(uid, ybtn.callback_data)
            new = sim.bot.outbox[idx:]
            v = vrow(e, b1["id"])
            c.hard(v.get("status") == "cancelled" and "Khách không đến" in (v.get("notes") or ""), f"bot: status={v.get('status')} notes={v.get('notes')!r}")
            # Owner decision 29/10: after "Khách không đến" the bot asks ONCE whether to rebook, with
            # "📅 Hẹn lại" (vw:c:<client>) and "Để sau"; the question may be an edited message.
            last = new[-1] if new else {}
            ltxt = last.get("text", "")
            lbtn = {b.text: b.callback_data for r in (getattr(last.get("markup"), "inline_keyboard", None) or []) for b in r}
            c.hard(new and "Đã ghi khách không đến" in ltxt and "hẹn lại" in ltxt.lower() and "SIM-KHACH-V6A" in ltxt,
                   f"tin kết quả phải ghi không đến + hỏi hẹn lại đúng khách: {[m['text'] for m in new]}")
            c.hard(lbtn.get("📅 Hẹn lại") == f"vw:c:{c1}" and "Để sau" in lbtn,
                   f"hỏi hẹn lại thiếu nút 📅 Hẹn lại (vw:c:<khách>) hoặc Để sau: {lbtn}")
            c.hard(sum("hẹn lại" in m["text"].lower() for m in new) == 1, "hỏi hẹn lại không đúng MỘT lần")
            idx2 = len(sim.bot.outbox)
            if lbtn.get("Để sau") is not None:
                sim.bot.tap(uid, lbtn["Để sau"])
                c.hard(sim.bot.outbox[idx2:] and "hẹn lại" not in sim.bot.outbox[-1]["text"].lower()
                       and vrow(e, b1["id"]).get("status") == "cancelled", "Để sau phải dừng hỏi, lịch vẫn đã huỷ")
            sim.bot.tap(uid, f"vw:noshow:{b1['id']}")
            c.hard(vrow(e, b1["id"]).get("status") == "cancelled", "bấm lại làm đổi trạng thái")
        s, _, jb = e.api("POST", f"/api/viewing/{b2['id']}/cancel", {"no_show": True})
        c.hard(s == 200 and isinstance(jb, dict) and jb.get("status") == "cancelled", f"app no_show: {s} {jb}")
        c.hard("Khách không đến" in (vrow(e, b2["id"]).get("notes") or ""),
               f"app {{no_show: true}} không ghi ghi chú 'Khách không đến' (notes={vrow(e, b2['id']).get('notes')!r}) - nút app và bot khác kết quả")
        s2, _, jb2 = e.api("POST", f"/api/viewing/{b2['id']}/cancel", {"no_show": True})
        c.hard(s2 == 200 and isinstance(jb2, dict) and jb2.get("changed") is False, f"lặp lần 2: {s2} {jb2}")
        today = e.api("GET", "/api/today")[2]
        follow = items_of(today, "followups", "follow_ups")
        names = json.dumps(follow, ensure_ascii=False)
        c.missing("SIM-KHACH-V6A" in names, f"kế hoạch: khách vắng mặt vào danh sách theo dõi (/api/today.followups); hiện có: {len(follow)} mục, không có khách A")
        c.hard(e.rows("SELECT status FROM clients WHERE id=?", (c1,))[0]["status"] == "new", "khách đổi trạng thái khi no-show")
    return c.finish("V6", ["bot không đến", "app no_show", "lặp", "hỏi lại", "theo dõi"], sim, start)


# ============================================================================ V7
def V7(sim):
    """Reschedule a viewing: new time, status, reminders follow the new time; pending becomes scheduled."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        la = e.listing("SIM-TOA-A")
        cid = e.client("SIM-KHACH-V7")
        goto(sim, 2026, 10, 26, 7, 0)
        _, b = mk_viewing(e, cid, [la], "2026-10-26", "10:00")
        vid = b["id"]
        s, _, j = e.api("POST", f"/api/viewing/{vid}/reschedule", {"date": "2026-10-26", "time": "15:00"})
        c.hard(s == 200 and j.get("changed") is True and j.get("status") == "scheduled"
               and vrow(e, vid).get("scheduled_at") == epoch_vn(2026, 10, 26, 15, 0), f"đổi giờ: {s} {j.get('changed')} {j.get('status')} {vrow(e, vid).get('scheduled_at')}")
        s2, _, j2 = e.api("POST", f"/api/viewing/{vid}/reschedule", {"date": "2026-10-26", "time": "15:00"})
        c.hard(s2 == 200 and j2.get("changed") is False, f"đổi về đúng giờ cũ: {s2} {j2.get('changed')}")
        goto(sim, 2026, 10, 26, 9, 0)
        c.hard(not [m for m in tick(sim, e) if "nữa là lịch xem nhà" in m["text"]], "giờ cũ 09:00 vẫn nhắc sau khi dời")
        goto(sim, 2026, 10, 26, 14, 0)
        c.hard(len([m for m in tick(sim, e) if "nữa là lịch xem nhà" in m["text"]]) == 1, "giờ mới 14:00 không có đúng 1 nhắc")
        sp, _, jp = e.api("POST", f"/api/viewing/{vid}/reschedule", {"date": "2026-10-25", "time": "10:00"})
        c.hard(sp == 400 and jp.get("reason") == "in_the_past", f"đổi về quá khứ: {sp} {jp}")
        # pending -> scheduled via reschedule
        t = e.share([la])
        e.pubj(f"/s/{t}/book", {"listing_id": la, "name": "SIM-KHACH-V7P", "phone": "0911222555", "preferred_date": "2026-10-27", "note": ""})
        pend = e.rows("SELECT id FROM viewings WHERE status='pending'")
        c.hard(len(pend) == 1, f"không có lịch pending để đổi: {pend}")
        if pend:
            pid = pend[0]["id"]
            idx = len(sim.bot.outbox)
            sim.bot.tap(uid, f"vw:rs:{pid}")
            sim.bot.tap(uid, "vw:date:20261028")
            sim.bot.tap(uid, "vw:time:1400")
            txt = sim.bot.outbox[-1]["text"]
            c.hard(txt.startswith("Đã đổi giờ xem ✓") and "28/10 lúc 14:00" in txt, f"bot đổi giờ: {txt!r}")
            r = vrow(e, pid)
            c.hard(r.get("status") == "scheduled" and r.get("scheduled_at") == epoch_vn(2026, 10, 28, 14, 0), f"pending sau đổi giờ: {r.get('status')} {r.get('scheduled_at')}")
        sc, _, jc = e.api("POST", f"/api/viewing/{vid}/cancel", {})
        sr, _, jr = e.api("POST", f"/api/viewing/{vid}/reschedule", {"date": "2026-10-30", "time": "10:00"})
        c.hard(sc == 200 and sr == 409 and jr.get("error") == "viewing_closed", f"đổi giờ lịch đã đóng: {sr} {jr}")
        c.qs("sheet đổi giờ trong /v2/", "chưa kiểm (Chromium)")
    return c.finish("V7", ["đổi giờ web", "nhắc theo giờ mới", "quá khứ", "pending -> scheduled", "đã đóng"], sim, start)


FEE_RATE = 0.30   # DEAL30: phí 30% hoa hồng, chỉ khi khách đến từ TrueNest (db/settings.py TRUENEST_FEE_RATE)


def fee_switch_on(fn):
    """Bật công tắc thu phí (TRUENEST_FEE_ENABLED, mặc định tắt) chỉ trong lúc chạy một ca, rồi trả lại như cũ."""
    import functools
    import os

    @functools.wraps(fn)
    def wrapper(sim):
        old = os.environ.get("TRUENEST_FEE_ENABLED")
        os.environ["TRUENEST_FEE_ENABLED"] = "true"
        try:
            return fn(sim)
        finally:
            if old is None:
                os.environ.pop("TRUENEST_FEE_ENABLED", None)
            else:
                os.environ["TRUENEST_FEE_ENABLED"] = old
    return wrapper


def truenest_client(e, sim, name):
    """A client card whose renter came from TrueNest: the state renter_schedule.confirm leaves behind
    (a released contact intent on the broker, inside the 90-day window). Built by SQL, independent of the product."""
    import sqlite3
    import db.renter as renter_db
    renter_db.migrate(sim.db_path)
    now = time.time()
    rid = "rr:" + uuid.uuid4().hex[:12]
    cid = db.create_client(e.uid, name=name, phone="0977000111", status="viewed", requirements_raw="Synthetic")
    with sqlite3.connect(sim.db_path) as conn:
        conn.execute("INSERT INTO renter_requests (id, renter_telegram_id, name, phone, language, status,"
                     " created_at, expires_at, contact_channel) VALUES (?,?,?,?,?,?,?,?,?)",
                     (rid, 88000000 + uuid.uuid4().int % 100000, name, "0977000111", "en", "chosen",
                      now - 3600, now + 7 * 86400, "phone"))
        conn.execute("INSERT INTO renter_contact_intents (request_id, broker_id, status, created_at,"
                     " client_id, contact_released_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                     (rid, e.uid, "booked", now - 1800, cid, now - 600, now - 600))
        conn.commit()
    return cid


# ============================================================================ V8
@fee_switch_on
def V8(sim):
    """Record deals from the app and the bot: fee 30% only for TrueNest-sourced clients (own client: 0), month total, idempotency, amount bounds."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        l1, l2, l3 = e.listing("SIM-TOA-A"), e.listing("SIM-TOA-B"), e.listing("SIM-TOA-C")
        # DEAL30: c1, c2 là khách TrueNest (thu phí 30%); c3 là khách tự có (phí 0)
        c1, c2 = truenest_client(e, sim, "SIM-KHACH-V8A"), truenest_client(e, sim, "SIM-KHACH-V8B")
        c3 = e.client("SIM-KHACH-V8C", "viewed")
        before = e.snap()
        key = "e2e-" + uuid.uuid4().hex
        s, h, j = e.api("POST", "/api/deals", {"client_id": c1, "listing_id": l1, "commission_amount": 15_000_000}, key=key)
        j = j if isinstance(j, dict) else {}
        after = e.snap()
        d = e.added(before, after, "deals")
        c.hard(s == 201 and len(d) == 1 and d[0]["commission_vnd"] == 15_000_000 and j.get("commission_vnd") == 15_000_000,
               f"deal app: {s} {j} +{len(d)}")
        c.hard((j.get("fee") or {}).get("platform_fee_vnd") == 4_500_000 and (j.get("fee") or {}).get("paid") is False,
               f"phí sàn 30% của 15tr (khách TrueNest) phải là 4.500.000: {j.get('fee')}")
        c.hard(db.get_listing(l1)["status"] == "rented" and j.get("listing_rented") is True, "căn chưa sang rented")
        c.hard(e.rows("SELECT status FROM clients WHERE id=?", (c1,))[0]["status"] == "rented" and j.get("client_status") == "rented", "khách chưa sang rented")
        c.hard(any(o["ntype"] == "deal_fee_instructions" for o in e.added(before, after, "outbox_notifications")), "không xếp hướng dẫn nộp phí")
        s_r, h_r, j_r = e.api("POST", "/api/deals", {"client_id": c1, "listing_id": l1, "commission_amount": 15_000_000}, key=key)
        c.hard(hget(h_r, "Idempotent-Replay") == "true" and len(e.rows("SELECT id FROM deals")) == len(before["deals"]) + 1, "gửi lại cùng khoá tạo thêm deal / không có Idempotent-Replay")
        s_d, _, j_d = e.api("POST", "/api/deals", {"client_id": c1, "listing_id": l1, "commission_amount": 15_000_000})
        c.hard(s_d == 409 and j_d.get("error") == "duplicate_deal" and j_d.get("existing_id") == j.get("id"), f"deal trùng khoá mới: {s_d} {j_d}")
        s2, _, j2 = e.api("POST", "/api/deals", {"client_id": c2, "listing_id": l2, "commission_amount": 10_000_000})
        month = e.api("GET", "/api/deals?month=2026-10")[2]
        c.hard(s2 == 201 and month.get("month_total") == 25_000_000 and month.get("fee_owed_vnd") == 7_500_000,
               f"cộng dồn tháng: total={month.get('month_total')} fee_owed={month.get('fee_owed_vnd')}")
        for bad, why in ((0, "0"), (-5_000_000, "âm"), (10 ** 12, "quá lớn"), ("abc", "chữ")):
            sb, _, jb = e.api("POST", "/api/deals", {"client_id": c3, "listing_id": l3, "commission_amount": bad})
            c.hard(sb == 400, f"số tiền {why}: mã {sb}")
        c.hard(len(e.rows("SELECT id FROM deals")) == len(before["deals"]) + 2, "số tiền xấu đã tạo deal")
        # bot path
        b0 = e.snap()
        sim.bot.tap(uid, f"deal:pick:{c3}:{l3}")
        sim.bot.text(uid, "12000000")
        b1 = e.snap()
        bd = e.added(b0, b1, "deals")
        c.hard(len(bd) == 1 and bd[0]["commission_vnd"] == 12_000_000 and bd[0]["listing_id"] == l3 and bd[0]["client_id"] == c3,
               f"deal qua bot: +{len(bd)} {[(x['commission_vnd']) for x in bd]}; tin cuối: {sim.bot.outbox[-1]['text'][:120]!r}")
        c.hard(db.get_listing(l3)["status"] == "rented", "bot: căn chưa rented")
        month2 = e.api("GET", "/api/deals?month=2026-10")[2]
        c.hard(month2.get("month_total") == 37_000_000, f"tổng tháng sau deal bot = {month2.get('month_total')}")
        # khách tự có (c3) không phát sinh phí: nợ phí giữ nguyên 7.500.000, deal ghi own_client
        c.hard(month2.get("fee_owed_vnd") == 7_500_000, f"deal khách tự có làm đổi nợ phí: {month2.get('fee_owed_vnd')}")
        own = e.rows("SELECT fee_vnd, fee_reason FROM deals WHERE client_id=?", (c3,))
        c.hard(len(own) == 1 and own[0]["fee_vnd"] == 0 and own[0]["fee_reason"] == "own_client", f"deal khách tự có: {own}")
    return c.finish("V8", ["deal app", "phí 30% khách TrueNest / 0 khách tự có", "idempotent", "trùng", "cộng dồn", "biên số tiền", "deal bot"], sim, start)


# ============================================================================ V9
@fee_switch_on
def V9(sim):
    """Edit and cancel a deal: audit rows, admin notices, and the bill-pending / paid locks."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        l1, l2, l3 = e.listing("SIM-TOA-A"), e.listing("SIM-TOA-B"), e.listing("SIM-TOA-C")
        c1, c2, c3 = (truenest_client(e, sim, "SIM-KHACH-V9A"), truenest_client(e, sim, "SIM-KHACH-V9B"),
                      truenest_client(e, sim, "SIM-KHACH-V9C"))
        did = e.api("POST", "/api/deals", {"client_id": c1, "listing_id": l1, "commission_amount": 15_000_000})[2]["id"]
        b0 = e.snap()
        s, _, j = e.api("PUT", f"/api/deal/{did}", {"commission_amount": 20_000_000})
        j = j if isinstance(j, dict) else {}
        b1 = e.snap()
        c.hard(s == 200 and j.get("commission_vnd") == 20_000_000 and "commission_vnd" in (j.get("changed") or [])
               and j.get("platform_fee_vnd") == 6_000_000 and j.get("can_edit") is True, f"sửa tiền: {s} {j}")
        c.hard(e.rows("SELECT commission_vnd FROM deals WHERE id=?", (did,))[0]["commission_vnd"] == 20_000_000, "DB chưa đổi")
        aud = e.added(b0, b1, "deal_audit")
        c.hard(len(aud) == 1 and aud[0]["action"] == "edit" and aud[0]["field"] == "commission_vnd" and aud[0]["source"] == "web", f"audit: {aud}")
        c.hard(len([o for o in e.added(b0, b1, "outbox_notifications") if o["ntype"] == "deal_changed"]) == 1, "không có đúng 1 thông báo deal_changed cho admin")
        s0, _, j0 = e.api("PUT", f"/api/deal/{did}", {"commission_amount": 20_000_000})
        c.hard(s0 == 200 and j0.get("changed") == [], f"sửa y nguyên: {s0} {j0.get('changed')}")
        sbad, _, _ = e.api("PUT", f"/api/deal/{did}", {"commission_amount": -1})
        c.hard(sbad == 400, f"sửa tiền âm: {sbad}")
        sempty, _, _ = e.api("PUT", f"/api/deal/{did}", {})
        c.hard(sempty == 400, f"PUT rỗng: {sempty}")
        # bill pending lock (state built by marking the bill as sent)
        d2 = e.api("POST", "/api/deals", {"client_id": c2, "listing_id": l2, "commission_amount": 10_000_000})[2]["id"]
        with __import__("sqlite3").connect(sim.db_path) as conn:
            conn.execute("UPDATE deals SET bill_sent_at=? WHERE id=?", (time.time(), d2))
        sp, _, jp = e.api("PUT", f"/api/deal/{d2}", {"commission_amount": 11_000_000})
        c.hard(sp == 409 and isinstance(jp, dict) and jp.get("error") == "bill_pending", f"sửa deal đã gửi hoá đơn: {sp} {jp}")
        sc, _, jc = e.api("POST", f"/api/deal/{d2}/cancel", {})
        c.hard(sc == 409 and isinstance(jc, dict) and jc.get("error") == "bill_pending", f"huỷ deal đã gửi hoá đơn: {sc} {jc}")
        # paid lock
        d3 = e.api("POST", "/api/deals", {"client_id": c3, "listing_id": l3, "commission_amount": 9_000_000})[2]["id"]
        with __import__("sqlite3").connect(sim.db_path) as conn:
            conn.execute("UPDATE deals SET paid=1 WHERE id=?", (d3,))
        spd, _, jpd = e.api("PUT", f"/api/deal/{d3}", {"commission_amount": 8_000_000})
        c.hard(spd == 409 and isinstance(jpd, dict) and jpd.get("error") == "deal_paid", f"sửa deal đã trả phí: {spd} {jpd}")
        # cancel the editable one
        b2 = e.snap()
        sx, _, jx = e.api("POST", f"/api/deal/{did}/cancel", {})
        b3 = e.snap()
        c.hard(sx == 200 and isinstance(jx, dict) and jx.get("deleted") is True and not e.rows("SELECT id FROM deals WHERE id=?", (did,)), f"huỷ deal: {sx} {jx}")
        a3 = e.added(b2, b3, "deal_audit")
        c.hard(len(a3) == 1 and a3[0]["action"] == "delete", f"audit huỷ: {a3}")
        c.hard(len([o for o in e.added(b2, b3, "outbox_notifications") if o["ntype"] == "deal_changed"]) == 1, "huỷ deal thiếu thông báo admin")
        s404, _, _ = e.api("POST", f"/api/deal/{did}/cancel", {})
        c.hard(s404 == 404, f"huỷ lần 2: {s404}")
        c.hard(e.rows("SELECT status FROM clients WHERE id=?", (c1,))[0]["status"] != "rented" or jx.get("ask_client_status") is not None,
               "khách vẫn rented và không hỏi trạng thái sau khi huỷ deal")
        sf, _, _ = e.api("PUT", f"/api/deal/{did}", {"commission_amount": 5_000_000})
        c.hard(sf == 404, f"sửa deal đã xoá: {sf}")
    return c.finish("V9", ["sửa tiền", "audit", "thông báo admin", "bill_pending", "deal_paid", "huỷ"], sim, start)


# ============================================================================ V10
@fee_switch_on
def V10(sim):
    """Pilot mode waives the platform fee on deals made during it, permanently."""
    start = counters(sim)
    c = Checks()
    from core import config
    with Env(sim) as e, patch.object(config, "ADMIN_TELEGRAM_ID", e_uid(sim)):
        l1, l2 = e.listing("SIM-TOA-A"), e.listing("SIM-TOA-B")
        c1, c2 = truenest_client(e, sim, "SIM-KHACH-V10A"), truenest_client(e, sim, "SIM-KHACH-V10B")
        r = db.gate.set_pilot_mode(e.uid, True)
        c.hard(not (isinstance(r, dict) and r.get("kind") == "not_admin"), f"bật pilot: {r}")
        b0 = e.snap()
        s, _, j = e.api("POST", "/api/deals", {"client_id": c1, "listing_id": l1, "commission_amount": 15_000_000})
        j = j if isinstance(j, dict) else {}
        b1 = e.snap()
        c.hard(s == 201 and j.get("fee") is None, f"deal trong pilot phải không có fee: {s} {j.get('fee')}")
        w = e.rows("SELECT deal_id FROM pilot_fee_waivers")
        c.hard(len(w) == 1 and w[0]["deal_id"] == j.get("id"), f"pilot_fee_waivers: {w}")
        c.hard(not [o for o in e.added(b0, b1, "outbox_notifications") if o["ntype"] == "deal_fee_instructions"], "pilot vẫn xếp hướng dẫn nộp phí")
        m = e.api("GET", "/api/deals?month=2026-10")[2]
        row = next((x for x in m.get("closed", []) if x["id"] == j.get("id")), None)
        c.hard(row is not None and row.get("platform_fee_vnd") is None and row.get("fee_paid") is None
               and m.get("fee_owed_vnd") is None and m.get("month_total") == 15_000_000, f"danh sách deal trong pilot: {row} owed={m.get('fee_owed_vnd')}")
        db.gate.set_pilot_mode(e.uid, False)
        m2 = e.api("GET", "/api/deals?month=2026-10")[2]
        row2 = next((x for x in m2.get("closed", []) if x["id"] == j.get("id")), None)
        c.hard(row2 is not None and row2.get("platform_fee_vnd") is None and m2.get("fee_owed_vnd") == 0,
               f"deal pilot sau khi tắt phải vẫn miễn phí: {row2} owed={m2.get('fee_owed_vnd')}")
        s3, _, j3 = e.api("POST", "/api/deals", {"client_id": c2, "listing_id": l2, "commission_amount": 10_000_000})
        c.hard(s3 == 201 and (j3.get("fee") or {}).get("platform_fee_vnd") == 3_000_000, f"deal sau pilot (khách TrueNest) phải có phí 30% = 3.000.000: {j3.get('fee')}")
        c.hard(len(e.rows("SELECT deal_id FROM pilot_fee_waivers")) == 1, "deal sau pilot bị miễn phí")
    return c.finish("V10", ["bật pilot", "không phí", "waiver", "danh sách", "sau khi tắt"], sim, start)


def e_uid(sim):
    return sim.seed["broker_id"]


# ============================================================================ V11
def V11(sim):
    """List screen: empty, with items, scope validation, Free tier refusal."""
    start = counters(sim)
    c = Checks()
    from broker_clients import feat_viewings
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        la = e.listing("SIM-TOA-A")
        s, _, j = e.api("GET", "/api/viewings?scope=upcoming")
        c.hard(s == 200 and j.get("viewings") == [] and j.get("awaiting_feedback") == [], f"danh sách rỗng: {s} {j}")
        text, markup = feat_viewings._viewings_list(uid)
        c.hard(text == "Chưa có lịch xem nào sắp tới.", f"bot rỗng: {text!r}")
        lb = [b.text for row in (markup.inline_keyboard if markup else []) for b in row]
        c.missing(any(("Đặt lịch" in t or "Thêm lịch" in t) for t in lb), f"tin rỗng phải có nút thêm lịch; nút thật: {lb}")
        cid = e.client("SIM-KHACH-V11")
        goto(sim, 2026, 10, 26, 7, 0)
        _, b1 = mk_viewing(e, cid, [la], "2026-10-27", "10:00")
        s1, _, j1 = e.api("GET", "/api/viewings?scope=upcoming")
        c.hard(s1 == 200 and [x["id"] for x in j1["viewings"]] == [b1["id"]] and j1["viewings"][0]["status_label"] == "Đã hẹn"
               and j1["viewings"][0]["client_name"] == "SIM-KHACH-V11" and j1["viewings"][0]["listing_titles"], f"có 1 lịch: {j1}")
        # awaiting feedback: pass its time by 3 hours
        goto(sim, 2026, 10, 27, 13, 0)
        sa, _, ja = e.api("GET", "/api/viewings?scope=past")
        c.hard(sa == 200 and [x["id"] for x in ja["viewings"]] == [b1["id"]] and [x["id"] for x in ja["awaiting_feedback"]] == [b1["id"]],
               f"lịch quá giờ chưa feedback phải nằm ở past + awaiting_feedback: {ja}")
        su, _, ju = e.api("GET", "/api/viewings?scope=upcoming")
        c.hard(su == 200 and b1["id"] not in [x["id"] for x in ju["viewings"]], "lịch đã qua vẫn ở upcoming")
        sall, _, jall = e.api("GET", "/api/viewings?scope=all")
        c.hard(sall == 200 and b1["id"] in [x["id"] for x in jall["viewings"]], "scope=all thiếu lịch")
        sbad, _, jbad = e.api("GET", "/api/viewings?scope=xyz")
        c.hard(sbad == 400 and jbad.get("error") == "bad_scope", f"scope sai: {sbad} {jbad}")
        free = e.broker(7700001, tier="free")
        sf, _, jf = e.api("GET", "/api/viewings?scope=upcoming", uid=free)
        c.hard(sf == 200 and isinstance(jf, dict) and jf.get("viewings") == [] and jf.get("awaiting_feedback") == [],
               f"gói Free: {sf} {jf}")
        text2, mk2 = feat_viewings._viewings_list(uid)
        c.hard(text2.startswith("<b>Lịch xem (1):</b>") and "27/10 lúc 10:00" in text2 and "SIM-KHACH-V11" in text2, f"bot có 1 lịch: {text2!r}")
        c.qs("danh sách /v2/ trên trình duyệt", "chưa kiểm (Chromium)")
    return c.finish("V11", ["rỗng", "1 lịch", "past/awaiting", "bad_scope", "Free 200"], sim, start)


RUNNERS = {"V1": V1, "V2": V2, "V3": V3, "V4": V4, "V5": V5, "V6": V6, "V7": V7, "V8": V8, "V9": V9, "V10": V10, "V11": V11}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return V1(sim)
