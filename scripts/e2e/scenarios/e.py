"""Round-13 E checks (edit a listing).

Every code has its own function with its own set-up, its own action through the
real bot handlers or the real local web server, and its own assertions.  Helpers
below only BUILD state or CALL an entry point; no helper asserts a code result.
A check written to the plan that the product does not meet is collected in
``gaps`` and reported as "THIẾU SẢN PHẨM: ..." after every real check passed.
"""
import re
import sqlite3
from pathlib import Path

import db
from scripts.e2e.scenario_support import (api_json, button_labels, check, counters,
                                           message_texts, result, run_server,
                                           stop_server, with_local_post_translator)

ROOT = Path(__file__).resolve().parents[3]
BASE_PARSED = {"bedrooms": 2.0, "bathrooms": 1, "area_m2": 40.0, "price_vnd": 9_500_000,
               "primary_phone": "0900000000", "property_type": "apartment",
               "furnishing": "full", "available_from": "2026-11-01",
               "min_lease_months": 6, "deposit_months": 1, "pet_policy": "not_allowed",
               "building_name": "SIM-E2E"}


PRICE_TEXT = {"vi": ("10.000.000đ", "9.500.000"), "en": ("10,000,000 VND", "9,500,000")}


# ---------------------------------------------------------------- builders / callers
def gap(gaps, ok, step, reason):
    """Record a plan expectation the product does not meet (never marks ĐẠT)."""
    if not ok:
        gaps.append(f"{step}: {reason}")


def finish(gaps):
    check(not gaps, "THIẾU SẢN PHẨM", "; ".join(gaps))


def sql(sim, query, args=()):
    with sqlite3.connect(sim.db_path) as conn:
        conn.execute(query, args)


def clear_seed(sim):
    """Retire the incidental seed listings so each code owns its whole inventory."""
    sql(sim, "UPDATE tg_listings SET status='deleted'")


def mk(sim, uid=None, photos=1, status="submitted", **overrides):
    parsed = dict(BASE_PARSED, district=sim.seed["district"])
    for key, value in overrides.items():
        if value is None:
            parsed.pop(key, None)
        else:
            parsed[key] = value
    return db.create_listing(uid or sim.seed["broker_id"], status=status,
                             photo_file_ids=[f"sim-e-{i}" for i in range(photos)],
                             raw_text="Synthetic", parsed=parsed, missing_fields=[])


def api(sim, method, path, body=None, uid=None):
    srv, thread, base = run_server()
    try:
        return api_json(base, method, path, body, uid or sim.seed["broker_id"])
    finally:
        stop_server(srv, thread)


def parsed_of(lid):
    return dict(db.get_listing(lid)["parsed"])


def match_ids(uid, client_id):
    client = db.get_client(client_id)
    return [item["listing"]["id"] for item in
            __import__("db.matching", fromlist=["x"]).client_matches(
                uid, client, include_stale=True, limit=None)["items"]]


def bot_edit(sim, lid, label, value):
    """Card -> Sửa tin -> field -> typed value, exactly as a broker does."""
    uid = sim.seed["broker_id"]
    sim.bot.tap(uid, f"detail:{lid}:0:s:a")
    sim.bot.tap_label(uid, "✏️ Sửa tin")
    sim.bot.tap_label(uid, label)
    sim.bot.text(uid, value)


def post_listing(sim, hand_edit=True):
    """A listing with a Vietnamese and an English saved post (vi hand edited)."""
    from db import listing_rules
    uid = sim.seed["broker_id"]
    lid = mk(sim, description="Gần biển, yên tĩnh")
    for lang in ("vi", "en"):
        generated = listing_rules.generate_post_for(uid, lid, lang)
        check(generated["ok"], f"dựng bài {lang}", repr(generated))
    if hand_edit:
        original = db.get_saved_post(lid, "vi")
        settings = db.get_post_settings(uid)
        db.save_post(lid, original + "\nGhi chú sửa tay", "vi",
                     meta=listing_rules.post_meta(parsed_of(lid), settings, original))
    return lid


