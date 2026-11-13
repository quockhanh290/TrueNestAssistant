"""K family ROUND 2, nhóm 2: K23 huỷ lịch, K24 MG báo căn đã thuê, K14 đóng yêu cầu còn lịch, K13 hỏi 'đã cọc/đàm phán'.
Quy ước như k2.py (mỗi kịch bản một đột biến trong tiến trình, câu khách ghi nhãn)."""
import datetime as dt
import json
import os
from contextlib import nullcontext
from unittest import mock

from scripts.e2e import renter_support as rs
from scripts.e2e import renter_world as rw
from scripts.e2e.renter_support import RENTER_A, RENTER_B
from scripts.e2e.scenario_support import counters
from scripts.e2e.scenarios.k2 import (LINH, TUAN, MAI, RED_REAL, _kinds, _vn, book_with, dump_tables, mutate, new_request)
from scripts.e2e.scenarios.r import Checks

PHONE_A = "0977888999"


def _broker_code(sim, rid, broker):
    found = rs.rows(sim, "SELECT code FROM renter_offer_codes WHERE request_id=? AND kind='broker' AND target=?", rid, str(broker))
    return found[0]["code"] if found else None


def _msgs_to(sim, uid, mark):
    return [m for m in sim.bot.outbox[mark:] if m.get("chat_id") == uid]


