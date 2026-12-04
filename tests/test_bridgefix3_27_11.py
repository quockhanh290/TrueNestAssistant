"""ACCEPTANCE BRIDGEFIX3 (Khanh 27/11, đặc tả .coord/bridgefix3/spec.md) — viết trước code, người code không sửa tệp này.

Lỗi thử thật 27/11 (giờ VN): 15:30:48 bài WA tới -> phiên cầu đổi sang whatsapp; 15:31:24 Zalo trả lời "1" bị nuốt
(no_session); 15:30:50 ảnh Zalo lẻ ghép vào bài WA (gap_s=376 level=sure); câu giữ bài hứa "sau đó vẫn gửi được" nhưng
câu 10 phút lại báo "đã đưa vào Cần xem".

Mục 1 (chú thích ảnh Zalo) và phần core.js của mục 3 nằm ở zalo_bridge/test_bridgefix3.js (chạy qua test cuối tệp).
Ở đây: mục 2 (mỗi kênh một phiên), 3 (bridge_save + cầu WA), 4 (không ghép chéo kênh), 5 (ảnh muộn > 10 phút, câu chữ).

Giao diện test giả định (người code làm khớp):
- db/bridge.py: open_session / active_channel(b, channel=None) / refresh_session / purge theo khoá (broker_id, channel).
- tg_listings.source_channel TEXT: 'zalo' | 'whatsapp' | 'telegram'; NULL = căn cũ, không rõ kênh.
- intake/review_queue.bridge_join_candidates(broker_id, received_at, now=None, channel=None) và
  bridge_suggestion(broker_id, received_at, now=None, channel=None).
- Log "bridge join ... photo_ch=<kênh> target_ch=<kênh>".
- Câu cố định: TEXT_WAIT_REVIEW_NEW, EXPIRED_ANSWER (bên dưới).
"""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

from test_bridgefix2_27_11 import _COMPLETE, _rid_photos, _rid_texts  # noqa: F401
from test_bridgefix2_m5_27_11 import WA_BTN, ZALO_BTN, _buttons, _final_markup_of

ROOT = Path(__file__).resolve().parents[1]
UID = 7_250_011                     # môi giới của tests/bridgefix_driver.py
TEXT_WAIT_REVIEW_NEW = ("Bài này đã 10 phút chưa có ảnh, em vẫn giữ 5 ngày. "
                        "Anh gửi ảnh sau, em sẽ hỏi có ghép vào bài này không.")   # BRIDGETEXT C1 (Khanh 03/12)
REVIEW_TEXT_OLD = "Em chưa chắc tin này đi với ảnh nào, đã đưa vào mục Cần xem trong TrueNest để anh ghép."
REVIEW_PHOTO = "Em chưa chắc {n} ảnh này thuộc bài nào, đã đưa vào mục Cần xem trong TrueNest để anh ghép."
EXPIRED_ANSWER = ("Câu hỏi này đã hết hạn trả lời ở đây. Anh mở bot TrueNest trên Telegram để trả lời, "
                  "hoặc gửi lại bài vào đây nhé.")
JOIN_ASK = re.compile(r"^Ghép (\d+ )?ảnh này vào bài")


# ====================================================================== hạ tầng
@pytest.fixture
def broker(tmp_path, monkeypatch):
    from core import config
    import db
    from db import whatsapp as wam
    from db import zalo as zdb
    path = str(tmp_path / "bf3.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.delenv("BRIDGE_ZALO_STYLES", raising=False)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_fix3", "Anh Cau Fix")
    db.update_broker(UID, pronoun="anh", phone="0905123456", display_name="Anh Fix")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(UID, "premium", days=0)
    return path


def _story(path, photos, story, channel="zalo"):
    spec = {"broker": UID, "photos": photos, "channel": channel, "story": story}
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridgefix_driver.py"), path, json.dumps(spec)],
                         capture_output=True, text=True, encoding="utf-8", timeout=240,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, (out.returncode, out.stderr[-3000:])
    return json.loads(line[-1][len("BRJSON "):])


def _steps(res, name):
    return [s for s in res["steps"] if s["step"] == name]


def _rows_between(res, i, j=None):
    lo = res["steps"][i]["n_relay"]
    hi = res["steps"][j]["n_relay"] if j is not None else len(res["relay"])
    return res["relay"][lo:hi]


def _field_rows(relay, field):
    return [r for r in relay if any(f":{field}:" in str(o.get("data") or "") for o in r["options"])]


def _sql(path, q, args=()):
    with sqlite3.connect(path) as c:
        return c.execute(q, args).fetchall()


def _listing_channels(path):
    cols = {r[1] for r in _sql(path, "PRAGMA table_info(tg_listings)")}
    assert "source_channel" in cols, "mục 4: tg_listings phải có cột source_channel"
    return [r[0] for r in _sql(path, "SELECT source_channel FROM tg_listings WHERE broker_id=? ORDER BY created_at",
                               (UID,))]


def _photo_holds(src=None):
    from db import paste_drafts
    rows = paste_drafts.list_photo_holds(UID)
    return [r for r in rows if src is None or r.get("forward_source") == src]


