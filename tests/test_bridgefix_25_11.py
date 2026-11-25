"""ACCEPTANCE BRIDGEFIX (docs/design/bridgefix-2026-11-25.md, F1-F10 + F2b) — viết trước code, Codex không sửa.

Khanh 25/11: trên Zalo/WA chỉ còn thẻ tóm tắt, câu hỏi trường thiếu, Lưu; mọi tin trích tin gốc;
ảnh tới sau chữ tự ghép (đúng 1 bài mở ≤ 10 phút), không chắc thì vào Cần xem + 1 tin báo.

HỢP ĐỒNG TÊN (đặc tả định tên thì dùng đúng; chỗ đặc tả chưa định tên thì test này chọn — người code
làm theo đúng các tên dưới đây):
- intake/bridge_relay.py
  * ``relay_as(kind)``                      context manager (ContextVar). kind ∈ card, ask_field, saved,
                                            photo_merged, review_sent, text_wait, dup_review.            [đặc tả]
  * ``BRIDGE_OPTION_PREFIXES``              tuple/set tiền tố callback_data được chép; gồm "cfm:save:"
                                            và "editval:" (nút của _ask_missing); không gồm "paste:",
                                            "menu:", "notify:", "cfm:edit:", "cfm:add_hl:".   [đặc tả + chọn]
  * ``DUP_REVIEW_TEXT``                     hằng câu dup_review (K3; bỏ DUP_WAIT_TEXT).    [chọn]
  * ``build_bridge_text(html_text, options) -> (text, styles)``  bộ dựng chữ F8 duy nhất cho Zalo + WA.
                                            Nhận chữ HTML của bot (parse_mode HTML) — tự bóc thẻ và đổi
                                            <b>/<i>/<u>/<s> thành styles — và lựa chọn đã lọc
                                            [{n, label, data}]. Trả chữ NFC + styles [[start, len, st]]
                                            offset UTF-16. Luôn tính styles; cờ chỉ quyết có lưu/gửi. [chọn]
  * ``wa_format(text, styles) -> str``      đoạn b → *…*, i → _…_, bỏ màu/cỡ.               [chọn]
  * Cờ ``BRIDGE_ZALO_STYLES=1`` (env, đọc lúc ghi hàng): bật → ``styles_json`` có JSON; tắt → NULL.
- db/bridge.py
  * cột mới bridge_relay_out: ``quote_ref TEXT``, ``styles_json TEXT``.             [đặc tả]
  * bảng ``bridge_source(broker_id, channel, tg_message_id, src_ref, created_at)``.  [đặc tả]
  * ``add_source(broker_id, channel, tg_message_id, src_ref, *, now=None, path=None)`` ghi một tin tới
    (bài forward hoặc câu trả lời; tg_message_id có thể NULL).                     [chọn]
  * cột ``text`` của bridge_relay_out = chữ CUỐI CÙNG đã dựng (build_bridge_text, đã có khối
    "Gõ số để chọn:"); core.js gửi nguyên ``row.text``, KHÔNG nối thêm "\\n{n}. nhãn".  [chọn]
  * hàng ghi từ editMessageReplyMarkup (F4) có ``sent_at`` khác NULL ngay lúc ghi.
- bridge_save.py
  * ``forward_to_bot(telegram_id, text, photo_datas, channel, src_ref=None)``  → payload outbox có "src_ref".
  * ``answer_to_bot(telegram_id, text, channel, quote_ids=None, src_ref=None)`` → payload có "src_ref";
    kết quả nhắc có "why"; nhắc ≥2 câu trên Zalo khi không dựng được quote → ``quote="self_unavailable"``.
- intake/feat_bridge.handle_bridge_forward / handle_bridge_answer ghi bridge_source (câu trả lời chữ:
  tg_message_id = id tin giả; số → NULL).
- F7/F10: "bài mở ≤ 10 phút" xét theo mốc thời gian trong DB (created_at/updated_at của paste_drafts,
  paste_photo_holds, tg_listings) để test làm già được (bước "age" của tests/bridgefix_driver.py).
- F10 ba mức: hằng BRIDGE_JOIN_SURE_S=600, BRIDGE_JOIN_SUGGEST_S=600 (Khanh chốt 25/11: gợi ý chỉ trong 10 phút) ở intake/bridge_relay HOẶC intake/feat_bridge
  (đặc tả không định chỗ). join_ask: hàng relay 2 lựa chọn [1 Có, 2 Không], quote_ref = src_ref tin gốc bài gợi ý;
  trả lời đi qua answer_to_bot kind='callback'. Không ghim group/kind/suggested_listing_id.
- K1: ``intake/feat_bridge.text_wait_review_job(ctx)`` (job_queue, nhịp <= 1 phút; driver gọi thẳng) gửi
  tin báo Cần xem (chữ) đúng 1 lần cho nháp chữ từ cầu đã có text_wait, chưa ảnh, quá 10 phút.  [chọn]
- Câu tin báo: ``Đã ghép {N} ảnh vào bài {tiêu đề}.``; Cần xem: đúng câu vi trong F10; lưu: ``Đã lưu ✅ {tiêu đề}``.
- Zalo (core.js): ``deps.send(z, text, quote, styles)``; row có ``quote_ref`` (chuỗi JSON) và ``styles_json``
  (chuỗi JSON hoặc null) — xem tests/test_bridgefix_zalo_25_11.js.
Mục Cần xem: chỉ ghim "có mặt trong review_queue.list_items, nguồn Zalo, đủ số ảnh" (điều phối 25/11),
không ghim nhóm/kind/suggested_listing_id. Dòng F10 "Chữ tới, không có ảnh nào" chờ K1 — không ghim.
"""
import asyncio
import json
import logging
import os
import shutil
import subprocess
import sys
import time
import types
import unicodedata
from contextlib import closing
from pathlib import Path

import pytest

import db
import bridge_save
from core import config
from db import bridge as B
from db import whatsapp as wam
from db import zalo as zdb

ROOT = Path(__file__).resolve().parent.parent
UID = 7_250_011
PHOTO_DIR = Path(os.environ.get("E2E_RID_PHOTOS", r"D:\TrueNest\TrueNestAssistant\photos"))
FORBIDDEN = ("bấm", "Bấm", "👆", "👇", "http", "Trang chính", "mini app", "web app", "Telegram")
ALLOWED_PREFIXES = ("cfm:save:", "editval:")
_COMPLETE = {"property_type": "apartment", "district": "Sơn Trà", "bedrooms": 1,
             "bathrooms": 1, "furnishing": "full", "available_from": "2026-12-01",
             "min_lease_months": 6, "deposit_months": 1, "pet_policy": "ask",
             "price_vnd": 15_000_000, "primary_phone": "0905123456"}