# ------------------------------------------------------------------ K23
def K23(sim):
    """K23  Huỷ lịch: (a) khách huỷ -> lịch xem 'cancelled', giờ trả lại (Tuấn thấy 'free'), Linh nhận đúng 1 tin huỷ không có SĐT khách,
    khách MẤT SỐ Linh NGAY (quyết S5 04/11); (b) MG Tuấn từ chối ý muốn xem -> khách nhận đúng 1 tin 'MG không nhận', không có số Tuấn.
    Đã phủ một phần bởi tests/acceptance/s5s12/test_s5.py (số trên thẻ MG); E2E này phủ chuỗi web + hàng gửi + tin."""
    import write_core
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built = rw.lead_to_booking(sim, w)
        rid, slot = built["rid"], built["slots"][0]
        code = _broker_code(sim, rid, LINH)
        before = rs.rows(sim, "SELECT status FROM viewings")
        st_t, tview = w.broker("GET", f"/api/renter-viewing/{rid}", uid=TUAN)
        taken0 = {s["slot_at"]: s["state"] for s in tview.get("slots", [])}
        _s, booked0 = w.renter("GET", f"/api/renter/booked/{rid}")
        ck.hard(before and before[0]["status"] == "scheduled" and taken0.get(slot) == "taken"
                and rs.PHONES[LINH] in json.dumps(booked0, ensure_ascii=False),
                f"K23 đối chứng: lịch Linh 'scheduled', giờ đó 'taken' với Tuấn, khách thấy số Linh trên màn đã đặt: {before} {taken0.get(slot)}")

        def cancel_probe():
            st, _b = w.renter("POST", f"/api/renter/schedule/{rid}/cancel", {"key": code})
            v = rs.rows(sim, "SELECT status FROM viewings")
            _s2, tv = w.broker("GET", f"/api/renter-viewing/{rid}", uid=TUAN)
            state = {s["slot_at"]: s["state"] for s in tv.get("slots", [])}.get(slot)
            fails = []
            if not v or v[0]["status"] != "cancelled":
                fails.append(f"lịch xem vẫn {v and v[0]['status']} sau khi khách huỷ (st={st})")
            if state != "free":
                fails.append(f"giờ không được trả lại: {state}")
            return fails

        # đột biến: close_viewing giả vờ thành công nhưng không làm gì (giờ không được trả, lịch không đổi)
        mutate(ck, "M1 huỷ không trả giờ", mock.patch.object(write_core, "close_viewing", lambda *a, **k: {"ok": True}), cancel_probe)
        mark = len(sim.bot.outbox)
        ck.hard(not cancel_probe(), "K23 khách huỷ lịch (đường thật): lịch 'cancelled' và giờ trả lại cho Tuấn")
        rs.tick_until(sim, 90)
        told = _msgs_to(sim, LINH, mark)
        ck.hard(len(told) == 1 and PHONE_A not in told[0].get("text", ""),
                f"K23 Linh nhận đúng 1 tin huỷ lịch, không chứa SĐT khách: {len(told)}")
        _s3, contacts1 = w.renter("GET", f"/api/renter/contacts/{rid}")
        _s4, booked1 = w.renter("GET", f"/api/renter/booked/{rid}")
        dump = json.dumps([contacts1, booked1], ensure_ascii=False)
        states = [i.get("state") for i in contacts1.get("items", []) if i.get("held")]
        ck.hard(rs.PHONES[LINH] not in dump and not (booked1.get("bookings") or []) and not states
                and any(i.get("state") == "cancelled" for i in contacts1.get("items", [])),
                f"K23 sau khi huỷ khách MẤT SỐ Linh ngay (S5 04/11): số không còn trên màn đã đặt/liên hệ, không dòng nào 'held', lịch sử ghi 'cancelled': {states} {len(booked1.get('bookings') or [])}")
        # (b) MG từ chối
        mark = len(rb.outbox)
        st_d, _b = w.broker("POST", f"/api/renter-viewing/{rid}/decline", {}, uid=TUAN)
        rs.run_ticks(sim)
        notices = [m for m in rb.to(RENTER_A, mark)]
        ck.hard(st_d == 200 and len(_kinds(sim, rid, "notice:declined")) == 1 and len(notices) == 1
                and rs.PHONES[TUAN] not in notices[0].get("text", ""),
                f"K23 Tuấn từ chối: khách nhận đúng 1 tin, không có số Tuấn: {st_d} {len(notices)}")
        st_d2, _b = w.broker("POST", f"/api/renter-viewing/{rid}/decline", {}, uid=TUAN)
        rs.run_ticks(sim)
        ck.hard(st_d2 >= 400 and len(_kinds(sim, rid, "notice:declined")) == 1, f"K23 từ chối lần hai bị chặn, không thêm tin: {st_d2}")
        _s5, contacts2 = w.renter("GET", f"/api/renter/contacts/{rid}")
        ck.hard(rs.PHONES[TUAN] not in json.dumps(contacts2, ensure_ascii=False), "K23 khách không bao giờ thấy số Tuấn (MG từ chối)")
        ck.qs("CÂU", "yêu cầu tự viết SON_TRA_TEXT (cần khớp 3 MG Sơn Trà)")
    return ck.finish("K23", ["K23a đối chứng", "K23b huỷ", "K23c tin Linh", "K23d mất số", "K23e MG từ chối", "K23 đột biến"], sim, start)