def _review_stray(src):
    from intake import review_queue
    return [i for i in review_queue.list_items(UID)
            if i.get("kind") in ("stray", "photohold") and i.get("source") == src]


def _join_logs(res):
    return [m for m in res["logs"] if m.startswith("bridge join")]


# ====================================================================== 2. mỗi kênh một phiên (DB)
def test_2_open_session_keeps_one_row_per_channel(broker):
    from db import bridge as B
    B.open_session(UID, "zalo")
    B.open_session(UID, "whatsapp")
    assert B.active_channel(UID, channel="zalo") == "zalo", \
        "mở phiên WA không được xoá phiên Zalo (mỗi kênh một phiên, Khanh 27/11)"
    assert B.active_channel(UID, channel="whatsapp") == "whatsapp", "phiên WA vẫn còn"


def test_2_active_channel_without_channel_is_the_newest_live_session(broker):
    from db import bridge as B
    t = time.time()
    B.open_session(UID, "zalo", now=t - 100)
    B.open_session(UID, "whatsapp", now=t - 50)
    assert B.active_channel(UID, now=t) == "whatsapp", "không truyền kênh: kênh có last_at mới nhất"
    assert B.refresh_session(UID, "zalo", now=t) is True, "làm mới phiên Zalo chỉ đụng dòng Zalo, phải được"
    assert B.active_channel(UID, now=t + 1) == "zalo", "Zalo vừa làm mới -> thành phiên mới nhất"
    assert B.active_channel(UID, channel="whatsapp", now=t + 1) == "whatsapp", "phiên WA không bị đụng"


def test_2_one_channel_expired_the_other_still_works(broker):
    from db import bridge as B
    t = time.time()
    B.open_session(UID, "zalo", now=t - 60)
    B.open_session(UID, "whatsapp", now=t - B.SESSION_SECONDS - 60)
    assert B.active_channel(UID, channel="whatsapp", now=t) is None, "phiên WA quá 30 phút -> hết hạn"
    assert B.active_channel(UID, channel="zalo", now=t) == "zalo", "phiên Zalo còn hạn vẫn hoạt động"
    assert B.active_channel(UID, now=t) == "zalo", "không truyền kênh: chỉ tính phiên còn hạn"
    assert B.refresh_session(UID, "whatsapp", now=t) is False, "không làm sống lại phiên đã hết hạn"
    assert B.refresh_session(UID, "zalo", now=t) is True


def test_2_purge_drops_only_the_expired_channel(broker):
    from db import bridge as B
    t = time.time()
    B.open_session(UID, "zalo", now=t - 60)
    B.open_session(UID, "whatsapp", now=t - B.SESSION_SECONDS - 3600)
    B.purge(now=t)
    rows = _sql(broker, "SELECT channel FROM bridge_sessions WHERE broker_id=?", (UID,))
    assert [r[0] for r in rows] == ["zalo"], ("dọn phiên: chỉ xoá dòng hết hạn, giữ dòng kênh còn hạn", rows)


def test_2_bridge_save_answer_on_zalo_after_wa_session_opened(broker):
    """Ca 15:31: bài WA mở phiên WA sau, Zalo trả lời vẫn tới được bot (không no_session)."""
    import bridge_save
    from db import bridge as B
    B.open_session(UID, "zalo")
    B.open_session(UID, "whatsapp")
    res = bridge_save.answer_to_bot(UID, "1", "zalo")
    assert res.get("error") != "no_session", ("Zalo còn phiên thì không được trả no_session", res)


def test_3_bridge_save_no_session_still_reports_no_session(broker):
    import bridge_save
    from db import bridge as B
    t = time.time()
    assert bridge_save.answer_to_bot(UID, "1", "zalo") == {"ok": False, "error": "no_session"}, \
        "không có phiên: trả no_session như cũ"
    B.open_session(UID, "whatsapp")
    B.open_session(UID, "zalo", now=t - B.SESSION_SECONDS - 60)
    assert bridge_save.answer_to_bot(UID, "1", "zalo") == {"ok": False, "error": "no_session"}, \
        "phiên Zalo hết hạn (WA còn) -> vẫn no_session cho Zalo"


def _old_schema_db(path, rows):
    with sqlite3.connect(path) as c:
        c.execute("DROP TABLE IF EXISTS bridge_sessions")
        c.execute("CREATE TABLE bridge_sessions (broker_id INTEGER PRIMARY KEY, channel TEXT NOT NULL,"
                  " last_at REAL NOT NULL)")
        c.executemany("INSERT INTO bridge_sessions VALUES (?,?,?)", rows)


