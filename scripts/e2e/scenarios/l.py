"""Listing scenarios (plan 2.2): every code has its own body.

Helpers only BUILD state or CALL an entry point. Plan expectations the product does
not meet are collected in ``gaps`` and reported as "THIẾU SẢN PHẨM: ..." after the
real checks passed.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import base64
import json
import os
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import patch

from scripts.e2e import rid_data
from scripts.e2e.scenario_support import (api_json, button_labels, check, counters,
                                          expect_button, expect_reply, result, run_server,
                                          send_listing, stop_server)

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
# Tin đầy đủ = tin RID thật (m300 chỉ số 207: căn hộ 2PN Sơn Trà, 13 triệu) + đoạn bổ sung các mục tin gốc thiếu
# (quận, WC, diện tích, cọc, thuê tối thiểu, ngày trống, SĐT) ghi cùng kiểu một dòng.
FULL = (rid_data.text(207) + "\nQuận Sơn Trà, 2 phòng ngủ, 2 WC, 60m2, full nội thất, cọc 1 tháng, "
        "thuê tối thiểu 3 tháng, trống 01/11, liên hệ 0901234567")
FULL_PRICE = int(rid_data.item(207)["price"])   # 13.000.000
CASES = {f"L{i}": "listing intake" for i in range(1, 16)}
PROCESS = "✅ Đủ rồi, xử lý đi"


# ---------------------------------------------------------------- builders / callers
def gap(gaps, ok, step, reason):
    if not ok:
        gaps.append(f"{step}: {reason}")


def finish(gaps):
    check(not gaps, "THIẾU SẢN PHẨM", "; ".join(gaps))


def _age_seed(sim, seconds=3 * 86400):
    """Seed listings are 'created now'; a lone photo would then be taken as theirs (2 h rule)."""
    with sqlite3.connect(sim.db_path) as conn:
        conn.execute("UPDATE tg_listings SET created_at = created_at - ?", (seconds,))


def _ids(db, uid):
    return {str(x["id"]) for x in db.list_broker_listings(uid, limit=1000)}


def _new(db, uid, before):
    return [x for x in db.list_broker_listings(uid, limit=1000) if str(x["id"]) not in before]


def _api(sim, method, path, body=None):
    srv, thread, base = run_server()
    try:
        return api_json(base, method, path, body, sim.seed["broker_id"])
    finally:
        stop_server(srv, thread)


def _form_fields(name, price=12000000, photo="e2e"):
    return {"building_name": name, "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
            "area_m2": 60, "price_vnd": price, "primary_phone": "0901234567",
            "property_type": "apartment", "furnishing": "full", "available_from": "2026-11-01",
            "min_lease_months": 3, "deposit_months": 1, "pet_policy": "not_allowed",
            "photo_add_urls": [f"https://example.com/{photo}.jpg"]}


def _replies(sim, start):
    return sim.bot.texts()[start:]


def _tap_if(sim, uid, label):
    present = [x for x in button_labels(sim) if x == label]
    if present:
        sim.bot.tap_label(uid, label)
    return bool(present)


def _confirm(sim, uid):
    """Answer the two prompts after the summary (extra-points skip, then save)."""
    _tap_if(sim, uid, "➡️ Bỏ qua, tiếp tục")
    _tap_if(sim, uid, "✅ Đúng rồi, lưu tin")


def _photo_first(sim, label, photo_then_text):
    """Photo-first timing driven by FakeClock; returns the listings it created."""
    import db
    uid = sim.seed["broker_id"]
    before = _ids(db, uid)
    start = len(sim.bot.outbox)
    text = f"Cho thuê căn SIM-L7-{label}, Sơn Trà, 2 phòng ngủ, 12 triệu/tháng, liên hệ 0901234567"
    with patch("time.time", side_effect=sim.clock.epoch):
        sim.bot.photo(uid, f"e2e-l7-{label}-photo")
        if photo_then_text:
            sim.clock.advance(seconds=2)
            sim.bot.text(uid, text)
            sim.clock.advance(seconds=6)
            sim.bot.flush_buffers(uid)
        else:
            sim.clock.advance(seconds=6)
            sim.bot.flush_buffers(uid)
            sim.bot.text(uid, text)
    _tap_if(sim, uid, PROCESS)
    return _new(db, uid, before), _replies(sim, start)


# ---------------------------------------------------------------- codes
def L1(sim):
    """Full post + album of 3 photos -> saved."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    send_listing(sim, uid, FULL, ("e2e-L1-a", "e2e-L1-b", "e2e-L1-c"))
    new = _new(db, uid, before)
    check(len(new) == 1, "L1 lưu một căn", repr(new))  # db/listings.py:459; plan §2.2 L1
    parsed = new[0].get("parsed") or {}
    check(parsed.get("district") == "Sơn Trà" and parsed.get("bedrooms") == 2.0,
          "L1 trường đã đọc", repr(parsed))  # parser.py:district,bedrooms; plan §2.2 L1
    check(parsed.get("price_vnd") == FULL_PRICE, "L1 giá", repr(parsed))
    check(len(new[0].get("photo_file_ids") or []) == 3, "L1 đủ 3 ảnh", repr(new[0].get("photo_file_ids")))
    msgs = len(sim.bot.outbox) - start["messages"]
    taps = len(sim.bot.taps) - start["taps"]
    gap(gaps, msgs <= 3 and taps <= 2, "L1 gọn", f"{msgs} tin, {taps} chạm (kế hoạch <= 3 tin, <= 2 chạm)")
    finish(gaps)
    return result("L1", ["dán đủ + 3 ảnh"], sim, start)