TEXT_WAIT_JOB = "text_wait_review_job"   # K1: async def text_wait_review_job(ctx) trong intake/feat_bridge.py
REVIEW_PHOTO = "Em chưa chắc {n} ảnh này thuộc bài nào, đã đưa vào mục Cần xem trong TrueNest để anh/chị ghép."
REVIEW_TEXT = "Em chưa chắc tin này đi với ảnh nào, đã đưa vào mục Cần xem trong TrueNest để anh/chị ghép."
TEXT_WAIT = "Đã nhận tin, anh/chị gửi ảnh trong 10 phút nhé."
DUP_REVIEW = ("Tin này giống một căn đã có, em đã đưa vào mục Cần xem trong TrueNest để anh/chị "
              "chọn giữ hay cập nhật.")
F2B_REMIND = "Câu này đang chờ anh/chị trả lời — trả lời vào đây giúp em nhé."


# ====================================================================== chung
@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "bridgefix.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.delenv("BRIDGE_ZALO_STYLES", raising=False)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_fix", "Anh Cau Fix")
    db.update_broker(UID, pronoun="anh", phone="0905123456", display_name="Anh Fix")
    B.open_session(UID, "zalo")
    return UID


def _sql(query, args=()):
    with closing(db.core.connect()) as c:
        cur = c.execute(query, args)
        c.commit()
        if not cur.description:
            return []
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


def _rows(channel="zalo"):
    out = _sql("SELECT * FROM bridge_relay_out WHERE broker_id=? AND channel=? ORDER BY id",
               (UID, channel))
    for r in out:
        r["options"] = json.loads(r.get("options_json") or "[]")
    return out


def _need(mod, name, fid):
    obj = getattr(mod, name, None)
    if obj is None:
        pytest.fail(f"{fid}: thiếu {mod.__name__}.{name} (tính năng chưa có)")
    return obj


def _cols_or_fail(*names):
    cols = {r["name"] for r in _sql("PRAGMA table_info(bridge_relay_out)")}
    missing = [n for n in names if n not in cols]
    if missing:
        pytest.fail(f"bridge_relay_out thiếu cột {missing}")


def _opts(k, tag):
    return [{"n": i, "label": f"{tag} chọn {i}", "data": f"{tag}:{i}"} for i in range(1, k + 1)]


def _add(text, k, mid, tag, channel="zalo"):
    assert B.add_relay(UID, channel, text, _opts(k, tag), mid)
    return _sql("SELECT id FROM bridge_relay_out WHERE broker_id=? AND channel=? AND tg_message_id=?"
                " ORDER BY id DESC LIMIT 1", (UID, channel, mid))[0]["id"]


def _answers():
    return [json.loads(r["payload"]) for r in _sql(
        "SELECT payload FROM outbox_notifications WHERE ntype='bridge_answer' ORDER BY id")]


def _reminders(channel="zalo"):
    return [r for r in _rows(channel) if r["tg_message_id"] is None and not r["options"]]


# --------------------------------------------------------------- RelayRequest giả mạng
class _Deleg:
    def __init__(self):
        self.calls = []
        self.mid = 600
        self.read_timeout = 5

    async def initialize(self):
        pass

    async def shutdown(self):
        pass

    async def do_request(self, url, method, request_data=None, **kw):
        self.calls.append(url.rsplit("/", 1)[-1])
        self.mid += 1
        mid = (request_data.parameters.get("message_id") if request_data else None) or self.mid
        return 200, json.dumps({"ok": True, "result": {"message_id": mid}}).encode()


def _rd(params):
    from telegram.request import RequestData
    from telegram.request._requestparameter import RequestParameter
    return RequestData([RequestParameter.from_input(k, v) for k, v in params.items()])


def _relay():
    from intake import bridge_relay
    d = _Deleg()
    return bridge_relay.RelayRequest(d), d


def _call(rr, endpoint, params, kind=None):
    from intake import bridge_relay
    url = f"https://api.telegram.org/bot1:x/{endpoint}"

    async def go():
        if kind is None:
            return await rr.do_request(url, "POST", request_data=_rd(params))
        relay_as = _need(bridge_relay, "relay_as", "F1")
        with relay_as(kind):
            return await rr.do_request(url, "POST", request_data=_rd(params))
    return asyncio.run(go())


def _kb(*buttons):
    return {"inline_keyboard": [[b] for b in buttons]}


def _cb(text, data):
    return {"text": text, "callback_data": data}


# ====================================================================== F1
def test_f1_unmarked_message_is_not_mirrored_even_with_open_session(broker):
    rr, d = _relay()
    _call(rr, "sendMessage", {"chat_id": UID, "text": "Nhắc việc hằng ngày",
                              "reply_markup": _kb(_cb("Tắt", "notify:off:x"))})
    _call(rr, "sendMessage", {"chat_id": UID, "text": "Ghép ảnh vào bài nào?",
                              "reply_markup": _kb(_cb("Bài A", "paste:pick:pd:1:ph:2"))})
    assert d.calls == ["sendMessage", "sendMessage"], "tin vẫn gửi trên Telegram"
    assert _rows() == [], "F1: tin không đánh dấu relay_as không được ghi hàng cầu"