def test_2_migrate_old_one_row_per_broker_table(broker):
    from db import bridge as B
    t = time.time()
    _old_schema_db(broker, [(UID, "zalo", t - 30), (UID + 1, "whatsapp", t - 20)])
    assert B.active_channel(UID, channel="zalo", now=t) == "zalo", "dữ liệu cũ đọc được sau migrate"
    assert B.active_channel(UID + 1, now=t) == "whatsapp", "dữ liệu cũ của môi giới khác giữ nguyên"
    B.open_session(UID, "whatsapp", now=t)
    assert B.active_channel(UID, channel="zalo", now=t) == "zalo", \
        "sau migrate, mở WA không xoá dòng Zalo cũ (khoá (broker_id, channel))"
    pk = [r[1] for r in sorted(_sql(broker, "PRAGMA table_info(bridge_sessions)"), key=lambda r: r[5]) if r[5]]
    assert sorted(pk) == ["broker_id", "channel"], ("khoá chính bảng mới là (broker_id, channel)", pk)


def test_2_migrate_is_safe_in_parallel(broker):
    from db import bridge as B
    from db.core import connect
    t = time.time()
    _old_schema_db(broker, [(UID, "zalo", t - 30)])
    errors = []

    def run():
        try:
            c = connect()
            try:
                B.migrate(c)
                c.commit()
            finally:
                c.close()
        except Exception as exc:  # noqa: BLE001 - test đọc
            errors.append(repr(exc))
    ths = [threading.Thread(target=run) for _ in range(4)]
    for th in ths:
        th.start()
    for th in ths:
        th.join(20)
    assert not errors, ("migrate chạy song song phải an toàn như các migrate hiện có", errors)
    assert B.active_channel(UID, channel="zalo", now=t) == "zalo", "không mất dòng cũ khi migrate song song"
    assert len(_sql(broker, "SELECT * FROM bridge_sessions")) == 1, "không nhân đôi dòng"


# ====================================================================== 2. định tuyến tin bot -> đúng kênh (driver)
def test_2_zalo_answers_after_wa_post_reach_the_zalo_question(broker):
    """Ca 15:30-15:31: bài Zalo đang hỏi số phòng ngủ, bài WA (chỉ chữ) tới sau, Zalo trả lời "1" trích câu hỏi."""
    texts = _rid_texts()
    pa = _rid_photos(0, 2)
    res = _story(broker, pa, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_ZA"}},           # 0
        {"wait_card": 20}, {"quiet": 1.5}, {"mark_sent": True},                           # 1-3
        {"answer": {"text": "1", "quote": "card", "src_ref": "ZR1"}},                     # 4 lưu nháp -> hỏi PN
        {"quiet": 2.5}, {"mark_sent": True},                                              # 5-6
        {"forward": {"text": texts[2], "src_ref": "SRC_WB", "channel": "whatsapp"}},     # 7 bài WA chỉ chữ
        {"quiet": 2.0}, {"mark_sent": True},                                              # 8-9
        {"answer": {"text": "1", "quote": "field:bedrooms", "src_ref": "ZR2", "channel": "zalo"}},  # 10
        {"quiet": 2.5}])                                                                  # 11
    relay = res["relay"]
    q = _field_rows(relay, "bedrooms")
    assert q, ("tiền đề: bot hỏi số phòng ngủ qua cầu", [r["text"][:40] for r in relay])
    assert {r["channel"] for r in q} == {"zalo"}, ("câu hỏi trường của bài Zalo chỉ đi Zalo",
                                                   [(r["channel"], r["text"][:30]) for r in q])
    wa_rows = _rows_between(res, 7, 9)
    assert wa_rows and {r["channel"] for r in wa_rows} == {"whatsapp"}, \
        ("tin bot cho bài WA chỉ đi WA", [(r["channel"], r["text"][:30]) for r in wa_rows])
    ans = _steps(res, "answer")[1]["result"]
    assert ans.get("ok") is True and ans.get("kind") == "callback", \
        ("Zalo trả lời '1' trích câu hỏi -> bấm nút trên Telegram, không bị nuốt", ans)
    last = _final_markup_of(res, q[0]["tg_message_id"])
    assert [b.get("text") for b in (_buttons(last) if last else [])] == [ZALO_BTN], \
        ("tin câu hỏi trên Telegram sửa như BRIDGEFIX2: đúng 1 nút 'Đã xử lý bên Zalo'", last and last["m"])
    after = [r for r in _rows_between(res, 10) if r["options"]]
    assert all(r["channel"] == "zalo" for r in after), \
        ("câu hỏi kế tiếp của bài Zalo vẫn đi Zalo", [(r["channel"], r["text"][:30]) for r in after])
    assert _listing_channels(broker) == ["zalo"], "căn tạo từ bài Zalo ghi source_channel='zalo'"


