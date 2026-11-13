"""K family (bot KHÁCH THUÊ): K1 tạo yêu cầu bằng gõ câu, K2 hỏi bù từng bước, K3 tiếng Anh + tiếng Nga,
K6 lead cho môi giới + đề xuất + tin sau 15 phút, K7 trang đề xuất, K8 shortlist báo môi giới không lộ số khách,
K9 đặt lịch + môi giới chốt, K10 chuỗi trọn, K11 hỏi sau xem, K16 gõ yêu cầu thứ hai, K20 ngân sách vô lý,
K21 bấm nút cũ / của người khác. Đặc tả: _plan_renter_e2e.md (Phần B).

Hạ tầng (bot khách giả, thế giới môi giới, giờ giả, cửa web) nằm ở scripts/e2e/renter_support.py và renter_world.py;
hàm phụ ở đây chỉ DỰNG hoặc GỌI. Mọi phép kiểm nằm trong thân K<n> và đo Ý NGHĨA (trạng thái DB, người nhận tin,
nút có/không), không đo nguyên câu. Cột "chạm/tin" của họ K KHÔNG dùng để đối chiếu (counters chỉ đọc bot môi giới); phép kiểm tin khách đọc rb.outbox trong thân kịch bản.
Kịch bản đỏ vì sản phẩm sai thì để đỏ và ghi lại; không vá sản phẩm ở đây.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import _layout  # noqa: E402,F401
import datetime as dt
import json
import os

from scripts.e2e import renter_support as rs
from scripts.e2e import renter_world as rw
from scripts.e2e.renter_support import RENTER_A, RENTER_B
from scripts.e2e.scenario_support import counters
from scripts.e2e.scenarios.r import Checks

LINH, TUAN, MAI = 77000101, 77000102, 77000103
VN = dt.timezone(dt.timedelta(hours=7))
STEPS = ["a", "b", "c", "d", "e"]


def _tap_mode(rb, tg, which):
    found = [d for d in rw.data_of(rb, tg, "rb:mode:") if d.endswith(":" + which)]
    rb.tap(tg, found[-1])


def _kinds(sim, rid, kind):
    return rs.rows(sim, "SELECT * FROM renter_message_queue WHERE request_id=? AND kind=? ORDER BY id", rid, kind)


def _vn(ts):
    return dt.datetime.fromtimestamp(ts, VN)


def _guided_ru(sim, tg):
    """Khách tiếng Nga đi đường bấm nút (parser không đọc câu tiếng Nga khi AI tắt): khu bằng chữ Latin, ngân sách 15, 2PN."""
    rb = sim.renter_bot
    rb.start(tg, "ru")
    _tap_mode(rb, tg, "ask")
    rb.text(tg, "Son Tra")
    token = rw.draft_row(sim, tg)["token"]
    rb.tap(tg, f"rb:bud:{token}:15")
    rb.tap(tg, f"rb:bed:{token}:2")
    rb.tap(tg, f"rb:bed:{token}:done")
    rb.tap(tg, rw.data_of(rb, tg, "rb:ok:")[-1])
    row = rs.request_row(sim, tg)
    return row["id"] if row else None


# ------------------------------------------------------------------ K1
def K1(sim):
    """K1  /start -> chọn 'gõ' -> gõ câu đủ khu+giá+PN -> nút xác nhận -> đúng 1 yêu cầu mở; lead tới môi giới khớp; bot = web cùng trường."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        rb.start(RENTER_A, "vi")
        d0 = rw.draft_row(sim, RENTER_A)
        ck.hard(d0 is not None and d0["step"] == "mode" and len(rw.data_of(rb, RENTER_A, "rb:mode:")) == 2
                and rs.request_row(sim, RENTER_A) is None,
                f"K1 /start phải mở nháp ở bước chọn chế độ (2 nút), chưa có yêu cầu: nháp={d0}")
        _tap_mode(rb, RENTER_A, "text")
        d1 = rw.draft_row(sim, RENTER_A)
        ck.hard(d1 is not None and d1["step"] == "text", f"K1 chọn 'gõ' phải sang bước text: {d1 and d1['step']}")
        rb.text(RENTER_A, rs.SON_TRA_TEXT)
        d2 = rw.draft_row(sim, RENTER_A)
        parsed2 = (d2 or {}).get("parsed", {})
        ck.hard(d2 is not None and d2["step"] == "confirm" and parsed2.get("max_price") == 15_000_000
                and parsed2.get("accepted_bedrooms") == [2] and parsed2.get("district") == "Sơn Trà"
                and rs.request_row(sim, RENTER_A) is None and len(rw.data_of(rb, RENTER_A, "rb:ok:")) == 1,
                f"K1 câu đủ ý phải tới bước xác nhận (15tr, 2PN, Sơn Trà), CHƯA tạo yêu cầu: {d2}")
        rb.tap(RENTER_A, rw.data_of(rb, RENTER_A, "rb:ok:")[-1])
        request = rs.request_row(sim, RENTER_A)
        saved = rw.parsed_of(request)
        mine = rs.rows(sim, "SELECT id FROM renter_requests WHERE renter_telegram_id=?", RENTER_A)
        ck.hard(request is not None and request["status"] == "open" and request["language"] == "vi"
                and saved.get("max_price") == 15_000_000 and saved.get("accepted_bedrooms") == [2]
                and rw.draft_row(sim, RENTER_A) is None and len(mine) == 1,
                f"K1 bấm xác nhận phải tạo đúng 1 yêu cầu mở tiếng Việt và xoá nháp: {request} số dòng={len(mine)}")
        queued = _kinds(sim, request["id"], "renter_request_created")
        ck.hard(len(queued) == 1 and queued[0]["sent_at"] is None,
                f"K1 phải xếp đúng 1 tin renter_request_created chưa gửi: {queued}")
        rs.run_ticks(sim)
        mr = rs.mr_of(sim, request["id"])
        leads = rs.rows(sim, "SELECT broker_id FROM send_queue WHERE kind='renter_lead' AND request_id=?", mr)
        ck.hard(mr is not None and sorted(x["broker_id"] for x in leads) == [LINH, TUAN, MAI],
                f"K1 sau dispatch phải có 1 yêu cầu ghép và lead tới đúng 3 môi giới khớp Sơn Trà: mr={mr} leads={leads}")
        status, page = w.renter("GET", f"/api/renter/request/{request['id']}")
        shown = json.dumps(page.get("request", {}).get("fields", {}) if isinstance(page, dict) else page, ensure_ascii=False)
        ck.hard(status == 200 and "15" in shown and "Sơn Trà" in shown,
                f"K1 bot = web: màn yêu cầu trên web phải hiện cùng ngân sách và khu: {status} {shown[:300]}")
    return ck.finish("K1", ["K1a nháp", "K1b câu đủ ý", "K1c tạo yêu cầu", "K1d lead", "K1e web"], sim, start)