def test_f1_marked_card_keeps_only_allowed_options_numbered_from_1(broker):
    from intake import bridge_relay
    prefixes = tuple(_need(bridge_relay, "BRIDGE_OPTION_PREFIXES", "F1"))
    assert "cfm:save:" in prefixes and "editval:" in prefixes
    for bad in ("paste:", "menu:", "notify:", "cfm:edit:", "cfm:add_hl:"):
        assert not any(bad.startswith(p) or p.startswith(bad) for p in prefixes), bad
    _add("Câu khác đang mở", 3, 5, "other")                  # một câu mở khác: không dời số
    rr, _ = _relay()
    _call(rr, "sendMessage", {"chat_id": UID, "text": "Em tóm tắt lại tin này nhé:", "reply_markup": {
        "inline_keyboard": [
            [_cb("✅ Đúng rồi, lưu tin", "cfm:save:tg:1")],
            [_cb("✨ Thêm điểm nổi bật", "cfm:add_hl:tg:1")],
            [{"text": "Xem trong web app", "web_app": {"url": "https://x.example/v2"}}],
            [{"text": "Mở link", "url": "https://x.example/a"}],
            [_cb("☰ Trang chính", "menu:home")],
            [_cb("1. Căn hộ 1PN", "editval:tg:1:bedrooms:1:0:s:a:i")]]}}, kind="card")
    row = _rows()[-1]
    assert [o["n"] for o in row["options"]] == [1, 2], row["options"]
    assert [o["data"] for o in row["options"]] == ["cfm:save:tg:1", "editval:tg:1:bedrooms:1:0:s:a:i"]
    assert row["options"][1]["label"] == "Căn hộ 1PN", "nhãn có sẵn số đầu bỏ phần số"
    assert "http" not in row["text"] and "web app" not in row["text"] and "Trang chính" not in row["text"]
    assert "1. 1." not in row["text"]


def test_f1_numbering_restarts_at_1_in_every_message(broker):
    a = _add("Thẻ tóm tắt căn 2PN", 3, 6, "card")
    b = _add("Câu hỏi trường thiếu", 4, 7, "ask")
    ns = lambda rid: [o["n"] for o in json.loads(_sql(
        "SELECT options_json FROM bridge_relay_out WHERE id=?", (rid,))[0]["options_json"])]
    assert ns(a) == [1, 2, 3]
    assert ns(b) == [1, 2, 3, 4], "F1: bỏ đánh số nối tiếp R3, mỗi tin đánh lại từ 1"


def test_k3_dup_review_text_constant():
    from intake import bridge_relay
    text = _need(bridge_relay, "DUP_REVIEW_TEXT", "K3")
    assert text == DUP_REVIEW
    assert "Telegram" not in text
    assert getattr(bridge_relay, "DUP_WAIT_TEXT", None) is None, "K3: bỏ dup_wait"


# ====================================================================== F2 / F2b quote_ref
def _add_source(mid, ref, now=None):
    add_source = _need(B, "add_source", "F2")
    add_source(UID, "zalo", mid, ref, now=now)


def test_f2_quote_ref_order_reply_to_then_edit_then_newest_source(broker, caplog):
    _cols_or_fail("quote_ref")
    t = time.time()
    _add_source(500, '{"msgId":"SRC_A"}', now=t - 30)
    _add_source(501, '{"msgId":"SRC_B"}', now=t - 20)
    rr, _ = _relay()
    with caplog.at_level(logging.DEBUG):
        # 1. reply_to_message_id trỏ tin gốc -> src_ref của tin đó (không phải mới nhất)
        _call(rr, "sendMessage", {"chat_id": UID, "text": "Thẻ A", "reply_to_message_id": 500,
                                  "reply_markup": _kb(_cb("Lưu", "cfm:save:tg:a"))}, kind="card")
        # 1b. reply_parameters.message_id cũng vậy
        _call(rr, "sendMessage", {"chat_id": UID, "text": "Thẻ A2", "reply_parameters": {"message_id": 500},
                                  "reply_markup": _kb(_cb("Lưu", "cfm:save:tg:a2"))}, kind="card")
        first = _rows()[0]
        # 2. sửa tin cùng tg_message_id, không có tin tới mới hơn -> kế thừa
        _call(rr, "editMessageText", {"chat_id": UID, "message_id": first["tg_message_id"],
                                      "text": "Thẻ A sửa", "reply_markup": _kb(_cb("Lưu", "cfm:save:tg:a"))},
              kind="card")
        # 3. còn lại -> src_ref mới nhất
        _call(rr, "sendMessage", {"chat_id": UID, "text": "Câu hỏi giá",
                                  "reply_markup": _kb(_cb("12tr", "editval:tg:a:price_vnd:12000000:0:s:a:i"))},
              kind="ask_field")
    rows = _rows()
    assert [r["quote_ref"] for r in rows] == [
        '{"msgId":"SRC_A"}', '{"msgId":"SRC_A"}', '{"msgId":"SRC_A"}', '{"msgId":"SRC_B"}'], rows
    logs = "\n".join(r.getMessage() for r in caplog.records)
    assert "SRC_A" not in logs and "SRC_B" not in logs, "quote_ref không bao giờ ghi log"


def test_f2b_newer_incoming_answer_wins_over_edit_inheritance(broker):
    _cols_or_fail("quote_ref")
    t = time.time()
    _add_source(500, "SRC_POST", now=t - 60)
    rr, _ = _relay()
    _call(rr, "sendMessage", {"chat_id": UID, "text": "Thẻ", "reply_to_message_id": 500,
                              "reply_markup": _kb(_cb("Lưu", "cfm:save:tg:a"))}, kind="card")
    card = _rows()[-1]
    _add_source(None, "SRC_ANS", now=time.time() + 1)            # môi giới vừa trả lời (số)
    _call(rr, "editMessageText", {"chat_id": UID, "message_id": card["tg_message_id"], "text": "Thẻ (giá 12tr)",
                                  "reply_markup": _kb(_cb("Lưu", "cfm:save:tg:a"))}, kind="card")
    assert _rows()[-1]["quote_ref"] == "SRC_ANS", "F2b: thẻ sửa sau câu trả lời trích câu trả lời"


def test_f2_forward_to_bot_carries_src_ref(broker):
    import inspect
    assert "src_ref" in inspect.signature(bridge_save.forward_to_bot).parameters, "F2: forward_to_bot(src_ref=)"
    r = bridge_save.forward_to_bot(UID, "Cho thuê căn 2PN Sơn Trà 12tr", [], "zalo", src_ref='{"msgId":"Q"}')
    assert r["ok"]
    payload = json.loads(_sql("SELECT payload FROM outbox_notifications WHERE ntype='bridge_forward'")[-1]["payload"])
    assert payload.get("src_ref") == '{"msgId":"Q"}'
    cli = (ROOT / "zalo_bridge" / "save_cli.py").read_text(encoding="utf-8")
    assert "src_ref" in cli, "save_cli chuyển src_ref xuống forward_to_bot/answer_to_bot"


def _fake_ctx():
    from telegram import Bot
    q = asyncio.Queue()
    return types.SimpleNamespace(bot=Bot("123456:BRIDGEFIX"), application=types.SimpleNamespace(update_queue=q)), q