# ---------------------------------------------------------------- E1 .. E10
def E1(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); lid = mk(sim)
    sim.bot.tap(uid, "menu:listings"); sim.bot.tap_label(uid, "Danh sách căn")
    sim.bot.tap_label(uid, "1. Chi tiết")
    check("SIM-E2E" in sim.bot.texts()[-1], "E1 thẻ căn", sim.bot.texts()[-1][:120])
    taps0, typed0 = len(sim.bot.taps), len(sim.bot.typed)
    sim.bot.tap_label(uid, "✏️ Sửa tin"); sim.bot.tap_label(uid, "💰 Giá thuê"); sim.bot.text(uid, "10tr")
    confirm = sim.bot.texts()[-1]
    check(parsed_of(lid)["price_vnd"] == 10_000_000, "E1 DB giá", repr(parsed_of(lid)["price_vnd"]))
    check(len(sim.bot.taps) - taps0 <= 3, "E1 số chạm", f"{len(sim.bot.taps) - taps0} chạm từ thẻ căn")
    check(len(sim.bot.typed) - typed0 == 1, "E1 tin gõ", f"{len(sim.bot.typed) - typed0} tin gõ")
    head = confirm.split("\n\n")[0]
    gap(gaps, len(head.splitlines()) == 1 and "9,5tr" in head and "10tr" in head, "E1 dòng xác nhận",
        f"dòng xác nhận phải có giá cũ 9,5tr -> mới 10tr, thực tế {head!r}")
    gap(gaps, "Trạng thái:" not in confirm and "Độ đầy đủ" not in confirm, "E1 không gửi lại thẻ căn",
        f"tin xác nhận còn {len(confirm.splitlines())} dòng (thẻ căn)")
    finish(gaps)
    return result("E1", ["bot sửa giá", "DB"], sim, start)


def E2(sim):
    start = counters(sim); uid = sim.seed["broker_id"]
    clear_seed(sim); lid = mk(sim); before = parsed_of(lid)
    status, detail = api(sim, "GET", f"/api/listing/{lid}")
    check(status == 200 and detail.get("price_vnd") == 9_500_000, "E2 GET trước", repr(detail)[:200])
    status, body = api(sim, "PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": 10_000_000, "area_m2": 45}})
    check(status == 200, "E2 PUT", f"HTTP {status}: {body}")
    check(set(body.get("updated", [])) == {"price_vnd", "area_m2"}, "E2 updated", repr(body.get("updated")))
    after = parsed_of(lid)
    check(after["price_vnd"] == 10_000_000 and after["area_m2"] == 45, "E2 DB hai trường", repr(after))
    others = {k for k in set(before) | set(after) if k not in ["price_vnd", "area_m2"] and before.get(k) != after.get(k)}
    check(not others, "E2 trường khác không đổi", repr(others))
    status, again = api(sim, "GET", f"/api/listing/{lid}")
    check(again.get("price_vnd") == 10_000_000 and again.get("area_m2") == 45, "E2 GET sau lưu", repr(again)[:200])
    js = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "webapp" / "static" / "v2").glob("*.js"))
    check("tel:" in js and "Gọi" in js, "E2 nút Gọi", "frontend không có nút Gọi (tel:)")
    check("Lưu thay đổi" in js and "requireChange" in js, "E2 nút Lưu tắt khi chưa đổi",
          "forms.js không có cờ requireChange cho nút Lưu thay đổi")
    return result("E2", ["PUT 2 trường", "DB", "GET"], sim, start)