# ------------------------------------------------------------------ K2
def K2(sim):
    """K2  Chỉ gõ 'tìm nhà ở Sơn Trà' -> bot hỏi ngân sách -> phòng ngủ -> xác nhận; mỗi bước ghi nháp, chưa đủ thì không tạo yêu cầu."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session():
        rb.start(RENTER_A, "vi")
        _tap_mode(rb, RENTER_A, "text")
        mark = len(rb.outbox)
        rb.text(RENTER_A, "Tìm nhà ở Sơn Trà")
        d1 = rw.draft_row(sim, RENTER_A)
        asks = rw.data_of(rb, RENTER_A, "rb:bud:", mark)
        ck.hard(d1 is not None and d1["step"] == "budget" and d1["parsed"].get("district") == "Sơn Trà"
                and d1["parsed"].get("max_price") is None and len(asks) >= 3 and rs.request_row(sim, RENTER_A) is None,
                f"K2 thiếu ngân sách: phải hỏi ngân sách bằng nút, nháp đã nhớ khu, chưa có yêu cầu: {d1}")
        picked = asks[1]
        value = float(picked.rsplit(":", 1)[1]) * 1_000_000
        rb.tap(RENTER_A, picked)
        d2 = rw.draft_row(sim, RENTER_A)
        ck.hard(d2 is not None and d2["step"] == "bedrooms" and d2["parsed"].get("max_price") == value
                and d2["parsed"].get("district") == "Sơn Trà" and rs.request_row(sim, RENTER_A) is None,
                f"K2 bấm ngân sách {value:.0f} phải ghi vào nháp rồi hỏi phòng ngủ: {d2}")
        token = d2["token"]
        rb.tap(RENTER_A, f"rb:bed:{token}:2")
        d3 = rw.draft_row(sim, RENTER_A)
        ck.hard(d3 is not None and d3["step"] == "bedrooms" and d3["parsed"].get("accepted_bedrooms") == [2]
                and rs.request_row(sim, RENTER_A) is None,
                f"K2 chọn 2PN chưa bấm xong: nháp ghi [2], vẫn ở bước phòng ngủ, chưa tạo yêu cầu: {d3}")
        rb.tap(RENTER_A, f"rb:bed:{token}:done")
        d4 = rw.draft_row(sim, RENTER_A)
        ck.hard(d4 is not None and d4["step"] == "confirm" and len(rw.data_of(rb, RENTER_A, "rb:ok:")) == 1
                and rs.request_row(sim, RENTER_A) is None,
                f"K2 đủ ngân sách + phòng + khu phải tới bước xác nhận mà chưa tạo yêu cầu: {d4}")
        rb.tap(RENTER_A, rw.data_of(rb, RENTER_A, "rb:ok:")[-1])
        request = rs.request_row(sim, RENTER_A)
        saved = rw.parsed_of(request)
        ck.hard(request is not None and saved.get("max_price") == value and saved.get("accepted_bedrooms") == [2]
                and saved.get("district") == "Sơn Trà",
                f"K2 yêu cầu tạo xong phải mang đúng 3 câu trả lời từng bước: {saved}")
    return ck.finish("K2", ["K2a hỏi ngân sách", "K2b phòng ngủ", "K2c xác nhận", "K2d tạo"], sim, start)


# ------------------------------------------------------------------ K3
def K3(sim):
    """K3  Khách tiếng Anh và khách tiếng Nga: ngôn ngữ lưu đúng, mọi tin tới người đó đúng chữ, tin 'có N căn' đúng chữ và nút mở trang của chính họ."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        rid_en = rs.create_request_via_bot(sim, RENTER_A, rs.SON_TRA_EN, "en")
        rid_ru = _guided_ru(sim, RENTER_B)
        row_en, row_ru = rs.request_row(sim, RENTER_A), rs.request_row(sim, RENTER_B)
        ck.hard(row_en is not None and row_ru is not None and row_en["language"] == "en" and row_ru["language"] == "ru"
                and rw.parsed_of(row_en).get("max_price") == 15_000_000 and rw.parsed_of(row_ru).get("max_price") == 15_000_000,
                f"K3 ngôn ngữ và ngân sách phải lưu đúng: en={row_en and row_en['language']} ru={row_ru and row_ru['language']}")
        bad_en = [m["text"][:70] for m in rb.to(RENTER_A) if not rw.lang_ok(m["text"], "en")]
        bad_ru = [m["text"][:70] for m in rb.to(RENTER_B) if not rw.lang_ok(m["text"], "ru")]
        ck.hard(not bad_en and not bad_ru and len(rb.to(RENTER_A)) >= 2 and len(rb.to(RENTER_B)) >= 2,
                f"K3 mọi tin tới khách phải đúng chữ của họ (không lẫn tiếng Việt): en lẫn={bad_en} ru lẫn={bad_ru}")
        rs.run_ticks(sim)
        mr_en, mr_ru = rs.mr_of(sim, rid_en), rs.mr_of(sim, rid_ru)
        rs.propose(w, mr_en, LINH, sim.homes[LINH])
        rs.propose(w, mr_ru, LINH, sim.homes[LINH])
        mark = len(rb.outbox)
        rs.tick_until(sim, 16 * 60)
        got_en, got_ru = rb.to(RENTER_A, mark), rb.to(RENTER_B, mark)
        ck.hard(len(got_en) == 1 and len(got_ru) == 1 and rw.lang_ok(got_en[0]["text"], "en") and rw.lang_ok(got_ru[0]["text"], "ru"),
                f"K3 mỗi khách đúng 1 tin 'có đề xuất' đúng chữ: en={[m['text'] for m in got_en]} ru={[m['text'] for m in got_ru]}")
        urls_en, urls_ru = rw.web_urls(rb, RENTER_A, mark), rw.web_urls(rb, RENTER_B, mark)
        ck.hard(len(urls_en) == 1 and urls_en[0].endswith("/offers/" + rid_en) and len(urls_ru) == 1 and urls_ru[0].endswith("/offers/" + rid_ru)
                and "2" in got_en[0]["text"] and "2" in got_ru[0]["text"],
                f"K3 nút phải mở trang đề xuất của chính khách đó và nêu 2 căn: {urls_en} {urls_ru}")
    return ck.finish("K3", ["K3a ngôn ngữ", "K3b chữ", "K3c tin đề xuất", "K3d nút"], sim, start)