def test_f2b_answer_src_ref_is_recorded_as_incoming_message(broker):
    from intake import feat_bridge
    try:
        r = bridge_save.answer_to_bot(UID, "cọc 2 tháng", "zalo", src_ref='{"msgId":"ANS1"}')
    except TypeError:
        pytest.fail("F2b: answer_to_bot chưa nhận src_ref=")
    assert r["ok"] and r["kind"] == "text"
    payload = _answers()[-1]
    assert payload.get("src_ref") == '{"msgId":"ANS1"}'
    ctx, q = _fake_ctx()
    asyncio.run(feat_bridge.handle_bridge_answer(ctx, payload))
    upd = q.get_nowait()
    src = _sql("SELECT * FROM bridge_source WHERE broker_id=?", (UID,))
    assert [(s["src_ref"], s["tg_message_id"]) for s in src] == [('{"msgId":"ANS1"}', upd.message.message_id)]


# ====================================================================== F3 ghép câu trả lời
def _ans(text, quote_ids=None, channel="zalo"):
    if quote_ids is None:
        return bridge_save.answer_to_bot(UID, text, channel)
    return bridge_save.answer_to_bot(UID, text, channel, quote_ids=quote_ids)


def test_f3_quote_of_an_old_version_uses_the_newest_version(broker):
    a = _add("Thẻ", 3, 6, "card")
    B.mark_relay_sent(a, ext_msg_id="7001")
    a2 = _add("Thẻ sửa", 2, 6, "card2")                          # bot sửa thẻ, lựa chọn mới
    B.mark_relay_sent(a2, ext_msg_id="7002")
    r = _ans("2", ["7001"])
    assert r["kind"] == "callback" and _answers()[-1]["data"] == "card2:2", r
    r = _ans("3", ["7001"])
    assert r["kind"] == "remind" and r.get("why") == "number_not_in_quoted", r
    rem = _reminders()[-1]["text"]
    assert "card2 chọn 1" in rem and "card2 chọn 2" in rem, "nhắc kèm lựa chọn của câu được trích"


def test_f3_quoted_closed_question(broker):
    a = _add("Thẻ", 3, 6, "card")
    B.mark_relay_sent(a, ext_msg_id="7001")
    assert B.add_relay(UID, "zalo", "Thẻ đã lưu", [], 6)        # bản mới nhất không còn lựa chọn
    n = len(_answers())
    r = _ans("1", ["7001"])
    assert r["kind"] == "remind" and r.get("why") == "quoted_closed", r
    assert _reminders()[-1]["text"] == "Câu hỏi đó đã xong rồi ạ."
    assert len(_answers()) == n


def test_f3_unquoted_number_with_two_open_questions_needs_quote_whatsapp(broker):
    B.open_session(UID, "whatsapp")
    a = _add("Thẻ 2PN", 3, 6, "card", channel="whatsapp")
    b = _add("Câu hỏi giá", 2, 7, "ask", channel="whatsapp")
    B.mark_relay_sent(a, ext_msg_id="wamid.A")
    B.mark_relay_sent(b, ext_msg_id="wamid.B")
    r = _ans("1", channel="whatsapp")
    assert r["kind"] == "remind" and r.get("why") == "need_quote", r
    assert _answers() == [], "không đoán câu nào"
    _cols_or_fail("quote_ref")
    rem = _reminders("whatsapp")
    assert len(rem) == 2, "F2b: mỗi câu chờ một tin nhắc"
    assert all(x["text"] == F2B_REMIND for x in rem)
    assert {x["quote_ref"] for x in rem} == {"wamid.A", "wamid.B"}, "mỗi tin nhắc trích chính câu hỏi"