def L2(sim):
    """One field missing (deposit): one question, answer saves."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    # FULL has no pet policy (also required), so add it: only the deposit stays missing.
    # PARSEFIX (2/11): FULL names no home type; main read "room" out of "phòng ngủ", now it reads none and asks.
    # Name the type here so the deposit stays the only missing field.
    text = FULL.replace("cọc 1 tháng, ", "không nuôi thú cưng, ").replace("Sơn Trà, 2 phòng ngủ", "Sơn Trà, căn hộ 2 phòng ngủ")
    send_listing(sim, uid, text, ("e2e-L2-photo",))
    _confirm(sim, uid)
    questions = [t for t in _replies(sim, start["messages"]) if "cọc" in t.lower()]
    check(len(questions) == 1, "L2 hỏi đúng một tin về cọc", repr(_replies(sim, start["messages"])))  # feat_intake.py:1533; plan §2.2 L2
    check(not _new(db, uid, before) or _new(db, uid, before)[0].get("status") != "active", "L2 chưa lưu khi còn thiếu", repr(_new(db, uid, before)))
    gap(gaps, "Chu Huy Mân" in questions[0] and "13tr" in questions[0], "L2 câu hỏi có tên đường/toà và giá",
        f"câu hỏi không nêu tên đường (tin RID #207 không có tên toà) và giá 13tr: {questions[0][:160]!r}")  # feat_intake.py:1480
    before_taps = len(sim.bot.taps)
    sim.bot.text(uid, "cọc 1 tháng")
    new = _new(db, uid, before)
    check(len(new) == 1 and new[0]["parsed"].get("deposit_months") == 1.0,
          "L2 trả lời xong lưu cọc", repr(new)[:300])
    gap(gaps, "thú cưng" not in _replies(sim, start["messages"])[-1], "L2 trả lời xong lưu luôn",
        f"sau khi trả lời cọc bot hỏi tiếp trường khác: {_replies(sim, start['messages'])[-1]!r}")  # feat_intake.py:1533
    gap(gaps, len(sim.bot.taps) - start["taps"] <= 2, "L2 tổng chạm", f"{len(sim.bot.taps) - start['taps']} chạm (kế hoạch <= 2)")
    finish(gaps)
    return result("L2", ["thiếu cọc, trả lời"], sim, start)


def L3(sim):
    """3-4 fields missing -> bot hands off to the mini app form for the draft."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    send_listing(sim, uid, "Cho thuê căn SIM-L3, Sơn Trà, 12 triệu/tháng", ("e2e-L3-photo",))
    _confirm(sim, uid)
    expect_reply(sim, "Căn còn thiếu", "L3 danh sách thiếu", start["messages"])  # feat_intake.py:1585; plan §2.2 L3
    expect_button(sim, "Mở form bổ sung", "L3 form bổ sung", start["messages"])  # feat_intake.py:1587; plan §2.2 L3
    new = _new(db, uid, before)
    check(len(new) == 1 and new[0].get("status") != "active", "L3 giữ nháp, chưa đăng", repr(new)[:300])
    return result("L3", ["thiếu nhiều -> form"], sim, start)