# ------------------------------------------------------------------ K24
def K24(sim):
    """K24  MG báo căn đã thuê khi khách đang shortlist: trang đề xuất đánh dấu 'gone' + không chọn được, shortlist căn đó bị chặn (409),
    số căn còn lại giảm 1. Khách có nhận tin báo hay không: ghi nhận hiện trạng (soft)."""
    import db
    import renter_offers
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built = rw.lead_to_shortlist(sim, w)
        rid = built["rid"]
        keys = [built["groups"]["Linh Trần"][0], built["groups"]["Tuấn Võ"][0]]
        st, _b = w.renter("POST", f"/api/renter/offers/{rid}/shortlist", {"keys": keys})
        short = rs.rows(sim, "SELECT broker_id, listing_id FROM renter_shortlist WHERE request_id=? ORDER BY broker_id", rid)
        linh_home = [s["listing_id"] for s in short if s["broker_id"] == LINH]
        _s, page0 = w.renter("GET", f"/api/renter/offers/{rid}")
        live0 = page0["summary"]["homes"]
        ck.hard(st == 200 and len(short) == 2 and linh_home and not any(h.get("gone") for h in page0["homes"]),
                f"K24 đối chứng: shortlist 2 căn, chưa căn nào 'gone': {st} {short}")
        mark = len(rb.outbox)
        ok = db.set_listing_status(linh_home[0], "rented", "broker")
        rs.tick_until(sim, 120)
        _s2, page1 = w.renter("GET", f"/api/renter/offers/{rid}")

        def probe():
            fails = []
            homes = [h for h in page1["homes"] if h["key"] == keys[0]]
            if not homes or not homes[0].get("gone"):
                fails.append("căn đã thuê không bị đánh dấu gone")
            if homes and homes[0].get("selectable"):
                fails.append("căn đã thuê vẫn chọn được")
            st2, body2 = w.renter("POST", f"/api/renter/offers/{rid}/shortlist", {"keys": [keys[0]]})
            if st2 == 200:
                fails.append("shortlist căn đã thuê vẫn 200")
            return fails

        ck.hard(ok and not probe(), f"K24 MG báo thuê rồi: trang đề xuất đánh dấu gone, không chọn được, shortlist căn đó bị chặn: {probe()}")
        live1 = page1["summary"]["homes"]
        ck.hard(live1 == live0 - 1, f"K24 số căn còn trống giảm đúng 1: {live1} so với {live0}")
        # đột biến: coi 'rented' là còn hoạt động -> trang không đánh dấu gone
        def mutated_probe():
            nonlocal page1
            with mock.patch.object(renter_offers, "LIVE_STATUSES", frozenset(renter_offers.LIVE_STATUSES) | {"rented"}):
                _s3, page1 = w.renter("GET", f"/api/renter/offers/{rid}")
                return probe()
        saved = page1
        mutate(ck, "M1 coi rented là còn trống", nullcontext(), mutated_probe)
        page1 = saved
        told = rb.to(RENTER_A, mark)
        ck.soft(len(told) >= 1, f"K24 THIẾU BẰNG CHỨNG yêu cầu: khách KHÔNG nhận tin báo khi căn đã shortlist được MG báo thuê ({len(told)} tin); "
                                "kế hoạch ghi 'khách nhận 1 tin' nhưng không có đặc tả/mã sản phẩm gửi tin này (grep 'rented' trong renter_*.py chỉ có nhãn).")
        ck.qs("CÂU", "yêu cầu tự viết SON_TRA_TEXT")
    return ck.finish("K24", ["K24a đối chứng", "K24b gone", "K24c đếm", "K24 tin báo (soft)", "K24 đột biến"], sim, start)


