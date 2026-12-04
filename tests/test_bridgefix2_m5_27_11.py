"""ACCEPTANCE BRIDGEFIX2 mục 5 (Khanh 27/11) — viết trước code, người code không sửa tệp này.

Câu hỏi (câu hỏi trường thiếu, hoặc thẻ tóm tắt) đã trả lời / xử lý bên Zalo hay WhatsApp thì tin tương ứng trên
Telegram đổi: bỏ các nút cũ, thay bằng ĐÚNG MỘT nút "Đã xử lý bên Zalo" ("bên WhatsApp" với WA — tên kênh lấy từ
nguồn, không viết cứng "Zalo"). Bấm nút đó: bot trả lời "Tin này đã được xử lý bên Zalo. Muốn sửa gì thì vào mini
app: <link>" kèm kết quả đã chọn; link: căn đã lưu mở chi tiết căn (startapp l_<hex12>), nháp mở Cần xem
(startapp cx_d_<hex12>, cùng cơ chế BRIDGELINK). Bấm không đổi dữ liệu nào.
Trả lời thẳng trên Telegram (Khanh chọn phương án b, 27/11): tin câu hỏi sửa thành "✓ <Trường>: <giá trị>", bỏ hết
nút. Hai đường dùng chung một hàm sửa tin, chỉ khác tham số nguồn.

Đã đo trên HEAD 982997a1 (thăm dò bằng bridgefix_driver): trả lời "1" bên Zalo cho câu "Căn này mấy phòng ngủ ạ?"
-> bot gửi "Đã nhận thông tin ✓" + câu kế tiếp, tin câu hỏi cũ trên Telegram KHÔNG bị sửa (còn đủ nút). Bấm thẳng
trên Telegram cũng vậy: listings.feat_listings.edit_value_cb không sửa tin câu hỏi (lỗi chung, đã báo điều phối).
Thẻ tóm tắt trả lời bên Zalo thì bị editMessageText thành "Ok anh, em lưu nháp rồi…" không nút nào.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from test_bridgefix2_27_11 import PHOTO_DIR, STORY_UID, _COMPLETE, _rid_photos, _rid_texts, _txt  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
BOT = "truenest_test_bot"
ZALO_BTN, WA_BTN = "Đã xử lý bên Zalo", "Đã xử lý bên WhatsApp"


@pytest.fixture
def broker_path(tmp_path, monkeypatch):
    from core import config
    import db
    from db import whatsapp as wam
    from db import zalo as zdb
    path = str(tmp_path / "bf2m5.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.delenv("BRIDGE_ZALO_STYLES", raising=False)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(STORY_UID, "cau_fix2", "Anh Cau Fix")
    db.update_broker(STORY_UID, pronoun="anh", phone="0905123456", display_name="Anh Fix")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(STORY_UID, "premium", days=0)
    from db import listing_defaults as _ld
    _ld.mark_onboarding(STORY_UID, "asked")   # DEFAULTS1: these tests are not about the first-save defaults question
    return path


def _story(path, photos, story, channel="zalo", bridge=True):
    from db import bridge as B
    if bridge:
        B.open_session(STORY_UID, channel)
    spec = {"broker": STORY_UID, "photos": photos, "channel": channel, "story": story,
            "patch": [["core.config", "BOT_USERNAME", BOT]]}
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridgefix_driver.py"), path, json.dumps(spec)],
                         capture_output=True, text=True, encoding="utf-8", timeout=240,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, (out.returncode, out.stderr[-3000:])
    return json.loads(line[-1][len("BRJSON "):])


def _markup(call):
    mk = (call.get("p") or {}).get("reply_markup")
    if isinstance(mk, str):
        try:
            mk = json.loads(mk)
        except ValueError:
            return None
    return mk if isinstance(mk, dict) else None


def _buttons(call):
    mk = _markup(call)
    return [b for row in (mk or {}).get("inline_keyboard", []) for b in row]


def _final_markup_of(res, mid):
    """Markup the Telegram message `mid` ends with (last send/edit touching it)."""
    last = None
    for c in res["calls"]:
        p = c.get("p") or {}
        if c["m"] == "sendMessage" and c.get("res_mid") == mid:
            last = c
        elif c["m"] in ("editMessageText", "editMessageReplyMarkup", "editMessageCaption") \
                and p.get("message_id") == mid:
            last = c
    return last


def _step(res, name, k=0):
    return [s for s in res["steps"] if s["step"] == name][k]


_ASK_STORY = [
    {"wait_card": 20}, {"quiet": 1.5},
    {"mark_sent": 1},
    {"answer": {"text": "1", "quote": "card", "src_ref": "R1"}},     # lưu nháp -> hỏi số phòng ngủ
    {"quiet": 3.0},
    {"mark_sent": 1},
    {"answer": {"text": "1", "quote": "last_options", "src_ref": "R2"}},   # chọn "Studio" bên Zalo
    {"quiet": 3.0},
]


def _ask_story(path, channel="zalo", extra=()):
    texts = _rid_texts()
    pa = _rid_photos(0, 2)
    return _story(path, pa, [{"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_A"}}]
                  + _ASK_STORY + list(extra), channel=channel)


def _bedrooms_row(res):
    rows = [r for r in res["relay"] if any(":bedrooms:" in str(o.get("data") or "") for o in r["options"])]
    assert rows, ("tiền đề: bot hỏi số phòng ngủ qua cầu", [r["text"][:40] for r in res["relay"]])
    return rows[0]


# ---------------------------------------------------------------- (a) câu hỏi trường thiếu trả lời bên Zalo
def test_5a_field_question_answered_on_zalo_gets_one_handled_button_on_telegram(broker_path):
    res = _ask_story(broker_path)
    row = _bedrooms_row(res)
    assert row.get("answered_at") is not None, "tiền đề: câu đã được trả lời bên Zalo"
    last = _final_markup_of(res, row["tg_message_id"])
    btns = _buttons(last) if last else []
    assert [b.get("text") for b in btns] == [ZALO_BTN], \
        ("tin câu hỏi trên Telegram phải còn đúng 1 nút 'Đã xử lý bên Zalo'",
         last and last["m"], [b.get("text") for b in btns])
    assert not any(str(b.get("callback_data") or "").startswith("editval:") for b in btns)


# ---------------------------------------------------------------- (c)(d) bấm nút: câu trả lời + link nháp, không đổi dữ liệu
def test_5c_tapping_the_handled_button_replies_with_result_and_draft_link(broker_path):
    res = _ask_story(broker_path, extra=[{"tap_text": ZALO_BTN}])
    row = _bedrooms_row(res)
    tap = _step(res, "tap_text")
    assert tap["found"], "không thấy nút 'Đã xử lý bên Zalo' để bấm"
    assert tap["mid"] == row["tg_message_id"], "nút nằm trên đúng tin câu hỏi đó"
    reply = "\n".join(tap["texts"])
    assert "Tin này đã được xử lý bên Zalo. Muốn sửa gì thì vào mini app:" in reply, reply
    listing_id = res["listings"][-1]["id"]
    assert res["listings"][-1]["status"] == "draft", "tiền đề: căn vẫn là nháp (còn thiếu số phòng tắm)"
    want = f"https://t.me/{BOT}?startapp=cx_d_{listing_id[3:]}"
    assert want in reply, ("nháp: link Cần xem cx_d_ của đúng nháp đó", want, reply)
    chosen = next(o["label"] for o in row["options"] if o["n"] == 1)
    assert chosen.strip() in reply, ("kèm kết quả đã chọn", chosen, reply)
    assert tap["before"] == tap["after"], "bấm nút không đổi dữ liệu căn"
    assert tap["relay_before"] == tap["relay_after"], "bấm nút trên Telegram không gửi thêm gì sang Zalo"


def test_5d_saved_card_handled_on_zalo_links_to_the_listing_detail(broker_path):
    texts = _rid_texts()
    pa = _rid_photos(0, 2)
    res = _story(broker_path, pa, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_A"}},
        {"wait_card": 20}, {"quiet": 1.5},
        {"fill": _COMPLETE},
        {"mark_sent": 1},
        {"answer": {"text": "1", "quote": "card", "src_ref": "R1"}},   # "Đúng rồi, lưu tin" -> Đã lưu ✅
        {"quiet": 3.0},
        {"tap_text": ZALO_BTN}])
    assert any(r["text"].startswith("Đã lưu ✅") for r in res["relay"]), [r["text"][:40] for r in res["relay"]]
    card = next(r for r in res["relay"]
                if any(str(o.get("data") or "").startswith("cfm:save:") for o in r["options"]))
    last = _final_markup_of(res, card["tg_message_id"])
    assert [b.get("text") for b in (_buttons(last) if last else [])] == [ZALO_BTN], \
        ("thẻ tóm tắt đã lưu bên Zalo: đúng 1 nút", last and _txt(last)[:60])
    tap = _step(res, "tap_text")
    assert tap["found"] and tap["mid"] == card["tg_message_id"]
    reply = "\n".join(tap["texts"])
    listing = res["listings"][-1]
    assert listing["status"] != "draft", "tiền đề: căn đã lưu"
    want = f"https://t.me/{BOT}?startapp=l_{listing['id'][3:]}"
    assert want in reply, ("căn đã lưu: link mở chi tiết căn đó", want, reply)
    assert "cx_d_" not in reply
    assert "lưu" in reply.lower(), ("kèm kết quả (đã lưu)", reply)
    assert tap["before"] == tap["after"], "bấm nút không đổi dữ liệu căn"


def test_5e_draft_card_handled_on_zalo_also_gets_the_button(broker_path):
    """Thẻ tóm tắt lưu nháp bên Zalo (còn thiếu trường): thẻ trên Telegram cũng còn đúng 1 nút, link nháp."""
    res = _ask_story(broker_path)
    card = next(r for r in res["relay"]
                if any(str(o.get("data") or "").startswith("cfm:save:") for o in r["options"]))
    last = _final_markup_of(res, card["tg_message_id"])
    assert [b.get("text") for b in (_buttons(last) if last else [])] == [ZALO_BTN], \
        ("thẻ đã xử lý bên Zalo", last and last["m"], last and _txt(last)[:60])


# ---------------------------------------------------------------- (f) tên kênh lấy từ nguồn
def test_5f_whatsapp_says_whatsapp(broker_path):
    res = _ask_story(broker_path, channel="whatsapp", extra=[{"tap_text": WA_BTN}])
    row = _bedrooms_row(res)
    last = _final_markup_of(res, row["tg_message_id"])
    labels = [b.get("text") for b in (_buttons(last) if last else [])]
    assert labels == [WA_BTN], labels
    reply = "\n".join(_step(res, "tap_text")["texts"])
    assert "Tin này đã được xử lý bên WhatsApp." in reply and "Zalo" not in reply, reply


# ---------------------------------------------------------------- (b) trả lời thẳng trên Telegram (Khanh chọn b, 27/11)
# Tin câu hỏi sửa thành "✓ <Trường>: <giá trị>", bỏ hết nút; không có nút "Đã xử lý bên …".
def test_5b_answer_tapped_on_telegram_is_not_labelled_as_bridge(broker_path):
    texts = _rid_texts()
    pa = _rid_photos(0, 2)
    res = _story(broker_path, pa, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_A"}},
        {"wait_card": 20}, {"quiet": 1.5},
        {"mark_sent": 1},
        {"answer": {"text": "1", "quote": "card", "src_ref": "R1"}},
        {"quiet": 3.0},
        {"tap_relay": 1},                      # chọn "Studio" bằng nút trên Telegram
        {"quiet": 2.0}])
    assert _step(res, "tap_relay").get("tapped"), "tiền đề: bấm được nút câu số phòng ngủ trên Telegram"
    i = next(k for k, c in enumerate(res["calls"]) if c["m"] == "_step" and c["p"]["step"] == "tap_relay")
    after = res["calls"][i:]
    assert not any(b.get("text", "").startswith("Đã xử lý bên") for c in after for b in _buttons(c)), \
        "trả lời trên Telegram thì không có nút 'Đã xử lý bên …'"
    from db import listing_rules
    row = _bedrooms_row(res)
    assert _step(res, "tap_relay")["mid"] == row["tg_message_id"]
    last = _final_markup_of(res, row["tg_message_id"])
    assert last is not None and last["m"] in ("editMessageText", "editMessageCaption"), \
        ("tin câu hỏi trên Telegram phải được sửa", last and last["m"])
    want = f"✓ {listing_rules.listing_field_label('bedrooms')}: " + \
        next(o["label"] for o in row["options"] if o["n"] == 1).strip()
    assert _txt(last).strip() == want, ("sửa thành '✓ <Trường>: <giá trị>'", want, _txt(last))
    assert _buttons(last) == [], ("bỏ hết nút", [b.get("text") for b in _buttons(last)])


def test_5b2_grouped_question_keeps_the_unanswered_part(broker_path):
    """Không có cầu, bot gộp câu ngắn vào một tin ("Nội thất…?" + "Ngày nào căn trống?"). Bấm "Đầy đủ" thì bot
    sửa tin còn câu ngày trống + nút "Trống ngay"; tin đó không được bị ghi đè thành "✓ Nội thất: Đầy đủ" mất câu
    còn lại (đo trên bản sửa đầu tiên 27/11: mất)."""
    texts = _rid_texts()
    pa = _rid_photos(0, 2)
    res = _story(broker_path, pa, [
        {"tg_text": texts[1]}, {"tg_photo": 1}, {"tg_photo": 2}, {"sleep": 8},
        {"fill": {k: v for k, v in _COMPLETE.items() if k not in ("furnishing", "available_from")}},
        {"tap_text": "✅ Đúng rồi, lưu tin"}, {"sleep": 3},
        {"tap_text": "Đầy đủ"}, {"sleep": 3}], bridge=False)
    tap = _step(res, "tap_text", 1)
    assert tap["found"], "tiền đề: câu nội thất có nút 'Đầy đủ'"
    asked = [c for c in res["calls"] if c["m"] == "sendMessage" and c.get("res_mid") == tap["mid"]]
    assert asked and ":available_from:" in json.dumps(asked[0]["p"].get("reply_markup")), \
        "tiền đề: tin đó gộp cả câu ngày trống"
    last = _final_markup_of(res, tap["mid"])
    datas = [str(b.get("callback_data") or "") for b in _buttons(last)]
    assert any(":available_from:" in d for d in datas), \
        ("câu ngày trống chưa trả lời vẫn phải còn trên tin", _txt(last)[:80], datas)


# ---------------------------------------------------------------- (g) BTNLOCK: nút cũ bấm lại không đổi dữ liệu
def test_5g_old_option_button_tapped_after_zalo_answer_changes_nothing(broker_path):
    res = _ask_story(broker_path, extra=[{"tap_data": {"field": "bedrooms", "n": 2}}])
    tap = _step(res, "tap_data")
    assert ":bedrooms:" in tap["tapped"], tap
    assert tap["before"] == tap["after"], ("nút cũ không được ghi đè câu đã trả lời bên Zalo", tap["texts"])