def test_f3_need_quote_on_zalo_quotes_each_question_or_falls_back(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    b = _add("Câu hỏi giá", 2, 7, "ask")
    B.mark_relay_sent(a, ext_msg_id="7001")
    B.mark_relay_sent(b, ext_msg_id="7002")
    r = _ans("2")
    assert r["kind"] == "remind" and r.get("why") == "need_quote", r
    rem = _reminders()
    if r.get("quote") == "self_unavailable":
        assert len(rem) == 1 and "Thẻ 2PN" in rem[0]["text"] and "Câu hỏi giá" in rem[0]["text"]
    else:
        _cols_or_fail("quote_ref")
        assert len(rem) == 2 and all(x["quote_ref"] for x in rem), rem


def test_f3_single_open_question_rules(broker):
    assert _ans("3")["kind"] == "text", "0 câu mở -> text"
    _add("Thẻ", 2, 6, "card")
    r = _ans("5")
    assert r["kind"] == "remind" and r.get("why") == "number_not_in_quoted", r
    assert "card chọn 1" in _reminders()[-1]["text"]
    r = _ans("2")
    assert r["kind"] == "callback" and "why" not in r and _answers()[-1]["data"] == "card:2"


def test_f3_unmatched_quote_behaves_as_unquoted(broker):
    _add("Thẻ", 2, 6, "card")
    r = _ans("1", ["không-có"])
    assert r["kind"] == "callback" and r["quote"] == "unmatched"


def test_f3_quoted_text_answer_targets_quoted_question(broker):
    a = _add("Thẻ", 2, 6, "card")
    _add("Câu khác", 2, 7, "ask")
    B.mark_relay_sent(a, ext_msg_id="7001")
    r = _ans("cọc 2 tháng", ["7001"])
    assert r["kind"] == "text" and _answers()[-1]["tg_message_id"] == 6


# ====================================================================== F4
def test_f4_reply_markup_edit_writes_a_sent_replacement_row(broker):
    rr, _ = _relay()
    _call(rr, "sendMessage", {"chat_id": UID, "text": "Câu hỏi nội thất", "reply_markup": _kb(
        _cb("Đầy đủ", "editval:tg:a:furnishing:full:0:s:a:i"),
        _cb("Cơ bản", "editval:tg:a:furnishing:basic:0:s:a:i"))}, kind="ask_field")
    old = _rows()[-1]
    assert len(old["options"]) == 2
    _call(rr, "editMessageReplyMarkup", {"chat_id": UID, "message_id": old["tg_message_id"],
                                         "reply_markup": {"inline_keyboard": []}})
    rows = _rows()
    assert len(rows) == 2, "F4: editMessageReplyMarkup ghi hàng thay"
    new = rows[-1]
    assert new["text"] == old["text"] and new["options"] == [] and new["sent_at"] is not None
    assert all(p["id"] != new["id"] for p in B.pending_relays("zalo")), "không gửi sang Zalo"
    assert B.open_relays(UID, "zalo") == []
    assert _ans("2")["kind"] == "text", "số cũ không thành callback chết"
    assert _answers()[-1]["kind"] == "text"


# ====================================================================== F5
def test_f5_quoted_text_answer_becomes_reply_to_bot_message():
    from intake import feat_bridge
    ctx, q = _fake_ctx()
    asyncio.run(feat_bridge.handle_bridge_answer(ctx, {
        "broker_id": UID, "channel": "zalo", "kind": "text", "text": "cọc 2 tháng", "tg_message_id": 6}))
    msg = q.get_nowait().message
    rep = msg.reply_to_message
    assert rep is not None, "F5: thiếu reply_to_message"
    assert rep.message_id == 6 and rep.from_user and rep.from_user.is_bot is True
    assert rep.chat.id == UID
    asyncio.run(feat_bridge.handle_bridge_answer(ctx, {
        "broker_id": UID, "channel": "zalo", "kind": "text", "text": "x", "tg_message_id": None}))
    assert q.get_nowait().message.reply_to_message is None


# ====================================================================== F6
def test_f6_fake_callback_is_answered_locally(broker):
    rr, d = _relay()
    res = _call(rr, "answerCallbackQuery", {"callback_query_id": "bridge:zalo:123"})
    assert d.calls == [], "F6: không gọi Telegram cho callback giả"
    assert res == (200, b'{"ok":true,"result":true}')
    _call(rr, "answerCallbackQuery", {"callback_query_id": "4567"})
    assert d.calls == ["answerCallbackQuery"]


# ====================================================================== F8
def _u16(s):
    return len(s.encode("utf-16-le")) // 2


def _slice16(s, start, length):
    b = s.encode("utf-16-le")
    return b[2 * start:2 * (start + length)].decode("utf-16-le")


def _node_len(s):
    node = shutil.which("node")
    if not node:
        return _u16(s)
    out = subprocess.run([node, "-e", "let d='';process.stdin.setEncoding('utf8');"
                          "process.stdin.on('data',c=>d+=c).on('end',()=>"
                          "console.log(Buffer.from(d,'utf16le').length/2, d.length))"],
                         input=s.encode("utf-8"), capture_output=True, timeout=30)
    a, b = map(int, out.stdout.split())
    assert a == b
    return a


def test_f8_styles_offsets_are_utf16_on_nfc_text():
    from intake import bridge_relay
    build = _need(bridge_relay, "build_bridge_text", "F8")
    nfd = unicodedata.normalize("NFD", "Căn hộ 1️⃣ 🏠 Sơn Trà")
    html = (f"<b>{nfd}</b>\n🏠 Loại: Căn 2PN\n💰 Giá: 12tr/tháng\n📍 Khu vực: Sơn Trà 🌊\n"
            "Phần <i>nghiêng</i> và <u>gạch</u> <s>bỏ</s>\n⚠️ còn thiếu diện tích")
    opts = [{"n": 1, "label": "Lưu tin", "data": "cfm:save:tg:1"},
            {"n": 2, "label": "Căn hộ 🏠", "data": "editval:tg:1:x:1:0:s:a:i"}]
    text, styles = build(html, opts)
    assert text == unicodedata.normalize("NFC", text), "chữ ra là NFC"
    assert "<b>" not in text and "<i>" not in text
    got = {(st, _slice16(text, s, n)) for s, n, st in styles}
    first = text.split("\n")[0]
    assert ("b", first) in got and first == unicodedata.normalize("NFC", "Căn hộ 1️⃣ 🏠 Sơn Trà")
    assert ("b", "Căn 2PN") in got, "giá trị sau 'Nhãn: ' đậm"
    assert ("b", "💰 Giá: 12tr/tháng") in got, "dòng giá đậm cả dòng"
    assert ("b", "Sơn Trà 🌊") in got
    assert ("i", "nghiêng") in got and ("u", "gạch") in got and ("s", "bỏ") in got
    assert ("f_13", "Gõ số để chọn:") in got and ("i", "Gõ số để chọn:") in got
    assert ("b", "1.") in got and ("b", "2.") in got
    assert "Gõ số để chọn:\n1. Lưu tin\n2. Căn hộ 🏠" in text
    assert any(st == "c_db342e" for _, _, st in styles), "'còn thiếu' màu"
    assert len({st for _, _, st in styles if st.startswith("c_")}) <= 2
    for s, n, _ in styles:
        assert 0 <= s and s + n <= _u16(text)
    assert _node_len(text) == _u16(text), "đếm UTF-16 khớp JS"


def test_f8_saved_line_is_green():
    from intake import bridge_relay
    build = _need(bridge_relay, "build_bridge_text", "F8")
    text, styles = build("Đã lưu ✅ Căn 2PN Sơn Trà", [])
    assert any(st == "c_15a85f" and _slice16(text, s, n).startswith("Đã lưu ✅") for s, n, st in styles)


def test_f8_card_text_through_relay_has_no_forbidden_words(broker):
    from core.utils import _confirm_summary
    listing = {"id": "tg:bf1", "broker_id": UID, "photos": [],
               "parsed": {"bedrooms": 2, "property_type": "apartment", "district": "Sơn Trà"}}
    html, kb = _confirm_summary(listing, pn="anh", forward_source="Zalo")
    assert "bấm" in html and "↗️" in html, "mẫu thẻ hôm nay còn 'bấm' + dòng chuyển tiếp (tiền đề)"
    rr, _ = _relay()
    _call(rr, "sendMessage", {"chat_id": UID, "text": html, "parse_mode": "HTML",
                              "reply_markup": kb.to_dict()}, kind="card")
    row = _rows()[-1]
    for w in FORBIDDEN:
        assert w not in row["text"], (w, "F8: chữ cuối trên cầu")
    assert "chuyển tiếp từ" not in row["text"]
    assert "Gõ số để chọn:" in row["text"]
    assert [o["data"].split(":")[0] + ":" + o["data"].split(":")[1] for o in row["options"]] == ["cfm:save"]


def test_f8_styles_flag_off_stores_no_styles_on_writes_them(broker, monkeypatch):
    _cols_or_fail("styles_json")
    rr, _ = _relay()
    params = {"chat_id": UID, "text": "<b>Căn 2PN</b>\n💰 Giá: 12tr", "parse_mode": "HTML",
              "reply_markup": _kb(_cb("Lưu", "cfm:save:tg:1"))}
    _call(rr, "sendMessage", params, kind="card")
    assert _rows()[-1]["styles_json"] in (None, ""), "cờ tắt: không styles"
    monkeypatch.setenv("BRIDGE_ZALO_STYLES", "1")
    _call(rr, "sendMessage", params, kind="card")
    st = json.loads(_rows()[-1]["styles_json"])
    assert st and all(len(x) == 3 for x in st)


def test_f8_whatsapp_format():
    from intake import bridge_relay
    wa_format = _need(bridge_relay, "wa_format", "F8")
    text = "Căn 2PN\n💰 Giá: 12tr\nGõ số để chọn:"
    styles = [[0, 7, "b"], [8, _u16("💰 Giá: 12tr"), "b"], [8 + _u16("💰 Giá: 12tr") + 1, 14, "i"],
              [0, 3, "c_db342e"], [0, 3, "f_13"]]
    out = wa_format(text, styles)
    assert out == "*Căn 2PN*\n*💰 Giá: 12tr*\n_Gõ số để chọn:_", out


# ====================================================================== bot thật (driver)
def _rid_texts():
    rows = json.loads((ROOT / "tests" / "data" / "fixpack_rid50.json").read_text(encoding="utf-8"))
    return [r["text"] for r in rows]


def _rid_photos(start, n):
    if not PHOTO_DIR.is_dir():
        pytest.skip("khong co thu muc anh RID")
    files = sorted(p for p in PHOTO_DIR.glob("*.jpg") if not p.name.endswith(".thumb.jpg"))
    if len(files) < start + n:
        pytest.skip("thieu anh RID")
    return [str(p) for p in files[start:start + n]]


def _story(photos, story, channel="zalo"):
    spec = {"broker": UID, "photos": photos, "channel": channel, "story": story}
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridgefix_driver.py"), config.DB_PATH,
                          json.dumps(spec)], capture_output=True, text=True, encoding="utf-8",
                         timeout=240, env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, (out.returncode, out.stderr[-3000:])
    return json.loads(line[-1][len("BRJSON "):])


