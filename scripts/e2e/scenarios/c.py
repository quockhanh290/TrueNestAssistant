"""Client scenarios (plan 2.4): every code has its own body.

Helpers only BUILD state (paste a client through the real bot) or CALL an entry point.
A plan expectation the product does not meet is collected in ``gaps`` and reported as
"THIẾU SẢN PHẨM: ..." after every real check passed.
"""
import json
import re
import sqlite3
from pathlib import Path

from scripts.e2e.scenario_support import (api_json, button_labels, check, counters,
                                          expect_button, expect_reply, result, run_server,
                                          stop_server)

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
CASES = {f"C{i}": "client flow" for i in range(1, 11)}
PASTE = ("Khách Synthetic E2E, 2 phòng ngủ, Sơn Trà, ngân sách 13 triệu, "
         "dọn vào 01/11, có nuôi mèo, liên hệ 0901234567")


# ---------------------------------------------------------------- builders / callers
def gap(gaps, ok, step, reason):
    """Record a plan expectation the product does not meet (never marks ĐẠT)."""
    if not ok:
        gaps.append(f"{step}: {reason}")


def finish(gaps):
    check(not gaps, "THIẾU SẢN PHẨM", "; ".join(gaps))


def _api(sim, method, path, body=None, uid=None):
    srv, thread, base = run_server()
    try:
        return api_json(base, method, path, body, uid or sim.seed["broker_id"])
    finally:
        stop_server(srv, thread)


def _ids(db, uid):
    return {str(x["id"]) for x in db.list_clients(uid, limit=1000)}


def _new_clients(db, uid, before):
    return [x for x in db.list_clients(uid, limit=1000) if str(x["id"]) not in before]


def _paste_summary(sim, uid, text):
    """clients:new -> paste mode -> text; returns the summary message the bot shows."""
    sim.bot.tap(uid, "clients:new")
    sim.bot.tap(uid, "clients:addmode:paste")
    sim.bot.text(uid, text)
    return sim.bot.outbox[-1]


def _skip_callback(sim):
    return next(b.callback_data for m in reversed(sim.bot.outbox)
                for row in getattr(m.get("markup"), "inline_keyboard", None) or []
                for b in row if "clients:extrareq:skip:" in b.callback_data)


def _saved_by_paste(sim, uid, text=PASTE):
    """Build a saved client through the real paste flow and return its id."""
    import db
    before = _ids(db, uid)
    _paste_summary(sim, uid, text)
    sim.bot.tap(uid, "clients:pasteok")
    sim.bot.tap(uid, _skip_callback(sim))
    created = _new_clients(db, uid, before)
    check(len(created) == 1, "dựng khách bằng dán", f"tạo {len(created)} khách")
    return created[0]["id"]


def _open_more(sim, uid, cid):
    sim.bot.tap(uid, f"client:{cid}:0:a:a")
    sim.bot.tap(uid, f"client:more:{cid}")


