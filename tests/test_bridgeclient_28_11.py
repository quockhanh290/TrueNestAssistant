"""BRIDGECLIENT (Khanh 28/11): adding a client from a renter post works end to end on the Zalo /
WhatsApp bridge, like a listing post.

Measured on staging f34a1684 (Zalo Web): a renter post pasted into the bridge chat got
"Tin này có vẻ là nhu cầu tìm nhà. Anh muốn thêm khách từ nội dung này không?" with no
"Gõ số để chọn" — the "Thêm khách" button (clients:frompost:<token>) was filtered out by
intake/bridge_relay.relay_content, so the broker was stuck.

Contract:
  * the renter post on the bridge -> "1️⃣ Thêm khách";
  * typing 1 runs client_from_post_cb; the card "Em bóc được như này" comes back to the same
    channel with "1️⃣ Lưu khách" (clients:pasteok) and only the allowed client choices;
  * the follow-up text question (client name) and the "Đã lưu khách" message go back too, and
    the client is saved;
  * WhatsApp the same; Telegram's own renter post keeps its buttons and is not mirrored.
Runs the real bot.main() through tests/bridgefix_driver.py (subprocess).
"""
import json
import os
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
UID = 72810028
# The Vietnamese half of the staging post (1,418 chars of requirements). The whole bilingual post
# (2,790) is refused at save by the 2,000-char requirements limit on every channel (separate finding).
SAMPLE = "\n".join((ROOT / "tests" / "fixtures" / "clientread_vallisa.txt")
                   .read_text(encoding="utf-8").splitlines()[:30])
ALLOWED = ("clients:frompost:", "clients:pasteok", "clients:pastearea:",
           "clients:extrareq:", "clientadd:urg:dup:new")


@pytest.fixture
def broker_path(tmp_path, monkeypatch):
    from core import config
    import db
    from db import whatsapp as wam
    from db import zalo as zdb
    path = str(tmp_path / "bridgeclient.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.delenv("BRIDGE_ZALO_STYLES", raising=False)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_client", "Anh Cau Client")
    db.update_broker(UID, pronoun="anh", phone="0905123456", display_name="Anh Client")
    # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
    db.set_tier(UID, "premium", days=0)
    return path