def _buttons(call):
    mk = call["p"].get("reply_markup")
    if isinstance(mk, str):
        try:
            mk = json.loads(mk)
        except ValueError:
            return []
    if not isinstance(mk, dict):
        return []
    return [b.get("callback_data") or "" for row in mk.get("inline_keyboard", []) for b in row]


def _calls_after(res, step_index):
    marks = [i for i, c in enumerate(res["calls"]) if c["m"] == "_step"]
    lo = marks[step_index]
    hi = marks[step_index + 1] if step_index + 1 < len(marks) else len(res["calls"])
    return res["calls"][lo:hi]


def _check_bridge_rows(relay):
    for r in relay:
        for o in r["options"]:
            assert str(o.get("data") or "").startswith(ALLOWED_PREFIXES), ("F1 lựa chọn lạ", o.get("data"))
        for w in FORBIDDEN:                       # K3: không còn ngoại lệ "Telegram"
            assert w not in r["text"], ("F8 chữ cấm", w)


def test_morning_25_11_text_then_photos_auto_merge_and_save(broker):
    """Ca sáng 25/11: chữ qua cầu, vài giây sau lô ảnh; trả lời '1' không trích; Lưu."""
    texts = _rid_texts()
    photos = _rid_photos(0, 3)
    res = _story(photos, [
        {"forward": {"text": texts[1], "src_ref": "SRC_TEXT"}},
        {"sleep": 3},
        {"forward": {"photos": photos, "src_ref": "SRC_PHOTO"}},
        {"wait_card": 15}, {"quiet": 1.5},
        {"fill": _COMPLETE},
        {"answer": {"text": "1"}},
        {"quiet": 1.5}])
    calls, relay = res["calls"], res["relay"]
    assert not any(d.startswith("paste:pick") for c in calls for d in _buttons(c)), \
        "F7: không hỏi 'ghép vào bài nào' (paste:pick)"
    photo_step = [s for s in res["steps"] if s["step"] == "forward"][1]
    before_photos = relay[:photo_step["n_relay"]]
    assert [r["text"] for r in before_photos] == [TEXT_WAIT], \
        ("K1: chữ chưa ảnh -> ngay 1 hàng text_wait", [r["text"][:30] for r in before_photos])
    assert before_photos[0]["options"] == [] and before_photos[0].get("quote_ref") == "SRC_TEXT"
    merged = [r for r in relay if r["text"].startswith("Đã ghép 3 ảnh vào bài")]
    assert len(merged) == 1 and merged[0]["options"] == [], [r["text"][:30] for r in relay]
    cards = [r for r in relay if any(o["data"].startswith("cfm:save:") for o in r["options"])]
    assert cards, "thẻ tóm tắt lên cầu"
    assert [o["n"] for o in cards[-1]["options"]] == [1], "thẻ chỉ còn lựa chọn Lưu, số 1"
    step = [s for s in res["steps"] if s["step"] == "answer"][0]
    assert step["result"]["kind"] == "callback", step["result"]
    assert [x["status"] for x in res["listings"]] not in ([], ["draft"], ["pending_info"])
    assert len(res["listings"]) == 1 and res["listings"][0]["n_photos"] == 3
    saved = [r for r in relay if r["text"].startswith("Đã lưu ✅")]
    assert len(saved) == 1 and saved[0]["options"] == []
    after = [r for r in relay if r["id"] > saved[0]["id"]]
    assert not any(w in r["text"] for r in after for w in ("Nhập tiếp", "Xong", "web app", "Trang chính")), \
        "F1: chuỗi sau Lưu không sang cầu"
    _check_bridge_rows(relay)
    # F2: mọi hàng trích một tin gốc của lô; bridge_source có cả hai lô
    assert res["sources"] is not None, "F2: thiếu bảng bridge_source"
    assert {"SRC_TEXT", "SRC_PHOTO"} <= {s["src_ref"] for s in res["sources"]}
    assert all(r.get("quote_ref") in ("SRC_TEXT", "SRC_PHOTO") for r in relay), \
        [r.get("quote_ref") for r in relay]
    # F9: log định tuyến tin chữ, không có nội dung
    routes = [m for m in res["logs"] if "intake route uid=" in m and "action=" in m]
    assert routes, "F9: thiếu log 'intake route uid=… action='"
    probe = texts[1][:24]
    assert not any(probe in m for m in res["logs"]), "log không in nội dung tin"


