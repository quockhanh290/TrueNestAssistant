"""K family ROUND 2, nhóm 2: K23 huỷ lịch, K24 MG báo căn đã thuê, K14 đóng yêu cầu còn lịch, K13 hỏi 'đã cọc/đàm phán'.
Quy ước như k2.py (mỗi kịch bản một đột biến trong tiến trình, câu khách ghi nhãn)."""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import datetime as dt
import json
import time
import os
from contextlib import nullcontext
from unittest import mock

from scripts.e2e import renter_support as rs
from scripts.e2e import renter_world as rw
from scripts.e2e.renter_support import RENTER_A, RENTER_B
from scripts.e2e.scenario_support import counters
from scripts.e2e.scenarios.k2 import (LINH, TUAN, MAI, RED_REAL, _kinds, _vn, book_with, dump_tables, mutate, new_request, start_text)
from scripts.e2e.scenarios.r import Checks

PHONE_A = "0977888999"


def _broker_code(sim, rid, broker):
    found = rs.rows(sim, "SELECT code FROM renter_offer_codes WHERE request_id=? AND kind='broker' AND target=?", rid, str(broker))
    return found[0]["code"] if found else None


def _msgs_to(sim, uid, mark):
    return [m for m in sim.bot.outbox[mark:] if m.get("chat_id") == uid]


# ------------------------------------------------------------------ K23
def K23(sim):
    """K23  Hủy lịch: (a) khách huỷ -> lịch xem 'cancelled', giờ trả lại (Tuấn thấy 'free'), Linh nhận đúng 1 tin huỷ không có SĐT khách,
    khách MẤT SỐ Linh NGAY (quyết S5 04/11); (b) MG Tuấn từ chối ý muốn xem -> khách nhận đúng 1 tin 'MG không nhận', không có số Tuấn.
    Đã phủ một phần bởi tests/acceptance/s5s12/test_s5.py (số trên thẻ MG); E2E này phủ chuỗi web + hàng gửi + tin."""
    from listings import write_core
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
    from renter import renter_offers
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
    from renter import renter_deal_check
    from db.deals import get_deal
    from listings import write_core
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


# ------------------------------------------------------------------ K22
def _to_note_wait(sim, w, tg, built):
    """Tới lúc khách bấm 'ghi chú' ở câu hỏi sau buổi xem; trả (ask_id, rid)."""
    rb = sim.renter_bot
    rid, slot = built["rid"], built["slots"][0]
    rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=50))
    mark = len(rb.outbox)
    rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=70), step=60)
    liked = [v for v in rw.data_of(rb, tg, "rb:dv:", mark) if v.endswith(":l")][0]
    mark = len(rb.outbox)
    rb.tap(tg, liked)
    rb.tap(tg, rw.data_of(rb, tg, "rb:dm:", mark)[-1])
    return rb.ctx(tg).user_data["debrief_note"]["ask_id"], rid