# ---------------------------------------------------------------- codes
def C1(sim):
    """Paste a client description: the summary shows what was typed, one tap saves."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    summary = _paste_summary(sim, uid, PASTE)
    shown = summary["text"]
    expect_reply(sim, "Sơn Trà", "C1 tóm tắt", start["messages"])  # feat_clients.py:369; plan §2.4 C1
    expect_button(sim, "✅ Có, em gửi luôn", "C1 lưu", start["messages"])  # feat_clients.py:392; plan §2.4 C1
    check("2PN" in shown and "13" in shown and "0901234567" in shown, "C1 tóm tắt có phòng/giá/số", shown[:300])
    taps_before_save = len(sim.bot.taps)
    sim.bot.tap(uid, "clients:pasteok")
    check(len(sim.bot.taps) - taps_before_save == 1, "C1 một chạm lưu", f"{len(sim.bot.taps) - taps_before_save} chạm")
    new = _new_clients(db, uid, before)
    check(len(new) == 1 and new[0].get("budget_max") == 13000000,
          "C1 DB", repr(new))  # db/clients.py:306; plan §2.4 C1
    check(new[0].get("district") == "Sơn Trà" and new[0].get("accepted_bedrooms") == [2], "C1 DB khu/phòng", repr(new[0]))
    gap(gaps, "01/11" in shown and "mèo" in shown.lower(), "C1 tóm tắt đủ ngày dọn + thú cưng",
        f"tóm tắt thiếu ngày dọn/thú cưng đã gõ: {shown[:200]!r}")  # feat_clients.py:369
    gap(gaps, bool(new[0].get("move_in_date")) and "mèo" in str(new[0].get("pets")).lower(), "C1 DB ngày dọn + thú cưng",
        f"move_in_date={new[0].get('move_in_date')!r} pets={new[0].get('pets')!r}")  # db/client_rules.py:432
    finish(gaps)
    return result("C1", ["dán, tóm tắt, lưu"], sim, start)


def C2(sim):
    """Add a client step by step."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    sim.bot.tap(uid, "clients:new")
    sim.bot.tap(uid, "clients:addmode:guided")
    sim.bot.text(uid, "Khách từng bước E2E")
    sim.bot.text(uid, "0901234567")
    need_question = sim.bot.outbox[-1]
    sim.bot.text(uid, "2PN Sơn Trà dưới 15tr")
    sim.bot.tap_label(uid, "🟡 Bình thường — trong 1 tháng")
    expect_reply(sim, "2PN", "C2 guided", start["messages"])  # feat_clients.py:934; plan §2.4 C2
    new = _new_clients(db, uid, before)
    # _decode_client exposes canonical requirement fields at row top level.
    check(len(new) == 1 and new[0].get("bedrooms") == 2.0 and new[0].get("accepted_bedrooms") == [2],
          "C2 DB phòng", repr(new))  # db/clients.py:306; plan §2.4 C2
    check(new[0].get("district") == "Sơn Trà" and new[0].get("budget_max") == 15000000
          and new[0].get("phone") == "0901234567" and new[0].get("urgency") == "normal",
          "C2 DB khu/giá/số/gấp", repr(new[0]))
    expect_button(sim, "👀 Xem khách", "C2 xem khách", start["messages"])
    labels = [b.text for row in getattr(need_question.get("markup"), "inline_keyboard", None) or [] for b in row]
    # Owner decision 29/10 (SIMGAP C2): the bedroom button is followed by ONE message asking the area,
    # with 5 district buttons + "Bất kỳ khu nào"; typing an area still works.
    check({"Studio", "1PN", "2PN", "3PN"} <= set(labels), "C2 câu hỏi nhu cầu có nút số phòng", repr(labels))
    areas = ("Hải Châu", "Sơn Trà", "Ngũ Hành Sơn", "Thanh Khê", "Cẩm Lệ")

    def _area_walk(name, phone, finish_step):
        sim.bot.tap(uid, "clients:new")
        sim.bot.tap(uid, "clients:addmode:guided")
        sim.bot.text(uid, name)
        sim.bot.text(uid, phone)
        mark = len(sim.bot.outbox)
        sim.bot.tap_label(uid, "2PN", start=mark - 1)
        area_msgs = [m for m in sim.bot.outbox[mark:]
                     if sum(any(a in b.text for a in areas)
                            for row in getattr(m.get("markup"), "inline_keyboard", None) or [] for b in row) >= 5]
        check(len(area_msgs) == 1, "C2 sau nút số phòng có đúng MỘT tin hỏi khu với 5 nút quận",
              f"{len(area_msgs)} tin: {[m.get('text') for m in sim.bot.outbox[mark:]]!r}")
        area_labels = [b.text for row in getattr(area_msgs[0].get("markup"), "inline_keyboard", None) or [] for b in row]
        check(any("bất kỳ" in t.lower() for t in area_labels), "C2 có nút Bất kỳ khu nào", repr(area_labels))
        check(len(area_labels) <= 6, "C2 tin hỏi khu không quá 6 nút", repr(area_labels))
        finish_step(area_msgs[0], mark)

    # Path A: tap the district button, then type only the budget.
    before2 = _ids(db, uid)

    def _button_then_budget(msg, mark):
        sim.bot.tap_label(uid, next(t for row in msg["markup"].inline_keyboard for b in row
                                    for t in [b.text] if "Hải Châu" in t), start=mark)
        sim.bot.text(uid, "dưới 10tr")
        sim.bot.tap_label(uid, "🟡 Bình thường — trong 1 tháng")
    _area_walk("Khách nút phòng E2E", "0907654321", _button_then_budget)
    new2 = _new_clients(db, uid, before2)
    check(len(new2) == 1 and new2[0].get("bedrooms") == 2.0 and new2[0].get("district") == "Hải Châu"
          and new2[0].get("budget_max") == 10000000, "C2 nút số phòng + nút khu lưu phòng + khu + giá", repr(new2))

    # Path B: ignore the district buttons and type area + budget.
    before3 = _ids(db, uid)

    def _typed(msg, mark):
        sim.bot.text(uid, "Sơn Trà dưới 12tr")
        sim.bot.tap_label(uid, "🟡 Bình thường — trong 1 tháng")
    _area_walk("Khách gõ khu E2E", "0907654322", _typed)
    new3 = _new_clients(db, uid, before3)
    check(len(new3) == 1 and new3[0].get("bedrooms") == 2.0 and new3[0].get("district") == "Sơn Trà"
          and new3[0].get("budget_max") == 12000000, "C2 gõ khu sau nút số phòng vẫn lưu", repr(new3))
    finish(gaps)
    return result("C2", ["từng bước"], sim, start)