def _run(path, story, channel="zalo", bridge=True):
    from db import bridge as B
    if bridge:
        B.open_session(UID, channel)
    spec = {"broker": UID, "photos": [], "channel": channel, "story": story,
            "patch": [["core.config", "BOT_USERNAME", "truenest_test_bot"]]}
    out = subprocess.run([sys.executable, str(ROOT / "tests" / "bridgefix_driver.py"), path,
                          json.dumps(spec)],
                         capture_output=True, text=True, encoding="utf-8", timeout=240,
                         env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    line = [ln for ln in out.stdout.splitlines() if ln.startswith("BRJSON ")]
    assert line, (out.returncode, out.stderr[-3000:])
    return json.loads(line[-1][len("BRJSON "):])


def _clients(path):
    import sqlite3
    with closing(sqlite3.connect(path)) as c:
        return [r[0] for r in c.execute("SELECT name FROM clients WHERE broker_id = ?", (UID,))]


def _row(res, needle):
    rows = [r for r in res["relay"] if needle in (r.get("text") or "")]
    assert rows, (needle, [(r.get("channel"), (r.get("text") or "")[:60]) for r in res["relay"]])
    return rows[-1]


_STORY = [
    {"forward": {"text": SAMPLE, "photos": [], "src_ref": "SRC_R"}},
    {"quiet": 3.0}, {"mark_sent": 1},
    {"answer": {"text": "1", "quote": "last_options", "src_ref": "R1"}},   # 1. Thêm khách
    {"mark_sent": 1},
    {"answer": {"text": "1", "quote": "last_options", "src_ref": "R2"}},   # 1. Lưu khách
    {"mark_sent": 1},
    {"answer": {"text": "Vallisa", "quote": "none", "src_ref": "R3"}},     # "Tên khách là gì ạ?"
    {"mark_sent": 1},
    {"answer": {"text": "1", "quote": "last_options", "src_ref": "R4"}},   # 1. Lưu khách
    {"mark_sent": 1},
]


def _check_bridge_story(res, path, channel):
    ask = _row(res, "nhu cầu tìm nhà")
    assert ask["channel"] == channel
    assert [o["label"] for o in ask["options"]] == ["Thêm khách"], ask["options"]
    assert ask["options"][0]["data"].startswith("clients:frompost:")
    assert "Gõ số để chọn" in ask["text"] and "1️⃣ Thêm khách" in ask["text"]

    cards = [r for r in res["relay"] if "Em bóc được như này" in (r.get("text") or "")]
    assert cards, [(r.get("channel"), (r.get("text") or "")[:50]) for r in res["relay"]]
    for card in cards:
        assert card["channel"] == channel
        assert card["options"] and card["options"][0]["label"] == "Lưu khách", card["options"]
        assert card["options"][0]["data"] == "clients:pasteok"
        assert "1️⃣ Lưu khách" in card["text"]
        assert all(o["data"].startswith(ALLOWED) for o in card["options"]), card["options"]
        assert not any(o["data"] in ("clients:pastefix", "clients:cancel") for o in card["options"])
        # BRIDGECLIENT2 (2) (Khanh 29/11): the old "lưu trước rồi sửa trong TrueNest" note is gone;
        # the saved-client message carries the edit link instead (tests/test_bridgeclient3_29_11.py).
        assert "lưu trước rồi sửa trong TrueNest" not in card["text"]

    name_q = _row(res, "Tên khách là gì")
    assert name_q["channel"] == channel

    saved = _row(res, "Đã lưu khách")
    assert saved["channel"] == channel
    assert [o["data"].split(":")[2] for o in saved["options"]] == ["skip"], saved["options"]
    assert _clients(path) == ["Vallisa"]
    for r in res["relay"]:
        assert r["channel"] == channel, (r["channel"], r["text"][:60])


def test_zalo_renter_post_adds_client_on_the_bridge(broker_path):
    res = _run(broker_path, _STORY, channel="zalo")
    _check_bridge_story(res, broker_path, "zalo")


def test_whatsapp_renter_post_adds_client_on_the_bridge(broker_path):
    res = _run(broker_path, _STORY, channel="whatsapp")
    _check_bridge_story(res, broker_path, "whatsapp")


def test_telegram_renter_post_keeps_buttons_and_is_not_mirrored(broker_path):
    res = _run(broker_path, [
        {"tg_text": SAMPLE}, {"quiet": 3.0},
        {"tap_text": "Thêm khách"}, {"quiet": 1.5},
    ], bridge=False)
    tap = [s for s in res["steps"] if s["step"] == "tap_text"][0]
    assert tap["found"], "Telegram vẫn có nút Thêm khách"
    datas = []
    for c in res["calls"]:
        mk = (c.get("p") or {}).get("reply_markup")
        if isinstance(mk, str):
            try:
                mk = json.loads(mk)
            except ValueError:
                mk = None
        if isinstance(mk, dict):
            datas += [b.get("callback_data") for row in mk.get("inline_keyboard", []) for b in row]
    for d in ("clients:pasteok", "clients:pastefix", "clients:cancel"):
        assert d in datas, (d, datas)
    assert res["relay"] == []


def test_relay_content_filters_client_buttons():
    from intake import bridge_relay
    kb = {"inline_keyboard": [
        [{"text": "Q. Hải Châu", "callback_data": "clients:pastearea:0"}],
        [{"text": "✅ Đúng rồi, tìm tin", "callback_data": "clients:pasteok"}],
        [{"text": "✏️ Có chỗ chưa đúng", "callback_data": "clients:pastefix"}],
        [{"text": "❌ Hủy", "callback_data": "clients:cancel"}],
        [{"text": "Đây là nội dung sửa tin", "callback_data": "paste:fix:ab12"}],
        [{"text": "Xem khách", "callback_data": "client:cli:1:0:a:a"}],
    ]}
    _, options = bridge_relay.relay_content({"text": "Em bóc được như này, đúng không ạ?",
                                             "reply_markup": kb})
    assert [(o["label"], o["data"]) for o in options] == [
        ("Q. Hải Châu", "clients:pastearea:0"), ("Lưu khách", "clients:pasteok")]
