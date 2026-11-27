"""ACCEPTANCE BRIDGEREPLY (docs/design/bridgereply-2026-11-24.md) — viết trước code, Codex không sửa.

BRIDGEFIX 25/11 thay R3/R4: mỗi tin đánh số lại từ 1; khi có nhiều câu mở,
số không trích dẫn được nhắc trích đúng câu hỏi.
"""
import asyncio
import itertools
import json
import logging
import os
import subprocess
import sys
import threading
import time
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
UID = 7_240_031
PHONE = "84905111444"


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "reply.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_reply", "Anh Tra Loi")
    B.open_session(UID, "zalo")
    return UID


def _sql(query, args=()):
    with closing(db.core.connect()) as c:
        cur = c.execute(query, args)
        c.commit()
        return [tuple(r) for r in cur.fetchall()] if cur.description else []


def _opts(k, tag):
    return [{"n": i, "label": f"{tag} chọn {i}", "data": f"{tag}:{i}"} for i in range(1, k + 1)]


def _add(text, k, mid, tag, channel="zalo", now=None):
    assert B.add_relay(UID, channel, text, _opts(k, tag), mid, now=now)
    return _row(mid, channel)


def _row(mid, channel="zalo"):
    rows = _sql("SELECT id FROM bridge_relay_out WHERE broker_id=? AND channel=? AND tg_message_id=?"
                " ORDER BY id DESC LIMIT 1", (UID, channel, mid))
    return rows[0][0]


def _ns(row_id):
    raw = _sql("SELECT options_json FROM bridge_relay_out WHERE id=?", (row_id,))[0][0]
    return [o["n"] for o in json.loads(raw)]


def _datas(row_id):
    raw = _sql("SELECT options_json FROM bridge_relay_out WHERE id=?", (row_id,))[0][0]
    return [o["data"] for o in json.loads(raw)]


def _answers():
    return [json.loads(r[0]) for r in _sql(
        "SELECT payload FROM outbox_notifications WHERE ntype='bridge_answer' ORDER BY id")]


def _reminders(channel="zalo"):
    return [r[0] for r in _sql(
        "SELECT text FROM bridge_relay_out WHERE broker_id=? AND channel=? AND tg_message_id IS NULL"
        " AND options_json IN ('', '[]') ORDER BY id", (UID, channel))]


def _ans(text, quote_ids=None, channel="zalo"):
    if quote_ids is None:
        return bridge_save.answer_to_bot(UID, text, channel)
    return bridge_save.answer_to_bot(UID, text, channel, quote_ids=quote_ids)


# ------------------------------------------------------------------ R1 cột mới
def test_old_table_gets_the_two_columns_and_sent_rows_keep_the_external_id(tmp_path):
    path = str(tmp_path / "old.sqlite")
    with closing(db.core.connect(path)) as c:
        c.executescript(
            "CREATE TABLE bridge_relay_out (id INTEGER PRIMARY KEY AUTOINCREMENT, broker_id INTEGER NOT NULL,"
            " channel TEXT NOT NULL, text TEXT NOT NULL, options_json TEXT NOT NULL DEFAULT '[]',"
            " tg_message_id INTEGER, created_at REAL NOT NULL, sent_at REAL);"
            "INSERT INTO bridge_relay_out(broker_id,channel,text,created_at) VALUES (1,'zalo','x',1);")
        B.migrate(c)
        B.migrate(c)                                            # lần hai không lỗi
        cols = {r[1] for r in c.execute("PRAGMA table_info(bridge_relay_out)")}
        c.commit()
    assert {"ext_msg_id", "answered_at"} <= cols
    B.mark_relay_sent(1, ext_msg_id=987654321, path=path)
    with closing(db.core.connect(path)) as c:
        row = c.execute("SELECT sent_at, ext_msg_id FROM bridge_relay_out WHERE id=1").fetchone()
    assert row[0] is not None and row[1] == "987654321"


# ------------------------------------------------------------------ R3 đánh số nối tiếp
def test_each_open_question_restarts_numbers_and_keeps_callback_data(broker):
    a = _add("Thẻ tóm tắt căn 2PN", 3, 6, "card")
    b = _add("Căn này giống căn 1PN đã có", 4, 7, "dup")
    assert _ns(a) == [1, 2, 3]
    assert _ns(b) == [1, 2, 3, 4]
    assert _datas(b) == ["dup:1", "dup:2", "dup:3", "dup:4"]