def test_2_b1_each_channel_answers_its_own_open_question(broker):
    """B1 (điều phối 27/11): phiên Zalo và WA cùng mở, mỗi kênh một câu hỏi mở. Trả lời Zalo bấm đúng câu Zalo,
    trả lời WA bấm đúng câu WA; tin Telegram của câu đó đổi, câu kia giữ nút. Đột biến khoá về broker_id -> đỏ."""
    texts = _rid_texts()
    pa, pb = _rid_photos(0, 2), _rid_photos(2, 2)
    res = _story(broker, pa + pb, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_ZA"}},                       # 0
        {"wait_card": 20}, {"quiet": 1.0}, {"mark_sent": True},                                       # 1-3
        {"answer": {"text": "1", "quote": "card", "src_ref": "ZR1", "channel": "zalo"}},             # 4 -> câu hỏi Zalo
        {"quiet": 0.8},                                                                               # 5
        {"forward": {"text": texts[3], "photos": pb, "src_ref": "SRC_WB", "channel": "whatsapp"}},  # 6
        {"wait_card": 15, "new": True}, {"quiet": 1.0}, {"mark_sent": True},                          # 7-9
        {"answer": {"text": "1", "quote": "card", "src_ref": "WR1", "channel": "whatsapp"}},         # 10 -> câu hỏi WA
        {"quiet": 0.8}, {"mark_sent": True},                                                          # 11-12
        {"answer": {"text": "1", "quote": "last_options", "src_ref": "ZR2", "channel": "zalo"}},     # 13 trả lời Zalo
        {"quiet": 0.8},                                                                               # 14
        {"answer": {"text": "1", "quote": "last_options", "src_ref": "WR2", "channel": "whatsapp"}},  # 15 trả lời WA
        {"quiet": 0.8}])                                                                              # 16

    def _q(lo, hi, ch):
        return [r for r in _rows_between(res, lo, hi) if r["channel"] == ch and any(
            str(o.get("data") or "").startswith("editval:") for o in r["options"])]
    zq, wq = _q(4, 6, "zalo"), _q(10, 12, "whatsapp")
    assert zq and wq, ("mỗi bài hỏi trường thiếu trên đúng kênh của nó",
                       [(r["channel"], r["text"][:30]) for r in res["relay"]])
    a = _steps(res, "answer")
    assert all(s["result"].get("ok") for s in a), ("mọi câu trả lời phải tới bot", [s["result"] for s in a])
    zrow = next(r for r in res["relay"] if r["id"] == zq[-1]["id"])
    wrow = next(r for r in res["relay"] if r["id"] == wq[-1]["id"])
    assert zrow.get("answered_at") is not None and wrow.get("answered_at") is not None, \
        "trả lời Zalo bấm câu Zalo, trả lời WA bấm câu WA"
    z_last = _final_markup_of(res, zq[-1]["tg_message_id"])
    assert [b.get("text") for b in (_buttons(z_last) if z_last else [])] == [ZALO_BTN], \
        "câu Zalo được bấm -> tin Telegram của nó còn đúng nút 'Đã xử lý bên Zalo'"
    cut = next(i for i, c in enumerate(res["calls"]) if c["m"] == "_step" and c["t"] == a[2]["t"])
    w_mid = _final_markup_of({"calls": res["calls"][:cut]}, wq[-1]["tg_message_id"])
    w_btns = [b.get("callback_data") or "" for b in (_buttons(w_mid) if w_mid else [])]
    assert any(d.startswith("editval:") for d in w_btns), \
        ("sau khi Zalo trả lời, câu WA (chưa trả lời) giữ nguyên nút", w_btns)
    w_last = _final_markup_of(res, wq[-1]["tg_message_id"])
    assert [b.get("text") for b in (_buttons(w_last) if w_last else [])] == [WA_BTN], \
        "câu WA được bấm -> 'Đã xử lý bên WhatsApp'"


def test_2_one_channel_expired_other_keeps_routing(broker):
    texts = _rid_texts()
    pa = _rid_photos(0, 2)
    res = _story(broker, pa, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_ZA"}},           # 0
        {"wait_card": 20}, {"quiet": 1.5}, {"mark_sent": True},                           # 1-3
        {"answer": {"text": "1", "quote": "card", "src_ref": "ZR1"}},                     # 4
        {"quiet": 2.5}, {"mark_sent": True},                                              # 5-6
        {"forward": {"text": texts[2], "src_ref": "SRC_WB", "channel": "whatsapp"}},     # 7
        {"quiet": 2.0}, {"mark_sent": True},                                              # 8-9
        {"expire_session": "whatsapp"},                                                   # 10
        {"answer": {"text": "1", "quote": "field:bedrooms", "src_ref": "ZR2", "channel": "zalo"}},  # 11
        {"quiet": 2.5}])
    ans = _steps(res, "answer")[1]["result"]
    assert ans.get("ok") is True, ("phiên WA hết hạn, phiên Zalo còn -> Zalo vẫn trả lời được", ans)
    after = _rows_between(res, 11)
    assert after and all(r["channel"] == "zalo" for r in after), \
        ("tin bot sau đó đi Zalo (kênh còn phiên)", [(r["channel"], r["text"][:30]) for r in after])


# ====================================================================== 3. cầu WA: không phiên thì báo lại
@pytest.fixture
def wa(monkeypatch, broker):
    import importlib
    import itertools
    from db import whatsapp as wam
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))
    ids = itertools.count(1)
    graph, forwards = [], []
    monkeypatch.setattr(bridge, "_graph_post", lambda p: graph.append(p) or f"wamid.T{next(ids)}")
    monkeypatch.setattr(bridge, "wa_send_reaction", lambda *a, **k: True)
    monkeypatch.setattr(bridge, "tg_send", lambda tid, text: None)
    monkeypatch.setattr(bridge, "download_media", lambda mid: None)
    monkeypatch.setattr(bridge, "do_forward", lambda *a, **k: forwards.append(a) or True)
    bridge._engines.clear()
    phone = "84905111222"
    wam.redeem_wa_pairing_code(wam.create_wa_pairing_code(UID), phone, "Anh Fix")
    yield bridge, graph, forwards, phone
    bridge._engines.clear()