def test_quoted_answers_reply_to_card_and_quote_the_answer(broker):
    """F5 + F2b + số có trích dẫn, trên bot thật (một lô chữ + ảnh)."""
    texts = _rid_texts()
    photos = _rid_photos(3, 2)
    res = _story(photos, [
        {"forward": {"text": texts[2], "photos": photos, "src_ref": "SRC_POST"}},
        {"wait_card": 15}, {"quiet": 1.5},
        {"mark_sent": True},
        {"answer": {"text": "cọc 2 tháng", "quote": "card", "src_ref": "SRC_ANS1"}},
        {"fill": _COMPLETE},
        {"mark_sent": True},
        {"answer": {"text": "1", "quote": "card", "src_ref": "SRC_ANS2"}},
        {"quiet": 1.5}])
    steps = [s for s in res["steps"] if s["step"] == "answer"]
    assert steps[0]["result"].get("error") is None, steps[0]["result"]
    assert steps[0]["result"]["kind"] == "text" and steps[0]["result"]["quote"] == "matched"
    after_text = _calls_after(res, 4)
    assert any("handle_summary_card_supplement" in " ".join(c.get("stack") or []) for c in after_text), \
        "F5: câu trả lời chữ có trích dẫn đi đường bổ sung thẻ (reply_to_message)"
    assert steps[1]["result"]["kind"] == "callback" and steps[1]["result"]["quote"] == "matched", steps[1]
    relay = res["relay"]
    first_card = [r for r in relay if any(o["data"].startswith("cfm:save:") for o in r["options"])][0]
    assert first_card.get("quote_ref") == "SRC_POST"
    n1, n2 = steps[0]["n_relay"], steps[1]["n_relay"]
    mid_rows = [r for r in relay[n1:n2] if r["tg_message_id"] is not None]
    assert mid_rows and all(r.get("quote_ref") == "SRC_ANS1" for r in mid_rows), \
        "F2b: phản hồi sau câu trả lời trích câu trả lời"
    late = [r for r in relay[n2:] if r["tg_message_id"] is not None]
    assert late and all(r.get("quote_ref") == "SRC_ANS2" for r in late)
    refs = {(s["src_ref"], s["tg_message_id"] is None) for s in res["sources"] or []}
    assert ("SRC_ANS1", False) in refs and ("SRC_ANS2", True) in refs
    _check_bridge_rows(relay)


def _review_rows(relay):
    return [r for r in relay if r["text"].startswith("Em chưa chắc")]


def _items():
    from intake import review_queue
    return review_queue.list_items(UID)


def _zalo_items(n_photos):
    return [i for i in _items() if i.get("source") == "Zalo" and i.get("photo_count") == n_photos]


def test_f10_constants():
    from intake import bridge_relay, feat_bridge
    vals = {name: getattr(bridge_relay, name, getattr(feat_bridge, name, None))
            for name in ("BRIDGE_JOIN_SURE_S", "BRIDGE_JOIN_SUGGEST_S")}
    assert vals == {"BRIDGE_JOIN_SURE_S": 600, "BRIDGE_JOIN_SUGGEST_S": 600}, vals


def test_f10_join_ask_yes_merges_and_no_goes_to_review(broker):
    """Ngưỡng gợi ý = 10 phút (Khanh 25/11): câu Có/Không chỉ khi >= 2 bài chữ <= 10 phút trước ảnh.
    (a) 2 bài chữ rồi ảnh -> câu Có/Không trích bài GẦN NHẤT; '1' ghép + 'Đã ghép…' + thẻ.
    (b) cùng tình huống (sau khi làm già bài cũ quá 10 phút), '2' -> không ghép, ảnh ở Cần xem + tin báo."""
    texts = _rid_texts()
    pa, pb = _rid_photos(13, 2), _rid_photos(15, 1)
    res = _story(pa + pb, [
        {"forward": {"text": texts[8], "src_ref": "S_TA0"}},        # 0
        {"quiet": 1.5},                                              # 1
        {"forward": {"text": texts[10], "src_ref": "S_TA"}},        # 2
        {"quiet": 1.5},                                              # 3
        {"forward": {"photos": pa, "src_ref": "S_PA"}},             # 4  2 bài <= 10 phút -> join_ask
        {"quiet": 2.5},                                              # 5
        {"mark_sent": True},                                         # 6
        {"answer": {"text": "1", "quote": "last_options", "src_ref": "S_YES"}},   # 7
        {"quiet": 1.5},                                              # 8
        {"age": 700},                                                # 9  mọi bài cũ ra ngoài 10 phút
        {"forward": {"text": texts[9], "src_ref": "S_TB0"}},        # 10
        {"quiet": 1.5},                                              # 11
        {"forward": {"text": texts[11], "src_ref": "S_TB"}},        # 12
        {"quiet": 1.5},                                              # 13
        {"forward": {"photos": pb, "src_ref": "S_PB"}},             # 14 -> join_ask
        {"quiet": 2.5},                                              # 15
        {"mark_sent": True},                                         # 16
        {"answer": {"text": "2", "quote": "last_options", "src_ref": "S_NO"}},    # 17
        {"quiet": 1.5}])                                             # 18
    relay, steps = res["relay"], res["steps"]
    calls = res["calls"]
    assert not any(d.startswith("paste:pick") for c in calls for d in _buttons(c)), "không hỏi 'ghép vào bài nào'"
    ask_a = [r for r in relay[steps[4]["n_relay"]:steps[6]["n_relay"]] if r["options"]]
    assert len(ask_a) == 1 and len(ask_a[0]["options"]) == 2, [r["text"][:30] for r in relay]
    assert ask_a[0]["text"].startswith("Ghép 2 ảnh này vào bài «"), ask_a[0]["text"][:40]
    assert [o["n"] for o in ask_a[0]["options"]] == [1, 2]
    assert ask_a[0].get("quote_ref") == "S_TA", "trích tin gốc của bài được gợi ý"
    a = [s for s in steps if s["step"] == "answer"]
    assert a[0]["result"]["kind"] == "callback", a[0]["result"]
    after_yes = relay[steps[7]["n_relay"]:steps[9]["n_relay"]]
    assert any(r["text"].startswith("Đã ghép 2 ảnh vào bài") for r in after_yes)
    assert any(any(o["data"].startswith("cfm:save:") for o in r["options"]) for r in after_yes), "thẻ sau khi ghép"
    assert any(x["n_photos"] == 2 for x in res["listings"])
    # (b)
    ask_b = [r for r in relay[steps[14]["n_relay"]:steps[16]["n_relay"]] if r["options"]]
    assert len(ask_b) == 1 and ask_b[0]["text"].startswith("Ghép 1 ảnh này vào bài «")
    assert a[1]["result"]["kind"] == "callback", a[1]["result"]
    after_no = [r["text"] for r in relay[steps[17]["n_relay"]:]]
    assert "Dạ, em đã đưa 1 ảnh này vào mục Cần xem trong TrueNest để anh/chị ghép." in after_no, after_no
    assert not any(x["n_photos"] == 1 for x in res["listings"]), "Không -> không ghép"
    assert _zalo_items(1), "ảnh nằm ở Cần xem, nguồn Zalo, đủ số ảnh"
    _check_bridge_rows(relay)