# ------------------------------------------------------------------ K14
def K14(sim):
    """K14  Khách đóng yêu cầu khi còn lịch xem tương lai (bấm rb:close rồi rb:closeyes): yêu cầu 'closed', lịch xem 'cancelled',
    Linh nhận đúng 1 tin huỷ không có SĐT khách, Linh mất số khách, /start sau đó mở được yêu cầu mới (S5 04/11)."""
    from db import send_queue
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built_b = book_with(sim, w, RENTER_B, 28, "0977888777")
        built_a = book_with(sim, w, RENTER_A, 27, PHONE_A)

        def close_probe(tg, built, phone):
            rid = built["rid"]
            mark = len(sim.bot.outbox)
            rb.tap(tg, "rb:close:" + rid)
            rb.tap(tg, "rb:closeyes:" + rid)
            rs.tick_until(sim, 90)
            told = _msgs_to(sim, LINH, mark)
            req = rs.rows(sim, "SELECT status FROM renter_requests WHERE id=?", rid)[0]
            views = rs.rows(sim, "SELECT status FROM viewings WHERE scheduled_at=?", built["slots"][0])
            fails = []
            if req["status"] != "closed":
                fails.append(f"yêu cầu {req['status']}")
            if not views or views[0]["status"] != "cancelled":
                fails.append(f"lịch xem {views and views[0]['status']}")
            if len(told) != 1:
                fails.append(f"Linh nhận {len(told)} tin huỷ (cần 1)")
            elif phone in told[0].get("text", ""):
                fails.append("tin huỷ lộ SĐT khách")
            return fails

        # đột biến chạy trên khách B: bỏ xếp tin huỷ cho môi giới
        mutate(ck, "M1 không báo MG khi đóng", mock.patch.object(send_queue, "enqueue", lambda *a, **k: None),
               lambda: close_probe(RENTER_B, built_b, "0977888777"))
        fails = close_probe(RENTER_A, built_a, PHONE_A)
        ck.hard(not fails, f"K14 khách A đóng yêu cầu khi còn lịch tương lai: yêu cầu closed, lịch cancelled, Linh nhận đúng 1 tin: {fails}")
        st_v, view = w.broker("GET", f"/api/renter-viewing/{built_a['rid']}", uid=LINH)
        ck.hard(PHONE_A not in json.dumps(view, ensure_ascii=False),
                f"K14 sau khi đóng, màn của Linh không còn SĐT khách: {st_v}")
        mark = len(rb.outbox)
        mine = rs.rows(sim, "SELECT id FROM renter_requests WHERE renter_telegram_id=? AND status IN ('open','proposed','chosen')", RENTER_A)
        rb.start(RENTER_A, "vi")
        ck.hard(not mine and len(rw.data_of(rb, RENTER_A, "rb:mode:", mark)) >= 1,
                f"K14 /my không còn yêu cầu mở và /start mở được yêu cầu mới: {mine}")
        ck.qs("CÂU", "yêu cầu tự viết SON_TRA_TEXT")
    return ck.finish("K14", ["K14a đóng", "K14b tin Linh", "K14c mất số", "K14d yêu cầu mới", "K14 đột biến"], sim, start)