def test_number_goes_to_the_quoted_question_when_two_are_open(broker):
    a = _add("Thẻ tóm tắt căn 2PN", 3, 6, "card")
    b = _add("Căn này giống căn 1PN đã có", 4, 7, "dup")
    B.mark_relay_sent(a, ext_msg_id="7001")
    B.mark_relay_sent(b, ext_msg_id="7002")
    assert _ans("2", quote_ids=["7001"])["kind"] == "callback"
    assert _ans(" 2. ", quote_ids=["7002"])["kind"] == "callback"
    a = _answers()
    assert (a[0]["data"], a[0]["tg_message_id"]) == ("card:2", 6)
    assert (a[1]["data"], a[1]["tg_message_id"]) == ("dup:2", 7)


def test_answered_question_closes_and_other_numbers_never_change_meaning(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    b = _add("Trùng 1PN", 4, 7, "dup")
    B.mark_relay_sent(a, ext_msg_id="7001")
    _ans("1", quote_ids=["7001"])                              # đóng thẻ 2PN
    # BRIDGEOPEN 26/11 luật 3: câu mới nhất hỏi quá 10 phút thì số trơn mới phải trích dẫn.
    c = _add("Câu thứ ba", 2, 8, "third", now=time.time() - 15 * 60)
    B.mark_relay_sent(b, ext_msg_id="7002")
    B.mark_relay_sent(c, ext_msg_id="7003")
    assert _ns(b) == [1, 2, 3, 4]
    assert _ns(c) == [1, 2]
    assert _ans("2")["kind"] == "remind", "nhiều câu mở phải yêu cầu trích dẫn"
    assert _ans("2", quote_ids=["7003"])["kind"] == "callback" and _answers()[-1]["data"] == "third:2"
    _ans("4", quote_ids=["7002"])                              # đóng câu trùng
    d = _add("Hết câu mở thì bắt đầu lại", 2, 9, "fresh")
    assert _ns(d) == [1, 2]


def test_bot_edit_of_an_open_question_keeps_its_numbers_and_edit_without_buttons_closes_it(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    b = _add("Trùng 1PN", 4, 7, "dup")
    a2 = _add("Thẻ 2PN (đã sửa giá)", 3, 6, "card")             # editMessageText cùng tg id
    assert a2 != a and _ns(a2) == [1, 2, 3]
    assert [r["id"] for r in B.open_relays(UID, "zalo")] == [a2, b]
    assert B.add_relay(UID, "zalo", "✅ Đã lưu tin", [], 7)       # sửa bỏ nút -> câu trùng đóng
    assert [r["id"] for r in B.open_relays(UID, "zalo")] == [a2]


def test_edit_that_would_overlap_another_open_question_moves_above_it(broker):
    _add("Câu A", 2, 6, "a")
    b = _add("Câu B", 2, 7, "b")
    a2 = _add("Câu A nhiều lựa chọn hơn", 4, 6, "a")
    assert _ns(b) == [1, 2]
    assert _ns(a2) == [1, 2, 3, 4]


def test_question_older_than_24_hours_is_not_open(broker):
    _add("Câu cũ", 2, 5, "old", now=time.time() - 25 * 3600)
    fresh = _add("Câu mới", 2, 6, "new")
    assert _ns(fresh) == [1, 2], "câu hết hạn không giữ số"
    assert [r["id"] for r in B.open_relays(UID, "zalo")] == [fresh]


# ------------------------------------------------------------------ R4 trích dẫn
def test_quoted_reply_picks_the_quoted_question(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    b = _add("Trùng 1PN", 4, 7, "dup")
    B.mark_relay_sent(a, ext_msg_id="7001")
    B.mark_relay_sent(b, ext_msg_id="7002")
    r = _ans("2", quote_ids=["7002", "c-9"])
    assert r["kind"] == "callback" and r["quote"] == "matched"
    assert _answers()[-1]["data"] == "dup:2"
    r = _ans("2", quote_ids=["x", "7001"])                      # khớp mã thứ hai cũng được
    assert r["kind"] == "callback" and _answers()[-1]["data"] == "card:2"


def test_quoted_question_without_that_number_or_already_closed_gets_a_reminder(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    b = _add("Trùng 1PN", 4, 7, "dup")
    B.mark_relay_sent(a, ext_msg_id="7001")
    B.mark_relay_sent(b, ext_msg_id="7002")
    n = len(_answers())
    assert _ans("5", quote_ids=["7002"])["kind"] == "remind", "5 không thuộc câu được trích"
    _ans("1", quote_ids=["7001"])                               # đóng thẻ
    assert _ans("1", quote_ids=["7001"])["kind"] == "remind", "câu được trích đã đóng"
    assert len(_answers()) == n + 1


def test_unknown_quote_falls_back_to_numbering(broker):
    _add("Thẻ 2PN", 3, 6, "card")
    r = _ans("3", quote_ids=["không-có"])
    assert r["kind"] == "callback" and r["quote"] == "unmatched"
    assert _ans("hello")["quote"] == "none"


def test_quoted_text_answer_carries_the_quoted_message(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    _add("Trùng 1PN", 4, 7, "dup")
    B.mark_relay_sent(a, ext_msg_id="7001")
    r = _ans("cọc 2 tháng", quote_ids=["7001"])
    assert r["kind"] == "text"
    assert _answers()[-1] == {**_answers()[-1], "kind": "text", "text": "cọc 2 tháng", "tg_message_id": 6}


# ------------------------------------------------------------------ R4 nhắc
def test_stray_number_reminds_with_the_open_questions_and_sends_nothing_to_the_bot(broker):
    _add("Thẻ tóm tắt căn 2PN Sơn Trà\ndòng hai", 3, 6, "card")
    _add("Căn này giống căn 1PN đã có", 4, 7, "dup")
    _add("Một lựa chọn", 1, 8, "one")
    r = _ans("12")
    assert r["ok"] is True and r["kind"] == "remind"
    assert _answers() == []
    rem = _reminders()
    assert len(rem) == 1
    text = rem[0]
    # "Anh/chị" là chỗ giữ: máy đổi theo xưng hô môi giới chọn (test_pron_check, BRIDGEFIX mục P).
    from db.brokers import with_pronoun
    # BRIDGEOPEN bổ sung 26/11 (Khanh): thay danh sách từng câu bằng câu gọn đếm theo bài; 3 câu không khoá bài = 3.
    assert text == with_pronoun("Đang có 3 căn chờ hoàn tất. Anh/chị mở mini app TrueNest, mục Cần xem, "
                                "để xem và làm tiếp nhé.\nHoặc trích dẫn đúng câu hỏi rồi gõ số.", UID)
    assert B.pending_relays("zalo")[-1]["text"] == text, "cầu sẽ gửi lời nhắc"


def test_number_with_no_open_question_is_plain_text_like_before(broker):
    r = _ans("3")
    assert r["kind"] == "text" and _answers()[-1]["text"] == "3"


def test_quoting_a_closed_question_when_nothing_is_open(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    B.mark_relay_sent(a, ext_msg_id="7001")
    _ans("1")
    assert _ans("2", quote_ids=["7001"])["kind"] == "remind"
    assert _reminders()[-1] == "Câu hỏi đó đã xong rồi ạ."


# ------------------------------------------------------------------ R6 cho BTNLOCK
def test_mark_relay_answered_closes_by_telegram_message(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    b = _add("Trùng 1PN", 4, 7, "dup")
    assert B.mark_relay_answered(UID, 6) == 1
    assert B.mark_relay_answered(UID, 6) == 0
    assert B.mark_relay_answered(UID, 999) == 0
    assert [r["id"] for r in B.open_relays(UID, "zalo")] == [b]
    assert _ans("2")["kind"] == "callback"


# ------------------------------------------------------------------ R1 + R5 cầu WhatsApp
@pytest.fixture
def wa(monkeypatch, broker):
    import importlib
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    monkeypatch.setattr(bridge, "APP_SECRET", "test-app-secret")
    ids = itertools.count(1)
    graph = []

    def fake_post(payload):
        graph.append(payload)
        return f"wamid.T{next(ids)}"
    monkeypatch.setattr(bridge, "_graph_post", fake_post)
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: None)
    monkeypatch.setattr(bridge, "download_media", lambda mid: None)
    bridge._engines.clear()
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(broker), PHONE, "Anh Tra Loi")
    B.open_session(UID, "whatsapp")
    graph.clear()
    yield bridge, graph
    bridge._engines.clear()


def test_graph_post_returns_the_whatsapp_message_id(monkeypatch, broker):
    import importlib
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))

    class Resp:
        status = 200
        def read(self):
            return json.dumps({"messaging_product": "whatsapp",
                               "messages": [{"id": "wamid.REAL1"}]}).encode()
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
    monkeypatch.setattr(bridge, "ACCESS_TOKEN", "t")
    monkeypatch.setattr(bridge, "PHONE_NUMBER_ID", "p")
    monkeypatch.setattr(bridge.urllib.request, "urlopen", lambda req, timeout=15: Resp())
    assert bridge._graph_post({"to": PHONE}) == "wamid.REAL1"
    assert bridge.wa_send_text(PHONE, "x") == "wamid.REAL1"


def test_whatsapp_tick_stores_id_quotes_and_uses_final_text_once(wa, monkeypatch):
    bridge, graph = wa
    a = _add("Thẻ 2PN", 3, 6, "card", channel="whatsapp")
    b = _add("Trùng 1PN", 4, 7, "dup", channel="whatsapp")
    monkeypatch.setenv("BRIDGE_ZALO_STYLES", "1")
    _sql("UPDATE bridge_relay_out SET quote_ref='wamid.IN', styles_json='[[0, 7, \"b\"]]'"
         " WHERE id IN (?,?)", (a, b))
    bridge._tick_once()
    ext = dict(_sql("SELECT id, ext_msg_id FROM bridge_relay_out WHERE id IN (?,?)", (a, b)))
    assert ext[a].startswith("wamid.T") and ext[b].startswith("wamid.T") and ext[a] != ext[b]
    assert graph[0]["context"] == {"message_id": "wamid.IN"}
    assert graph[0]["interactive"]["body"]["text"] == "*Thẻ 2PN*"
    assert graph[1]["context"] == {"message_id": "wamid.IN"}
    # WAUX 27/11: 4 lựa chọn gửi bằng danh sách bấm được của WhatsApp; thân tin vẫn đúng chữ cuối, không nối lần hai.
    assert graph[1]["interactive"]["body"]["text"] == "*Trùng 1*PN", "không nối lựa chọn lần hai"


def _post_event(bridge, msg):
    import hashlib
    import hmac
    import urllib.request
    from http.server import ThreadingHTTPServer
    srv = ThreadingHTTPServer(("127.0.0.1", 0), bridge.Handler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        body = {"object": "whatsapp_business_account", "entry": [{"changes": [{"value": {
            "messaging_product": "whatsapp", "messages": [{"timestamp": "1", **msg}]}}]}]}
        raw = json.dumps(body).encode()
        sig = "sha256=" + hmac.new(b"test-app-secret", raw, hashlib.sha256).hexdigest()
        req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/wa-webhook", data=raw,
                                     headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig})
        with urllib.request.urlopen(req, timeout=60) as r:
            assert r.status == 200
            r.read()
    finally:
        srv.shutdown()
        srv.server_close()


def test_whatsapp_quoted_text_and_quoted_button_use_context_id(wa):
    bridge, graph = wa
    a = _add("Thẻ 2PN", 3, 6, "card", channel="whatsapp")
    b = _add("Trùng 1PN", 4, 7, "dup", channel="whatsapp")
    B.mark_relay_sent(a, ext_msg_id="wamid.A")
    B.mark_relay_sent(b, ext_msg_id="wamid.B")
    _post_event(bridge, {"from": PHONE, "id": "in1", "type": "text", "text": {"body": "1"},
                         "context": {"from": "x", "id": "wamid.A"}})
    _post_event(bridge, {"from": PHONE, "id": "in2", "type": "interactive", "context": {"id": "wamid.B"},
                         "interactive": {"type": "button_reply", "button_reply": {"id": "n:3", "title": "x"}}})
    a_ = _answers()
    assert [(x["kind"], x["data"], x["tg_message_id"]) for x in a_] == [
        ("callback", "card:1", 6), ("callback", "dup:3", 7)], a_


# ------------------------------------------------------------------ R1 + R5 worker Zalo (save_cli)
def test_zalo_worker_passes_external_id_and_quote_ids(broker):
    a = _add("Thẻ 2PN", 3, 6, "card")
    b = _add("Trùng 1PN", 4, 7, "dup")
    reqs = [{"id": 1, "cmd": "relay_sent", "row_id": a, "ext_id": "8801"},
            {"id": 2, "cmd": "relay_sent", "row_id": b, "ext_id": "8802"},
            {"id": 3, "cmd": "answer", "tg_id": UID, "text": "2", "quote_ids": ["8802", "123"]}]
    out = subprocess.run([sys.executable, str(ROOT / "zalo_bridge" / "save_cli.py"), "worker"],
                         input="\n".join(json.dumps(r) for r in reqs) + "\n", capture_output=True,
                         text=True, encoding="utf-8", timeout=120,
                         env=dict(os.environ, BOT_DB_PATH=config.DB_PATH, PYTHONIOENCODING="utf-8"))
    lines = [json.loads(ln) for ln in out.stdout.splitlines() if ln.startswith("{")]
    assert len(lines) == 3, (out.stdout[-1000:], out.stderr[-2000:])
    assert lines[2]["result"]["kind"] == "callback" and lines[2]["result"]["quote"] == "matched"
    ext = dict(_sql("SELECT id, ext_msg_id FROM bridge_relay_out WHERE id IN (?,?)", (a, b)))
    assert ext == {a: "8801", b: "8802"}
    assert _answers()[-1]["data"] == "dup:2"


# ------------------------------------------------------------------ R7 log job
_SKIP = 'Execution of job "%s" skipped: maximum number of running instances reached (%d)'


def _skip_record(job):
    lg = logging.getLogger("apscheduler.scheduler")
    return lg.makeRecord(lg.name, logging.WARNING, __file__, 1, _SKIP,
                         (f"{job} (trigger: interval[0:00:00.250000], next run at: x)", 1), None)


def test_skip_warnings_of_the_bridge_job_are_collapsed_into_one_summary(caplog):
    from intake import feat_bridge as fb
    t = [1000.0]
    f = fb.install_skip_log_filter(clock=lambda: t[0])
    assert fb.install_skip_log_filter(clock=lambda: t[0]) is f
    lg = logging.getLogger("apscheduler.scheduler")
    assert lg.filters.count(f) == 1
    assert f.filter(_skip_record("outbox_send")), "job khác đi qua"
    for _ in range(3):
        assert not f.filter(_skip_record("bridge_outbox_send"))
    f.note_duration(4321)
    t[0] += 601
    with caplog.at_level(logging.INFO, logger="intake.feat_bridge"):
        assert not f.filter(_skip_record("bridge_outbox_send"))
    summary = [r.getMessage() for r in caplog.records if r.name == "intake.feat_bridge"]
    assert any("bỏ 3 lượt trong 10 phút" in m and "4321 ms" in m for m in summary), summary
    src = (ROOT / "bot.py").read_text(encoding="utf-8")
    assert src.index("install_skip_log_filter(") < src.index('name="bridge_outbox_send"')


def test_slow_bridge_row_logs_its_duration_without_payload(broker, monkeypatch, caplog):
    from broker_clients import feat_match
    db.queue_notification("bridge_answer", request_id=None,
                          payload={"broker_id": UID, "channel": "zalo", "kind": "text", "text": "BÍ MẬT 0905"})
    ticks = itertools.count(0, 2.5)
    monkeypatch.setattr(feat_match, "_clock", lambda: next(ticks))

    async def slow(ctx, n):
        return None
    monkeypatch.setattr(feat_match, "_handle_bridge_outbox_row", slow)
    with caplog.at_level(logging.INFO):
        asyncio.run(feat_match.send_bridge_outbox(None))
    msgs = [r.getMessage() for r in caplog.records]
    assert any("bridge outbox bridge_answer chạy 2500 ms" in m for m in msgs), msgs
    assert not any("BÍ MẬT" in m or "0905" in m for m in msgs)