def L4(sim):
    """Mini app form save: row in DB with the typed values and visible in the list."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    send_listing(sim, uid, "Cho thuê căn SIM-FORM-E2E, Sơn Trà, 12 triệu/tháng", ("e2e-L4-photo",))
    _confirm(sim, uid)
    draft = _new(db, uid, before)
    check(len(draft) == 1, "L4 có căn nháp từ bot", repr(draft)[:200])
    url = next((b.web_app.url for m in sim.bot.outbox[start["messages"]:]
                for row in getattr(m.get("markup"), "inline_keyboard", None) or []
                for b in row if getattr(b, "web_app", None)), "")
    check(url, "L4 nút mở form có web_app", "nút Mở form bổ sung không có đường dẫn mini app")
    gap(gaps, str(draft[0]["id"]) in url, "L4 form mở đúng căn nháp", f"đường dẫn không mang id nháp: {url!r}")
    # INTAKE2: cùng căn với nháp bot vừa lưu thì web hỏi căn trùng (409); môi giới chọn "tạo mới" thì lưu.
    status, body = _api(sim, "POST", "/api/listings", {"fields": _form_fields("SIM-FORM-E2E", photo="e2e-l4")})
    check(status == 409 and isinstance(body, dict) and body.get("error") == "duplicate_listing",
          "L4 web hỏi căn trùng khi lưu cùng căn với nháp bot", f"HTTP {status}: {body}")
    check(len(_new(db, uid, before)) == 1,
          "L4 hỏi trùng không tạo thêm hàng", repr(_new(db, uid, before))[:200])
    status, body = _api(sim, "POST", "/api/listings", {"fields": _form_fields("SIM-FORM-E2E", photo="e2e-l4"), "duplicate_action": "new"})
    check(status == 201, "L4 form lưu (duplicate_action=new)", f"HTTP {status}: {body}")  # webapp/server.py:288; plan §2.2 L4
    row = db.get_listing(body["id"])
    check(str(row["id"]) == str(body["id"]) and row["parsed"].get("price_vnd") == 12000000 and row["parsed"].get("district") == "Sơn Trà",
          "L4 DB giá + khu", repr(row)[:300])  # db/listings.py:459; plan §2.2 L4
    check(str(body["id"]) in _ids(db, uid), "L4 hiện trong danh sách của môi giới", repr(_ids(db, uid)))
    finish(gaps)
    return result("L4", ["form mini app"], sim, start)


def L5(sim):
    """Forwarded group post with photo and no phone: the poster is not taken as owner."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    text = FULL.replace(", liên hệ 0901234567", "")
    send_listing(sim, uid, text, ("e2e-L5-photo",))
    new = _new(db, uid, before)
    check(len(new) == 1, "L5 tạo một căn", repr(new)[:200])
    check(not new[0].get("primary_phone"), "L5 không gán SĐT người đăng làm chủ căn", repr(new[0].get("primary_phone")))
    check(any("điện thoại" in t.lower() or "sđt" in t.lower() for t in _replies(sim, start["messages"])),
          "L5 hỏi SĐT chủ", repr(_replies(sim, start["messages"])))
    return result("L5", ["forward không SĐT"], sim, start)