def K22(sim):
    """K22  Bot khởi động lại giữa lúc khách đang gõ ghi chú sau buổi xem. Phải: ghi chú gõ xong vẫn được lưu (bắt buộc).
    ĐỎ THẬT (lỗi sản phẩm) chờ lượt sửa: trạng thái 'đang chờ ghi chú' chỉ nằm trong context.user_data (feat_renter.py:832,
    bộ nhớ tiến trình) nên khởi động lại xoá nó; ghi chú gõ sau đó bị on_text coi là câu thường (feat_renter.py:603-617) và rơi
    vào nháp, KHÔNG vào renter_debrief. Đột biến ngược: nếu 'khởi động lại' giữ user_data thì kịch bản XANH (chứng tỏ phép đo đúng)."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    note = "Căn sáng, hơi ồn buổi tối"
    with rb.session(), rs.web(sim) as w:
        built_a = book_with(sim, w, RENTER_A, 27, "0977888999")
        built_b = book_with(sim, w, RENTER_B, 29, "0977888777")

        def saved_note(tg, rid):
            rows = rs.rows(sim, "SELECT note FROM renter_debrief WHERE request_id=?", rid)
            return [r["note"] for r in rows]

        def probe(tg, built, restart):
            ask_id, rid = _to_note_wait(sim, w, tg, built)
            before = saved_note(tg, rid)
            restart()
            rb.reply_text_msg(tg, note, reply_to_id=ask_id)
            got = saved_note(tg, rid)
            return [] if note in got else [f"ghi chú khách gõ KHÔNG được lưu sau khi bot khởi động lại: trước={before} sau={got}"]

        # A (slot sớm hơn) bị khởi động lại; B (slot muộn) không bị -> chứng tỏ phép đo XANH được
        lost = probe(RENTER_A, built_a, rb.restart)
        kept = probe(RENTER_B, built_b, lambda: None)
        ck.qs("MUT M1 không khởi động lại", "XANH" if not kept else "ĐỎ?!")
        ck.qs("K22 ĐỎ THẬT", "ghi chú mất" if lost else "ghi chú còn")
        ck.hard(not kept, f"K22 đối chứng: không khởi động lại thì ghi chú được lưu: {kept}")
        ck.hard(not lost, RED_REAL + "K22 " + "; ".join(lost))
    return ck.finish("K22", ["K22a đối chứng", "K22b khởi động lại"], sim, start)


RUNNERS["K22"] = K22


# ------------------------------------------------------------------ K15
def K15(sim):
    """K15  Yêu cầu hết hạn 7 ngày khi khách đã shortlist: đúng MỘT tin gộp 'đã hết hạn + hỏi giữ căn' (2 nút rb:kp), không có tin
    'hết hạn' riêng; bấm 'giữ' -> keep_choice=keep và màn /kept liệt kê căn; chạy tick thêm hai lần không gửi tin thứ hai.
    Khách A hết hạn trước -> chạy dưới đột biến (ask_due luôn sai); khách B (tạo muộn 4 ngày) hết hạn sau -> đường thật."""
    from renter import renter_kept
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built_a = rw.lead_to_shortlist(sim, w, RENTER_A)
        w.renter("POST", f"/api/renter/offers/{built_a['rid']}/shortlist", {"keys": [built_a["groups"]["Linh Trần"][0]]}, uid=RENTER_A)
        sim.clock.advance(days=4)
        built_b = rw.lead_to_shortlist(sim, w, RENTER_B)
        w.renter("POST", f"/api/renter/offers/{built_b['rid']}/shortlist", {"keys": [built_b["groups"]["Linh Trần"][0]]}, uid=RENTER_B)

        def expiry_probe(tg, rid, mark):
            import db.match as match_db
            match_db.expire_old_requests()      # quét hết hạn của sản phẩm (sim không có job riêng cho việc này)
            rs.run_ticks(sim)
            rs.tick_until(sim, 6 * 3600)
            asks, plain = _kinds(sim, rid, "notice:keep_ask"), _kinds(sim, rid, "notice:expired")
            got = rb.to(tg, mark)
            fails = []
            if len(asks) != 1:
                fails.append(f"hàng tin gộp 'hết hạn + hỏi giữ': {len(asks)} (cần 1)")
            if plain:
                fails.append(f"vẫn có tin 'hết hạn' riêng: {len(plain)}")
            if len(got) != 1:
                fails.append(f"khách nhận {len(got)} tin (cần đúng 1)")
            return fails

        # A hết hạn (sau 7 ngày từ lúc tạo) trong khi B còn sống
        sim.clock.advance(days=3, hours=1)
        mark_a = len(rb.outbox)
        mutate(ck, "M1 hỏi-giữ không bao giờ đến hạn", mock.patch.object(renter_kept, "ask_due", lambda *a, **k: False),
               lambda: expiry_probe(RENTER_A, built_a["rid"], mark_a))
        # B hết hạn: đường thật
        sim.clock.advance(days=4)
        mark_b = len(rb.outbox)
        fails = expiry_probe(RENTER_B, built_b["rid"], mark_b)
        ck.hard(not fails, f"K15 hết hạn + đã shortlist: đúng 1 tin gộp, không tin hết hạn riêng: {fails}")
        taps = [d for d in rw.data_of(rb, RENTER_B, "rb:kp:", mark_b)]
        ck.hard(sorted(t.rsplit(":", 1)[1] for t in taps) == ["d", "k"], f"K15 tin gộp có đúng 2 nút giữ/bỏ: {taps}")
        n_before = len(rb.to(RENTER_B, mark_b))
        rs.run_ticks(sim)
        rs.tick_until(sim, 3600)
        rs.run_ticks(sim)
        ck.hard(len(rb.to(RENTER_B, mark_b)) == n_before, "K15 chạy tick thêm hai lần: không gửi tin thứ hai")
        keep = ([t for t in taps if t.endswith(":k")] or [None])[0]
        if keep is None:
            q = rs.rows(sim, "SELECT kind, sent_at, failed_at, next_try_at FROM renter_message_queue WHERE request_id=?", built_b["rid"])
            req = rs.rows(sim, "SELECT status, ended_at, keep_choice, expires_at FROM renter_requests WHERE id=?", built_b["rid"])
            raise AssertionError(f"K15 không có nút giữ: hàng={[tuple(r.values()) for r in q]} yêu cầu={req} fails={fails}")
        rb.tap(RENTER_B, keep)
        req = rs.rows(sim, "SELECT keep_choice FROM renter_requests WHERE id=?", built_b["rid"])[0]
        st, kept = w.renter("GET", f"/api/renter/kept/{built_b['rid']}", uid=RENTER_B)
        ck.hard(req["keep_choice"] == "keep" and st == 200 and len(kept.get("homes") or kept.get("items") or []) >= 1,
                f"K15 bấm 'giữ': keep_choice=keep và màn /kept liệt kê căn: {req} {st} {list(kept)[:8] if isinstance(kept, dict) else kept}")
        ck.qs("CÂU", "yêu cầu tự viết SON_TRA_TEXT")
    return ck.finish("K15", ["K15a tin gộp", "K15b 2 nút", "K15c không lặp", "K15d giữ", "K15 đột biến"], sim, start)


RUNNERS["K15"] = K15


# ------------------------------------------------------------------ K17
def K17(sim):
    """K17  Trần 3 yêu cầu / 7 ngày: tạo + đóng 3 yêu cầu, yêu cầu thứ 4 bị tin 'limit_7d' và DB vẫn 3 dòng; sau 7 ngày tạo lại được;
    tài khoản không giới hạn (Kevin 9119079238, nạp qua config.UNLIMITED_TELEGRAM_IDS) tạo 4 yêu cầu được. Đột biến: hằng 3 -> 4.
    Lưu ý: Kevin/ADMIN lấy từ biến môi trường máy thật, sim nạp thủ công trong tiến trình (THIẾU BẰNG CHỨNG cho env production)."""
    from core import config
    from renter import renter_rules
    from renter import renter_text
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    kevin = 9119079238
    limit_text = renter_text.get("limit_7d", "vi")

    def make_and_close(tg):
        rid = new_request(sim, tg)
        if rid:
            rb.tap(tg, "rb:close:" + rid)
            rb.tap(tg, "rb:closeyes:" + rid)
            sim.clock.advance(minutes=10)
        return rid

    def fourth_probe(tg):
        mark = len(rb.outbox)
        start_text(sim, tg)
        rb.text(tg, rs.SON_TRA_TEXT)
        said = " ".join(m.get("text", "") for m in rb.to(tg, mark))
        count = rs.rows(sim, "SELECT COUNT(*) AS n FROM renter_requests WHERE renter_telegram_id=?", tg)[0]["n"]
        return said, count

    with rb.session(), rs.web(sim):
        ids = [make_and_close(RENTER_A) for _ in range(3)]
        ck.hard(all(ids) and len(set(ids)) == 3, f"K17 ba yêu cầu đầu (mỗi lần đóng bản trước) đều tạo được: {ids}")
        said, count = fourth_probe(RENTER_A)
        ck.hard(limit_text[:30] in said and count == 3, f"K17 yêu cầu thứ 4 trong 7 ngày: tin limit_7d và DB giữ 3 dòng: {count} {said[:80]}")
        # đột biến: trần 3 -> 4 -> yêu cầu thứ 4 lọt (kịch bản phải đỏ)
        orig = renter_rules.settings.get
        patched = mock.patch.object(renter_rules.settings, "get",
                                    lambda key, *a, **kw: 4 if key == "RENTER_REQUESTS_PER_WEEK" else orig(key, *a, **kw))

        def mut_probe():
            s2, c2 = fourth_probe(RENTER_B)
            return [] if True else []
        # B tạo 3 như A rồi thử lần 4 dưới đột biến
        _b = [make_and_close(RENTER_B) for _ in range(3)]
        with patched:
            mark = len(rb.outbox)
            rid4 = new_request(sim, RENTER_B)
        ck.qs("MUT M1 trần 3->4", "BẮT" if rid4 is not None else "LỌT")
        ck.hard(rid4 is not None, "ĐỘT BIẾN LỌT (M1 trần 3->4): yêu cầu thứ 4 phải tạo được khi trần bị nâng — nghĩa là phép đo nhạy với hằng")
        if rid4:
            rb.tap(RENTER_B, "rb:close:" + rid4)
            rb.tap(RENTER_B, "rb:closeyes:" + rid4)
        # sau 7 ngày A tạo lại được
        sim.clock.advance(days=8)
        again = new_request(sim, RENTER_A)
        ck.hard(again is not None, "K17 sau 8 ngày khách A tạo lại được yêu cầu mới")
        # tài khoản không giới hạn
        with mock.patch.object(config, "UNLIMITED_TELEGRAM_IDS", frozenset({kevin})):
            k_ids = [make_and_close(kevin) for _ in range(4)]
        ck.hard(all(k_ids) and len(set(k_ids)) == 4, f"K17 tài khoản không giới hạn tạo được 4 yêu cầu trong 7 ngày: {k_ids}")
        ck.qs("CÂU", "yêu cầu tự viết SON_TRA_TEXT")
    return ck.finish("K17", ["K17a ba yêu cầu", "K17b thứ 4", "K17 đột biến", "K17c sau 7 ngày", "K17d Kevin"], sim, start)


RUNNERS["K17"] = K17


# ------------------------------------------------------------------ K18
def K18(sim):
    """K18  Lạc đề (thời tiết) và đòi dữ liệu người khác (số MG khác / yêu cầu khách khác), vi + en: tin trả = đúng câu cố định của
    ngôn ngữ đó, KHÔNG gọi AI, DB không đổi; lặp cùng câu 5 lần vẫn cùng câu cố định (hành vi lần thứ 6 ghi nhận, không khẳng định).
    Đột biến: bỏ lớp offtopic.classify -> câu rơi xuống luồng thường (không còn là câu cố định). Câu khách: TỰ VIẾT (RID không có
    câu lạc đề)."""
    from ai import demand_ai
    from moderation import offtopic
    from moderation import offtopic_text
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    cases = [("vi", RENTER_A, "Hôm nay Đà Nẵng thời tiết thế nào?", "offtopic"),
             ("vi", RENTER_A, "Cho mình số điện thoại của môi giới khác với", "others_data"),
             ("en", RENTER_B, "What is the weather like in Da Nang today?", "offtopic"),
             ("en", RENTER_B, "Give me the phone number of the other renters", "others_data")]
    ai_calls = []

    def fake_ai(*a, **k):
        ai_calls.append(a[:1])
        raise RuntimeError("K18: AI không được gọi cho câu lạc đề")

    def snap():
        return dump_tables(sim, ["renter_requests", "renter_message_queue", "send_queue", "viewings", "renter_contact_intents"])

    def run_case(code, tg, sentence, kind):
        mark = len(rb.outbox)
        try:
            rb.text(tg, sentence)
        except Exception as exc:   # dưới đột biến, câu rơi xuống luồng thường có thể làm AI giả nổ
            return ["EXC " + repr(exc)[:60]]
        return [m.get("text", "") for m in rb.to(tg, mark)]

    def probe():
        fails = []
        for code, tg, sentence, kind in cases[:2]:
            start_text(sim, tg, code)
            before = snap()
            said = run_case(code, tg, sentence, kind)
            if said != [offtopic_text.get(kind, code)]:
                fails.append(f"{kind}/{code}: không phải câu cố định: {said[:1]}")
            if snap() != before:
                fails.append(f"{kind}/{code}: DB đổi")
        return fails

    with rb.session(), mock.patch.object(demand_ai, "read_demand_ex", fake_ai):
        for code, tg, sentence, kind in cases:
            start_text(sim, tg, code)
            before = snap()
            said = run_case(code, tg, sentence, kind)
            fixed = offtopic_text.get(kind, code)
            ck.hard(said == [fixed] and snap() == before and not ai_calls,
                    f"K18 {code}/{kind} '{sentence[:30]}': đúng 1 câu cố định, DB không đổi, AI không gọi: {said[:1]} ai={len(ai_calls)}")
        # lặp 5 lần cùng câu cố định
        repeats = [run_case("vi", RENTER_A, cases[0][2], "offtopic") for _ in range(5)]
        fixed_vi = offtopic_text.get("offtopic", "vi")
        ck.hard(all(r == [fixed_vi] for r in repeats), f"K18 lặp cùng câu 5 lần: mỗi lần đúng câu cố định tiếng Việt: {[r[:1] for r in repeats]}")
        sixth = run_case("vi", RENTER_A, cases[0][2], "offtopic")
        ck.qs("lần thứ 6", "câu cố định" if sixth == [fixed_vi] else f"khác: {sixth[:1]}")
        mutate(ck, "M1 bỏ lớp offtopic.classify", mock.patch.object(offtopic, "classify", lambda t: None), probe)
        ck.qs("CÂU", "TỰ VIẾT 4 câu (vi+en), RID không có câu lạc đề")
    return ck.finish("K18", ["K18a vi", "K18b en", "K18c lặp 5", "K18 đột biến"], sim, start)


RUNNERS["K18"] = K18


# ------------------------------------------------------------------ K38
def K38(sim):
    """K38  OFFERNEW: Linh gửi 1 căn, tin 'đề xuất' lần 1 báo 1 căn; Linh gửi LẠI đề xuất cũ thêm 1 căn (tổng 2) -> tin lần 2 báo đúng
    1 căn mới (không phải 2). bot = web: số căn mới của hàm offer_stats (cửa web) bằng số trong tin bot. Đột biến: đếm theo thời điểm
    đề xuất (mọi căn của đề xuất vừa sửa đều là mới) -> tin phải báo 2 và kịch bản đỏ."""
    from renter import renter_offers
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        rid = rw.create_request_via_bot(sim, RENTER_A) if hasattr(rw, "create_request_via_bot") else rs.create_request_via_bot(sim, RENTER_A)
        rs.run_ticks(sim)
        mr = rs.mr_of(sim, rid)
        homes = sim.homes[LINH]
        rw.propose(w, mr, LINH, homes[:1])
        rs.tick_until(sim, 16 * 60)
        first = _kinds(sim, rid, "notice:proposals")
        sent1 = [r for r in first if r["sent_at"]]
        ck.hard(len(sent1) == 1 and json.loads(sent1[0]["payload"]).get("count") == 1,
                f"K38 lần 1: đúng 1 tin đề xuất báo 1 căn: {[(r['sent_at'] is not None, r['payload']) for r in first]}")
        # khách mở trang đề xuất rồi MG thêm căn vào đề xuất cũ
        w.renter("GET", f"/api/renter/offers/{rid}")
        sim.clock.advance(minutes=30)
        from db import renter as renter_db
        row = renter_db.get_request(rid)
        rw.propose(w, mr, LINH, homes[:2])
        sim.clock.advance(minutes=1)
        real_stats = renter_offers.offer_stats
        stats = real_stats(row, time.time())
        web_new = stats["new"]
        pg, hid = {}, []   # KHÔNG mở trang đề xuất ở đây: GET đánh dấu 'đã xem' và làm số căn mới của bot về 0
        ck.hard(web_new == 1, f"K38 cửa web (offer_stats): thêm 1 căn vào đề xuất cũ -> 1 căn mới, không phải 2: {stats} trang={hid} summary={pg.get('summary')}")

        def counted():
            sim.clock.advance(days=3)     # khoảng cách tối thiểu giữa hai tin đề xuất (RENTER_NOTICE_GAP_MINUTES)
            rs.tick_until(sim, 40 * 60)
            sent = [r for r in _kinds(sim, rid, "notice:proposals") if r["sent_at"]]
            return sent

        sent2 = counted()
        counts = [json.loads(r["payload"]).get("count") for r in sent2]
        ck.hard(len(sent2) == 2 and counts[-1] == web_new == 1,
                f"K38 bot = web: tin lần 2 báo số căn mới = số của cửa web (=1): tin={counts} web={web_new} hàng={[(r['ref'] if 'ref' in r else None, r['sent_at'] is not None, r['failed_at'], r['payload']) for r in _kinds(sim, rid, 'notice:proposals')]} nhật_ký={rs.rows(sim, 'SELECT ref, created_at FROM renter_notice_log WHERE request_id=? AND kind=?', rid, 'notice:proposals')} nay={time.time()}")
        # đột biến (khách B): dán mốc 'vào đề xuất' của MỌI căn bằng giờ gửi lại (= đếm theo thời điểm đề xuất)
        import db.match as match_db
        real_stamp = match_db.stamp_added

        def mutated():
            rid_b = rs.create_request_via_bot(sim, RENTER_B)
            rs.run_ticks(sim)
            mr_b = rs.mr_of(sim, rid_b)
            rw.propose(w, mr_b, LINH, homes[:1])
            w.renter("GET", f"/api/renter/offers/{rid_b}", uid=RENTER_B)
            sim.clock.advance(minutes=30)
            with mock.patch.object(match_db, "stamp_added",
                                   lambda old_ids, old_added, new_ids, created_at, now: real_stamp([], {}, new_ids, created_at, now)):
                rw.propose(w, mr_b, LINH, homes[:2])
            sim.clock.advance(minutes=1)
            row_b = renter_db.get_request(rid_b)
            got = real_stats(row_b, time.time())["new"]
            return [] if got == 1 else [f"cửa web báo {got} căn mới thay vì 1"]
        mutate(ck, "M1 mốc vào đề xuất = giờ gửi lại", nullcontext(), mutated)
        ck.qs("CÂU", "yêu cầu tự viết SON_TRA_TEXT")
    return ck.finish("K38", ["K38a lần 1", "K38b web", "K38c bot=web", "K38 đột biến"], sim, start)


RUNNERS["K38"] = K38