def C3(sim):
    """Mini app add-client form: wards filter by district, save returns the client."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    status, options = _api(sim, "GET", "/api/area-options")
    check(status == 200 and "Sơn Trà" in options.get("districts", []), "C3 quận", repr(options)[:200])  # webapp/server.py:280; plan §2.4 C3
    son_tra_wards = [w["name"] for w in options.get("wards", []) if "Sơn Trà" in w.get("districts", [])]
    other_wards = [w["name"] for w in options.get("wards", []) if "Sơn Trà" not in w.get("districts", [])]
    check(son_tra_wards and other_wards and "An Hải" in son_tra_wards and "Hòa Cường" not in son_tra_wards,
          "C3 phường lọc theo quận", f"Sơn Trà={son_tra_wards!r} khác={other_wards[:5]!r}")
    status, body = _api(sim, "POST", "/api/clients", {"name": "Synthetic C3", "district": "Sơn Trà", "ward": "An Hải", "bedrooms": 2})
    check(status == 201, "C3 lưu khách", f"HTTP {status}: {body}")  # webapp/server.py:374; plan §2.4 C3
    saved = db.get_client(body["id"], broker_id=uid)
    check(saved.get("district") == "Sơn Trà" and saved.get("ward") == "An Hải" and saved.get("bedrooms") == 2.0,
          "C3 DB quận + phường + phòng", repr(saved))
    check(len(_new_clients(db, uid, before)) == 1, "C3 đúng một khách mới", repr(_new_clients(db, uid, before)))
    hub = (V2 / "pages-hub.js").read_text(encoding="utf-8")
    lists = (V2 / "pages-lists.js").read_text(encoding="utf-8")
    forms = (V2 / "pages-forms.js").read_text(encoding="utf-8")
    check("'/clients'" in hub and "/clients/new" in lists, "C3 hai chạm tới form",
          "hub không có dòng Quản lý khách hoặc danh sách khách không có dòng Thêm khách")
    check("Xem khách" in forms, "C3 nút Xem khách", "form khách không có nút 'Xem khách' sau khi lưu")
    return result("C3", ["quận, phường, lưu khách"], sim, start)


def C4(sim):
    """A pasted client with an existing phone: ask at once, 'Vẫn tạo mới' in one tap, same rule on web."""
    import db
    uid = sim.seed["broker_id"]
    db.update_client(sim.seed["client"], phone="0901234567", broker_id=uid)
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    _paste_summary(sim, uid, PASTE)
    sim.bot.tap(uid, "clients:pasteok")
    question = sim.bot.outbox[-1]
    expect_reply(sim, "trùng", "C4 trùng số", start["messages"])  # feat_clients.py:296; plan §2.4 C4
    expect_button(sim, "Vẫn tạo mới", "C4 tạo mới", start["messages"])  # feat_clients.py:296; plan §2.4 C4
    check(not _new_clients(db, uid, before), "C4 chưa tạo khi chưa trả lời", repr(_new_clients(db, uid, before)))
    status, body = _api(sim, "POST", "/api/clients", {"name": "Trùng Web", "phone": "0901234567", "district": "Sơn Trà", "bedrooms": 2})
    check(status == 409 and body.get("error") == "duplicate_client", "C4 web cùng luật", f"HTTP {status}: {body}")
    check([c.get("id") for c in body.get("candidates", [])] == [sim.seed["client"]], "C4 web liệt kê khách trùng", repr(body.get("candidates")))
    check(not _new_clients(db, uid, before), "C4 web chưa tạo", repr(_new_clients(db, uid, before)))
    taps = len(sim.bot.taps)
    sim.bot.tap(uid, "clientadd:urg:dup:new")
    check(len(sim.bot.taps) - taps == 1, "C4 một chạm tạo mới", f"{len(sim.bot.taps) - taps} chạm")
    created = _new_clients(db, uid, before)
    check(len(created) == 1 and created[0].get("phone") == "0901234567", "C4 tạo mới sau khi chọn", repr(created))
    gap(gaps, sim.seed["client"] in str(question.get("markup")) or "Synthetic Client" in question["text"], "C4 bot liệt kê khách trùng",
        f"tin hỏi của bot không có dòng khách trùng mở được (web có candidates): {question['text'][:120]!r}")  # feat_clients.py:296
    finish(gaps)
    return result("C4", ["trùng số"], sim, start)


def C5(sim):
    """Edit the need of a pasted client: studio dropped, "thêm Hải Châu" ADDS the area (owner 25/10), matches follow at once."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    gaps = []
    cid = _saved_by_paste(sim, uid)
    status, before_matches = _api(sim, "GET", f"/api/client/{cid}/matches")
    check(status == 200 and before_matches.get("total") == 0, "C5 trước khi sửa: khu Sơn Trà chưa có căn hợp", repr(before_matches)[:200])
    for data in (f"client:{cid}:0:a:a", f"client:more:{cid}", f"client:edit:{cid}", f"client:editfield:{cid}:requirements"):
        sim.bot.tap(uid, data)
    sim.bot.text(uid, "không cần studio nữa, thêm Hải Châu")
    row = db.get_client(cid, broker_id=uid)
    check("Hải Châu" in (row.get("requirements_raw") or ""), "C5 nhu cầu ghi Hải Châu", repr(row))  # db/clients.py:get_client; plan §2.4 C5
    areas = {a for a in [row.get("district")] + list(row.get("accepted_areas") or []) if a}
    areas_text = " ".join(str(a) for a in areas)
    gap(gaps, "Sơn Trà" in areas_text and "Hải Châu" in areas_text, "C5 'thêm Hải Châu' = cộng khu: giữ Sơn Trà và thêm Hải Châu",
        f"đo được: khu sau khi sửa = {sorted(map(str, areas))}, district={row.get('district')!r}, accepted_areas={row.get('accepted_areas')!r} (quyết định 25/10: thêm = cộng khu)")
    check(row.get("accepted_bedrooms") == [2] and row.get("bedrooms") == 2.0, "C5 giữ 2PN, không có studio", repr(row))
    check(row.get("budget_max") == 13000000, "C5 giữ ngân sách", repr(row))
    status, after_matches = _api(sim, "GET", f"/api/client/{cid}/matches")
    check(status == 200 and after_matches.get("total") >= 1
          and "Hải Châu" in {i.get("district") for i in after_matches["items"]},
          "C5 danh sách căn hợp đổi theo ngay", repr(after_matches)[:300])  # db/listings.py:search_listings; plan §2.4 C5
    finish(gaps)
    return result("C5", ["sửa nhu cầu"], sim, start)