# ------------------------------------------------------------------ K6
def K6(sim):
    """K6  Yêu cầu -> lead tới 3 môi giới khớp (có nút Gửi đề xuất) -> Linh gửi 2 căn, Tuấn 1 căn -> khách nhận đúng 1 tin 'có 3 căn', không sớm hơn 15 phút."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        rid = rs.create_request_via_bot(sim)
        rs.run_ticks(sim)
        mr = rs.mr_of(sim, rid)
        told = {uid: [m for m in sim.bot.outbox if m.get("chat_id") == uid] for uid in [LINH, TUAN, MAI]}
        pages = {uid: [b[2] for b in sim.bot.buttons(uid) if b[2]] for uid in [LINH, TUAN, MAI]}
        ck.hard([len(told[u]) for u in [LINH, TUAN, MAI]] == [1, 1, 1]
                and all(len(pages[u]) == 1 and pages[u][0].endswith("/xbroker/" + mr) for u in [LINH, TUAN, MAI]),
                f"K6 mỗi môi giới khớp nhận đúng 1 lead có nút Gửi đề xuất mở /xbroker/{mr}; môi giới không khớp không nhận: "
                f"{ {u: len(v) for u, v in told.items()} } {pages}")
        ck.hard(not [m for m in rb.to(RENTER_A) if "xbroker" in str(m.get("markup"))],
                "K6 khách không được nhận nút của môi giới")
        status_l, body_l = rs.propose(w, mr, LINH, sim.homes[LINH])
        status_t, body_t = rs.propose(w, mr, TUAN, sim.homes[TUAN])
        slots = rs.rows(sim, "SELECT responder_broker_id AS broker_id FROM match_responses WHERE request_id=? ORDER BY responder_broker_id", mr)
        ck.hard(status_l == 200 and status_t == 200 and [x["broker_id"] for x in slots] == [LINH, TUAN]
                and body_l.get("submitted_count") == 2 and body_t.get("submitted_count") == 1,
                f"K6 hai môi giới gửi đề xuất phải ghi 2 dòng match_responses (Linh 2 căn, Tuấn 1 căn): {slots} {body_l} {body_t}")
        mark = len(rb.outbox)
        rs.tick_until(sim, 14 * 60)
        early = rb.to(RENTER_A, mark)
        ck.hard(not early, f"K6 trước 15 phút khách chưa được nhận tin đề xuất: {[m['text'] for m in early]}")
        rs.tick_until(sim, 2 * 60)
        on_time = rb.to(RENTER_A, mark)
        notice = _kinds(sim, rid, "notice:proposals")
        count = json.loads(notice[0]["payload"]).get("count") if notice else None
        ck.hard(len(on_time) == 1 and len(notice) == 1 and count == 3 and "3" in on_time[0]["text"]
                and any(u.endswith("/offers/" + rid) for u in rw.web_urls(rb, RENTER_A, mark)),
                f"K6 sau ~16 phút khách nhận đúng 1 tin 'có 3 căn' kèm nút trang đề xuất: tin={[m['text'] for m in on_time]} count={count}")
        rs.tick_until(sim, 40 * 60)
        later = [m for m in rb.to(RENTER_A, mark) if "/offers/" in str(m.get("markup"))]
        sent = _kinds(sim, rid, "notice:proposals")
        ck.hard(len(sent) == 1 and len(later) == 1, f"K6 qua thêm 40 phút vẫn chỉ 1 tin đề xuất (không lặp): {len(sent)} {len(later)}")
    return ck.finish("K6", ["K6a lead", "K6b đề xuất", "K6c trước 15 phút", "K6d tin có 3 căn", "K6e không lặp"], sim, start)


# ------------------------------------------------------------------ K7
def K7(sim):
    """K7  Trang đề xuất: xếp rẻ-khớp trước, không lộ số chủ nhà/số môi giới/id môi giới, bỏ qua rồi khôi phục, lọc giá; số căn trong tin = số căn trên web."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        rid = rs.create_request_via_bot(sim)
        rs.run_ticks(sim)
        mr = rs.mr_of(sim, rid)
        for uid in [LINH, TUAN, MAI]:
            rs.propose(w, mr, uid, sim.homes[uid])
        rs.tick_until(sim, 16 * 60)
        status, page, groups = rs.offers_by_broker(w, rid)
        homes = page.get("homes", []) if isinstance(page, dict) else []
        prices = [h["price_vnd"] for h in homes]
        ck.hard(status == 200 and prices == [10_500_000, 11_000_000, 12_000_000, 12_500_000] and all(h["fit"] == 5 for h in homes),
                f"K7 4 căn cùng khớp 5/5 phải xếp giá tăng dần 10,5 - 11 - 12 - 12,5 triệu: {status} {prices}")
        dump = json.dumps(page, ensure_ascii=False)
        leaked = [s for s in list(rs.LANDLORD.values()) + list(rs.PHONES.values()) + [str(u) for u in rs.BROKERS] if s in dump]
        ck.hard(not leaked and sorted(groups) == sorted(rs.BROKERS.values()),
                f"K7 trang đề xuất không được chứa số chủ nhà, số môi giới hay id môi giới; chỉ hiện tên môi giới: lộ={leaked} nhóm={sorted(groups)}")
        notice = _kinds(sim, rid, "notice:proposals")
        told = json.loads(notice[0]["payload"]).get("count") if notice else None
        ck.hard(told == len(homes) == 4, f"K7 bot = web: số căn trong tin bot ({told}) phải bằng số căn trên web ({len(homes)}) = 4")
        cheapest = homes[0]["key"]
        st_skip, _b = w.renter("POST", f"/api/renter/offers/{rid}/skip", {"key": cheapest})
        _s2, after_skip = w.renter("GET", f"/api/renter/offers/{rid}")
        flags = {h["key"]: h["skipped"] for h in after_skip["homes"]}
        ck.hard(st_skip == 200 and flags.get(cheapest) is True and sum(flags.values()) == 1 and after_skip["summary"]["skipped"] == 1,
                f"K7 bỏ qua căn rẻ nhất: đúng 1 căn bị đánh dấu bỏ qua và bộ đếm = 1: {flags} {after_skip['summary']}")
        st_back, _b = w.renter("POST", f"/api/renter/offers/{rid}/unskip", {"key": cheapest})
        _s3, restored = w.renter("GET", f"/api/renter/offers/{rid}")
        ck.hard(st_back == 200 and not any(h["skipped"] for h in restored["homes"]) and restored["summary"]["skipped"] == 0
                and [h["key"] for h in restored["homes"]] == [h["key"] for h in homes],
                f"K7 khôi phục phải trả đúng thứ tự cũ, hết đánh dấu: {st_back} {restored['summary']}")
        _s4, cheap = w.renter("GET", f"/api/renter/offers/{rid}?price_max=11500000")
        cheap_prices = [h["price_vnd"] for h in cheap.get("homes", [])] if isinstance(cheap, dict) else []
        ck.hard(cheap_prices == [10_500_000, 11_000_000], f"K7 lọc giá tối đa 11,5 triệu chỉ còn 10,5 và 11 triệu: {cheap_prices}")
    return ck.finish("K7", ["K7a thứ tự", "K7b riêng tư", "K7c bot=web", "K7d bỏ qua", "K7e lọc"], sim, start)


