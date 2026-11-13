"""K family, ROUND 2 (bot KHÁCH THUÊ): rủi ro tiền / SĐT / quyền sở hữu / mất việc của khách.
K19 SĐT khách gõ, K29 xác thực + quyền sở hữu, K30 xoá hồ sơ, K23 huỷ lịch, K24 MG báo đã thuê, K13 hỏi đã cọc,
K14 đóng yêu cầu còn lịch, K18 lạc đề, K17 trần 3 yêu cầu, K15 hết hạn + giữ căn, K22 khởi động lại giữa chừng,
K38 đếm căn mới, K31 10 khách song song.

Luật của file này (kế hoạch .coord/e2e-round23-plan-2026-11-12.md, Khanh quyết 12/11):
- Dùng hạ tầng của k.py/renter_support.py; chỉ DỰNG và GỌI, phép kiểm nằm trong thân K<n>, đo Ý NGHĨA (DB, người nhận, nút).
- Mỗi kịch bản có ĐÚNG MỘT đột biến trong tiến trình (monkeypatch, không sửa tệp): kịch bản tự chạy bản đột biến và
  PHẢI thấy nó đỏ; ghi ở observations dạng 'MUT <nhãn>=BẮT|LỌT' để báo cáo đọc.
- Câu của khách: LẤY từ bài tìm nhà thật trong RID (fixtures/rid_renter_leads.json, SĐT đã che); chỗ nào dùng câu
  tự viết thì ghi observation 'CÂU TỰ VIẾT'. Kịch bản đỏ vì sản phẩm sai thì để đỏ và ghi 'ĐỎ THẬT'.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import datetime as dt
import json
import re
import sqlite3
import time
from contextlib import closing, contextmanager, nullcontext
from pathlib import Path
from unittest import mock
from urllib.request import Request, urlopen

from scripts.e2e import renter_support as rs
from scripts.e2e import renter_world as rw
from scripts.e2e.api_client import signed_init_data
from scripts.e2e.renter_support import BROKER_TOKEN, RENTER_A, RENTER_B
from scripts.e2e.scenario_support import counters
from scripts.e2e.scenarios.r import Checks

LINH, TUAN, MAI = 77000101, 77000102, 77000103
VN = dt.timezone(dt.timedelta(hours=7))
_FIX = Path(__file__).resolve().parents[1] / "fixtures" / "rid_renter_leads.json"
LEADS = {x["code"]: x["text"] for x in json.loads(_FIX.read_text(encoding="utf-8"))["leads"]}
MASKED = "0900000111"          # SĐT đã che của bài thật L1
RED_REAL = "ĐỎ THẬT (lỗi sản phẩm) chờ lượt sửa: "


# ------------------------------------------------------------------ hàm phụ (chỉ dựng / gọi)
def _vn(ts):
    return dt.datetime.fromtimestamp(ts, VN)


def _kinds(sim, rid, kind):
    return rs.rows(sim, "SELECT * FROM renter_message_queue WHERE request_id=? AND kind=? ORDER BY id", rid, kind)


def start_text(sim, tg, code="vi"):
    rb = sim.renter_bot
    rb.start(tg, code)
    found = [d for d in rw.data_of(rb, tg, "rb:mode:") if d.endswith(":text")]
    rb.tap(tg, found[-1])


def drive(sim, tg, district="Sơn Trà"):
    """Bấm tiếp nháp tới lúc có yêu cầu (hỏi ngân sách 15, 2PN, khu, rồi xác nhận). Trả id yêu cầu hoặc None."""
    rb = sim.renter_bot
    for _ in range(10):
        d = rw.draft_row(sim, tg)
        if d is None:
            break
        step, token = d["step"], d["token"]
        if step == "confirm":
            rb.tap(tg, rw.data_of(rb, tg, "rb:ok:")[-1])
            break
        if step == "budget":
            rb.tap(tg, f"rb:bud:{token}:15")
        elif step == "bedrooms":
            rb.tap(tg, f"rb:bed:{token}:2")
            rb.tap(tg, f"rb:bed:{token}:done")
        elif step == "area":
            rb.text(tg, district)
        else:
            break
    row = rs.request_row(sim, tg)
    return row["id"] if row else None


def new_request(sim, tg, text=None, code="vi"):
    """Khách thật gõ một câu (mặc định bài thật L2: studio/1PN An Hải-Sơn Trà 8 triệu) rồi bấm cho tới khi có yêu cầu."""
    start_text(sim, tg, code)
    sim.renter_bot.text(tg, text or rs.SON_TRA_TEXT)
    return drive(sim, tg)


def raw_call(base, method, path, body=None, init=None):
    """Gọi web với initData tuỳ ý (init=None: không gửi header)."""
    data = None if body is None else json.dumps(body).encode()
    headers = {"Content-Type": "application/json"}
    if init is not None:
        headers["X-Telegram-Init-Data"] = init
    req = Request(base + path, data=data, method=method, headers=headers)
    try:
        with urlopen(req, timeout=5) as response:
            return response.status, response.read().decode()
    except Exception as exc:
        if hasattr(exc, "read"):
            try:
                return getattr(exc, "code", 0), exc.read().decode()
            except Exception:
                pass
        return getattr(exc, "code", 0), str(exc)


def dump_tables(sim, tables):
    out = {}
    for name in tables:
        try:
            out[name] = rs.rows(sim, f"SELECT * FROM {name}")
        except sqlite3.Error:
            out[name] = "NO_TABLE"
    return out


def db_text_hits(sim, needles):
    """Quét MỌI bảng trong DB: trả {needle: [bảng,...]} nơi chuỗi còn xuất hiện."""
    hits = {n: [] for n in needles}
    with closing(sqlite3.connect(sim.db_path)) as conn:
        names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")]
        for name in names:
            for row in conn.execute(f'SELECT * FROM "{name}"'):
                blob = " ".join("" if v is None else str(v) for v in row)
                for n in needles:
                    if n in blob and name not in hits[n]:
                        hits[n].append(name)
    return hits


class _SqlDropper:
    """Bọc kết nối: bỏ qua câu SQL bắt đầu bằng một trong các tiền tố (dùng để đột biến 'quên xoá bảng X')."""

    def __init__(self, conn, skip):
        self._c, self._skip = conn, skip

    def execute(self, sql, *args, **kwargs):
        if any(sql.lstrip().upper().startswith(p.upper()) for p in self._skip):
            return self._c.execute("SELECT 1 WHERE 0")
        return self._c.execute(sql, *args, **kwargs)

    def __getattr__(self, name):
        return getattr(self._c, name)


@contextmanager
def drop_sql(module, skip):
    real = module.connect
    with mock.patch.object(module, "connect", lambda *a, **k: _SqlDropper(real(*a, **k), skip)):
        yield


def mutate(ck, label, patcher, probe):
    """Chạy probe() dưới đột biến; probe trả list lỗi. Không lỗi nào = đột biến LỌT = kịch bản kém."""
    with patcher:
        fails = probe()
    ck.qs("MUT " + label, "BẮT" if fails else "LỌT")
    ck.hard(bool(fails), f"ĐỘT BIẾN LỌT ({label}): kịch bản không đỏ khi sản phẩm bị phá")
    return fails


def book_with(sim, w, tg, day, phone):
    """Giống renter_world.lead_to_booking nhưng SĐT khách tuỳ ý (để quét rò rỉ theo từng người)."""
    built = rw.lead_to_shortlist(sim, w, tg)
    rid = built["rid"]
    keys = [built["groups"]["Linh Trần"][0], built["groups"]["Tuấn Võ"][0]]
    w.renter("POST", f"/api/renter/offers/{rid}/shortlist", {"keys": keys}, uid=tg)
    slots = rw.free_slots(w, rid, day, tg)
    w.renter("POST", f"/api/renter/schedule/{rid}", {"slots": slots, "channel": "phone", "contact": phone}, uid=tg)
    rs.run_ticks(sim)
    status, body = w.broker("POST", f"/api/renter-viewing/{rid}/confirm", {"slot_at": slots[0]}, uid=LINH)
    built.update({"slots": slots, "keys": keys, "confirm": (status, body)})
    return built


# ------------------------------------------------------------------ K19
def K19(sim):
    """K19  SĐT khách gõ vào câu tìm nhà (bài thật L1 có Zalo): SĐT không nằm trong nháp, original_text, tin gửi môi giới
    hay trang web; dãy 9 chữ số trần không thành ngân sách; tin 'đã bỏ số' tối đa 1 lần/ngày.
    Câu khách: bài thật L1 (RID, SĐT che 0900000111)."""
    from moderation import offtopic
    from moderation import offtopic_text
    from renter import renter_rules
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    notice_vi = offtopic_text.get("phone_typed", "vi")

    def probe(uid):
        """Gõ bài L1 như khách mới; trả danh sách lỗi (SĐT lọt vào nháp hoặc tin trả về)."""
        fails = []
        start_text(sim, uid)
        mark = len(rb.outbox)
        rb.text(uid, LEADS["L1"])
        d = rw.draft_row(sim, uid)
        seen = json.dumps(d, ensure_ascii=False) if d else ""
        echoed = " ".join(m.get("text", "") for m in rb.to(uid, mark))
        if MASKED in seen or MASKED[1:] in seen:
            fails.append("SĐT nằm trong nháp")
        if MASKED[1:] in echoed:
            fails.append("SĐT nằm trong tin bot trả lại")
        return fails

    with rb.session(), rs.web(sim) as w:
        # A: kiểm đường thật từng bước
        start_text(sim, RENTER_A)
        mark = len(rb.outbox)
        rb.text(RENTER_A, LEADS["L1"])
        d1 = rw.draft_row(sim, RENTER_A)
        dump1 = json.dumps(d1, ensure_ascii=False) if d1 else ""
        bot_text = " ".join(m.get("text", "") for m in rb.to(RENTER_A, mark))
        notes = [m for m in rb.to(RENTER_A, mark) if notice_vi[:20] in m.get("text", "")]
        ck.hard(d1 is not None and MASKED[1:] not in dump1 and not re.search(r"\d{9,}", re.sub(r"[ .\-]", "", d1["original_text"]))
                and MASKED[1:] not in bot_text,
                f"K19 bài thật có Zalo: SĐT không được nằm trong nháp (original_text/parsed) hay tin bot trả lại: {dump1[:200]}")
        ck.hard(len(notes) == 1, f"K19 lần gõ SĐT đầu tiên trong ngày: đúng 1 tin 'đã bỏ số': {len(notes)}")
        ck.hard((d1 or {}).get("parsed", {}).get("max_price") == 13_000_000,
                f"K19 số 13 triệu của bài thật vẫn được đọc dù đã bỏ SĐT: {(d1 or {}).get('parsed')}")
        mark2 = len(rb.outbox)
        rb.text(RENTER_A, "Zalo em là " + MASKED)
        again = [m for m in rb.to(RENTER_A, mark2) if notice_vi[:20] in m.get("text", "")]
        ck.hard(not again, f"K19 gõ SĐT lần hai cùng ngày: KHÔNG thêm tin 'đã bỏ số' (≤1 lần/ngày): {len(again)}")
        sim.clock.advance(hours=25)
        mark3 = len(rb.outbox)
        rb.text(RENTER_A, "Zalo em là " + MASKED)
        next_day = [m for m in rb.to(RENTER_A, mark3) if notice_vi[:20] in m.get("text", "")]
        ck.hard(len(next_day) == 1, f"K19 qua 25 giờ gõ SĐT lại: được báo lại đúng 1 lần: {len(next_day)}")
        start_text(sim, RENTER_A)   # nháp cũ hết hạn sau 25 giờ: bắt đầu lại bằng chính bài L1
        rb.text(RENTER_A, LEADS["L1"])
        rid = drive(sim, RENTER_A)
        req = rs.request_row(sim, RENTER_A)
        stuck = rw.draft_row(sim, RENTER_A)
        ck.qs("NHÁP KẸT", f"{stuck and (stuck['step'], stuck['parsed'])}")
        ck.hard(rid and req and MASKED[1:] not in json.dumps(req, ensure_ascii=False),
                f"K19 yêu cầu đã tạo không chứa SĐT trong original_text/parsed_fields: {req and req['original_text'][:80]} nháp={stuck and (stuck['step'], stuck['parsed'])}")
        # lead tới môi giới: bài L1 là nhà nguyên căn nên không có MG khớp -> dùng khách thứ ba gõ câu tự viết có SĐT
        third = 9100003
        start_text(sim, third)
        rb.text(third, "Tìm căn 2 phòng ngủ ở Sơn Trà, Zalo em " + MASKED)
        rid3 = drive(sim, third)
        rs.run_ticks(sim)
        mr3 = rs.mr_of(sim, rid3) if rid3 else None
        queued = rs.rows(sim, "SELECT * FROM send_queue WHERE kind='renter_lead' AND request_id=?", mr3)
        mg_texts = " ".join(m.get("text", "") for m in sim.bot.outbox)
        everything = json.dumps(dump_tables(sim, ["renter_message_queue", "send_queue", "renter_requests"]), ensure_ascii=False)
        ck.hard(rid3 and queued and MASKED[1:] not in everything and MASKED[1:] not in mg_texts,
                f"K19 lead gửi môi giới ({len(queued)} dòng, câu tự viết có SĐT): không dòng DB hay tin môi giới nào chứa SĐT khách gõ")
        status, page = w.renter("GET", f"/api/renter/request/{rid}")
        ck.hard(status == 200 and MASKED[1:] not in json.dumps(page, ensure_ascii=False),
                f"K19 bot = web: màn yêu cầu trên web không chứa SĐT khách gõ: {status}")
        # B: dãy 9 chữ số trần không thành ngân sách
        start_text(sim, RENTER_B)
        rb.text(RENTER_B, "Tìm căn 2 phòng ngủ ở Sơn Trà 905123456")
        db_ = rw.draft_row(sim, RENTER_B)
        ck.hard(db_ is not None and db_["parsed"].get("max_price") is None and "905123456" not in db_["original_text"]
                and rs.request_row(sim, RENTER_B) is None,
                f"K19 dãy 9 số trần: không thành ngân sách, không nằm trong nháp, chưa tạo yêu cầu: {db_ and (db_['step'], db_['parsed'].get('max_price'))}")
        # đột biến: tắt CẢ HAI lớp lọc (strip_phones + redact_phones) -> SĐT phải lọt và probe phải đỏ
        patcher = mock.patch.multiple(offtopic, strip_phones=lambda t: (str(t or ""), False, False))
        redact = mock.patch.object(renter_rules, "redact_phones", lambda t: t)
        from contextlib import ExitStack
        stack = ExitStack()
        stack.enter_context(patcher)
        stack.enter_context(redact)
        mutate(ck, "M1 tắt lọc SĐT", stack, lambda: probe(9100777))
        ck.qs("CÂU", "bài thật L1 (RID) + 2 câu ngắn tự viết 'Zalo em là <số che>'")
    return ck.finish("K19", ["K19a nháp sạch", "K19b tin 1 lần/ngày", "K19c yêu cầu + lead", "K19d web", "K19e 9 số trần", "K19 đột biến"], sim, start)


# ------------------------------------------------------------------ K29
def K29(sim):
    """K29  Xác thực web: initData hết hạn, chữ ký sai, thiếu header, token môi giới gọi cửa khách, token khách gọi cửa môi giới,
    khách B gọi id yêu cầu của khách A trên 14 route -> 401/403/404, thân không chứa dữ liệu của A, DB không đổi."""
    from renter import renter_rules
    from db import renter as renter_db
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    with rb.session(), rs.web(sim) as w:
        built = rw.lead_to_booking(sim, w)
        rid, mr = built["rid"], built["mr"]
        tail = rid.split(":", 1)[1]
        rid_b = new_request(sim, RENTER_B)
        key = built["keys"][0]
        code = (rs.rows(sim, "SELECT code FROM renter_offer_codes WHERE request_id=? AND kind='broker'", rid) or [{"code": "x"}])[0]["code"]
        now = time.time()
        a_secret = ["0977888999"] + list(rs.PHONES.values()) + list(rs.LANDLORD.values()) + ["Linh Trần", "Tuấn Võ", tail]
        tables = ["renter_requests", "renter_shortlist", "renter_offer_skips", "renter_contact_intents", "renter_availability",
                  "renter_debrief", "renter_message_queue", "send_queue", "viewings", "match_responses"]
        routes = [("GET", f"/api/renter/request/{rid}", None), ("PUT", f"/api/renter/request/{rid}", {"changes": {"max_price": 14_000_000}}),
                  ("GET", f"/api/renter/offers/{rid}", None), ("POST", f"/api/renter/offers/{rid}/skip", {"key": key}),
                  ("POST", f"/api/renter/offers/{rid}/shortlist", {"keys": [key]}), ("GET", f"/api/renter/schedule/{rid}", None),
                  ("POST", f"/api/renter/schedule/{rid}", {"slots": built["slots"], "channel": "phone", "contact": "0911999000"}),
                  ("POST", f"/api/renter/schedule/{rid}/cancel", {"key": code}), ("GET", f"/api/renter/booked/{rid}", None),
                  ("GET", f"/api/renter/contacts/{rid}", None), ("GET", f"/api/renter/debrief/{rid}", None),
                  ("GET", f"/api/renter/kept/{rid}", None), ("GET", f"/api/renter/history/{rid}", None),
                  ("POST", f"/api/renter/followup/{rid}", {})]

        def foreign_probe():
            """Khách B gọi mọi route trên id của A. Trả lỗi nếu có route nào trả 2xx / lộ chuỗi của A / làm DB đổi."""
            fails, before = [], dump_tables(sim, tables)
            for method, path, body in routes:
                status, text = raw_call(w.base, method, path, body, signed_init_data(RENTER_B, rs.RENTER_TOKEN, time.time()))
                leaked = [s for s in a_secret if s in text]
                if not 400 <= status < 500 or leaked:
                    fails.append(f"{method} {path.split('/api/')[1][:34]} -> {status} lộ={leaked[:2]}")
            if dump_tables(sim, tables) != before:
                fails.append("DB đổi sau khi khách B gọi")
            return fails

        st_ok, body_ok = w.renter("GET", f"/api/renter/request/{rid}")
        ck.hard(st_ok == 200 and tail in json.dumps(body_ok), f"K29 đối chứng: chủ yêu cầu A gọi route request phải 200: {st_ok}")
        fails = foreign_probe()
        ck.hard(not fails, f"K29 khách B gọi id yêu cầu của A: mọi route phải 4xx, không lộ SĐT/tên môi giới của A, DB không đổi: {fails[:4]}")
        ck.hard(rid_b is not None and rid_b != rid, "K29 khách B có yêu cầu riêng (không bị lẫn với A)")
        before = dump_tables(sim, tables)
        cases = {
            "hết hạn (2 ngày trước)": signed_init_data(RENTER_A, rs.RENTER_TOKEN, time.time() - 2 * 86400),
            "chữ ký sai (token lạ)": signed_init_data(RENTER_A, "999999:WRONG", time.time()),
            "token môi giới ký cho cửa khách": signed_init_data(RENTER_A, BROKER_TOKEN, time.time()),
            "thiếu header": None,
            "chuỗi rác": "hash=abc&user=%7B%7D"}
        bad = []
        for label, init in cases.items():
            for method, path, body in (("GET", f"/api/renter/request/{rid}", None), ("PUT", f"/api/renter/request/{rid}", {"changes": {"max_price": 9_000_000}})):
                status, text = raw_call(w.base, method, path, body, init)
                if status != 401 or any(s in text for s in a_secret):
                    bad.append(f"{label}: {method} -> {status}")
        ck.hard(not bad and dump_tables(sim, tables) == before, f"K29 initData hết hạn / sai / thiếu / lẫn token: luôn 401, thân không có dữ liệu, DB không đổi: {bad[:4]}")
        # token khách gọi cửa môi giới
        rbad = []
        for method, path, body in (("GET", f"/api/renter-viewing/{rid}", None), ("POST", f"/api/propose/{mr}", {"listing_ids": sim.homes[LINH]}),
                                   ("POST", f"/api/renter-viewing/{rid}/confirm", {"slot_at": built["slots"][1]})):
            status, text = raw_call(w.base, method, path, body, signed_init_data(RENTER_A, rs.RENTER_TOKEN, time.time()))
            if status != 401:
                rbad.append(f"{method} {path[:30]} -> {status}")
        ck.hard(not rbad and dump_tables(sim, tables) == before, f"K29 token khách gọi cửa môi giới: 401, DB không đổi: {rbad}")
        # đột biến: bỏ kiểm chủ sở hữu ở route đọc yêu cầu
        mutate(ck, "M1 bỏ kiểm owner", mock.patch.object(renter_rules, "owned_request", lambda tg, request_id: renter_db.get_request(request_id)), foreign_probe)
        ck.qs("CÂU", "yêu cầu A: câu tự viết SON_TRA_TEXT (cần khớp 3 môi giới Sơn Trà); B: SON_TRA_TEXT")
    return ck.finish("K29", ["K29a đối chứng", "K29b khách lạ", "K29c initData xấu", "K29d token lẫn vai", "K29 đột biến"], sim, start)


# ------------------------------------------------------------------ K30
def K30(sim):
    """K30  Xoá hồ sơ khi có yêu cầu mở + lịch + ghi chú sau xem: SĐT và ghi chú khách biến khỏi mọi bảng, thẻ khách của môi giới
    bị ẩn danh, yêu cầu đóng và hết chủ; /start sau đó như mới. Đột biến: quên xoá ghi chú sau xem."""
    from renter import renter_profile
    ck, start = Checks(), counters(sim)
    rs.setup(sim)
    rb = sim.renter_bot
    phone_a, phone_b = "0977888999", "0977888777"
    note_a, note_b = "Căn sáng, hơi ồn buổi tối A", "Căn sáng, hơi ồn buổi tối B"
    with rb.session(), rs.web(sim) as w:
        built_b = book_with(sim, w, RENTER_B, 28, phone_b)
        built_a = book_with(sim, w, RENTER_A, 27, phone_a)
        out = {}
        for tg, built, note in ((RENTER_A, built_a, note_a), (RENTER_B, built_b, note_b)):
            rid, slot = built["rid"], built["slots"][0]
            rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=50))
            rs.tick_to(sim, _vn(slot) + dt.timedelta(minutes=70), step=60)
            mark = len(rb.outbox)
            verdicts = rw.data_of(rb, tg, "rb:dv:", 0)
            liked = [v for v in verdicts if v.endswith(":l") and v.split(":")[2] == rid.split(":", 1)[1]]
            rb.tap(tg, liked[-1])
            rb.tap(tg, rw.data_of(rb, tg, "rb:dm:", mark)[-1])
            waiting = rb.ctx(tg).user_data.get("debrief_note") or {}
            rb.reply_text_msg(tg, note, reply_to_id=waiting.get("ask_id"))
            out[tg] = rid
        stored = rs.rows(sim, "SELECT request_id, note FROM renter_debrief ORDER BY request_id")
        ck.hard(sorted(r["note"] for r in stored) == sorted([note_a, note_b]),
                f"K30 dựng xong: 2 khách đều có ghi chú sau xem trong DB: {stored}")
        before_hits = db_text_hits(sim, [phone_a, note_a, phone_b, note_b])
        ck.hard(all(before_hits[n] for n in (phone_a, note_a, phone_b, note_b)),
                f"K30 đối chứng: trước khi xoá SĐT và ghi chú còn trong DB (bảng): {before_hits}")
        # đột biến chạy trên khách B: quên xoá ghi chú sau xem
        def probe_b():
            with drop_sql(renter_profile, ["UPDATE renter_debrief"]):
                body, status = renter_profile.delete(RENTER_B)
            hits = db_text_hits(sim, [note_b])
            return [f"ghi chú B còn ở {hits[note_b]}"] if hits[note_b] else []
        mutate(ck, "M1 quên xoá ghi chú (renter_debrief)", nullcontext(), probe_b)
        # xoá thật (web) khách A
        status, body = w.renter("POST", "/api/renter/profile/delete", {}, uid=RENTER_A)
        after = db_text_hits(sim, [phone_a, note_a])
        req = rs.rows(sim, "SELECT * FROM renter_requests WHERE id=?", out[RENTER_A])[0]
        ck.hard(status == 200 and body.get("deleted") is True, f"K30 xoá hồ sơ phải 200 deleted: {status} {body}")
        ck.hard(not after[phone_a] and not after[note_a],
                f"K30 sau khi xoá: SĐT khách ({phone_a}) và ghi chú sau xem không còn ở bảng nào: {after}")
        ck.hard(req["renter_telegram_id"] == 0 and req["status"] in ("closed", "expired") and req["original_text"] == "" and not req["phone"],
                f"K30 yêu cầu của A: hết chủ, đã đóng, không còn câu gốc/SĐT: {req['renter_telegram_id']} {req['status']} {req['original_text'][:30]!r}")
        cards = rs.rows(sim, "SELECT * FROM clients WHERE broker_id=? AND (phone LIKE ? OR notes LIKE ?)", LINH, "%" + phone_a[1:] + "%", "%" + note_a[:12] + "%")
        ck.hard(not cards, f"K30 thẻ khách của Linh không còn SĐT/ghi chú của A: {cards}")
        st_v, view = w.broker("GET", f"/api/renter-viewing/{out[RENTER_A]}", uid=LINH)
        ck.hard(phone_a not in json.dumps(view, ensure_ascii=False) and note_a not in json.dumps(view, ensure_ascii=False),
                f"K30 màn của Linh cho yêu cầu đã xoá không còn SĐT/ghi chú: {st_v}")
        ck.hard(not rs.rows(sim, "SELECT * FROM renter_drafts WHERE renter_telegram_id=?", RENTER_A)
                and not rs.rows(sim, "SELECT * FROM renter_message_queue WHERE renter_telegram_id=?", RENTER_A),
                "K30 nháp và hàng tin chờ của A đã xoá")
        mark = len(rb.outbox)
        rb.start(RENTER_A, "vi")
        mode = rw.data_of(rb, RENTER_A, "rb:mode:", mark)
        draft = rw.draft_row(sim, RENTER_A)
        ck.hard(len(mode) == 2 and draft is not None and draft["step"] == "mode" and not rs.rows(sim, "SELECT id FROM renter_requests WHERE renter_telegram_id=?", RENTER_A),
                f"K30 /start sau xoá như khách mới (chọn chế độ, chưa yêu cầu nào): {len(mode)} {draft and draft['step']}")
        ck.qs("CÂU", "tự viết SON_TRA_TEXT cho 2 khách (cần khớp 3 môi giới)")
    return ck.finish("K30", ["K30a dựng", "K30b đối chứng", "K30c xoá", "K30d thẻ môi giới", "K30e /start mới", "K30 đột biến"], sim, start)


RUNNERS = {"K19": K19, "K29": K29, "K30": K30}
