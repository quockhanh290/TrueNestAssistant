"""ACCEPTANCE (BRIDGEQA lượt 1, spec .coord/bridgeqa/spec.md) — viết bởi người khác, Codex không sửa.

Khanh 23/11: môi giới forward tin qua Zalo/WhatsApp thì hỏi-đáp với bot diễn ra ngay trong
Zalo/WhatsApp; bot giữ nguyên logic, cầu chỉ chuyển lời.
"""
import json
import os
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

import pytest

import db
import bridge_save
from db import bridge as B
from core import config
from db import whatsapp as wam
from db import zalo as zdb

ROOT = Path(__file__).resolve().parent.parent
PHOTO_DIR = Path(os.environ.get("E2E_RID_PHOTOS", r"D:\TrueNest\TrueNestAssistant\photos"))
UID = 7_230_021
PHONE = "84905111333"


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "qa.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_qa", "Anh Hoi Dap")
    db.update_broker(UID, pronoun="anh", phone="0905123456", display_name="Anh Đáp")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(UID, "premium", days=0)
    return UID


def _sql(query, args=()):
    with closing(db.core.connect()) as c:
        cur = c.execute(query, args)
        c.commit()
        return [tuple(r) for r in cur.fetchall()] if cur.description else []


def _open_session(uid, channel="whatsapp", age=0.0):
    _sql("INSERT OR REPLACE INTO bridge_sessions(broker_id, channel, last_at) VALUES (?,?,?)",
         (uid, channel, time.time() - age))


def _relay_row(uid, text, options, channel="whatsapp", mid=555):
    _sql("INSERT INTO bridge_relay_out(broker_id, channel, text, options_json, tg_message_id,"
         " created_at) VALUES (?,?,?,?,?,?)",
         (uid, channel, text, json.dumps(options, ensure_ascii=False), mid, time.time()))


def _answers():
    return [json.loads(r[0]) for r in _sql(
        "SELECT payload FROM outbox_notifications WHERE ntype = 'bridge_answer' ORDER BY id")]


def _forward_rows():
    return _sql("SELECT payload FROM outbox_notifications WHERE ntype = 'bridge_forward'")


OPTS = [{"n": 1, "label": "Đúng rồi, lưu tin", "data": "cfm:save:tg:x"},
        {"n": 2, "label": "Sửa giá", "data": "cfm:edit:tg:x"}]


# ------------------------------------------------------------ Q3 answer_to_bot

def test_answer_number_maps_to_latest_options_and_text_stays_text(broker):
    _open_session(broker)
    _relay_row(broker, "cũ", [{"n": 1, "label": "Cũ", "data": "old"}], mid=1)
    _relay_row(broker, "Thẻ tóm tắt", OPTS, mid=777)
    _relay_row(broker, "Dòng không có nút", [], mid=778)       # mới nhất CÓ options vẫn là 777
    B.mark_relay_sent(_sql("SELECT id FROM bridge_relay_out WHERE tg_message_id=777")[0][0],
                      ext_msg_id="wamid.card")
    picked = bridge_save.answer_to_bot(
        broker, " 2. ", "whatsapp", quote_ids=["wamid.card"])
    assert picked == {"ok": True, "kind": "callback", "quote": "matched"}
    # BRIDGEREPLY 24/11 (Khanh): số không thuộc câu đang mở nào -> bot nhắc, không chuyển cho bot
    assert bridge_save.answer_to_bot(broker, "7", "whatsapp")["kind"] == "remind"
    assert bridge_save.answer_to_bot(broker, "cọc 1 tháng, thuê tối thiểu 6 tháng",
                                     "whatsapp")["kind"] == "text"
    a = _answers()
    assert a[0]["kind"] == "callback" and a[0]["data"] == "cfm:edit:tg:x"
    assert a[0]["tg_message_id"] == 777 and a[0]["broker_id"] == broker
    assert len(a) == 2
    assert a[1]["text"] == "cọc 1 tháng, thuê tối thiểu 6 tháng" and a[1]["channel"] == "whatsapp"


def test_answer_refused_without_session_broker_or_text(broker):
    assert bridge_save.answer_to_bot(broker, "1", "whatsapp")["error"] == "no_session"
    _open_session(broker, age=31 * 60)                         # hết hạn 30 phút
    assert bridge_save.answer_to_bot(broker, "1", "whatsapp")["error"] == "no_session"
    _open_session(broker, age=29 * 60)
    assert bridge_save.answer_to_bot(broker, "   ", "whatsapp")["error"] == "empty"
    assert bridge_save.answer_to_bot(999, "1", "whatsapp")["error"] == "no_broker"
    assert bridge_save.answer_to_bot(broker, "1", "telegram")["error"] == "source"
    assert len(_answers()) == 0
    assert bridge_save.answer_to_bot(broker, "1", "whatsapp")["ok"] is True   # còn hạn
    # câu trả lời làm mới phiên
    last = _sql("SELECT last_at FROM bridge_sessions WHERE broker_id = ?", (broker,))[0][0]
    assert time.time() - last < 5