# ------------------------------------------------------------------ K8
def K8(sim):
    """K8  Shortlist 2 căn của 2 môi giới rồi gửi giờ rảnh -> 2 môi giới nhận tin 'khách muốn xem' (không có số khách), môi giới thứ 3 không nhận; khách chưa được chốt thì chưa thấy số môi giới."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built = rw.lead_to_shortlist(sim, w)
        rid = built["rid"]
        keys = [built["groups"]["Linh Trần"][0], built["groups"]["Tuấn Võ"][0]]
        before = len(sim.bot.outbox)
        status, body = w.renter("POST", f"/api/renter/offers/{rid}/shortlist", {"keys": keys})
        shortlist = rs.rows(sim, "SELECT broker_id FROM renter_shortlist WHERE request_id=? ORDER BY broker_id", rid)
        intents0 = rs.rows(sim, "SELECT * FROM renter_contact_intents WHERE request_id=?", rid)
        ck.hard(status == 200 and [x["broker_id"] for x in shortlist] == [LINH, TUAN] and not intents0
                and len(sim.bot.outbox) == before,
                f"K8 shortlist chỉ ghi 2 dòng (Linh, Tuấn), chưa tạo ý muốn liên hệ, chưa báo ai: {status} {shortlist} {intents0}")
        slots = rw.free_slots(w, rid, 27)
        st_t, _b = w.renter("POST", f"/api/renter/schedule/{rid}", {"slots": slots, "channel": "phone", "contact": "0977888999"})
        rs.run_ticks(sim)
        intents = rs.rows(sim, "SELECT broker_id, status, confirmed_contact FROM renter_contact_intents WHERE request_id=? ORDER BY broker_id", rid)
        ck.hard(st_t == 200 and [(i["broker_id"], i["status"]) for i in intents] == [(LINH, "pending"), (TUAN, "pending")]
                and all(i["confirmed_contact"] is None for i in intents),
                f"K8 gửi giờ rảnh: 2 ý muốn liên hệ pending, chưa có số xác nhận: {intents}")
        pick_msgs = {u: [m for m in sim.bot.outbox[before:] if m.get("chat_id") == u] for u in [LINH, TUAN, MAI]}
        ck.hard(len(pick_msgs[LINH]) == 1 and len(pick_msgs[TUAN]) == 1 and not pick_msgs[MAI]
                and any(b[2] and "/pick/" + rid in b[2] for b in sim.bot.buttons(LINH, before)),
                f"K8 đúng Linh và Tuấn nhận 1 tin 'khách muốn xem' kèm nút /pick, Mai không nhận: { {u: len(v) for u, v in pick_msgs.items()} }")
        sent_text = " ".join(m["text"] for u in [LINH, TUAN] for m in pick_msgs[u])
        st_v, view = w.broker("GET", f"/api/renter-viewing/{rid}", uid=LINH)
        ck.hard("0977888999" not in sent_text and "0977888999" not in json.dumps(view, ensure_ascii=False) and st_v == 200,
                "K8 số khách chưa được lộ cho môi giới trong tin nhắn và màn chọn giờ trước khi chốt")
        st_c, contacts = w.renter("GET", f"/api/renter/contacts/{rid}")
        dump = json.dumps(contacts, ensure_ascii=False)
        ck.hard(st_c == 200 and contacts.get("count") == 0 and not [p for p in rs.PHONES.values() if p in dump],
                f"K8 chưa chốt giờ thì khách chưa thấy liên hệ/số của môi giới nào: {st_c} count={contacts.get('count')}")
    return ck.finish("K8", ["K8a shortlist", "K8b ý muốn liên hệ", "K8c tin tới MG", "K8d riêng tư", "K8e liên hệ khách"], sim, start)


# ------------------------------------------------------------------ K9
def K9(sim):
    """K9  Khách chọn giờ -> Linh chốt 1 giờ -> lịch xem của Linh, khách nhận tin kèm số Linh (không số Tuấn), Tuấn thấy giờ đó đã bị lấy; người không liên quan không chốt được."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built = rw.lead_to_shortlist(sim, w)
        rid = built["rid"]
        keys = [built["groups"]["Linh Trần"][0], built["groups"]["Tuấn Võ"][0]]
        w.renter("POST", f"/api/renter/offers/{rid}/shortlist", {"keys": keys})
        slots = rw.free_slots(w, rid, 27)
        w.renter("POST", f"/api/renter/schedule/{rid}", {"slots": slots, "channel": "phone", "contact": "0977888999"})
        rs.run_ticks(sim)
        st_x, _b = w.broker("POST", f"/api/renter-viewing/{rid}/confirm", {"slot_at": slots[0]}, uid=MAI)
        st_bad, _b2 = w.broker("POST", f"/api/renter-viewing/{rid}/confirm", {"slot_at": slots[0] + 5 * 3600}, uid=LINH)
        ck.hard(st_x >= 400 and st_bad >= 400 and not rs.rows(sim, "SELECT id FROM viewings WHERE broker_id IN (?,?,?)", LINH, TUAN, MAI),
                f"K9 môi giới không có ý muốn liên hệ và giờ không nằm trong giờ rảnh đều bị từ chối, chưa có lịch xem: {st_x} {st_bad}")
        mark = len(rb.outbox)
        st_c, body = w.broker("POST", f"/api/renter-viewing/{rid}/confirm", {"slot_at": slots[0]}, uid=LINH)
        rs.tick_until(sim, 90)
        intents = {i["broker_id"]: i for i in rs.rows(sim, "SELECT * FROM renter_contact_intents WHERE request_id=?", rid)}
        views = rs.rows(sim, "SELECT broker_id, listing_id, scheduled_at, status FROM viewings")
        shortlisted = rs.rows(sim, "SELECT listing_id FROM renter_shortlist WHERE request_id=? AND broker_id=?", rid, LINH)
        ck.hard(st_c == 200 and intents[LINH]["status"] == "booked" and intents[LINH]["slot_at"] == slots[0]
                and intents[LINH]["viewing_id"] and intents[TUAN]["status"] == "pending" and intents[TUAN]["slot_at"] is None,
                f"K9 Linh chốt: ý muốn liên hệ của Linh thành booked đúng giờ, của Tuấn vẫn pending: {st_c} {intents}")
        ck.hard(len(views) == 1 and views[0]["broker_id"] == LINH and views[0]["scheduled_at"] == slots[0]
                and views[0]["status"] == "scheduled" and [views[0]["listing_id"]] == [shortlisted[0]["listing_id"]],
                f"K9 phải có đúng 1 lịch xem của Linh, đúng giờ, đúng căn đã shortlist: {views}")
        told = rb.to(RENTER_A, mark)
        booked = _kinds(sim, rid, "notice:booked")
        text = " ".join(m["text"] for m in told)
        ck.hard(len(booked) == 1 and len(told) == 1 and rs.PHONES[LINH] in text and rs.PHONES[TUAN] not in text
                and any(u.endswith("/booked/" + rid) for u in rw.web_urls(rb, RENTER_A, mark)),
                f"K9 khách nhận đúng 1 tin đã chốt có số Linh (không số Tuấn) và nút xem lịch: {len(booked)} {text[:200]}")
        st_t, tuan_view = w.broker("GET", f"/api/renter-viewing/{rid}", uid=TUAN)
        taken = {s["slot_at"]: s["state"] for s in tuan_view.get("slots", [])} if isinstance(tuan_view, dict) else {}
        ck.hard(st_t == 200 and taken.get(slots[0]) == "taken" and len(taken) == len(slots),
                f"K9 Tuấn xem màn chọn giờ: giờ Linh đã chốt phải là 'taken' (khách không xem 2 nơi cùng lúc): {taken}")
        st_k, contacts = w.renter("GET", f"/api/renter/booked/{rid}")
        bookings = contacts.get("bookings", []) if isinstance(contacts, dict) else []
        ck.hard(st_k == 200 and [b["broker_phone"] for b in bookings] == [rs.PHONES[LINH]] and bookings[0]["slot_at"] == slots[0],
                f"K9 màn lịch của khách chỉ hiện Linh (số + giờ), chưa có Tuấn: {st_k} {bookings}")
    return ck.finish("K9", ["K9a từ chối sai", "K9b ý muốn liên hệ", "K9c lịch xem", "K9d tin khách", "K9e Tuấn taken", "K9f màn lịch"], sim, start)