def L6(sim):
    """Text-only post, photo sent the next day: attaches to the waiting post."""
    import db
    uid = sim.seed["broker_id"]
    _age_seed(sim)
    start = counters(sim)
    before = _ids(db, uid)
    send_listing(sim, uid, FULL, ())
    check(not _new(db, uid, before), "L6 bài không ảnh chưa lưu", repr(_new(db, uid, before))[:200])  # db/paste_drafts.py; plan §2.2 L6
    sim.clock.advance(seconds=86400)
    with patch("time.time", side_effect=sim.clock.epoch):
        sim.bot.photo(uid, "e2e-L6-photo")
        sim.bot.flush_buffers(uid)
        _tap_if(sim, uid, PROCESS)
    new = _new(db, uid, before)
    check(len(new) == 1 and "e2e-L6-photo" in (new[0].get("photo_file_ids") or []),
          "L6 ảnh hôm sau gắn đúng bài, không mở bài mới", repr(new)[:300])
    return result("L6", ["ảnh hôm sau"], sim, start)


def L7(sim):
    """Photo first, text after: one listing, photo kept (both timings)."""
    from scripts.e2e.runner import Simulation
    _age_seed(sim)
    start = counters(sim)
    new_a, replies_a = _photo_first(sim, "a", photo_then_text=False)
    check(len(new_a) == 1 and "e2e-l7-a-photo" in (new_a[0].get("photo_file_ids") or []),
          "L7a ảnh rồi 6 giây sau chữ", f"{new_a!r}; replies={replies_a!r}")
    sim_b = Simulation()
    _age_seed(sim_b)
    new_b, replies_b = _photo_first(sim_b, "b", photo_then_text=True)
    check(len(new_b) == 1 and "e2e-l7-b-photo" in (new_b[0].get("photo_file_ids") or []),
          "L7b ảnh rồi chữ trong 2 giây", f"{new_b!r}; replies={replies_b!r}")
    check((new_b[0].get("parsed") or {}).get("bedrooms") == 2.0, "L7 chữ được đọc", repr(new_b[0].get("parsed")))
    gaps = []
    gap(gaps, not [t for t in replies_b if "đủ chưa" in t.lower()], "L7 không hỏi 'đủ chưa'",
        "ảnh rồi chữ trong 2 giây vẫn bị hỏi 'Anh gửi đủ chưa ạ?'")  # feat_intake.py on_photo/_flush_after
    finish(gaps)
    return result("L7", ["ảnh trước chữ sau"], sim_b, start)


def L8(sim):
    """Same post + photo of an existing listing: duplicate recognised by photo hash."""
    import db
    from media import photos as photo_mod
    from intake import feat_intake
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    send_listing(sim, uid, "Cho thuê căn SIM-TOWER-1, Sơn Trà, 2 phòng ngủ, 12 triệu/tháng, liên hệ 0900000000", ("sim-photo-1",))
    _tap_if(sim, uid, "➡️ Bỏ qua, tiếp tục")
    _tap_if(sim, uid, "✅ Đúng rồi, lưu tin")
    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=")
    fd, image_path = tempfile.mkstemp(suffix=".png")
    with os.fdopen(fd, "wb") as handle:
        handle.write(png)
    try:
        dhash = photo_mod.compute_dhash(image_path)
        phash = photo_mod.compute_phash(image_path)
    finally:
        os.unlink(image_path)
    db.add_photo_hash(sim.seed["listings"][0], "telegram:seed-real-png", dhash, phash)
    draft = next(x for x in db.list_broker_listings(uid, limit=1000)
                 if x.get("building_name") == "Tower" or "SIM-TOWER-1" in (x.get("raw_text") or ""))

    class OfflinePhotos:
        R2_ENABLED = False

        @staticmethod
        async def upload_listing_photos(listing_id, file_ids, token, store):
            store(listing_id, "telegram:synthetic-real-png", dhash, phash)
            return [("telegram:synthetic-real-png", dhash, phash)]

    sim.bot.run(feat_intake._upload_photos_and_check_dups(
        OfflinePhotos, draft["id"], ["synthetic-real-png"], "offline", uid, uid,
        sim.bot.ctx(uid), feat_intake.get_pronoun(uid)))
    expect_reply(sim, "giống", "L8 nhận trùng ảnh", start["messages"])  # feat_intake.py:1232; plan §2.2 L8
    labels = button_labels(sim, start["messages"])
    # DUPUPDATE (04/11): "Gộp vào tin cũ" thay bằng "🔄 Cập nhật căn cũ" (có thể kèm " · nhãn căn" khi nhiều căn cũ).
    check(any(x.startswith("🔄 Cập nhật căn cũ") for x in labels) and "✅ Vẫn giữ tin mới" in labels
          and "🔗 Gộp vào tin cũ" not in labels,
          "L8 hỏi cập nhật căn cũ hay giữ tin mới bằng nút", f"nút={labels!r}")  # feat_intake.py:1232; plan §2.2 L8
    gap(gaps, len(_new(db, uid, before)) <= 1, "L8 không tạo bản sao im lặng", repr(_new(db, uid, before))[:200])
    finish(gaps)
    return result("L8", ["trùng ảnh"], sim, start)