# ------------------------------------------------------------------ K13
def K13(sim):
    """K13  Hỏi 'đã cọc / đang đàm phán / không thuê': MG báo căn đã chốt -> khách nhận đúng 1 câu hỏi trung tính (sau 07:00, không có
    tên/SĐT MG); bấm 2 lần ở bot = 1 dòng; web POST cùng kết quả (bot=web); câu trả lời không đổi phí 30% của MG."""
    import renter_deal_check
    from db.deals import get_deal
    import write_core
    from db import deal_outcome
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    os.environ["TRUENEST_FEE_ENABLED"] = "true"
    with rb.session(), rs.web(sim) as w:
        built = rw.lead_to_booking(sim, w)
        rid, slot = built["rid"], built["slots"][0]
        tail = rid.split(":", 1)[1]
        intent = rs.rows(sim, "SELECT viewing_id, client_id FROM renter_contact_intents WHERE request_id=? AND broker_id=?", rid, LINH)[0]
        lid = rs.rows(sim, "SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?", rid, LINH)[0]["listing_id"]
        rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=50))
        rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=70), step=60)
        deal_outcome.record_happened(LINH, intent["viewing_id"], True, "bot")
        deal_outcome.record_listing_outcome(LINH, intent["viewing_id"], lid, "closed", "bot")
        mark = len(rb.outbox)
        rs.tick_until(sim, 4 * 3600)
        buttons = rw.data_of(rb, RENTER_A, "rb:dc:", mark)
        queued = _kinds(sim, rid, "notice:deal_check")
        ck.hard(len(queued) == 1 and len(buttons) == 3, f"K13 sau khi MG báo chốt: đúng 1 câu hỏi 3 lựa chọn: hàng={len(queued)} nút={len(buttons)}")
        sent_vn = _vn(queued[0]["sent_at"]) if queued and queued[0]["sent_at"] else None
        text = " ".join(m.get("text", "") for m in rb.to(RENTER_A, mark))
        ck.hard(sent_vn is not None and sent_vn.hour >= 7 and sent_vn.hour < 22
                and not any(s in text for s in (rs.PHONES[LINH], "Linh Trần", "môi giới")),
                f"K13 câu hỏi gửi trong giờ 07-22 và trung tính (không tên/SĐT môi giới): {sent_vn} {text[:120]}")
        deposited = [b for b in buttons if b.split(":")[3] == "d"][0]

        def tap_probe():
            rb.tap(RENTER_A, deposited)
            rb.tap(RENTER_A, deposited)
            rows = rs.rows(sim, "SELECT answer FROM renter_deal_checks WHERE request_id=?", rid)
            return [] if len(rows) == 1 and rows[0]["answer"] == "deposited" else [f"đáp án đã lưu: {rows}"]

        # đột biến: bấm nút nhưng không lưu đáp án (record_answer rỗng)
        mutate(ck, "M1 record_answer không ghi", mock.patch.object(renter_deal_check, "record_answer", lambda *a, **k: {}), tap_probe)
        fails = tap_probe()
        ck.hard(not fails, f"K13 bấm 'Đã cọc' hai lần ở bot: đúng 1 dòng renter_deal_checks = deposited: {fails}")
        home_code = rs.rows(sim, "SELECT code FROM renter_offer_codes WHERE request_id=? AND kind='home' AND target=?", rid, str(lid))
        hc = home_code[0]["code"] if home_code else None
        st_g, got = w.renter("GET", f"/api/renter/deal-check/{rid}/{hc}")
        ck.hard(st_g == 200 and got.get("answer") == "deposited", f"K13 bot = web: màn web đọc đúng đáp án bot đã lưu: {st_g} {got.get('answer')}")
        st_p, _b = w.renter("POST", f"/api/renter/deal-check/{rid}/{hc}", {"answer": "negotiating"})
        rows = rs.rows(sim, "SELECT answer FROM renter_deal_checks WHERE request_id=?", rid)
        ck.hard(st_p == 200 and [r["answer"] for r in rows] == ["negotiating"], f"K13 web POST đổi đáp án: vẫn 1 dòng, = negotiating: {st_p} {rows}")
        st_bad, _b = w.renter("POST", f"/api/renter/deal-check/{rid}/{hc}", {"answer": "refund_me"})
        st_other, _b = w.renter("POST", f"/api/renter/deal-check/{rid}/{hc}", {"answer": "deposited"}, uid=RENTER_B)
        ck.hard(st_bad == 400 and st_other == 404 and [r["answer"] for r in rs.rows(sim, "SELECT answer FROM renter_deal_checks WHERE request_id=?", rid)] == ["negotiating"],
                f"K13 đáp án lạ bị 400, khách khác bị 404, DB giữ nguyên: {st_bad} {st_other}")
        # phí 30%: MG ghi deal cho đúng khách này; trả lời của khách không đổi phí
        done = write_core.record_deal(LINH, client_id=intent["client_id"], listing_id=lid, commission_vnd=10_000_000)
        deal = get_deal(done["deal_id"]) if done.get("ok") else {}
        fee_before = (deal.get("source"), int(deal.get("fee_vnd") or 0))
        w.renter("POST", f"/api/renter/deal-check/{rid}/{hc}", {"answer": "not_renting"})
        after = get_deal(done["deal_id"]) if done.get("ok") else {}
        fee_after = (after.get("source"), int(after.get("fee_vnd") or 0))
        ck.hard(done.get("ok") and fee_before == ("truenest", 3_000_000) and fee_after == fee_before,
                f"K13 khách từ TrueNest: phí 30% của 10 triệu = 3 triệu, và đáp án 'không thuê' của khách không đổi phí: {fee_before} {fee_after} {done}")
        ck.qs("CÂU", "yêu cầu tự viết SON_TRA_TEXT")
    return ck.finish("K13", ["K13a câu hỏi", "K13b bấm 2 lần", "K13c web", "K13d quyền", "K13e phí 30%", "K13 đột biến"], sim, start)


RUNNERS = {"K23": K23, "K24": K24, "K14": K14, "K13": K13}