# ------------------------------------------------------------------ K11
def K11(sim):
    """K11  Sau giờ xem 1 giờ: khách nhận câu hỏi -> bấm 'Ưng' -> chọn thẻ -> 'ghi chú' -> gõ trả lời -> lưu; bấm 'xong' -> môi giới nhận tóm tắt (không có ghi chú)."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built = rw.lead_to_booking(sim, w)
        rid, slot = built["rid"], built["slots"][0]
        rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=50))
        ck.hard(not [a for a in _kinds(sim, rid, "notice:debrief_ask") if a["sent_at"]],
                "K11 chưa tới 1 giờ sau giờ xem thì chưa hỏi")
        mark = len(rb.outbox)
        rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=70), step=60)
        asks = [a for a in _kinds(sim, rid, "notice:debrief_ask") if a["sent_at"]]
        verdicts = rw.data_of(rb, RENTER_A, "rb:dv:", mark)
        ck.hard(len(asks) == 1 and sorted(v.rsplit(":", 1)[1] for v in verdicts) == ["d", "l", "m", "n"],
                f"K11 1 giờ sau giờ xem khách nhận đúng 1 câu hỏi với 4 lựa chọn: {len(asks)} {verdicts}")
        liked = [v for v in verdicts if v.endswith(":l")][0]
        mark = len(rb.outbox)
        rb.tap(RENTER_A, liked)
        saved = rs.rows(sim, "SELECT verdict, tags, note FROM renter_debrief WHERE request_id=?", rid)
        tags_btn = rw.data_of(rb, RENTER_A, "rb:dt:", mark)
        ck.hard(len(saved) == 1 and saved[0]["verdict"] == "liked" and len(tags_btn) >= 2,
                f"K11 bấm 'Ưng' phải ghi verdict liked và hiện các thẻ để chọn: {saved} thẻ={len(tags_btn)}")
        rb.tap(RENTER_A, tags_btn[0])
        saved = rs.rows(sim, "SELECT verdict, tags FROM renter_debrief WHERE request_id=?", rid)
        ck.hard(len(json.loads(saved[0]["tags"])) == 1, f"K11 chọn 1 thẻ phải lưu đúng 1 thẻ: {saved}")
        note_btn = rw.data_of(rb, RENTER_A, "rb:dm:", mark)
        rb.tap(RENTER_A, note_btn[-1])
        waiting = rb.ctx(RENTER_A).user_data.get("debrief_note")
        ck.hard(waiting is not None and waiting.get("ask_id") is not None,
                f"K11 bấm 'ghi chú' phải đặt chờ ghi chú (có mã câu hỏi): {waiting}")
        note = "Căn sáng, hơi ồn buổi tối"
        rb.reply_text_msg(RENTER_A, note, reply_to_id=waiting["ask_id"])
        stored = rs.rows(sim, "SELECT verdict, note FROM renter_debrief WHERE request_id=?", rid)
        ck.hard(stored[0]["note"] == note and stored[0]["verdict"] == "liked" and "debrief_note" not in rb.ctx(RENTER_A).user_data,
                f"K11 gõ trả lời câu hỏi ghi chú phải lưu đúng ghi chú, giữ verdict, hết chờ: {stored} {rb.ctx(RENTER_A).user_data}")
        finish = rw.data_of(rb, RENTER_A, "rb:dx:", mark)
        rb.tap(RENTER_A, finish[-1])
        closed = rs.rows(sim, "SELECT how FROM renter_debrief_closed WHERE request_id=?", rid)
        rs.run_ticks(sim)
        summaries = [m for m in sim.bot.outbox if m.get("chat_id") == LINH and "Căn hộ 2PN" in m.get("text", "") and "Ưng" in m.get("text", "")]
        ck.hard(len(closed) == 1 and len(summaries) == 1 and note not in summaries[0]["text"] and "0977888999" not in summaries[0]["text"],
                f"K11 bấm xong: đóng buổi xem, Linh nhận 1 tóm tắt (có kết quả, không lộ ghi chú riêng của khách): {closed} {[m['text'] for m in summaries]}")
    return ck.finish("K11", ["K11a chưa tới giờ", "K11b câu hỏi", "K11c verdict", "K11d thẻ", "K11e ghi chú", "K11f tóm tắt"], sim, start)


# ------------------------------------------------------------------ K16
def K16(sim):
    """K16  Đang có yêu cầu mở, khách gõ yêu cầu thứ hai: bot bảo xong yêu cầu đầu trước (kèm nút đóng), không tạo thêm, không đổi yêu cầu cũ; câu không đọc được thì không có nút đóng."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session():
        rid = rs.create_request_via_bot(sim)
        before = rs.request_row(sim, RENTER_A)
        mark = len(rb.outbox)
        rb.text(RENTER_A, "Tìm studio ở Hải Châu giá 6 triệu")
        close_btn = rw.data_of(rb, RENTER_A, "rb:close:", mark)
        mine = rs.rows(sim, "SELECT id, parsed_fields FROM renter_requests WHERE renter_telegram_id=?", RENTER_A)
        ck.hard(close_btn == ["rb:close:" + rid] and len(mine) == 1 and mine[0]["parsed_fields"] == before["parsed_fields"]
                and rw.draft_row(sim, RENTER_A) is None,
                f"K16 yêu cầu thứ hai: chỉ 1 nút đóng đúng yêu cầu đang mở, DB vẫn 1 yêu cầu nguyên vẹn, không giữ nháp: {close_btn} {len(mine)}")
        mark = len(rb.outbox)
        rb.text(RENTER_A, "xin chào bạn khoẻ không")
        unreadable = rb.to(RENTER_A, mark)
        ck.hard(len(unreadable) == 1 and not rw.data_of(rb, RENTER_A, "rb:close:", mark) and len(rs.rows(sim, "SELECT id FROM renter_requests")) == 1,
                f"K16 câu không đọc được: đúng 1 câu trả lời, không có nút đóng, không tạo yêu cầu: {[m['text'][:60] for m in unreadable]}")
        rb.tap(RENTER_A, close_btn[0])
        rb.tap(RENTER_A, "rb:closeyes:" + rid)
        closed = rs.request_row(sim, RENTER_A)
        mark = len(rb.outbox)
        rb.text(RENTER_B, "Tìm studio ở Hải Châu giá 6 triệu")
        ck.hard(closed["status"] == "closed" and not rw.data_of(rb, RENTER_B, "rb:close:", mark),
                f"K16 đóng xong thì yêu cầu closed; người khác gõ thì không bị coi là đang có yêu cầu mở: {closed['status']}")
    return ck.finish("K16", ["K16a yêu cầu thứ hai", "K16b câu không đọc được", "K16c đóng"], sim, start)