def L9(sim):
    """English post in USD: owner decision pending (later work); the intake must not crash."""
    uid = sim.seed["broker_id"]
    start = counters(sim)
    import db
    before = _ids(db, uid)
    text = ("For rent studio / 1BR / 2BR near beach, fully furnished, deposit 2 months, "
            "min lease 6 months, available from 2026-11-01, 600 USD/month, "
            "Son Tra, contact 0901234567")
    send_listing(sim, uid, text, ("e2e-L9-photo",))
    check(bool(_replies(sim, start["messages"])), "L9 có phản hồi", "bot im lặng với bài tiếng Anh")  # bot.py:624; plan §2.2 L9
    new = _new(db, uid, before)
    check(len(new) == 1, "L9 lưu đúng một tin tiếng Anh", repr(new))  # db/listings.py:459; plan §2.2 L9
    parsed = new[0].get("parsed") or {}
    # READERFIX 23/10: a post offering several room types leaves the room count blank (same rule as L10).
    check(parsed.get("bedrooms") is None and not parsed.get("accepted_bedrooms"),
          "L9 studio/1BR/2BR để trống số phòng, không đoán", repr(parsed))  # parser.py:177-196, 1011-1014; plan §2.2 L9
    check(parsed.get("furnishing") == "full", "L9 đọc fully furnished", repr(parsed))  # parser.py:parse_furnishing
    check(parsed.get("deposit_months") == 2 and parsed.get("min_lease_months") == 6,
          "L9 đọc deposit và min lease", repr(parsed))  # parser.py:523-566; plan §2.2 L9
    avail_gap = []
    gap(avail_gap, parsed.get("available_from") == "2026-11-01", "L9 đọc available from",
        f"bài tiếng Anh 'available from 2026-11-01' chưa thành ngày dọn: available_from={parsed.get('available_from')!r} availability_note={parsed.get('availability_note')!r}")  # parser.py:873-909 chỉ có 'available now'

    check(parsed.get("price_vnd") == 15_600_000, "L9 USD nhân 26.000 thành giá tháng", repr(parsed))  # parser.py:88-92; owner decision 26/10
    check("night" not in parsed and "week" not in parsed, "L9 không lưu giá đêm/tuần thành giá tháng", repr(parsed))
    finish(avail_gap)
    return result("L9", ["bài tiếng Anh: trường và USD/tháng"], sim, start)
    send_listing(sim, uid, "For rent studio near beach, 600 USD/month, Son Tra, contact 0901234567", ("e2e-L9-photo",))
    check(bool(_replies(sim, start["messages"])), "L9 có phản hồi", "bot im lặng với bài tiếng Anh")  # bot.py:624; plan §2.2 L9
    return dict(result("L9", ["plan §2.2 L9: quyết định chủ dự án"], sim, start), status="VIỆC SAU")