# ------------------------------------------------------------ Q1 Q2 Q4 Q5 bot thật

def _rid():
    rows = json.loads((ROOT / "tests" / "data" / "fixpack_rid50.json").read_text(encoding="utf-8"))
    if not PHOTO_DIR.is_dir():
        pytest.skip("khong co anh RID")
    ph = sorted(p for p in PHOTO_DIR.glob("*.jpg") if not p.name.endswith(".thumb.jpg"))[:2]
    return rows[1]["text"], ph


def _run(uid, photos, answers):
    spec = {"broker": uid, "photos": [str(p) for p in photos], "answers": answers,
            "channel": "whatsapp"}
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridge_bot_driver.py"),
                          config.DB_PATH, json.dumps(spec)],
                         capture_output=True, text=True, encoding="utf-8", timeout=240,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, (out.stdout[-2000:], out.stderr[-4000:])
    return json.loads(line[-1][len("BRJSON "):])


def test_bot_card_and_questions_are_mirrored_and_number_answer_taps(broker):
    text, photos = _rid()
    assert bridge_save.forward_to_bot(broker, text, [p.read_bytes() for p in photos],
                                      "whatsapp")["ok"]
    res = _run(broker, photos, [{"pick_label": "lưu tin"}])
    relay = res["relay"]
    assert relay, "khong chep loi bot nao sang cau"
    # Q2: thẻ tóm tắt được chép, nút thành lựa chọn đánh số 1..n, giữ callback_data
    card = [r for r in relay if any(o["data"].startswith("cfm:save:") for o in r["options"])]
    assert card, [r["text"][:60] for r in relay]
    opts = card[0]["options"]
    assert [o["n"] for o in opts] == list(range(1, len(opts) + 1))
    assert all(r["channel"] == "whatsapp" and r["tg_message_id"] for r in card)
    assert "<b>" not in card[0]["text"] and "</" not in card[0]["text"]
    # tiêu đề + bản đăng lại tin gốc không bị chép
    assert not any(r["text"].startswith("📥 Tin chuyển từ") for r in relay)
    assert not any("SUPER NEW COURT" in r["text"][:40] for r in relay)
    # Q4 + Q5: số trả lời = bấm nút; bot trả lời lại qua cầu trong <= 2 s
    step = res["steps"][0]
    assert step["sent"] != "__no_option__" and step["result"]["kind"] == "callback"
    assert step["reply_s"] is not None and step["reply_s"] <= 2.0, step
    after = [r["text"] for r in relay if r["id"] > card[-1]["id"]]
    assert step["result"]["kind"] == "callback"
    assert any("mấy phòng ngủ" in t or "Gõ số để chọn" in t for t in after), after
    # không có lượt bấm trên Telegram nào (mọi hành động đi qua cầu)
    assert not any(c["m"] == "_tap" for c in res["calls"])


def _shown_texts(c):
    """Visible text of one recorded bot call: text, caption, or an album's first caption
    (BRIDGELANE b 27/11: the "Tin chuyển từ" header now rides in the album caption)."""
    p = c["p"]
    out = [p.get("text") or "", p.get("caption") or ""]
    media = p.get("media")
    if isinstance(media, str):
        try:
            media = json.loads(media)
        except Exception:
            media = []
    for item in media or []:
        if isinstance(item, dict):
            out.append(item.get("caption") or "")
    return [t for t in out if t]

def test_free_text_answer_reaches_bot_as_typed_message_not_new_forward(broker):
    text, photos = _rid()
    bridge_save.forward_to_bot(broker, text, [p.read_bytes() for p in photos], "whatsapp")
    res = _run(broker, photos, [{"pick_label": "lưu tin"},
                                {"text": "cọc 1 tháng, thuê tối thiểu 6 tháng, không nuôi thú"}])
    heads = [c for c in res["calls"] if c["m"] in ("sendMessage", "sendMediaGroup", "sendPhoto")
             and any(t.startswith("📥 Tin chuyển từ") for t in _shown_texts(c))]
    assert len(heads) == 1                                     # không bị coi là tin forward mới
    st = res["steps"][1]
    assert st["result"]["kind"] == "text" and st["sent"] == "cọc 1 tháng, thuê tối thiểu 6 tháng, không nuôi thú", st
    assert len(res["listings"]) == 1                           # không sinh căn thứ hai