def _wa_texts(graph):
    out = []
    for p in graph:
        body = (p.get("text") or {}).get("body") or ((p.get("interactive") or {}).get("body") or {}).get("text")
        out.append(body or "")
    return out


def _expired_re():
    """Câu cố định EXPIRED_ANSWER; chỉ chữ xưng hô đầu câu thứ hai theo cách cầu đang dùng."""
    return re.compile(r"^Câu hỏi này đã hết hạn trả lời ở đây\. (Anh|Chị|Anh/chị|Anh/Chị) "
                      r"mở bot TrueNest trên Telegram để trả lời, hoặc gửi lại bài vào đây nhé\.$")


@pytest.mark.parametrize("text, quote", [("1", ""), (" 2. ", ""), ("cọc 1 tháng", "wamid.OLDQ")])
def test_3_wa_short_answer_without_session_gets_one_notice(wa, caplog, text, quote):
    bridge, graph, forwards, phone = wa
    import logging
    caplog.set_level(logging.INFO)
    from batch import Event
    meta = {"quote_id": quote} if quote else {}
    bridge.route_event(phone, Event(sender=phone, kind="text", body=text, msg_id="wamid.IN1", meta=meta))
    rx = _expired_re()
    said = [t for t in _wa_texts(graph) if rx.match(t)]
    assert len(said) == 1, ("WA: không phiên + câu trả lời ngắn -> đúng 1 câu báo hết hạn", _wa_texts(graph))
    assert any("bridge answer drop why=no_session" in r.getMessage() for r in caplog.records), \
        "log drop có lý do, không id, không nội dung"
    drops = [r.getMessage() for r in caplog.records if "bridge answer drop" in r.getMessage()]
    assert all(re.fullmatch(r"bridge answer drop why=\w+", m) for m in drops), \
        ("log drop chỉ ghi lý do, không id, không nội dung", drops)


def test_3_wa_long_post_without_session_goes_to_batch_no_notice(wa):
    bridge, graph, forwards, phone = wa
    from batch import Event
    post = _rid_texts()[1][:280]
    bridge.route_event(phone, Event(sender=phone, kind="text", body=post, msg_id="wamid.IN2"))
    rx = _expired_re()
    assert not [t for t in _wa_texts(graph) if rx.match(t)], "bài mới không phiên: không câu báo hết hạn"
    assert bridge._engines.get(phone) is not None and bridge._engines[phone].batches, \
        "bài mới vẫn vào lô như cũ"


def test_3_wa_with_session_answers_as_before(wa):
    bridge, graph, forwards, phone = wa
    from db import bridge as B
    from batch import Event
    B.open_session(UID, "whatsapp")
    bridge.route_event(phone, Event(sender=phone, kind="text", body="1", msg_id="wamid.IN3"))
    rx = _expired_re()
    assert not [t for t in _wa_texts(graph) if rx.match(t)], "có phiên -> như cũ, không báo hết hạn"


# ====================================================================== 4. không ghép chéo kênh (đơn vị)
def _set_channel(path, lid, ch):
    with sqlite3.connect(path) as c:
        c.execute("UPDATE tg_listings SET source_channel=? WHERE id=?", (ch, lid))


def test_4_join_candidates_filter_by_channel_and_skip_unknown(broker):
    import db
    from intake import review_queue
    t = time.time()
    dz, _ = db.create_paste_draft(UID, UID, raw_text="Cho thuê căn hộ 1PN Sơn Trà 7tr", source="forward",
                                  forward_source="Zalo", now=t - 60)
    dw, _ = db.create_paste_draft(UID, UID, raw_text="Cho thuê căn hộ 2PN Hải Châu 9tr", source="forward",
                                  forward_source="WhatsApp", now=t - 50)
    dt, _ = db.create_paste_draft(UID, UID, raw_text="Cho thuê nhà 3PN Ngũ Hành Sơn 12tr", source="forward",
                                  forward_source=None, now=t - 40)
    lz = db.create_listing(UID, parsed={"bedrooms": 1, "price_vnd": 7_000_000}, photo_file_ids=["p"],
                           status="draft")
    lnull = db.create_listing(UID, parsed={"bedrooms": 2, "price_vnd": 8_000_000}, photo_file_ids=["p"],
                              status="draft")
    _set_channel(broker, lz, "zalo")
    _set_channel(broker, lnull, None)

    def ids(ch):
        return {c["target_id"] for c in review_queue.bridge_join_candidates(UID, t + 1, channel=ch)}
    assert ids("zalo") == {dz["id"], lz}, "ảnh Zalo: chỉ đích Zalo (bài giữ + căn), không WA, không Telegram"
    assert ids("whatsapp") == {dw["id"]}, "ảnh WA: chỉ đích WA"
    assert ids("telegram") == {dt["id"]}, "ảnh Telegram: chỉ đích Telegram (forward_source NULL)"
    assert lnull not in ids("zalo") | ids("whatsapp") | ids("telegram"), \
        "căn cũ source_channel NULL = không rõ kênh: không bao giờ là đích"