def C6(sim):
    """English client: bedrooms, USD converted, client language remembered for later sends."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    summary = _paste_summary(sim, uid, "English client, 2br near beach, budget 600 usd")
    check("2PN" in summary["text"] and "15,6tr" in summary["text"], "C6 tóm tắt", summary["text"][:300])
    sim.bot.tap(uid, "clients:pasteok")
    sim.bot.tap_label(uid, "➡️ Bỏ qua, tìm luôn")
    new = _new_clients(db, uid, before)
    check(len(new) == 1 and new[0].get("budget_max") == 15600000, "C6 USD", repr(new))  # db/clients.py:306; plan §2.4 C6
    check(new[0].get("bedrooms") == 2.0 and new[0].get("accepted_bedrooms") == [2], "C6 số phòng", repr(new[0]))
    gap(gaps, new[0].get("language") == "en", "C6 ngôn ngữ khách",
        f"khách không có trường ngôn ngữ để ghi tiếng Anh (cột có: {sorted(new[0])})")  # db/clients.py
    finish(gaps)
    return result("C6", ["khách tiếng Anh"], sim, start)


def C7(sim):
    """Cancel (asked first), vanish from Today, reopen."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    cid = _saved_by_paste(sim, uid)
    with sqlite3.connect(sim.db_path) as conn:
        conn.execute("UPDATE clients SET urgency='urgent', last_contact_at = last_contact_at - 5*86400 WHERE id=?", (cid,))
    status, today = _api(sim, "GET", "/api/today")
    check(status == 200 and cid in [f["id"] for f in today["followups"]], "C7 trước khi huỷ: khách nằm trong nhắc", repr(today["followups"]))
    _open_more(sim, uid, cid)
    sim.bot.tap(uid, f"client:delete:{cid}")
    asked = sim.bot.outbox[-1]
    check("Xóa khách" in asked["text"] and "Đã hủy" in asked["text"], "C7 hỏi lại khi huỷ", asked["text"][:200])
    expect_button(sim, "✅ Xóa luôn", "C7 nút xác nhận", start["messages"])
    check(db.get_client(cid, broker_id=uid).get("status") == "new", "C7 chưa huỷ khi chưa xác nhận", repr(db.get_client(cid, broker_id=uid)))
    sim.bot.tap(uid, f"client:delconfirm:{cid}")
    cancelled = db.get_client(cid, broker_id=uid)
    check(cancelled.get("status") == "cancelled", "C7 huỷ mềm", repr(cancelled))  # db/client_rules.py:cancel_client; plan §2.4 C7
    check(any("Đã huỷ" in t or "Đã hủy" in t for t in sim.bot.texts()[start["messages"]:]),
          "C7 soft cancel", "không thấy trạng thái huỷ thực tế")  # feat_clients.py:2168; plan §2.4 C7
    status, today = _api(sim, "GET", "/api/today")
    check(status == 200 and cid not in json.dumps(today), "C7 khách huỷ biến khỏi Hôm nay", repr(today)[:300])
    sim.bot.tap(uid, f"client:delconfirm:{cid}:reopen")
    row = db.get_client(cid, broker_id=uid)
    check(row.get("status") == "new", "C7 mở lại", repr(row))  # db/clients.py:get_client; plan §2.4 C7
    return result("C7", ["huỷ rồi mở lại"], sim, start)