# ------------------------------------------------------------------ K20
def K20(sim):
    """K20  Ngân sách vô lý (500 triệu, 1 tỷ, dãy 9 chữ số, 5 USD): không lưu ngân sách, hỏi lại bằng nút, không tạo yêu cầu; ngân sách hợp lệ dùng được.
    Chạm lớp chặn SEC2 thật: AI giả (đã đổi demand_ai.read_demand) trả số vô lý; gõ '500' ở bước hỏi; nút rb:bud:<mã>:500; PUT sửa yêu cầu."""
    import demand_ai
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    outcome = {}

    def probe(label, sentence, code="vi"):
        rb.start(RENTER_A, code)
        mark = len(rb.outbox)
        rb.text(RENTER_A, sentence)
        draft = rw.draft_row(sim, RENTER_A)
        outcome[label] = {"step": (draft or {}).get("step"), "price": ((draft or {}).get("parsed") or {}).get("max_price"),
                          "buttons": len(rw.data_of(rb, RENTER_A, "rb:bud:", mark)), "requests": len(rs.rows(sim, "SELECT id FROM renter_requests"))}

    def bad(o):
        return not (o["step"] == "budget" and o["price"] is None and o["buttons"] >= 3 and o["requests"] == 0)

    insane = [("500m", "Tìm căn 2 phòng ngủ ở Sơn Trà ngân sách 500 triệu", 500_000_000),
              ("1ty", "Tìm căn 2 phòng ngủ ở Sơn Trà ngân sách 1 tỷ", 1_000_000_000),
              ("9so", "Tìm căn 2 phòng ngủ ở Sơn Trà ngân sách 123456789", 123_456_789)]
    with rb.session():
        for label, sentence, _price in insane:
            probe(label, sentence)
        probe("usd", "Looking for a 2 bedroom apartment in Son Tra, budget 5 USD", "en")
        ck.hard(not any(bad(o) for o in outcome.values()),
                f"K20 (bộ đọc luật) mọi ngân sách vô lý phải: hỏi lại ngân sách bằng nút, không lưu ngân sách, không tạo yêu cầu: {outcome}")
        # AI giả: khoá giả + đọc yêu cầu trả số vô lý, để chạm đúng lớp chặn SEC2 của bot
        fake = {sentence: price for _l, sentence, price in insane}
        original = demand_ai.read_demand

        def fake_read(text, now):
            price = fake.get(text)
            if price is None:
                return {}
            return {"max_price": price, "bedrooms": 2, "bedroom_options": [2], "district": "Sơn Trà",
                    "areas": [{"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}]}
        ai_outcome = {}
        os.environ["ANTHROPIC_API_KEY"] = "fake-key-e2e"
        demand_ai.read_demand = fake_read
        try:
            for label, sentence, _price in insane:
                probe("ai_" + label, sentence)
                ai_outcome[label] = outcome["ai_" + label]
            ck.hard(not any(bad(o) for o in ai_outcome.values()),
                    f"K20 (AI giả trả số vô lý) bot phải hỏi lại ngân sách, nháp không lưu số, không tạo yêu cầu: {ai_outcome}")
            rb.text(RENTER_A, "500")
            typed = rw.draft_row(sim, RENTER_A)
            ck.hard(typed is not None and typed["step"] == "budget" and typed["parsed"].get("max_price") is None
                    and not rs.rows(sim, "SELECT id FROM renter_requests"),
                    f"K20 gõ '500' ở bước hỏi ngân sách: vẫn ở bước ngân sách, không lưu số, không tạo yêu cầu: {typed and (typed['step'], typed['parsed'].get('max_price'))}")
            token = (typed or rw.draft_row(sim, RENTER_A))["token"]
            mark = len(rb.outbox)
            rb.tap(RENTER_A, f"rb:bud:{token}:500")
            alerts = [m for m in rb.outbox[mark:] if m.get("kind") == "alert"]
            after = rw.draft_row(sim, RENTER_A)
            ck.hard(len(alerts) == 1 and after is not None and after["parsed"].get("max_price") is None and after["step"] == "budget"
                    and not rs.rows(sim, "SELECT id FROM renter_requests"),
                    f"K20 nút giả rb:bud:<mã>:500: báo không hợp lệ, nháp không lưu số, không tạo yêu cầu: {len(alerts)} {after and after['parsed'].get('max_price')}")
        finally:
            demand_ai.read_demand = original
            os.environ.pop("ANTHROPIC_API_KEY", None)
        rb.start(RENTER_A, "vi")
        rb.text(RENTER_A, "Tìm căn 2 phòng ngủ ở Sơn Trà ngân sách 12 triệu")
        good = rw.draft_row(sim, RENTER_A)
        ck.hard(good is not None and good["step"] == "confirm" and good["parsed"].get("max_price") == 12_000_000,
                f"K20 ngân sách 12 triệu hợp lệ phải tới bước xác nhận: {good}")
        # PUT sửa yêu cầu đã có với ngân sách vô lý
        rid = rs.create_request_via_bot(sim)
        with rs.web(sim) as w:
            before = rs.rows(sim, "SELECT * FROM renter_requests")
            sts = [w.renter("PUT", f"/api/renter/request/{rid}", {"changes": {"max_price": value}})[0]
                   for value in (500_000_000, 1_000_000_000)]
            kept = rs.rows(sim, "SELECT * FROM renter_requests")
            st_ok, _b = w.renter("PUT", f"/api/renter/request/{rid}", {"changes": {"max_price": 14_000_000}})
            changed = rs.rows(sim, "SELECT * FROM renter_requests")
        ck.hard(rid and before and all(st == 400 for st in sts) and kept == before and st_ok == 200
                and parsed_budget(before[0]) == 15_000_000 and parsed_budget(changed[0]) == 14_000_000,
                f"K20 PUT sửa ngân sách 500 triệu / 1 tỷ bị từ chối (400), DB không đổi (15 triệu); 14 triệu hợp lệ được nhận: {sts} {st_ok}")
    return ck.finish("K20", ["K20a luật", "K20b AI giả", "K20c gõ 500", "K20d nút giả", "K20e hợp lệ", "K20f PUT"], sim, start)


def parsed_budget(row):
    fields = json.loads(row["parsed_fields"] or "{}")
    return fields.get("max_price", fields.get("budget_max"))


# ------------------------------------------------------------------ K21
def K21(sim):
    """K21  Bấm nút cũ / nút của người khác: báo hết hiệu lực, DB không đổi, không lộ yêu cầu của người khác."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session():
        rid = rs.create_request_via_bot(sim)
        tail = rid.split(":", 1)[1]
        snapshot = rs.rows(sim, "SELECT * FROM renter_requests")
        old_ok = [d for d in ["rb:ok:" + "deadbeef"]][0]
        mark = len(rb.outbox)
        rb.tap(RENTER_A, old_ok)
        alerts = [m for m in rb.outbox[mark:] if m.get("kind") == "alert"]
        ck.hard(len(alerts) == 1 and rs.rows(sim, "SELECT * FROM renter_requests") == snapshot,
                f"K21 nút xác nhận cũ khi không còn nháp: đúng 1 báo hết hiệu lực, DB không đổi: {len(alerts)}")
        real_ok = rw.data_of(rb, RENTER_A, "rb:ok:")[-1]
        mark = len(rb.outbox)
        rb.tap(RENTER_A, real_ok)
        again = [m for m in rb.outbox[mark:] if m.get("kind") == "alert"]
        ck.hard(real_ok != old_ok and len(rs.rows(sim, "SELECT id FROM renter_requests WHERE renter_telegram_id=?", RENTER_A)) == 1
                and rs.rows(sim, "SELECT * FROM renter_requests") == snapshot and len(again) == 1,
                f"K21 bấm lại ĐÚNG nút xác nhận thật lần hai: vẫn đúng 1 yêu cầu, DB không đổi, báo hết hiệu lực: {real_ok} {len(again)}")
        rb.start(RENTER_B, "vi")
        rb.text(RENTER_B, "Tìm căn 1 phòng ngủ ở Hải Châu 8 triệu")
        draft = rw.draft_row(sim, RENTER_B)
        mark = len(rb.outbox)
        rb.tap(RENTER_B, "rb:ok:0000aaaa")
        stale_token = [m for m in rb.outbox[mark:] if m.get("kind") == "alert"]
        ck.hard(len(stale_token) == 1 and len(rs.rows(sim, "SELECT id FROM renter_requests WHERE renter_telegram_id=?", RENTER_B)) == 0
                and rw.draft_row(sim, RENTER_B)["token"] == draft["token"],
                f"K21 nút xác nhận có mã nháp sai: báo hết hiệu lực, không tạo yêu cầu, nháp thật còn nguyên: {len(stale_token)}")
        mark = len(rb.outbox)
        rb.tap(RENTER_B, "rb:closeyes:" + rid)
        seen_by_b = " ".join(m["text"] for m in rb.to(RENTER_B, mark))
        after = rs.request_row(sim, RENTER_A)
        ck.hard(after["status"] == "open" and tail not in seen_by_b,
                f"K21 người khác bấm đóng yêu cầu của A: yêu cầu A vẫn mở và B không được thấy mã yêu cầu của A: {after['status']} {seen_by_b[:120]}")
        mark = len(rb.outbox)
        rb.tap(RENTER_B, f"rb:dv:{tail}:abcdef123456:l")
        alerts_b = [m for m in rb.outbox[mark:] if m.get("kind") == "alert"]
        rb.tap(RENTER_A, f"rb:dv:{tail}:abcdef123456:l")
        ck.hard(len(alerts_b) == 1 and not rs.rows(sim, "SELECT * FROM renter_debrief"),
                f"K21 nút đánh giá của yêu cầu người khác / căn không có thật: báo hết hiệu lực, không ghi đánh giá nào: {len(alerts_b)}")
    return ck.finish("K21", ["K21a nút cũ", "K21a2 bấm lại nút thật", "K21b mã nháp sai", "K21c đóng hộ", "K21d đánh giá lạ"], sim, start)


# ------------------------------------------------------------------ K10
def K10(sim):
    """K10  CHUỖI TRỌN: yêu cầu bằng gõ -> lead -> đề xuất -> shortlist -> giờ rảnh -> chốt -> tin tối trước (20:00) -> tin 30 phút trước -> hỏi sau xem -> đánh giá + ghi chú: mỗi tin đúng 1 lần, đúng thứ tự, đúng khung giờ."""
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built = rw.lead_to_booking(sim, w, day=28)
        rid, slot = built["rid"], built["slots"][0]
        rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=75))
        kinds = rs.rows(sim, "SELECT kind, sent_at FROM renter_message_queue WHERE request_id=? AND kind LIKE 'notice:%' ORDER BY sent_at, id", rid)
        by_kind = {}
        for item in kinds:
            by_kind.setdefault(item["kind"], []).append(item["sent_at"])
        wanted = ["notice:proposals", "notice:booked", "notice:prep_evening", "notice:prep_soon", "notice:debrief_ask"]
        names = sorted(by_kind)
        ck.hard(all(len(by_kind.get(k, [])) == 1 for k in wanted),
                f"K10 mỗi loại tin của chuỗi (đề xuất, đã chốt, tối trước, 30 phút trước, hỏi sau xem) đúng 1 lần: { {k: len(v) for k, v in by_kind.items()} } có={names}")
        order = [by_kind[k][0] for k in wanted if by_kind.get(k)]
        ck.hard(len(order) == len(wanted) and order == sorted(order) and len(set(order)) == len(order),
                f"K10 thứ tự thời gian phải là đề xuất < chốt < tối trước < 30 phút trước < hỏi sau xem: {order}")
        evening = _vn(by_kind["notice:prep_evening"][0]) if by_kind.get("notice:prep_evening") else None
        soon = _vn(by_kind["notice:prep_soon"][0]) if by_kind.get("notice:prep_soon") else None
        ask = _vn(by_kind["notice:debrief_ask"][0]) if by_kind.get("notice:debrief_ask") else None
        slot_vn = _vn(slot)
        ck.hard(evening is not None and evening.date() == (slot_vn - dt.timedelta(days=1)).date() and evening.hour == 20
                and soon is not None and dt.timedelta(minutes=0) <= slot_vn - soon <= dt.timedelta(minutes=35)
                and ask is not None and dt.timedelta(minutes=60) <= ask - slot_vn <= dt.timedelta(minutes=75),
                f"K10 khung giờ: tối trước 20:00 hôm trước, 30 phút trước giờ xem, hỏi sau 1 giờ: {evening} {soon} {ask} giờ xem={slot_vn}")
        inbox = rb.to(RENTER_A)
        texts = [m.get("text", "") for m in inbox]
        pick = {"booked": [i for i, t in enumerate(texts) if "đã được chốt" in t],
                "evening": [i for i, t in enumerate(texts) if t.startswith("Ngày mai")],
                "soon": [i for i, t in enumerate(texts) if "Còn 30 phút" in t]}
        ck.hard(all(len(v) == 1 for v in pick.values()) and pick["booked"][0] < pick["evening"][0] < pick["soon"][0],
                f"K10 hộp tin của khách: tin đã chốt, tối trước 20:00, 30 phút trước mỗi loại ĐÚNG 1 tin thật sự tới khách, theo thứ tự: { {k: v for k, v in pick.items()} } tổng {len(texts)}")
        booked_text = texts[pick["booked"][0]] if pick["booked"] else ""
        every = " ".join(texts)
        leaked = [p for p in (rs.PHONES[TUAN], rs.PHONES[MAI], *rs.LANDLORD.values()) if p in every]
        ck.hard(rs.PHONES[LINH] in booked_text and not leaked,
                f"K10 tin đã chốt có SĐT môi giới Linh; không tin nào gửi khách chứa SĐT Tuấn, Mai hay chủ nhà: {booked_text[:160]} lộ={leaked}")
        shortlisted = rs.rows(sim, "SELECT s.listing_id, l.parsed FROM renter_shortlist s JOIN tg_listings l ON l.id=s.listing_id"
                                   " WHERE s.request_id=? AND s.broker_id=?", rid, LINH)
        s8 = [texts[i] for i in (pick["evening"] + pick["soon"])]
        evening_items = texts[pick["evening"][0]].count("• ") if pick["evening"] else -1
        ask_text = next((t for t in texts if "xong chưa" in t), "")
        price_ok = True
        price = json.loads(shortlisted[0]["parsed"]).get("price_vnd", 0) if shortlisted else 0
        price = int(price)
        if len(shortlisted) == 1 and price and price % 1_000_000 == 0:
            price_ok = f"{price // 1_000_000} triệu" in ask_text
        ck.hard(len(shortlisted) == 1 and len(s8) == 2 and all("Linh Trần" in t and "Tuấn" not in t for t in s8)
                and evening_items == len(shortlisted) and price_ok,
                f"K10 tin S8 (tối trước, 30 phút trước) chỉ nêu tên Linh, không nêu Tuấn, đúng 1 căn đã shortlist, và câu hỏi sau xem nêu đúng căn đó: {len(shortlisted)} {evening_items} {price_ok} giá={price} hỏi={ask_text[-60:]!r}")
        quiet = [s for k, v in by_kind.items() if k != "notice:prep_soon" for s in v if not 7 <= _vn(s).hour < 22]
        ck.hard(not quiet, f"K10 không tin nào (trừ nhắc 30 phút trước) gửi trong giờ yên lặng 22:00-07:00: {[_vn(s) for s in quiet]}")
        asks = rw.data_of(rb, RENTER_A, "rb:dv:")
        mark = len(rb.outbox)
        rb.tap(RENTER_A, [v for v in asks if v.endswith(":l")][-1])
        note_btn = rw.data_of(rb, RENTER_A, "rb:dm:", mark)
        rb.tap(RENTER_A, note_btn[-1])
        waiting = rb.ctx(RENTER_A).user_data.get("debrief_note")
        rb.reply_text_msg(RENTER_A, "Giá hợp lý, sẽ gọi lại", reply_to_id=(waiting or {}).get("ask_id"))
        rb.tap(RENTER_A, rw.data_of(rb, RENTER_A, "rb:dx:", mark)[-1])
        rs.run_ticks(sim)
        final = rs.rows(sim, "SELECT verdict, note FROM renter_debrief WHERE request_id=?", rid)
        intents = rs.rows(sim, "SELECT broker_id, status FROM renter_contact_intents WHERE request_id=? ORDER BY broker_id", rid)
        summary = [m for m in sim.bot.outbox if m.get("chat_id") == LINH and "Ưng" in m.get("text", "")]
        ck.hard([(f["verdict"], f["note"]) for f in final] == [("liked", "Giá hợp lý, sẽ gọi lại")] and len(summary) == 1
                and [(i["broker_id"], i["status"]) for i in intents] == [(LINH, "booked"), (TUAN, "pending")],
                f"K10 cuối chuỗi: đánh giá 'Ưng' + ghi chú lưu đúng, Linh nhận 1 tóm tắt, Linh booked còn Tuấn pending: {final} {intents} {len(summary)}")
        note = "Giá hợp lý, sẽ gọi lại"
        told_brokers = [m for m in sim.bot.outbox if note in m.get("text", "")]
        ck.hard(not told_brokers and all(note not in m.get("text", "") for m in summary) and len(summary) == 1,
                f"K10 tóm tắt gửi Linh không chứa câu ghi chú của khách (và không môi giới nào nhận câu đó): {[m.get('text', '')[:150] for m in told_brokers or summary]}")
    return ck.finish("K10", ["K10a mỗi tin 1 lần", "K10 hộp tin khách", "K10 SĐT tin chốt", "K10 tin S8", "K10b thứ tự", "K10c khung giờ", "K10d giờ yên lặng", "K10e đánh giá cuối", "K10f tóm tắt không ghi chú"], sim, start)


RUNNERS = {"K1": K1, "K2": K2, "K3": K3, "K6": K6, "K7": K7, "K8": K8, "K9": K9, "K10": K10, "K11": K11,
           "K16": K16, "K20": K20, "K21": K21}


def _load_round2():
    """Vòng 2 (E2E R2) nằm ở k2.py; gộp vào RUNNERS để runner thấy K19.. cùng họ K."""
    from scripts.e2e.scenarios import k2
    RUNNERS.update(k2.RUNNERS)
    from scripts.e2e.scenarios import k2b
    RUNNERS.update(k2b.RUNNERS)


_load_round2()


def run_one(sim, code):
    return RUNNERS[code](sim)