def test_4_suggestion_and_review_targets_same_channel_only(broker):
    """Cần xem chỉ gợi ý đích cùng kênh: ảnh Zalo đang giữ, bài WA mới hơn bài Zalo."""
    import db
    from intake import review_queue
    t = time.time()
    dz, _ = db.create_paste_draft(UID, UID, raw_text="Cho thuê căn hộ 1PN Sơn Trà 7tr", source="forward",
                                  forward_source="Zalo", now=t - 60)
    dw, _ = db.create_paste_draft(UID, UID, raw_text="Cho thuê căn hộ 2PN Hải Châu 9tr", source="forward",
                                  forward_source="WhatsApp", now=t - 30)
    sug, _ = review_queue.bridge_suggestion(UID, t, channel="zalo")
    assert sug and sug["target_id"] == dz["id"], ("gợi ý cho ảnh Zalo là bài Zalo, không phải bài WA mới hơn", sug)
    hold_id = db.hold_photos_for_choice(UID, ["fz1"], forward_source="Zalo")
    item = next(i for i in review_queue.list_items(UID) if i.get("kind") == "stray")
    assert (item.get("suggest") or {}).get("target_id") == dz["id"], \
        ("mục ảnh Zalo ở Cần xem gợi ý bài Zalo", item.get("suggest"))
    raw_id = hold_id if isinstance(hold_id, str) else hold_id.get("id")
    detail = review_queue.get_item(UID, "stray", raw_id)
    targets = {x["target_id"] for x in detail.get("targets") or []}
    assert dz["id"] in targets and dw["id"] not in targets, ("màn Cần xem: đích chỉ cùng kênh", targets)


def test_5_kept_notice_bridge_promises_to_ask_later(broker):
    import db
    from intake import feat_intake
    row, _ = db.create_paste_draft(UID, UID, raw_text=_rid_texts()[1], source="forward", forward_source="Zalo")
    text = feat_intake._kept_notice(row, broker_id=UID, bridge=True)
    text = text if isinstance(text, str) else json.dumps(text, ensure_ascii=False)
    assert "ảnh gửi sau em sẽ hỏi anh ghép" in text, ("câu giữ bài bản cầu đổi vế 'sau đó vẫn gửi được'", text)
    assert "vẫn gửi được" not in text, text
    assert "10 phút" in text and "5 ngày" in text, "vẫn đúng một câu có cả 10 phút và 5 ngày"


# ====================================================================== 4. không ghép chéo kênh (driver)
def test_4_wa_photo_after_zalo_text_is_not_joined(broker):
    texts = _rid_texts()
    pw = _rid_photos(4, 1)
    res = _story(broker, pw, [
        {"forward": {"text": texts[3], "src_ref": "SRC_ZT"}},                          # 0 chữ Zalo
        {"quiet": 1.5},                                                                 # 1
        {"forward": {"photos": pw, "src_ref": "SRC_WP", "channel": "whatsapp"}},       # 2 ảnh WA
        {"quiet": 2.5}])
    relay = res["relay"]
    assert not any(r["text"].startswith("Đã ghép") for r in relay), \
        ("ảnh WA không ghép vào chữ Zalo (Khanh: chỉ ghép cùng kênh)", [r["text"][:40] for r in relay])
    assert not any(JOIN_ASK.match(r["text"]) for r in relay), "khác kênh bị loại hẳn, không hạ xuống hỏi"
    assert not any(x["n_photos"] for x in res["listings"]), "không căn nào nhận ảnh WA"
    assert _review_stray("WhatsApp"), "ảnh WA vào Cần xem"
    wa_rows = _rows_between(res, 2)
    assert REVIEW_PHOTO.format(n=1) in [r["text"] for r in wa_rows if r["channel"] == "whatsapp"], \
        ("câu báo Cần xem đi WA", [(r["channel"], r["text"][:40]) for r in wa_rows])
    logs = _join_logs(res)
    assert logs and all("photo_ch=whatsapp" in m for m in logs), ("log bridge join ghi photo_ch", logs)
    assert not any("level=sure" in m or "level=suggest" in m for m in logs), logs


def test_4_wa_text_does_not_take_a_held_zalo_photo(broker):
    texts = _rid_texts()
    pz = _rid_photos(4, 1)
    res = _story(broker, pz, [
        {"forward": {"photos": pz, "src_ref": "SRC_ZP"}},                              # 0 ảnh Zalo lẻ
        {"quiet": 2.0},                                                                 # 1
        {"forward": {"text": texts[3], "src_ref": "SRC_WT", "channel": "whatsapp"}},   # 2 chữ WA
        {"quiet": 2.5}])
    assert not any(x["n_photos"] for x in res["listings"]), "chữ WA không nhận ảnh Zalo đang giữ"
    assert not any(r["text"].startswith("Đã ghép") for r in res["relay"]), [r["text"][:40] for r in res["relay"]]
    assert len(_photo_holds("Zalo")) == 1, "ảnh Zalo vẫn nằm chờ"