def C8(sim):
    """Add a note to a client: few taps, visible in the bot card and in the app."""
    import db
    uid = sim.seed["broker_id"]
    cid = _saved_by_paste(sim, uid)
    start = counters(sim)
    sim.bot.tap(uid, f"client:{cid}:0:a:a")
    sim.bot.tap(uid, f"client:more:{cid}")
    sim.bot.tap(uid, f"client:note:{cid}")
    sim.bot.text(uid, "Synthetic note")
    row = db.get_client(cid, broker_id=uid)
    check("Synthetic note" in (row.get("notes") or ""), "C8 DB note", repr(row))  # db/clients.py:get_client; plan §2.4 C8
    check(any("Synthetic note" in t for t in sim.bot.texts()[start["messages"]:]), "C8 bot card", "card không hiển thị note")  # feat_clients.py:1120; plan §2.4 C8
    taps = len(sim.bot.taps) - start["taps"]
    check(taps <= 3, "C8 số chạm", f"{taps} chạm từ thẻ khách (kế hoạch <= 3)")
    status, body = _api(sim, "GET", f"/api/client/{cid}")
    check(status == 200 and "Synthetic note" in json.dumps(body, ensure_ascii=False), "C8 ghi chú hiện ở app", repr(body)[:300])
    return result("C8", ["ghi chú"], sim, start)