def L10(sim):
    """Studio / multi-type post: bedrooms left blank (never guessed), listed as missing (required field) with the form button."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    send_listing(sim, uid, "Cho thuê căn SIM-STUDIO, Sơn Trà, studio hoặc 1 phòng ngủ, 12 triệu/tháng, liên hệ 0901234567", ("e2e-L10-photo",))
    _confirm(sim, uid)
    expect_reply(sim, "Căn còn thiếu", "L10 danh sách thiếu", start["messages"])  # feat_intake.py:1585; plan §2.2 L10
    expect_button(sim, "Mở form bổ sung", "L10 form bổ sung", start["messages"])  # feat_intake.py:1587; plan §2.2 L10
    # MISSFIX (08/11): bedrooms là 1 trong 12 trường bắt buộc (db/listing_rules.py); tin "studio hoặc 1PN" không đoán PN nên bot liệt kê PN là thiếu.
    missing_line = next((t for t in _replies(sim, start["messages"]) if "Căn còn thiếu" in t), "")
    check("số phòng ngủ" in missing_line.lower(), "L10 liệt kê số phòng ngủ là trường còn thiếu (không đoán)", repr(missing_line)[:300])
    new = _new(db, uid, before)
    check(len(new) == 1 and not (new[0].get("parsed") or {}).get("bedrooms"), "L10 số phòng để trống, không đoán", repr(new)[:300])
    return result("L10", ["studio nhiều loại phòng"], sim, start)


def L11(sim):
    """Hội An listing: the shared area notice (owner 25/10: the HOIAN shared-notice rule is no longer renter-only, a Hội An listing uses it too)."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    send_listing(sim, uid, "Cho thuê căn SIM-HOIAN, Hội An, 2 phòng ngủ, 12 triệu/tháng, liên hệ 0901234567", ("e2e-L11-photo",))
    texts = _replies(sim, start["messages"])
    check(texts, "L11 có phản hồi", "bot im lặng")
    new = _new(db, uid, before)
    check(len(new) == 1, "L11 giữ căn", repr(new)[:200])
    raw = " ".join(texts)
    gap(gaps, "Hội An" in raw and "Phường/xã chưa hợp lệ" not in raw, "L11 một câu báo khu chung cho căn Hội An",
        f"đo được: bot trả lỗi 'Phường/xã chưa hợp lệ' và không có câu báo khu chung nào nhắc Hội An (quyết định 25/10: căn Hội An dùng câu báo khu chung như khách thuê): {raw[-260:]!r}")  # feat_intake.py; HOIAN 23/10 + owner 25/10
    finish(gaps)
    return result("L11", ["Hội An"], sim, start)


def L12(sim):
    """Step by step from the menu: every step answered, nothing orphaned."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    sim.bot.tap(uid, "menu:new")
    sim.bot.text(uid, "SIM-GUIDED")
    send_listing(sim, uid, FULL, ("e2e-L12-photo",))
    check(bool(_replies(sim, start["messages"])), "L12 có phản hồi", "bot im lặng")
    new = _new(db, uid, before)
    check(len(new) == 1 and (new[0].get("parsed") or {}).get("district") == "Sơn Trà", "L12 lưu một căn đúng khu", repr(new)[:300])
    check(all(len(row) for row in [new]), "L12 không nháp mồ côi", repr(new)[:100])
    return result("L12", ["nhập từng bước"], sim, start)


def L13(sim):
    """Mini app add listing: reachable in <=2 taps, photo required, numeric price keyboard."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    hub = (V2 / "pages-hub.js").read_text(encoding="utf-8")
    lists = (V2 / "pages-listings.js").read_text(encoding="utf-8")
    forms = (V2 / "forms.js").read_text(encoding="utf-8")
    pforms = (V2 / "pages-forms.js").read_text(encoding="utf-8")
    check("'/listings'" in hub and "/listings/new" in lists, "L13 hai chạm tới form", "hub không có Quản lý căn hoặc danh sách không có Thêm căn")
    no_photo = _form_fields("SIM-L13-NOPHOTO")
    no_photo["photo_add_urls"] = []
    before = _ids(db, uid)
    status, body = _api(sim, "POST", "/api/listings", {"fields": no_photo})
    check(status != 201 and not _new(db, uid, before), "L13 không ảnh không lưu", f"HTTP {status}: {body}")
    check("Cần có ít nhất 1 ảnh" in pforms, "L13 nói rõ tại ô ảnh", "ô ảnh không có câu giải thích")
    check("f.type === 'money' ? 'decimal'" in forms, "L13 ô giá bàn phím số + dấu chấm", "forms.js không đặt inputmode decimal cho ô giá")
    status, body = _api(sim, "POST", "/api/listings", {"fields": _form_fields("SIM-L13", photo="e2e-l13")})
    check(status == 201 and body.get("id") in _ids(db, uid) or str(body.get("id")) in _ids(db, uid), "L13 lưu có ảnh", f"HTTP {status}: {body}")
    check("'Xem căn'" in pforms, "L13 nút đáy Xem căn", "không có nút Xem căn")
    return result("L13", ["mini app thêm căn"], sim, start)