def test_f10_text_8_minutes_after_photos_auto_merges_no_candidate_goes_to_review(broker):
    """(c) chữ tới 8 phút SAU một mục ảnh -> tự ghép, không hỏi; ảnh không có bài nào <= 10 phút -> review_sent."""
    texts = _rid_texts()
    pa, pb = _rid_photos(5, 2), _rid_photos(7, 1)
    res = _story(pa + pb, [
        {"forward": {"photos": pa, "src_ref": "S_PA"}},          # 0  không ứng viên -> review
        {"quiet": 2},                                             # 1
        {"age": 480},                                             # 2  8 phút
        {"forward": {"text": texts[3], "src_ref": "S_T1"}},      # 3  đúng 1 mục ảnh <= 10 phút -> ghép
        {"wait_card": 12}, {"quiet": 1.5},                        # 4, 5
        {"age": 1380},                                            # 6  23 phút > 10: không hỏi
        {"forward": {"photos": pb, "src_ref": "S_PB"}},          # 7  không ứng viên <= 10 phút -> review
        {"quiet": 2.5}])
    calls, relay, steps = res["calls"], res["relay"], res["steps"]
    assert not any(d.startswith("paste:pick") for c in calls for d in _buttons(c)), "không hỏi ghép bài nào"
    assert [r["text"] for r in _review_rows(relay)] == [REVIEW_PHOTO.format(n=2), REVIEW_PHOTO.format(n=1)], \
        [r["text"][:40] for r in relay]
    mid = relay[steps[3]["n_relay"]:steps[6]["n_relay"]]
    assert not [r for r in mid if r["text"].startswith("Ghép ")], "chắc -> không có câu hỏi"
    assert any(r["text"].startswith("Đã ghép") for r in mid), [r["text"][:30] for r in mid]
    assert any(any(o["data"].startswith("cfm:save:") for o in r["options"]) for r in mid), "thẻ lên cầu"
    assert any(x["n_photos"] == 2 for x in res["listings"]), "chữ ghép vào 2 ảnh đang chờ"
    assert _zalo_items(1), "ảnh lạc từ cầu có mặt trong Cần xem, nguồn Zalo, đủ số ảnh"
    _check_bridge_rows(relay)


def test_f10_two_recent_posts_suggest_nearest_k1_job_plain_telegram_unchanged(broker):
    """>= 2 bài chữ <= 10 phút -> gợi ý bài GẦN NHẤT (câu Có/Không trích bài đó); K1 text_wait + job;
    forward Telegram thường giữ hành vi cũ."""
    texts = _rid_texts()
    pc, ptg = _rid_photos(10, 2), _rid_photos(12, 1)
    allp = pc + ptg
    res = _story(allp, [
        {"forward": {"text": texts[5], "src_ref": "S_T2"}},      # 0  K1: text_wait
        {"quiet": 1.5},                                           # 1
        {"forward": {"text": texts[6], "src_ref": "S_T3"}},      # 2  K1: text_wait
        {"quiet": 1.5},                                           # 3
        {"forward": {"photos": pc, "src_ref": "S_C"}},           # 4  >= 2 bài <= 10 phút -> join_ask (T3)
        {"quiet": 2.5},                                           # 5
        {"tg_text": texts[7], "label": "Chị Hoa"},                # 6  forward Telegram thường
        {"quiet": 1.5},                                           # 7
        {"tg_photo": len(allp) - 1, "label": "Chị Hoa"},          # 8
        {"quiet": 3},                                             # 9
        {"age": 700},                                             # 10 T2, T3 quá 10 phút chưa ảnh
        {"run_job": TEXT_WAIT_JOB},                               # 11
        {"run_job": TEXT_WAIT_JOB},                               # 12 chạy lại: không báo lần hai
        {"quiet": 1.5}])
    relay, steps = res["relay"], res["steps"]
    texts_out = [r["text"] for r in relay]
    assert texts_out.count(TEXT_WAIT) == 2, "K1: mỗi tin chữ chưa ảnh một text_wait"
    ask = [r for r in relay[steps[4]["n_relay"]:steps[6]["n_relay"]] if r["options"]]
    assert len(ask) == 1 and ask[0]["text"].startswith("Ghép 2 ảnh này vào bài «"), \
        [r["text"][:30] for r in relay]
    assert ask[0].get("quote_ref") == "S_T3", "gợi ý bài gần nhất theo giờ nhận"
    assert not [s for s in steps if s.get("error")], [s.get("error") for s in steps]
    assert [r["text"] for r in _review_rows(relay)].count(REVIEW_TEXT) == 2, \
        "K1: T2, T3 qua job đúng 1 lần mỗi tin"
    bridge_calls = res["calls"][:[i for i, c in enumerate(res["calls"]) if c["m"] == "_step"][6]]
    assert not any(d.startswith("paste:pick") for c in bridge_calls for d in _buttons(c)), \
        "tin cầu không hỏi 'ghép vào bài nào'"
    tg_part = _calls_after(res, 8) + _calls_after(res, 9)
    assert any(d.startswith("paste:pick") for c in tg_part for d in _buttons(c)), \
        "forward Telegram thường giữ hành vi cũ (hỏi chọn bài)"
    _check_bridge_rows(relay)



# ====================================================================== cầu Zalo (node)
def test_zalo_core_bridgefix_node_tests():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    r = subprocess.run([node, str(ROOT / "tests" / "test_bridgefix_zalo_25_11.js")], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, (r.stdout + r.stderr)[-2500:]