def C9(sim):
    """Paste a client with no criteria: saved, not matched, reminder with 'Sửa nhu cầu'."""
    import db
    uid = sim.seed["broker_id"]
    start = counters(sim)
    before = _ids(db, uid)
    gaps = []
    _paste_summary(sim, uid, "Khách C9 cần thuê")
    sim.bot.tap(uid, "clients:pasteok")
    sim.bot.tap(uid, _skip_callback(sim))
    new = _new_clients(db, uid, before)
    check(len(new) == 1, "C9 lưu khách chờ bổ sung", "không lưu khách theo quyết định 20/10")  # db/clients.py:306; plan §2.4 C9
    check(not new[0].get("bedrooms") and not new[0].get("district") and not new[0].get("budget_max"), "C9 không có tiêu chí", repr(new[0]))
    expect_button(sim, "✏️ Sửa nhu cầu", "C9 nhắc bổ sung", start["messages"])  # feat_clients.py:1559; plan §2.4 C9
    check(not any("Gợi ý tin" in t or "Chọn tin" in t for t in sim.bot.texts()[start["messages"]:]),
          "C9 không đề xuất", "đã đề xuất listing dù thiếu tiêu chí")  # feat_clients.py:1555; plan §2.4 C9
    status, matches = _api(sim, "GET", f"/api/client/{new[0]['id']}/matches")
    check(status == 200 and matches.get("total") == 0, "C9 không ghép căn nào", repr(matches)[:200])
    gap(gaps, any("chưa có tiêu chí" in t for t in sim.bot.texts()[start["messages"]:]), "C9 câu nhắc",
        "không có dòng 'Khách chưa có tiêu chí' (kế hoạch 2.4 C9)")  # feat_clients.py:1559
    finish(gaps)
    return result("C9", ["khách không tiêu chí"], sim, start)


def C10(sim):
    """Mini app: client -> 'Đã kí HĐ' asks about the commission once."""
    cid = sim.seed["client"]
    start = counters(sim)
    status, body = _api(sim, "PUT", f"/api/client/{cid}", {"fields": {"status": "contracted"}})
    check(status == 200, "C10 trạng thái", f"HTTP {status}: {body}")  # webapp/server.py:384; plan §2.4 C10
    check(body.get("client", {}).get("status") == "contracted" and body["client"].get("status_vi") == "Đã kí HĐ",
          "C10 DB", repr(body)[:300])  # webapp/api_clients_deals.py:302; plan §2.4 C10
    check(body.get("ask_commission") is True, "C10 hỏi hoa hồng", repr(body.get("ask_commission")))
    status, again = _api(sim, "PUT", f"/api/client/{cid}", {"fields": {"status": "contracted"}})
    check(status == 200 and again.get("ask_commission") is not True and not again.get("updated"),
          "C10 chỉ hỏi một lần", repr(again)[:200])
    deals = (V2 / "pages-forms.js").read_text(encoding="utf-8") + (V2 / "pages-more.js").read_text(encoding="utf-8")
    check(re.search(r"ask_commission", deals) is not None or "Ghi hoa hồng" in deals, "C10 màn hỏi hoa hồng", "app không xử lý ask_commission")
    return result("C10", ["Đã kí HĐ"], sim, start)


FUNCS = {f"C{i}": fn for i, fn in enumerate((C1, C2, C3, C4, C5, C6, C7, C8, C9, C10), 1)}


def run_one(sim, code):
    return FUNCS[code](sim)


def run(sim):
    return run_one(sim, "C1")