# ------------------------------------------------------------ Q6 cầu WhatsApp

@pytest.fixture
def wa(monkeypatch, broker):
    import importlib
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    monkeypatch.setattr(bridge, "APP_SECRET", "test-app-secret")
    sent, graph = [], []
    monkeypatch.setattr(bridge, "wa_send_text",
                        lambda to, body, quote_msg_id="": sent.append((to, body)) or True)
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "_graph_post", lambda payload: graph.append(payload) or True)
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: None)
    monkeypatch.setattr(bridge, "download_media", lambda mid: None)
    bridge._engines.clear()
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(broker), PHONE, "Anh Dap")
    assert wam.get_telegram_id_by_phone(PHONE) == broker
    sent.clear()
    graph.clear()
    yield bridge, sent, graph
    bridge._engines.clear()


def _interactive(graph):
    return [g for g in graph if g.get("type") == "interactive"]


def test_whatsapp_sends_buttons_or_numbered_text_once(wa, broker):
    bridge, sent, graph = wa
    _open_session(broker)
    _relay_row(broker, "Thẻ tóm tắt căn", OPTS)
    from intake.bridge_relay import build_bridge_text
    choices = [{"n": i, "label": f"Lựa chọn {i}", "data": f"d{i}"}
               for i in range(1, 5)]
    final_text, _ = build_bridge_text("Chọn loại", choices)
    _relay_row(broker, final_text, choices)
    bridge._tick_once()
    # WAUX 27/11 (Khanh: trải nghiệm WA giống Telegram/Zalo): 4 lựa chọn giờ là danh sách bấm được của
    # WhatsApp thay cho tin chữ; thân tin vẫn giữ khối đánh số, nên gõ số vẫn trả lời được như trước.
    btn = [g for g in _interactive(graph) if g["interactive"]["type"] == "button"]
    assert len(btn) == 1
    ids = [b["reply"]["id"] for b in btn[0]["interactive"]["action"]["buttons"]]
    assert ids == ["n:1", "n:2"] and btn[0]["to"] == PHONE
    lists = [g for g in _interactive(graph) if g["interactive"]["type"] == "list"]
    assert len(lists) == 1 and not sent
    assert [r["id"] for r in lists[0]["interactive"]["action"]["sections"][0]["rows"]] == [
        f"n:{i}" for i in range(1, 5)]
    # WAUX 27/11: có nút/danh sách thì bỏ khối "Gõ số để chọn" khỏi thân tin (như Telegram); gõ số vẫn trả lời được.
    assert lists[0]["interactive"]["body"]["text"] == "Chọn loại"
    assert [r["title"] for r in lists[0]["interactive"]["action"]["sections"][0]["rows"]] == [
        f"Lựa chọn {i}" for i in range(1, 5)]
    assert _sql("SELECT COUNT(*) FROM bridge_relay_out WHERE sent_at IS NULL")[0][0] == 0
    graph.clear()
    sent.clear()
    bridge._tick_once()
    assert not _interactive(graph) and not sent                # không gửi lại


def test_whatsapp_inbound_button_and_short_text_are_answers_photo_post_is_forward(wa, broker):
    bridge, sent, graph = wa
    _open_session(broker)
    _relay_row(broker, "Thẻ", OPTS, mid=901)
    msg = {"from": PHONE, "id": "b1", "type": "interactive",
           "interactive": {"type": "button_reply", "button_reply": {"id": "n:1", "title": "x"}}}
    _post_event(bridge, msg)
    _post_event(bridge, {"from": PHONE, "id": "t1", "type": "text",
                         "text": {"body": "thuê tối thiểu 6 tháng"}})
    a = _answers()
    assert [x["kind"] for x in a] == ["callback", "text"], a
    assert a[0]["data"] == "cfm:save:tg:x" and a[0]["tg_message_id"] == 901
    bridge._tick_once()
    assert _forward_rows() == []                               # câu trả lời không bị gom thành tin


def _post_event(bridge, msg):
    """Đi qua máy chủ webhook thật như Meta gửi."""
    import threading
    import urllib.request
    from http.server import ThreadingHTTPServer
    srv = ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        body = {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {
            "messaging_product": "whatsapp", "messages": [{"timestamp": "1", **msg}]}}]}]}
        import hashlib
        import hmac
        raw = json.dumps(body).encode()   # WAVPS W1: signed with the App Secret like Meta does
        sig = "sha256=" + hmac.new(b"test-app-secret", raw, hashlib.sha256).hexdigest()
        req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/wa-webhook", data=raw,
                                     headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig})
        with urllib.request.urlopen(req, timeout=60) as r:
            assert r.status == 200
            r.read()
    finally:
        srv.shutdown()
        srv.server_close()