def test_4_zalo_photo_2s_after_zalo_post_still_joins_even_as_listing(broker):
    """Hồi quy ca 15:29: chữ Zalo đã thành căn (có ảnh, thẻ), ảnh Zalo 2 s sau vẫn ghép. Căn mới ghi kênh 'zalo'."""
    texts = _rid_texts()
    pa, p2 = _rid_photos(0, 1), _rid_photos(1, 1)
    res = _story(broker, pa + p2, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_ZA"}},
        {"wait_card": 20}, {"quiet": 1.0},
        {"forward": {"photos": p2, "src_ref": "SRC_ZP2"}},
        {"quiet": 2.5}])
    assert len(res["listings"]) == 1 and res["listings"][0]["n_photos"] == 2, \
        ("ảnh Zalo 2 s sau bài Zalo (đã thành căn) vẫn ghép", res["listings"])


def test_4_zalo_photo_2s_after_zalo_text_joins(broker):
    texts = _rid_texts()
    p = _rid_photos(1, 1)
    res = _story(broker, p, [
        {"forward": {"text": texts[1], "src_ref": "SRC_ZT"}},
        {"sleep": 2},
        {"forward": {"photos": p, "src_ref": "SRC_ZP"}},
        {"wait_card": 15}, {"quiet": 1.0}])
    assert any(r["text"].startswith("Đã ghép 1 ảnh vào bài") for r in res["relay"]), \
        ("hồi quy: ảnh Zalo 2 s sau chữ Zalo vẫn tự ghép", [r["text"][:40] for r in res["relay"]])
    assert any(x["n_photos"] == 1 for x in res["listings"])


def test_4_legacy_listing_without_channel_is_never_a_target(broker):
    """Điều phối 27/11: căn cũ source_channel NULL + ảnh Zalo 2 s sau -> không ghép, vào Cần xem."""
    texts = _rid_texts()
    pa, p2 = _rid_photos(0, 1), _rid_photos(1, 1)
    res = _story(broker, pa + p2, [
        {"forward": {"text": texts[1], "photos": pa, "src_ref": "SRC_ZA"}},   # 0
        {"wait_card": 20}, {"quiet": 1.0},                                     # 1-2
        {"legacy_channel": True},                                              # 3
        {"forward": {"photos": p2, "src_ref": "SRC_ZP2"}},                    # 4
        {"quiet": 2.5}])
    assert _steps(res, "legacy_channel")[0].get("has_column"), "tiền đề: có cột tg_listings.source_channel"
    assert [x["n_photos"] for x in res["listings"]] == [1], \
        ("căn không rõ kênh không bao giờ là đích tự ghép", res["listings"])
    assert _review_stray("Zalo"), "ảnh vào Cần xem"


def test_4_plain_telegram_photo_does_not_join_a_held_zalo_post(broker):
    texts = _rid_texts()
    pt = _rid_photos(4, 1)
    res = _story(broker, pt, [
        {"forward": {"text": texts[3], "src_ref": "SRC_ZT"}},   # 0 chữ Zalo đang giữ
        {"quiet": 1.5},
        {"tg_photo": 0, "label": "Chị Hoa"},                     # 2 ảnh forward thẳng trên Telegram
        {"quiet": 3.0}])
    import db
    from db import paste_drafts
    zalo_drafts = [r for r in paste_drafts.list_paste_drafts(UID) if r.get("forward_source") == "Zalo"]
    assert zalo_drafts and not any(r.get("photo_file_ids") for r in zalo_drafts), \
        "bài Zalo đang giữ không nhận ảnh Telegram"
    zalo_listings = [x for x in res["listings"] if x["n_photos"]
                     and (db.get_listing(x["id"]) or {}).get("forward_source") == "Zalo"]
    assert not zalo_listings, "không căn Zalo nào nhận ảnh Telegram"
    assert not any(r["text"].startswith("Đã ghép") for r in res["relay"]), [r["text"][:40] for r in res["relay"]]


def test_4_zalo_text_takes_only_the_zalo_photo_when_both_held(broker):
    texts = _rid_texts()
    pz, pw = _rid_photos(4, 1), _rid_photos(5, 1)
    res = _story(broker, pz + pw, [
        {"forward": {"photos": pz, "src_ref": "SRC_ZP"}},                          # 0 ảnh Zalo lẻ
        {"quiet": 1.5},
        {"forward": {"photos": pw, "src_ref": "SRC_WP", "channel": "whatsapp"}},   # 2 ảnh WA lẻ
        {"quiet": 1.5},
        {"forward": {"text": texts[3], "src_ref": "SRC_ZT"}},                      # 4 bài Zalo
        {"quiet": 2.5}])
    assert [x["n_photos"] for x in res["listings"] if x["n_photos"]] == [1], \
        ("bài Zalo nhận đúng 1 ảnh Zalo", res["listings"])
    assert len(_photo_holds("WhatsApp")) == 1 and not _photo_holds("Zalo"), \
        ("ảnh WA vẫn chờ, ảnh Zalo đã được nhận", [h.get("forward_source") for h in _photo_holds()])


