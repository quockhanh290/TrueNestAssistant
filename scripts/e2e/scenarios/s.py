"""Round-13 S checks (send to a client).

Each code builds its own state, acts through the real bot handlers or the real
local web server, and has its own assertions.  Helpers only BUILD state or CALL
an entry point.  Plan expectations the product does not meet are collected as
"THIẾU SẢN PHẨM: ..." after every real check passed.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import contextlib
import re
import sqlite3
from pathlib import Path

from core import config
import db
from scripts.e2e.scenario_support import (button_labels, check, counters, message_texts,
                                           pub, result, run_server, stop_server,
                                           with_local_post_translator)
from scripts.e2e.scenarios.e import api, clear_seed, finish, gap, match_ids, mk, parsed_of, sql

ROOT = Path(__file__).resolve().parents[3]
TOKEN_RE = re.compile(r"/s/([A-Za-z0-9_-]+)")
BASE_URL = "https://sim.example.test"


@contextlib.contextmanager
def public_base():
    """Give the product a public https address, as in production, for this code only."""
    old = getattr(config, "WEBAPP_URL", "")
    config.WEBAPP_URL = BASE_URL
    try:
        yield
    finally:
        config.WEBAPP_URL = old


def sent_ids(cid):
    return [e["id"] if isinstance(e, dict) else e for e in db.get_client(cid)["sent_listings"]]


def page_ids(token):
    page = db.share.get_share_page(token, bump_view=False)
    return list(page["listing_ids"]) if page else None


def tap_prefix(sim, uid, prefix, start=0):
    """Tap the newest button whose callback data starts with ``prefix``."""
    for item in reversed(sim.bot.outbox[start:]):
        for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
            for button in row:
                if (button.callback_data or "").startswith(prefix):
                    return sim.bot.tap(uid, button.callback_data)
    raise AssertionError(f"không có nút {prefix!r}")


def bot_send(sim, uid, cid, lids, lang):
    """Client card -> Gửi tin cho khách -> tick -> done -> language -> sent."""
    sim.bot.tap(uid, f"client:{cid}:0:a:a")
    taps0, n = len(sim.bot.taps), len(sim.bot.outbox)
    sim.bot.tap(uid, f"send2client:start:{cid}")
    for lid in lids:
        sim.bot.tap(uid, f"send2client:toggle:{lid}")
    n_done = len(sim.bot.outbox)
    sim.bot.tap(uid, "send2client:done")
    asked_language = any("Chọn ngôn ngữ" in t for t in message_texts(sim, n_done))
    if asked_language:  # a client with a stored language skips this screen (feat_sendclient.py:338-345)
        sim.bot.tap(uid, f"send2client:lang:{lang}")
    composed = sim.bot.texts()[-1]
    sim.bot.tap(uid, "send2client:sent")
    return {"taps": len(sim.bot.taps) - taps0, "asked_language": asked_language, "message": composed}


def make_broker(sim, uid, tier, pronoun="anh"):
    db.get_or_create_broker(uid, f"sim-{uid}", f"Sim {uid}")
    db.update_broker(uid, tier=tier, pronoun=pronoun)
    db.set_broker_phone(uid, "0900000001")
    return uid


def share_body(lids, cid=None, lang="vi", **extra):
    body = {"listing_ids": lids, "lang": lang, **extra}
    if cid:
        body["client_id"] = cid
    return body


# ---------------------------------------------------------------- S1 .. S12
def S1(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); k1 = sim.seed["clients"]["K1"]
    # K1 is a Vietnamese client; a client added through the bot gets this from db.client_rules.read_client_language
    # (feat_clients.py:818), the seed inserts rows straight into the DB so it must set it itself.
    db.update_client(k1, language="vi")
    check(db.get_client(k1).get("language") == "vi", "S1 tiền điều kiện: khách đã có ngôn ngữ", repr(db.get_client(k1).get("language")))
    lids = [mk(sim, building_name=f"SIM-S1-{i}", price_vnd=9_000_000 + i * 500_000) for i in range(3)]
    check(len(set(lids) & set(match_ids(uid, k1))) >= 3, "S1 tiền điều kiện", "K1 chưa khớp 3 căn")
    before = sent_ids(k1)
    with public_base():
        flow = bot_send(sim, uid, k1, [lids[0]], "vi")
    after = sent_ids(k1)
    check(len(after) - len(before) == 1 and after[-1] == lids[0], "S1 sent_listings +1 đúng căn", repr(after))
    token = TOKEN_RE.search(flow["message"])
    check(bool(token), "S1 tin soạn có link /s/", flow["message"][:200])
    check(page_ids(token.group(1)) == [lids[0]], "S1 link trỏ đúng căn", repr(page_ids(token.group(1))))
    check("Chào" in flow["message"] and "SIM-S1-0" in flow["message"], "S1 tin tiếng Việt về căn đã chọn", flow["message"][:200])
    gap(gaps, flow["taps"] <= 6, "S1 số chạm", f"{flow['taps']} chạm từ thẻ khách tới tin gửi (quyết định MULTI <= 6)")
    gap(gaps, not flow["asked_language"], "S1 không hỏi ngôn ngữ", "bot vẫn hiện màn chọn ngôn ngữ dù khách đã có ngôn ngữ")
    gap(gaps, "language" in db.get_client(k1), "S1 trường ngôn ngữ khách", "bảng clients không có cột ngôn ngữ")
    finish(gaps)
    return result("S1", ["bot gửi 1 căn", "sent_listings"], sim, start)


def S2(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); k1 = sim.seed["clients"]["K1"]
    prices = [8_000_000, 13_000_000, 10_000_000, 12_500_000, 9_000_000, 11_000_000]
    areas = [30, 70, 45, 65, 35, 50]
    lids = [mk(sim, building_name=f"SIM-S2-{i}", price_vnd=p, area_m2=float(a)) for i, (p, a) in enumerate(zip(prices, areas))]
    top3 = match_ids(uid, k1)[:3]
    status, options = api(sim, "GET", f"/api/send/listings?client_id={k1}")
    check(status == 200 and len(options["items"]) >= 5, "S2 danh sách gửi", f"HTTP {status}")
    matched = [i["id"] for i in options["items"] if i["matched"]]
    check(len(matched) >= 5 and len(options["suggested_ids"]) == 3, "S2 có ≥5 căn hợp, tick sẵn đúng 3", repr(options["suggested_ids"]))
    check(set(options["suggested_ids"]) == set(top3), "S2 căn tick sẵn = top3 hợp nhất", f"{options['suggested_ids']} != {top3}")
    ids = options["suggested_ids"]
    status, preview = api(sim, "POST", "/api/send/preview", share_body(ids, k1))
    check(status == 200 and preview["text"].count("SIM-S2-") == 3, "S2 preview 3 căn", f"HTTP {status}: {preview}")
    shares0, sent0 = len(db.share_pages_for_client(uid, client_id=k1)), len(sent_ids(k1))
    with public_base():
        status, shared = api(sim, "POST", "/api/share", share_body(ids, k1))
    check(status == 200, "S2 tạo share", f"HTTP {status}: {shared}")
    token = TOKEN_RE.search(shared["message"])
    check(token and set(page_ids(token.group(1))) == set(ids), "S2 tin soạn có /s/<token> của 3 căn", shared["message"][:200])
    check(len(db.share_pages_for_client(uid, client_id=k1)) == shares0 + 1, "S2 shares +1", "không thêm 1 dòng")
    check(len(sent_ids(k1)) == sent0 + 3, "S2 sent_listings +3", str(len(sent_ids(k1)) - sent0))
    finish(gaps)
    return result("S2", ["lối B chọn 3 căn hợp nhất"], sim, start)


def S3(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); k1 = sim.seed["clients"]["K1"]
    lid, other = mk(sim, building_name="SIM-S3-A"), mk(sim, building_name="SIM-S3-B")
    status, options = api(sim, "GET", f"/api/send/listings?client_id={k1}")
    check(lid in [i["id"] for i in options["items"]], "S3 căn gửi được", "không có trong danh sách gửi")
    sent0 = sent_ids(k1)
    with public_base():
        status, shared = api(sim, "POST", "/api/share", share_body([lid], k1))
    check(status == 200, "S3 share", f"HTTP {status}: {shared}")
    token = TOKEN_RE.search(shared["url"] or "")
    check(token is not None and page_ids(token.group(1)) == [lid], "S3 link /s/ đúng căn", repr(shared.get("url")))
    check(sent_ids(k1) == sent0 + [lid], "S3 sent_listings K1 +1", repr(sent_ids(k1)))
    check(other not in sent_ids(k1), "S3 căn khác không bị ghi", "ghi nhầm")
    finish(gaps)
    return result("S3", ["lối A chia sẻ trên thẻ"], sim, start)


def S4(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); clients = sim.seed["clients"]
    lid = mk(sim, building_name="SIM-S4")
    before = {name: sent_ids(cid) for name, cid in clients.items()}
    with public_base():
        status, shared = api(sim, "POST", "/api/share", share_body([lid]))
    check(status == 200 and shared.get("client_name") in [None, ""], "S4 share không khách", f"HTTP {status}: {shared}")
    message = shared["message"]
    check("Khách Thử" not in message and message.startswith("Chào anh/chị!"), "S4 tin chào không có tên khách", message[:200])
    check("SIM-S4" in message and TOKEN_RE.search(message) is not None, "S4 tin có căn và link", message[:200])
    check({name: sent_ids(cid) for name, cid in clients.items()} == before, "S4 sent_listings mọi khách không đổi", "có khách bị ghi")
    check(page_ids(TOKEN_RE.search(message).group(1)) == [lid], "S4 link đúng căn", "sai căn")
    finish(gaps)
    return result("S4", ["lối C không chọn khách"], sim, start)


def S5(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); k2 = sim.seed["clients"]["K2"]
    lid = mk(sim, building_name="SIM-S5")
    status, preview = api(sim, "POST", "/api/send/preview", share_body([lid], k2, lang="en"))
    check(status == 200 and "Which one would you like to view?" in preview["text"] and "Chào" not in preview["text"],
          "S5 preview tiếng Anh", preview.get("text", "")[:200])
    with public_base():
        status, shared = api(sim, "POST", "/api/share", share_body([lid], k2, lang="en"))
        flow = bot_send(sim, uid, k2, [lid], "en")
    check(status == 200 and "Hi " in shared["message"] and "Which one" in shared["message"], "S5 tin soạn tiếng Anh", shared.get("message", "")[:200])
    token = TOKEN_RE.search(shared["message"]).group(1)
    srv, thread, base = run_server()
    try:
        code, headers, html = pub(base, "GET", f"/s/{token}")
    finally:
        stop_server(srv, thread)
    check(code == 200 and "<html" in html, "S5 trang /s/ mở được", f"HTTP {code}")
    gap(gaps, 'lang="en"' in html, "S5 trang /s/ tiếng Anh", "trang /s/ luôn <html lang=\"vi\"> (webapp/share.py), không theo ngôn ngữ đã gửi")
    gap(gaps, not flow["asked_language"], "S5 không hỏi ngôn ngữ", "bot vẫn hiện màn chọn ngôn ngữ cho khách đã ghi en")
    gap(gaps, "language" in db.get_client(k2), "S5 trường ngôn ngữ khách", "bảng clients không có cột ngôn ngữ để ghi 'en'")
    finish(gaps)
    return result("S5", ["tin tiếng Anh", "trang /s/"], sim, start)


def S6(sim):
    start = counters(sim); gaps = []
    from db import gate
    free = make_broker(sim, 880002, "free")
    clear_seed(sim)
    lid = mk(sim, uid=free, building_name="SIM-S6")
    cid = db.create_client(free, name="Khách Thử 06", status="new", requirements_raw="x", requirements={"bedrooms": 2.0})
    refusal = gate.feature_refusal(free, "send2client")
    check(refusal is None,
          "S6 feature_refusal", repr(refusal))
    n = len(sim.bot.outbox)
    sim.bot.tap(free, f"send2client:start:{cid}")
    shown = " ".join(message_texts(sim, n))
    check("đã chọn 0/5" in shown and "nâng cấp" not in shown.casefold(), "S6 bot mở picker cho Free", shown[:200])
    status, body = api(sim, "GET", f"/api/send/listings?client_id={cid}", uid=free)
    check(status == 200 and any(x.get("id") == lid for x in body.get("items", [])), "S6 app GET /api/send/listings", f"HTTP {status}: {body}")
    status, body = api(sim, "POST", "/api/share", share_body([lid], cid), uid=free)
    check(status == 200 and body.get("listing_count") == 1 and body.get("url") is None, "S6 app POST /api/share", f"HTTP {status}: {body}")
    status, body = api(sim, "GET", f"/api/client/{cid}/matches", uid=free)
    check(status == 200, "S6 app matches cho Free", f"HTTP {status}: {body}")
    check(lid in [x.get("id") for x in db.get_client(cid)["sent_listings"]], "S6 ghi căn đã gửi", "chưa ghi")
    labels = button_labels(sim, n)
    upgrade = [b for b in labels if "Nâng cấp" in b or "Xem các gói" in b]
    gap(gaps, len(upgrade) == 0, "S6 không hiện khoá nâng cấp", f"có {len(upgrade)} nút nâng cấp/xem gói")
    finish(gaps)
    return result("S6", ["Free gửi qua bot và app"], sim, start)


def S7(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim)
    mk(sim, building_name="SIM-S7-1")
    k4 = db.create_client(uid, name="Khách Thử 04", status="new", requirements_raw="6PN 2tr",
                          requirements={"bedrooms": 6.0, "district": sim.seed["district"], "max_price": 2_000_000})
    check(match_ids(uid, k4) == [], "S7 tiền điều kiện K4 không khớp", repr(match_ids(uid, k4)))
    n = len(sim.bot.outbox)
    sim.bot.tap(uid, f"client:match:{k4}")
    shown = " ".join(message_texts(sim, n)); labels = button_labels(sim, n)
    check("SIM-S7" not in shown, "S7 bot không liệt kê căn", shown[:200])
    check("chưa có tiêu chí" not in shown.casefold(), "S7 không nói khách chưa có tiêu chí", shown[:200])
    status, body = api(sim, "GET", f"/api/client/{k4}/matches")
    check(status == 200 and body["items"] == [] and body["total"] == 0, "S7 app matches rỗng", f"HTTP {status}: {body}")
    gap(gaps, "Nới tiêu chí" in labels and "Xem tất cả căn còn trống" in labels, "S7 hai nút bước tiếp",
        f"nút thực tế {labels}")
    next_steps = [b for b in labels if b in ["Nới tiêu chí", "Xem tất cả căn còn trống"]]
    gap(gaps, len(next_steps) == 2, "S7 đúng 2 nút bước tiếp", f"có {len(next_steps)}")
    finish(gaps)
    return result("S7", ["khách không có căn hợp"], sim, start)


def S8(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); k1, k2 = sim.seed["clients"]["K1"], sim.seed["clients"]["K2"]
    def notices():
        with sqlite3.connect(sim.db_path) as conn:
            return [r[0] for r in conn.execute("SELECT ntype FROM outbox_notifications")]
    before_notes, n = notices(), len(sim.bot.outbox)
    fields = {"building_name": "SIM-S8-NEW", "district": sim.seed["district"], "bedrooms": 2, "bathrooms": 1,
              "area_m2": 60, "price_vnd": 11_000_000, "primary_phone": "0901234567", "property_type": "apartment",
              "furnishing": "full", "available_from": "2026-11-01", "min_lease_months": 3, "deposit_months": 1,
              "pet_policy": "not_allowed", "photo_add_urls": ["https://example.com/e2e-s8.jpg"]}
    status, body = api(sim, "POST", "/api/listings", {"fields": fields})
    check(status == 201, "S8 tạo căn mới", f"HTTP {status}: {body}")
    lid = body["id"]
    check(lid in match_ids(uid, k1) and lid in match_ids(uid, k2), "S8 căn mới khớp K1 và K2", "không khớp cả hai")
    new_notes = [t for t in notices()[len(before_notes):] if "match" in t.casefold()]
    from broker_clients import feat_match
    sim.bot.run(feat_match.process_outbox_notifications(sim.bot.ctx(uid)))
    told = [t for t in message_texts(sim, n) if "Khách Thử 01" in t and "Khách Thử 02" in t]
    gap(gaps, len(new_notes) == 1 and len(told) == 1, "S8 một tin gom 2 khách",
        f"thông báo khớp mới: {len(new_notes)}, tin gom cả hai khách: {len(told)}")
    status, _ = api(sim, "PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": 10_500_000}})
    again = [t for t in notices()[len(before_notes):] if "match" in t.casefold()]
    gap(gaps, len(again) == 1, "S8 sửa lần nữa không gửi thêm", f"sau sửa có {len(again)} thông báo khớp")
    finish(gaps)
    return result("S8", ["căn mới khớp 2 khách"], sim, start)


def S9(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); k1 = sim.seed["clients"]["K1"]
    lid = mk(sim, building_name="SIM-S9")
    sim.clock.advance(days=-1)
    db.record_sent_listings(k1, [lid], broker_id=uid)
    sim.clock.advance(days=1)
    check(sent_ids(k1) == [lid], "S9 tiền điều kiện đã gửi hôm qua", repr(sent_ids(k1)))
    status, options = api(sim, "GET", f"/api/send/listings?client_id={k1}")
    item = next(i for i in options["items"] if i["id"] == lid)
    with public_base():
        status, shared = api(sim, "POST", "/api/share", share_body([lid], k1))
    check(status == 200, "S9 gửi lại không bị chặn", f"HTTP {status}: {shared}")
    check(sent_ids(k1) == [lid] and page_ids(TOKEN_RE.search(shared["message"]).group(1)) == [lid], "S9 gửi lại tạo link mới, sent_listings không nhân đôi", repr(sent_ids(k1)))
    yesterday = (sim.clock.now().replace(hour=0) - __import__("datetime").timedelta(days=1)).strftime("%d/%m")
    gap(gaps, f"đã gửi ngày {yesterday}" in str(item), "S9 nhãn đã gửi", f"mục căn không có 'đã gửi ngày {yesterday}': {sorted(item)}")
    finish(gaps)
    return result("S9", ["gửi lại căn đã gửi"], sim, start)


def S10(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim); k1 = sim.seed["clients"]["K1"]
    groups = {"submitted": [], "rented": [], "deleted": []}
    for i in range(10):
        extra = {"building_name": None} if i in [8, 9] else {"building_name": "SIM-TOWER-S10" if i < 3 else f"SIM-S10-{i}"}
        price = 12_000_000 if i < 3 else 8_000_000 + i * 400_000 + (30_000_000 if i == 5 else 0)
        groups["submitted"].append(mk(sim, price_vnd=price, **extra))
    groups["rented"].append(mk(sim, status="rented", building_name="SIM-S10-R"))
    groups["deleted"].append(mk(sim, status="deleted", building_name="SIM-S10-D"))
    status, options = api(sim, "GET", f"/api/send/listings?client_id={k1}")
    ids = [i["id"] for i in options["items"]]
    check(set(groups["submitted"]) <= set(ids), "S10 đủ căn submitted có ảnh", f"thiếu {set(groups['submitted']) - set(ids)}")
    check(not (set(groups["rented"] + groups["deleted"]) & set(ids)), "S10 chỉ căn gửi được", "có căn đã thuê hoặc đã xoá")
    flags = [i["matched"] for i in options["items"]]
    check(flags == sorted(flags, reverse=True) and any(flags), "S10 căn hợp lên trước", repr(flags))
    nameless = [i for i in options["items"] if i["id"] in groups["submitted"][8:]]
    gap(gaps, all(i["title"] for i in nameless), "S10 căn thiếu tên tòa vẫn có tên hiển thị", f"title rỗng: {[i['title'] for i in nameless]}")
    pair = [i for i in options["items"] if i["id"] in groups["submitted"][:3]]
    gap(gaps, all("toà" in str(i).casefold() or "tòa" in str(i).casefold() for i in pair), "S10 gợi ý cùng toà", "payload không có gợi ý 'cùng toà'")
    from broker_clients import feat_viewings
    picker = [l["id"] for l in feat_viewings._picker_candidates(uid, {"client_id": k1})][:3]
    gap(gaps, len(picker) == 3 and picker == [i for i in ids if i in picker], "S10 thứ tự chọn lịch = thứ tự chọn gửi",
        f"bộ chọn căn đặt lịch cho khách trả {len(picker)} căn theo thứ tự riêng, khác thứ tự chọn gửi")
    status, listing_rows = api(sim, "GET", f"/api/listings?client_id={k1}&limit=30")
    web_ids = [r["id"] for r in listing_rows.get("items", [])]
    gap(gaps, [i for i in web_ids if i in ids] == [i for i in ids if i in web_ids], "S10 thứ tự chọn deal = thứ tự chọn gửi", "API.listings?client_id không theo thứ tự chung của khách (đã xem/gửi > khớp > mới nhất)")
    finish(gaps)
    return result("S10", ["thứ tự căn ở ba chỗ"], sim, start)


@with_local_post_translator
def S11(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    from db import listing_rules
    from scripts.e2e.scenarios.e import post_listing
    clear_seed(sim)
    lid = post_listing(sim, hand_edit=False)
    saved_vi, saved_en = db.get_saved_post(lid, "vi"), db.get_saved_post(lid, "en")
    check(saved_vi != saved_en, "S11 hai bài khác nhau", "vi = en")
    status, body = api(sim, "GET", f"/api/post/{lid}?lang=vi")
    check(status == 200 and body["text"] == saved_vi, "S11 nội dung sao chép = bài tiếng Việt", repr(body.get("text"))[:200])
    check(body["lang"] == "vi" and "Cho thuê" in body["text"], "S11 là bài tiếng Việt", body["text"][:80])
    pages = (ROOT / "webapp" / "static" / "v2" / "pages-listings.js").read_text(encoding="utf-8")
    gap(gaps, "/tools/templates" not in pages, "S11 hàng Bài đăng sẵn", "hàng 'Bài đăng sẵn' trỏ tới /tools/templates (3-4 chạm), kế hoạch cần 2 chạm")
    finish(gaps)
    return result("S11", ["bài đăng sẵn tiếng Việt"], sim, start)


def S12(sim):
    start = counters(sim); gaps = []
    clear_seed(sim)
    chi = make_broker(sim, 880003, "pro", "chị")
    anh = sim.seed["broker_id"]
    lid_chi, lid_anh = mk(sim, uid=chi, building_name="SIM-S12-C"), mk(sim, uid=anh, building_name="SIM-S12-A")
    st, created = api(sim, "POST", "/api/clients", {"name": "Chị Lan", "phone": "0900001201",
                                                        "requirements_raw": "2PN", "bedrooms": 2, "gender": "female"}, uid=chi)
    check(st == 201, "S12 (i) tạo khách qua app", f"HTTP {st}: {created}")
    c_chi = created["id"]
    st, created = api(sim, "POST", "/api/clients", {"name": "Chị Lan", "phone": "0900001202",
                                                        "requirements_raw": "2PN", "bedrooms": 2, "gender": "female"}, uid=anh)
    check(st == 201, "S12 (ii) tạo khách qua app", f"HTTP {st}: {created}")
    c_anh = created["id"]
    status, mine = api(sim, "POST", "/api/send/preview", share_body([lid_chi], c_chi), uid=chi)
    check(status == 200, "S12 (i) preview", f"HTTP {status}: {mine}")
    text = mine["text"]
    check("Chào Chị Lan" in text and "chị chị" not in text.casefold(), "S12 (i) không lặp 'chị chị'", text[:200])
    check("nhu cầu của chị" in text and "anh" not in text.casefold(), "S12 (i) xưng chị với khách", text[:300])
    status, other = api(sim, "POST", "/api/send/preview", share_body([lid_anh], c_anh), uid=anh)
    check(status == 200, "S12 (ii) preview", f"HTTP {status}: {other}")
    text2 = other["text"]
    check("Chào Chị Lan" in text2 and "chị chị" not in text2.casefold() and "anh Lan" not in text2, "S12 (ii) không 'anh Lan'/'chị chị'", text2[:200])
    gap(gaps, "nhu cầu của anh" not in text2, "S12 (ii) không gọi khách 'Chị Lan' là anh",
        "môi giới xưng anh thì tin gọi khách tên Chị Lan là 'anh' (client_pronoun lấy xưng hô của MÔI GIỚI); cần chủ dự án quyết")
    finish(gaps)
    return result("S12", ["Chị Lan cho MG-C và MG-A"], sim, start)


RUNNERS = {f"S{i}": globals()[f"S{i}"] for i in range(1, 13)}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return S1(sim)