def E3(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    from db import matching
    clear_seed(sim); k1 = sim.seed["clients"]["K1"]
    lid, lid2 = mk(sim, building_name="SIM-E3-BOT"), mk(sim, building_name="SIM-E3-APP")
    check(lid in match_ids(uid, k1) and lid2 in match_ids(uid, k1), "E3 tiền điều kiện", "K1 chưa khớp căn")
    sim.bot.tap(uid, f"detail:{lid}:0:s:a")
    n = len(sim.bot.outbox)
    t0 = len(sim.bot.taps)
    sim.bot.tap_label(uid, "🔑 Đã cho thuê")
    asked = db.get_listing(lid)["status"] != "rented"
    gap(gaps, not asked, "E3 bot không hỏi lại", "quyết định 25/10: đổi sang 'rented' ngay, không có confirm")
    gap(gaps, len(sim.bot.taps) - t0 == 1, "E3 bot một chạm", f"cần {len(sim.bot.taps) - t0} chạm")
    gap(gaps, db.get_listing(lid)["status"] == "rented", "E3 DB bot", db.get_listing(lid)["status"])
    after = " ".join(message_texts(sim, n)) + " " + " ".join(button_labels(sim, n))
    gap(gaps, "ghi deal" in after.casefold(), "E3 bước Ghi deal", "sau khi đổi không có lời mời Ghi deal")
    status, body = api(sim, "PUT", f"/api/listing/{lid2}/status", {"status": "rented"})
    check(status == 200 and body.get("status") == "rented", "E3 app PUT", f"HTTP {status}: {body}")
    # Quyết định 25/10 (xác nhận 26/10): đổi trạng thái trên app một chạm, không hỏi lại — không còn đòi PF.confirm.
    check(db.get_listing(lid2)["status"] == "rented", "E3 DB app", db.get_listing(lid2)["status"])
    ids = match_ids(uid, k1)
    check(lid not in ids and lid2 not in ids, "E3 rời gợi ý", repr(ids))
    status, send = api(sim, "GET", f"/api/send/listings?client_id={k1}")
    sent_ids = [item["id"] for item in send.get("items", [])]
    check(status == 200 and lid not in sent_ids and lid2 not in sent_ids, "E3 rời danh sách gửi", repr(sent_ids))
    check(not matching.is_sendable(db.get_listing(lid)) and not matching.is_sendable(db.get_listing(lid2)),
          "E3 is_sendable", "căn đã thuê vẫn gửi được")
    finish(gaps)
    return result("E3", ["bot", "app", "gợi ý"], sim, start)


def E4(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    from db import today, vntime
    import feat_remind_digests as digests
    clear_seed(sim)
    now = sim.clock.epoch()
    stale = [mk(sim, building_name=f"SIM-E4-{i}") for i in range(3)]
    fresh = mk(sim, building_name="SIM-E4-FRESH")
    for i, lid in enumerate(stale):
        sql(sim, "UPDATE tg_listings SET confirmed_at=?, updated_at=? WHERE id=?", (now - (15 + i) * 86400,) * 2 + (lid,))
    sql(sim, "UPDATE tg_listings SET confirmed_at=?, updated_at=? WHERE id=?", (now - 10 * 86400,) * 2 + (fresh,))
    check(today.stale_listing_count(uid) == 3, "E4 đếm tin cũ", str(today.stale_listing_count(uid)))
    check({r["id"] for r in today.listings_to_refresh(uid, limit=None)} == set(stale), "E4 đúng 3 căn", "tập khác 3 căn 15+ ngày")
    nowdt = vntime.now()
    text, markup, *_ = digests._morning(uid, nowdt, *digests._bounds(nowdt))
    check("3 căn" in text, "E4 tin nhắc nêu 3 căn", text[:200])
    in_brief = [b for row in markup.inline_keyboard for b in row
                if (b.callback_data or "").startswith(("stale:ok:", "stale:rented:"))
                or getattr(b, "text", "") == "Mở căn"]
    msg = sim.bot.message(uid, text=text)
    sim.bot.outbox.append({"text": text, "markup": markup})
    taps0 = len(sim.bot.taps)
    sim.bot.tap(uid, "stale:more:0", message=msg)
    n = len(sim.bot.outbox)
    sim.bot.tap_label(uid, "1 ✅", start=n - 1)
    confirmed = [r for r in stale if (db.get_listing(r)["confirmed_at"] or 0) >= now]
    check(len(confirmed) == 1, "E4 một căn được xác nhận", repr(confirmed))
    check(today.stale_listing_count(uid) == 2, "E4 đếm giảm đúng 1", str(today.stale_listing_count(uid)))
    check(db.get_listing(fresh)["confirmed_at"] == now - 10 * 86400, "E4 căn 10 ngày không đổi", "bị chạm")
    check(len(in_brief) == 3, "E4 digest có 3 nút R4 cho căn đầu",
          f"digest có {len(in_brief)} nút R4; quyết định yêu cầu đúng 3 nút")
    finish(gaps)
    return result("E4", ["tin nhắc sáng", "xác nhận", "đếm"], sim, start)


def E5(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    import feat_listings, listing_photos
    clear_seed(sim)
    lid = mk(sim, photos=3, building_name="SIM-E5-3"); one = mk(sim, photos=1, building_name="SIM-E5-1")
    count = lambda x: listing_photos.photo_count(db.get_listing(x))
    check(count(lid) == 3, "E5 tiền điều kiện", str(count(lid)))
    sim.bot.tap(uid, f"detail:{lid}:0:s:a"); sim.bot.tap_label(uid, "➕ Thêm ảnh")
    sim.bot.photo(uid, "sim-e5-new")
    sim.bot.run(feat_listings._commit_addphotos(uid, uid, sim.bot.ctx(uid)))
    check(count(lid) == 4, "E5 thêm 3->4", str(count(lid)))
    ctx = sim.bot.ctx(uid)
    async def album(chat_id, media, **kw):
        sim.bot.outbox.append({"text": "[album]", "markup": None})
    ctx.bot.send_media_group = album
    sim.bot.tap(uid, f"detail:{lid}:0:s:a"); sim.bot.tap_label(uid, "📸 Xem ảnh")
    check("photo_delete" in ctx.user_data, "E5 bot hỏi số ảnh xoá", "không vào chế độ xoá ảnh")
    listings_before = len(db.list_broker_listings(uid, limit=1000))
    n = len(sim.bot.outbox)
    sim.bot.text(uid, "2")
    asked = count(lid) == 4
    gap(gaps, asked, "E5 xác nhận trước khi xoá", "gõ số là xoá ngay, không hỏi lại (còn 3 ngay sau lần gõ)")
    if asked:
        sim.bot.tap_label(uid, [b for b in button_labels(sim, n) if re.search(r"xác nhận|chắc|xoá|xóa", b, re.I)][0], start=n)
    check(count(lid) == 3, "E5 xoá 4->3", str(count(lid)))
    check(len(db.list_broker_listings(uid, limit=1000)) == listings_before, "E5 không bị hiểu là tin dán", "tạo thêm căn")
    check("ảnh" in sim.bot.texts()[-1], "E5 thông báo xoá ảnh", sim.bot.texts()[-1][:100])
    sim.bot.tap(uid, f"detail:{one}:0:s:a"); sim.bot.tap_label(uid, "📸 Xem ảnh"); sim.bot.text(uid, "1")
    gap(gaps, count(one) == 1, "E5 bot giữ ảnh cuối", f"bot xoá hết ảnh, còn {count(one)}")
    entry = listing_photos.list_entries(db.get_listing(lid))[0]["id"]
    last = listing_photos.list_entries(db.get_listing(one))
    if last:
        status, body = api(sim, "DELETE", f"/api/listing/{one}/photo/{last[0]['id']}")
        check(status in (200, 400), "E5 app đường xoá ảnh cuối", f"HTTP {status}: {body}")
    else:
        one2 = mk(sim, photos=1)
        status, body = api(sim, "DELETE", f"/api/listing/{one2}/photo/{listing_photos.list_entries(db.get_listing(one2))[0]['id']}")
        check(status in (200, 400), "E5 app đường xoá ảnh cuối", f"HTTP {status}: {body}")
    forms = (ROOT / "webapp" / "static" / "v2" / "pages-forms.js").read_text(encoding="utf-8")
    check("Xoá ảnh cuối?" in forms and "PF.confirm" in forms, "E5 app hỏi lại trước xoá ảnh cuối",
          "pages-forms.js không có confirm cho ảnh cuối")
    finish(gaps)
    return result("E5", ["thêm ảnh", "xoá ảnh", "ảnh cuối"], sim, start)


def E6(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    import write_core
    from db import matching
    clear_seed(sim); k1 = sim.seed["clients"]["K1"]
    lid, lid2 = mk(sim, building_name="SIM-E6-BOT"), mk(sim, building_name="SIM-E6-APP")
    sched = write_core.schedule_viewing(uid, client_id=k1, client_name="", listing_ids=[lid],
                                        scheduled_at=sim.clock.epoch() + 2 * 86400, notes="")
    check(sched.get("ok"), "E6 dựng lịch xem", repr(sched))
    sim.bot.tap(uid, f"detail:{lid}:0:s:a")
    n = len(sim.bot.outbox)
    sim.bot.tap_label(uid, "🗑 Xoá tin")
    boxes = [b for b in button_labels(sim, n) if b == "✅ Xoá luôn"]
    check(len(boxes) == 1, "E6 đúng một hộp hỏi", repr(button_labels(sim, n)))
    check(db.get_listing(lid)["status"] == "submitted", "E6 chưa xoá khi mới hỏi", db.get_listing(lid)["status"])
    sim.bot.tap_label(uid, "❌ Giữ lại", start=n)
    check(db.get_listing(lid)["status"] == "submitted", "E6 giữ lại", db.get_listing(lid)["status"])
    sim.bot.tap_label(uid, "🗑 Xoá tin"); sim.bot.tap_label(uid, "✅ Xoá luôn")
    check(db.get_listing(lid)["status"] == "deleted", "E6 xoá hẳn", db.get_listing(lid)["status"])
    status, body = api(sim, "PUT", f"/api/listing/{lid2}/status", {"status": "deleted"})
    check(status == 200, "E6 app PUT xoá", f"HTTP {status}: {body}")
    listings_js = (ROOT / "webapp" / "static" / "v2" / "pages-listings.js").read_text(encoding="utf-8")
    check("PF.confirm" in listings_js and "Xoá" in listings_js, "E6 app xác nhận qua sheet",
          "pages-listings.js không có confirm cho đường xoá căn")
    status, body = api(sim, "GET", f"/api/listing/{lid2}")
    check(status == 404, "E6 GET sau xoá", f"HTTP {status}")
    again = write_core.schedule_viewing(uid, client_id=k1, client_name="", listing_ids=[lid],
                                        scheduled_at=sim.clock.epoch() + 3 * 86400, notes="")
    check(again.get("kind") == "not_found", "E6 schedule_viewing từ chối căn xoá", repr(again))
    status, body = api(sim, "POST", "/api/viewings", {"client_id": k1, "listing_ids": [lid2],
                                                      "scheduled_at": int(sim.clock.epoch()) + 3 * 86400})
    check(status == 404 and body.get("error") == "not_found", "E6 POST /api/viewings", f"HTTP {status}: {body}")
    status, body = api(sim, "POST", "/api/deals", {"client_id": k1, "listing_id": lid2, "commission_amount": 1_000_000})
    check(status == 404 and body.get("error") == "not_found", "E6 POST /api/deals", f"HTTP {status}: {body}")
    status, send = api(sim, "GET", f"/api/send/listings?client_id={k1}")
    ids = [i["id"] for i in send.get("items", [])]
    check(lid not in ids and lid2 not in ids and lid not in match_ids(uid, k1) and lid2 not in match_ids(uid, k1),
          "E6 rời gửi và gợi ý", repr(ids))
    finish(gaps)
    return result("E6", ["bot xoá", "app xoá", "không còn là đích"], sim, start)


@with_local_post_translator
def E7(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    from db import listing_rules
    clear_seed(sim)
    lid, lid2 = post_listing(sim), post_listing(sim)
    check(not any(listing_rules.read_post(uid, lid, g)["outdated"] for g in ("vi", "en")), "E7 chưa cũ", "đã outdated từ đầu")
    bot_edit(sim, lid, "💰 Giá thuê", "10tr")
    check(db.get_listing(lid)["parsed"]["price_vnd"] == 10_000_000, "E7 DB giá", "chưa sửa giá")
    check(all(listing_rules.read_post(uid, lid, g)["outdated"] for g in ("vi", "en")), "E7 nhãn bài cũ cả vi và en", "thiếu nhãn")
    sim.bot.tap(uid, f"writeview:{lid}:vi")
    check("🔄 Tạo lại bài" in button_labels(sim, len(sim.bot.outbox) - 1), "E7 nút Tạo lại", "không có nút")
    vi_before = db.get_saved_post(lid, "vi")
    n = len(sim.bot.outbox)
    sim.bot.tap(uid, f"postregen:{lid}:vi")
    check(button_labels(sim, n).count("✅ Vẫn tạo lại") == 1, "E7 bot hỏi trước khi ghi đè bài sửa tay", repr(button_labels(sim, n)))
    check(db.get_saved_post(lid, "vi") == vi_before, "E7 chưa ghi đè khi mới hỏi", "bài vi đã bị đổi")
    sim.bot.tap_label(uid, "✅ Vẫn tạo lại", start=n)
    for lang in ("vi", "en"):
        text = db.get_saved_post(lid, lang)
        new, old = PRICE_TEXT[lang]
        check(new in text and old not in text, f"E7 bot bài {lang} có giá mới", text[:200])
        check(not listing_rules.read_post(uid, lid, lang)["outdated"], f"E7 bot {lang} hết nhãn cũ", "vẫn outdated")
    check("Ghi chú sửa tay" not in db.get_saved_post(lid, "vi"), "E7 bot ghi đè bài sửa tay", "còn ghi chú tay")
    check("nội thất đầy đủ" in db.get_saved_post(lid, "vi"), "E7 nhãn thường 'nội thất đầy đủ'", db.get_saved_post(lid, "vi")[:300])
    api(sim, "PUT", f"/api/listing/{lid2}", {"fields": {"price_vnd": 10_000_000}})
    vi2 = db.get_saved_post(lid2, "vi")
    status, body = api(sim, "POST", f"/api/post/{lid2}/regenerate", {})
    check(status == 409 and body.get("error") == "hand_edited", "E7 app 409", f"HTTP {status}: {body}")
    check(db.get_saved_post(lid2, "vi") == vi2, "E7 app chưa ghi đè", "bài vi đã đổi")
    status, body = api(sim, "POST", f"/api/post/{lid2}/regenerate", {"confirm": True})
    check(status == 200 and sorted(body.get("regenerated", [])) == ["en", "vi"], "E7 app tạo lại 2 ngôn ngữ", f"HTTP {status}: {body}")
    for lang in ("vi", "en"):
        new, old = PRICE_TEXT[lang]
        check(new in db.get_saved_post(lid2, lang) and old not in db.get_saved_post(lid2, lang) and not listing_rules.read_post(uid, lid2, lang)["outdated"],
              f"E7 app {lang} giá mới", db.get_saved_post(lid2, lang)[:200])
    finish(gaps)
    return result("E7", ["sửa giá", "nhãn", "tạo lại"], sim, start)


@with_local_post_translator
def E8(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    from db import listing_rules
    clear_seed(sim)
    lid, lid2 = post_listing(sim, hand_edit=False), post_listing(sim, hand_edit=False)
    for x in (lid, lid2):
        db.update_listing_field(x, "description", "Mô tả cũ khác", changed_by="e2e")
    sim.bot.tap(uid, f"writeedit:{lid}:vi"); n = len(sim.bot.outbox)
    sim.bot.tap_label(uid, "Dùng làm mô tả căn", start=0)
    boxes = button_labels(sim, n).count("✅ Thay mô tả")
    check(boxes == 1, "E8 đúng một bước xác nhận", repr(button_labels(sim, n)))
    check(parsed_of(lid)["description"] == "Mô tả cũ khác", "E8 chưa ghi trước xác nhận", parsed_of(lid)["description"])
    sim.bot.tap_label(uid, "✅ Thay mô tả", start=n)
    desc = parsed_of(lid)["description"]
    check(desc == "Gần biển, yên tĩnh", "E8 bot chỉ chữ tự do", repr(desc))
    status, preview = api(sim, "GET", f"/api/post/{lid2}/description-preview?lang=vi")
    check(status == 200 and preview.get("description") == "Gần biển, yên tĩnh", "E8 app xem trước", f"HTTP {status}: {preview}")
    check(parsed_of(lid2)["description"] == "Mô tả cũ khác", "E8 app xem trước không ghi", "đã ghi")
    status, body = api(sim, "POST", f"/api/post/{lid2}/use-as-description", {"lang": "vi"})
    check(status == 200, "E8 app POST", f"HTTP {status}: {body}")
    desc2 = parsed_of(lid2)["description"]
    check(desc2 == "Gần biển, yên tĩnh" and "tr" not in desc2 and "Hải Châu" not in desc2, "E8 app chỉ chữ tự do", repr(desc2))
    db.update_listing_field(lid2, "description", "Mô tả cũ khác", changed_by="e2e")
    status, body = api(sim, "POST", f"/api/post/{lid2}/use-as-description", {"lang": "en"})
    check(status == 400 and parsed_of(lid2)["description"] == "Mô tả cũ khác", "E8 tiếng Anh bị từ chối", f"HTTP {status}: {body}")
    check(not listing_rules.can_use_post_as_description(uid, lid2, "en"), "E8 en không có nút", "can_use True")
    finish(gaps)
    return result("E8", ["xác nhận", "chữ tự do", "tiếng Anh"], sim, start)


def E9(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    from db import today
    import feat_menu
    clear_seed(sim)
    answers = {"bathrooms": ("text", "1"), "property_type": ("text", "apartment"), "furnishing": ("button", "Full"),
               "available_from": ("text", "15/11"), "min_lease_months": ("text", "6"), "deposit_months": ("text", "1"),
               "pet_policy": ("button", "Không nuôi"), "bedrooms": ("text", "2"), "price_vnd": ("text", "10tr")}
    ids = {field: mk(sim, building_name=f"SIM-E9-{field}", **{field: None}) for field in answers}
    check(len(today.incomplete_listings_for(uid)) == 9, "E9 trước = 9", str(len(today.incomplete_listings_for(uid))))
    for round_no in range(9):
        before = len(today.incomplete_listings_for(uid))
        rows = [b for row in feat_menu.main_menu_keyboard(uid).inline_keyboard for b in row if "thiếu thông tin" in b.text]
        check(len(rows) == 1 and rows[0].text.startswith(f"{before} "), "E9 một cửa vào, đúng số", repr([b.text for b in rows]))
        first_row, first_missing = today.incomplete_listings_for(uid)[0]
        check(rows[0].callback_data == f"editfield:{first_row['id']}:{first_missing[0]['field']}:0:s:a", "E9 cửa dẫn tới căn đầu", rows[0].callback_data)
        field = first_missing[0]["field"]; kind, answer = answers[field]
        taps0 = len(sim.bot.taps); n = len(sim.bot.outbox)
        sim.bot.tap(uid, rows[0].callback_data)
        if kind == "text":
            sim.bot.text(uid, answer)
        else:
            sim.bot.tap_label(uid, answer, start=n)
        check(len(sim.bot.taps) - taps0 <= 3, f"E9 chạm căn {field}", str(len(sim.bot.taps) - taps0))
        value = parsed_of(ids[field]).get(field)
        check(value not in [None, "", []], f"E9 DB có giá trị {field}", repr(value))
        check(len(today.incomplete_listings_for(uid)) == before - 1, f"E9 giảm đúng 1 sau {field}", str(len(today.incomplete_listings_for(uid))))
    check(len(today.incomplete_listings_for(uid)) == 0, "E9 sau = 0", str(len(today.incomplete_listings_for(uid))))
    check("thiếu thông tin" not in feat_menu.menu_text(uid), "E9 dòng Hôm nay biến mất", feat_menu.menu_text(uid))
    return result("E9", ["9 căn thiếu một trường", "sửa từng căn"], sim, start)


def E10(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim)
    lid, lid2 = mk(sim, building_name="SIM-E10-A"), mk(sim, building_name="SIM-E10-B")
    snapshots = {}
    for x in (lid, lid2):
        status, snap = api(sim, "GET", f"/api/listing/{x}")
        snapshots[x] = snap
        check(status == 200, "E10 app mở bản cũ", str(status))
    bot_edit(sim, lid, "💰 Giá thuê", "10tr")
    bot_edit(sim, lid2, "💰 Giá thuê", "10tr")
    sim.clock.advance(seconds=10)
    status, body = api(sim, "PUT", f"/api/listing/{lid}", {"fields": {"area_m2": 45},
                                                               "expected": {"price_vnd": snapshots[lid].get("price_vnd")}})
    after = parsed_of(lid)
    merged = status == 200 and after["price_vnd"] == 10_000_000 and after["area_m2"] == 45
    refused = status == 409 and after["price_vnd"] == 10_000_000 and after["area_m2"] == 40
    check(merged != refused and (merged or refused), "E10 đúng một nhánh (gộp 200 hoặc từ chối 409)", f"HTTP {status} {body} -> {after}")
    status, body = api(sim, "PUT", f"/api/listing/{lid2}", {"fields": {"price_vnd": 9_500_000, "area_m2": 45},
                                                    "expected": {"price_vnd": snapshots[lid2].get("price_vnd"),
                                                                 "area_m2": snapshots[lid2].get("area_m2")}})
    price = parsed_of(lid2)["price_vnd"]
    gap(gaps, status == 409 or price == 10_000_000, "E10 giá cũ không bị ghi lại âm thầm",
        f"PUT mang giá cũ 9.5tr trả HTTP {status} và ghi giá về {price:,.0f} không cảnh báo")
    finish(gaps)
    return result("E10", ["hai nơi sửa", "DB"], sim, start)


RUNNERS = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7, "E8": E8, "E9": E9, "E10": E10}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return E1(sim)