def test_4_telegram_listing_records_channel_telegram(broker):
    texts = _rid_texts()
    p = _rid_photos(1, 1)
    res = _story(broker, p, [{"tg_text": texts[1]}, {"quiet": 1.0}, {"tg_photo": 0}, {"wait_card": 15}])
    assert res["listings"], "tiền đề: forward Telegram tạo căn"
    assert set(_listing_channels(broker)) == {"telegram"}, "căn mới từ Telegram ghi source_channel='telegram'"


# ====================================================================== 5. ảnh muộn > 10 phút (driver)
def _late_story(broker, answer=None, extra_text=False, text_channel="zalo"):
    texts = _rid_texts()
    p = _rid_photos(6, 1)
    story = [{"forward": {"text": texts[3], "src_ref": "SRC_T1", "channel": text_channel}}, {"quiet": 1.5}]
    if extra_text:
        story += [{"forward": {"text": texts[5], "src_ref": "SRC_T2"}}, {"quiet": 1.5}]
    story += [{"age": 900}, {"forward": {"photos": p, "src_ref": "SRC_LATE"}}, {"quiet": 2.5}]
    if answer:
        story += [{"mark_sent": True},
                  {"answer": {"text": answer, "quote": "last_options", "src_ref": "S_ANS", "channel": "zalo"}},
                  {"quiet": 2.5}]
    return _story(broker, p, story)


def _ask_rows(res):
    return [r for r in res["relay"] if JOIN_ASK.match(r["text"]) and r["options"]]


def test_5_late_zalo_photo_single_post_asks_and_yes_joins(broker):
    res = _late_story(broker, answer="1")
    ask = _ask_rows(res)
    assert len(ask) == 1 and ask[0]["channel"] == "zalo", \
        ("ảnh Zalo 15 phút sau bài chữ Zalo duy nhất -> hỏi 'Ghép ảnh này vào bài …?'",
         [r["text"][:40] for r in res["relay"]])
    assert [o["label"] for o in ask[0]["options"]] == ["Có", "Không"], ask[0]["options"]
    assert _steps(res, "answer")[0]["result"].get("kind") == "callback"
    assert any(x["n_photos"] == 1 for x in res["listings"]) or any(
        r["text"].startswith("Đã ghép 1 ảnh") for r in res["relay"]), "Có -> ghép như sure"


def test_5_late_zalo_photo_no_goes_to_review(broker):
    res = _late_story(broker, answer="2")
    assert len(_ask_rows(res)) == 1, "tiền đề: có câu hỏi Có/Không"
    assert not any(x["n_photos"] for x in res["listings"]), "Không -> không ghép"
    assert _review_stray("Zalo"), "Không -> ảnh vào Cần xem"


def test_5_two_held_posts_ask_which_post(broker):
    """BRIDGETEXT C1 (Khanh 03/12, thay quyết định cũ «2 bài không hỏi»): hỏi «của bài nào» bằng số."""
    res = _late_story(broker, extra_text=True)
    assert not _ask_rows(res), "không phải câu Có/Không của một bài"
    pick = [r for r in res["relay"] if "ảnh này là của bài nào" in r["text"] and r["options"]]
    assert len(pick) == 1 and len(pick[0]["options"]) == 3, [r["text"][:40] for r in res["relay"]]
    assert REVIEW_PHOTO.format(n=1) not in [r["text"] for r in res["relay"]]


def test_5_single_post_other_channel_does_not_ask(broker):
    res = _late_story(broker, text_channel="whatsapp")
    assert not _ask_rows(res), "bài duy nhất khác kênh -> không hỏi"
    assert not any(x["n_photos"] for x in res["listings"])


def test_5_ten_minute_job_new_sentence_once(broker):
    texts = _rid_texts()
    res = _story(broker, [], [
        {"forward": {"text": texts[3], "src_ref": "SRC_T"}}, {"quiet": 1.5},
        {"age": 700},
        {"run_job": "text_wait_review_job"}, {"run_job": "text_wait_review_job"}, {"quiet": 1.0}])
    out = [r["text"] for r in res["relay"]]
    assert out.count(TEXT_WAIT_REVIEW_NEW) == 1, ("câu 10 phút mới, đúng 1 lần", out)
    assert REVIEW_TEXT_OLD not in out, "bỏ câu cũ 'đã đưa vào mục Cần xem' (mâu thuẫn câu giữ bài)"
    tg = [c for c in res["calls"] if c["m"] == "sendMessage"
          and (c["p"].get("text") or "") == TEXT_WAIT_REVIEW_NEW]
    assert len(tg) == 1, "Telegram cũng nhận đúng 1 lần"


# ====================================================================== 1 + 3. node (zalo_bridge/test_bridgefix3.js)
def test_zalo_bridgefix3_node():
    node = shutil.which("node")
    if not node:
        pytest.skip("không có node")
    r = subprocess.run([node, "--test", str(ROOT / "zalo_bridge" / "test_bridgefix3.js")], cwd=str(ROOT),
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