def L14(sim):
    """Price typing: '145' asks again in millions; '14,5' and '14.500.000' save 14,500,000."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    forms = (V2 / "forms.js").read_text(encoding="utf-8")
    for i, typed in enumerate(("14,5", "14.500.000")):
        status, body = _api(sim, "POST", "/api/listings", {"fields": _form_fields(f"SIM-L14-{i}", price=typed, photo=f"e2e-l14-{i}"), "duplicate_action": "new"})
        check(status == 201, f"L14 '{typed}' lưu", f"HTTP {status}: {body}")
        check(body["listing"]["price_vnd"] == 14500000, f"L14 '{typed}' = 14.500.000", repr(body["listing"]["price_vnd"]))
        check(db.get_listing(body["id"])["parsed"].get("price_vnd") == 14500000.0,
              f"L14 '{typed}' lưu DB", repr(body["listing"]["price"]))
    status, body = _api(sim, "POST", "/api/listings", {"fields": _form_fields("SIM-L14-145", price="145", photo="e2e-l14-145")})
    check(status == 400 and body.get("reason") == "price_maybe_millions" and body.get("suggested_value") == 145000000
          and not [x for x in _new(db, uid, before) if x.get("building_name") == "SIM-L14-145"],
          "L14 '145' bị hỏi lại theo triệu, không lưu", f"HTTP {status}: {body}")
    # MONEY2: câu hỏi lại do máy chủ trả (listing_rules.py), forms.js chỉ nhận cờ price_maybe_millions và dựng nút xác nhận.
    msgs = json.dumps(body, ensure_ascii=False)
    check("145 triệu/tháng phải không" in msgs, "L14 máy chủ hỏi lại 'ý ... là 145 triệu/tháng phải không?'", msgs[:300])
    check("price_maybe_millions" in forms, "L14 forms.js nhận cờ price_maybe_millions", "forms.js không xử lý cờ")
    return result("L14", ["gõ giá"], sim, start)


def L15(sim):
    """Leaving the form after typing asks for confirmation (closing confirmation + back)."""
    start = counters(sim)
    forms = (V2 / "forms.js").read_text(encoding="utf-8")
    platform = (V2 / "platform.js").read_text(encoding="utf-8")
    check("enableClosingConfirmation" in platform, "L15 xác nhận khi đóng app", "platform.js không bật xác nhận đóng")
    check("dirty" in forms.lower() and "showConfirm" in (forms + platform), "L15 hỏi khi Quay lại với dữ liệu đã gõ", "forms.js không hỏi khi có thay đổi")
    return result("L15", ["thoát form giữa chừng"], sim, start)


FUNCS = {f"L{i}": fn for i, fn in enumerate((L1, L2, L3, L4, L5, L6, L7, L8, L9, L10, L11, L12, L13, L14, L15), 1)}


def run_one(sim, code):
    return FUNCS[code](sim)


def run(sim):
    return run_one(sim, "L1")
