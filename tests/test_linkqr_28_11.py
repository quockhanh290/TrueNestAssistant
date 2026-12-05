"""LINKQR (Khanh 28/11): môi giới không phải tự tìm bot Zalo / WhatsApp.

API /api/bridges + /api/bridges/code trả contact, open_url (wa.me có mã / zalo.me), qr (data URL của đúng link);
POST /api/bridges/send gửi lại link + QR vào Telegram qua outbox; lệnh bot gửi ảnh QR + nút;
mã cấp 15 phút chưa dùng thì bot nhắc đúng một lần.
"""
import asyncio
import base64
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import db
from core import config
from db import bridge_links as bl
from db import whatsapp as wam
from db import zalo as zdb

from test_v3_n1 import render, scan, needs_node, _v3_gate_violations

ROOT = Path(__file__).resolve().parents[1]
A, B = 7_281_201, 7_281_202


@pytest.fixture
def env(tmp_path, monkeypatch):
    path = str(tmp_path / "linkqr.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setenv("WA_PHONE_NUMBER_ID", "1234567890123")
    monkeypatch.setenv("BRIDGE_WA_CONTACT", "+84703584425")
    monkeypatch.setenv("BRIDGE_ZALO_CONTACT", "0703584425")
    db.init_db()
    for uid in (A, B):
        db.get_or_create_broker(uid, "u%d" % uid, "MG %d" % uid)
        # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
        db.set_tier(uid, "premium", days=0)
    return path


def call(method, path, body=None, uid=A):
    from webapp import server
    for route in server.ROUTES:
        params = route.match(method, path)
        if params is not None:
            assert not route.public, path + " phải cần initData"
            data, code = route.fn(server.Req(uid, params, {}, body or {}, auth_user={"id": uid}))[:2]
            return code, data
    raise AssertionError("no route %s %s" % (method, path))


def decode_qr(data_url):
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    assert data_url.startswith("data:image/png;base64,")
    img = cv2.imdecode(np.frombuffer(base64.b64decode(data_url.split(",", 1)[1]), np.uint8), cv2.IMREAD_GRAYSCALE)
    text, _pts, _ = cv2.QRCodeDetector().detectAndDecode(img)
    return text


# ------------------------------------------------------------------ link + QR
def test_whatsapp_code_gives_wa_me_with_code_and_matching_qr(env):
    code, r = call("POST", "/api/bridges/code", {"channel": "whatsapp"})
    assert code == 200 and r["code"].startswith("WA-")
    assert r["open_url"] == "https://wa.me/84703584425?text=" + r["code"]
    assert r["contact"] == "+84703584425" and r["contact_copy"] == "+84703584425"
    assert r["texts"]["button"] == "Mở WhatsApp gửi mã" and len(r["texts"]["steps"]) == 3
    assert decode_qr(r["qr"]) == r["open_url"]


@pytest.mark.parametrize("raw", ["0703584425", "+84 703 584 425", "84703584425"])
def test_zalo_link_is_zero_form_whatever_the_config(env, monkeypatch, raw):
    monkeypatch.setenv("BRIDGE_ZALO_CONTACT", raw)
    code, r = call("POST", "/api/bridges/code", {"channel": "zalo"})
    assert code == 200 and r["open_url"] == "https://zalo.me/0703584425"
    assert r["contact_copy"] == "0703584425" and r["texts"]["button"] == "Mở Zalo"
    assert decode_qr(r["qr"]) == "https://zalo.me/0703584425"


@pytest.mark.parametrize("raw", ["", "1234567", "Zalo TrueNest"])
def test_short_or_missing_number_keeps_old_screen(env, monkeypatch, raw):
    monkeypatch.setenv("BRIDGE_ZALO_CONTACT", raw)
    monkeypatch.setenv("BRIDGE_WA_CONTACT", raw)
    for ch in ("zalo", "whatsapp"):
        r = call("POST", "/api/bridges/code", {"channel": ch})[1]
        assert r["open_url"] == "" and r["qr"] == "" and r["contact_copy"] == ""
        assert r["texts"]["button"] == "" and r["texts"]["steps"][0] == "Sao chép mã ở trên."


def test_get_bridges_carries_link_only_for_enabled_channels(env, monkeypatch):
    d = call("GET", "/api/bridges")[1]
    assert d["zalo"]["open_url"] == "https://zalo.me/0703584425"
    assert d["whatsapp"]["open_url"] == "https://wa.me/84703584425" and d["whatsapp"]["qr"]
    monkeypatch.delenv("WA_PHONE_NUMBER_ID")
    d = call("GET", "/api/bridges")[1]
    assert d["whatsapp"]["enabled"] is False and "open_url" not in d["whatsapp"]


def test_bot_and_web_use_the_same_steps(env):
    from intake import feat_bridge_link as fbl
    for ch in ("zalo", "whatsapp"):
        web = call("POST", "/api/bridges/code", {"channel": ch})[1]
        text, kb, png = fbl.build(ch, web["code"], 15, "bạn")
        for s in web["texts"]["steps"]:
            assert s.replace("«", "&laquo;") in text or s in text
        assert kb.inline_keyboard[0][0].url == web["open_url"] and kb.inline_keyboard[0][0].text == web["texts"]["button"]
        assert png[:8] == b"\x89PNG\r\n\x1a\n"


# ------------------------------------------------------------------ bot
class _Msg:
    def __init__(self):
        self.photos, self.texts = [], []

    async def reply_photo(self, photo=None, caption="", **kw):
        self.photos.append((photo, caption, kw.get("reply_markup")))

    async def reply_text(self, text, **kw):
        self.texts.append((text, kw.get("reply_markup")))


def _cmd(name, uid=A):
    from intake import feat_whatsapp, feat_zalo
    fn = getattr(feat_zalo, name, None) or getattr(feat_whatsapp, name)
    m = _Msg()
    asyncio.run(fn(SimpleNamespace(effective_user=SimpleNamespace(id=uid), message=m), None))
    return m


def test_linkwhatsapp_sends_qr_photo_with_button(env):
    m = _cmd("cmd_linkwhatsapp")
    assert not m.texts and len(m.photos) == 1
    photo, caption, kb = m.photos[0]
    code = re.search(r"WA-[A-Z2-9]{6}", caption).group(0)
    url = kb.inline_keyboard[0][0].url
    assert url == "https://wa.me/84703584425?text=" + code
    assert "<code>+84703584425</code>" in caption and "Mở WhatsApp gửi mã" in caption
    assert decode_qr("data:image/png;base64," + base64.b64encode(photo).decode()) == url


def test_linkzalo_sends_qr_photo_open_zalo_and_copyable_code(env):
    m = _cmd("cmd_linkzalo")
    photo, caption, kb = m.photos[0]
    assert re.search(r"<code>ZN-[A-Z2-9]{6}</code>", caption)
    assert kb.inline_keyboard[0][0].text == "Mở Zalo" and kb.inline_keyboard[0][0].url == "https://zalo.me/0703584425"
    assert "<code>0703584425</code>" in caption


def test_linkzalo_without_number_is_plain_text_as_before(env, monkeypatch):
    monkeypatch.delenv("BRIDGE_ZALO_CONTACT")
    m = _cmd("cmd_linkzalo")
    assert not m.photos and "cho tài khoản nhận tin của TrueNest, từ đó" in m.texts[0][0] and m.texts[0][1] is None


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_photo(self, chat_id, photo=None, caption="", **kw):
        self.sent.append(("photo", chat_id, caption, kw.get("reply_markup")))

    async def send_message(self, chat_id, text="", **kw):
        self.sent.append(("text", chat_id, text, kw.get("reply_markup")))


def test_send_to_telegram_goes_through_outbox_to_the_caller_only(env):
    from broker_clients import feat_match
    web = call("POST", "/api/bridges/code", {"channel": "whatsapp"})[1]
    code, r = call("POST", "/api/bridges/send", {"channel": "whatsapp"})
    assert code == 200 and r["queued"] is True and r["code"] == web["code"], "dùng lại mã còn hạn"
    bot = _Bot()
    asyncio.run(feat_match.send_outbox_notifications(SimpleNamespace(bot=bot)))
    assert [(k, c) for k, c, _t, _m in bot.sent] == [("photo", A)]
    assert web["code"] in bot.sent[0][2] and bot.sent[0][3].inline_keyboard[0][0].url == web["open_url"]
    asyncio.run(feat_match.send_outbox_notifications(SimpleNamespace(bot=bot)))
    assert len(bot.sent) == 1, "một dòng outbox chỉ gửi một lần"


def test_send_without_live_code_issues_one(env):
    code, r = call("POST", "/api/bridges/send", {"channel": "zalo"}, uid=B)
    assert code == 200 and r["code"].startswith("ZN-") and bl.current_code(B, "zalo")["code"] == r["code"]
    assert call("POST", "/api/bridges/send", {"channel": "nope"})[0] == 400


# ------------------------------------------------------------------ nhắc 15 phút
def _age_reminders(path):
    import sqlite3
    c = sqlite3.connect(path)
    c.execute("UPDATE bridge_link_reminders SET due_at = 0")
    c.commit()
    c.close()


def _remind():
    from intake import feat_bridge_link as fbl
    bot = _Bot()
    asyncio.run(fbl.remind_job(SimpleNamespace(bot=bot)))
    return bot.sent


def test_unused_code_is_reminded_exactly_once_with_a_fresh_code(env):
    old = call("POST", "/api/bridges/code", {"channel": "whatsapp"})[1]["code"]
    assert _remind() == [], "chưa tới 15 phút"
    assert bl.REMIND_AFTER_SEC == 15 * 60
    _age_reminders(env)
    sent = _remind()
    assert len(sent) == 1 and sent[0][0] == "photo" and sent[0][1] == A
    assert "chưa liên kết WhatsApp xong" in sent[0][2]
    fresh = re.search(r"WA-[A-Z2-9]{6}", sent[0][2]).group(0)
    assert fresh != old and sent[0][3].inline_keyboard[0][0].url.endswith("text=" + fresh)
    _age_reminders(env)
    assert _remind() == [], "mã do lời nhắc cấp không được nhắc lần nữa"


def test_no_reminder_after_linking(env):
    c = call("POST", "/api/bridges/code", {"channel": "zalo"})[1]["code"]
    assert zdb.redeem_pairing_code(c, "zalo-A-1", "A")["ok"]
    _age_reminders(env)
    assert _remind() == []


def test_newer_code_replaces_the_pending_reminder(env):
    from intake import feat_whatsapp  # noqa: F401
    call("POST", "/api/bridges/code", {"channel": "whatsapp"})
    m = _cmd("cmd_linkwhatsapp")  # bot cấp mã mới hơn
    newer = re.search(r"WA-[A-Z2-9]{6}", m.photos[0][1]).group(0)
    assert wam.redeem_wa_pairing_code(newer, "84905000111", "x")["ok"]
    _age_reminders(env)
    assert _remind() == [], "đã liên kết bằng mã mới hơn: không nhắc mã cũ"


def test_reminder_needs_no_table_on_a_fresh_db(env):
    assert bl.due_reminders() == []


# ------------------------------------------------------------------ màn v3
def test_gate_and_page_map():
    v3 = ROOT / "webapp" / "static" / "v3"
    for f in ("pages-settings.js", "v3.css"):
        assert _v3_gate_violations(f, (v3 / f).read_text(encoding="utf-8")) == []
    js = (v3 / "pages-settings.js").read_text(encoding="utf-8")
    assert "window.Telegram" not in js and "fetch(" not in js and not re.search(r"location\.", js)
    assert "PF.isDesktop()" in js and "PF.openLink(" in js
    doc = (ROOT / "docs" / "design" / "v3-page-map-2026-11-23.md").read_text(encoding="utf-8")
    assert "LINKQR" in doc
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert re.search(r"^segno==\d+\.\d+\.\d+\s*$", req, re.M)


NONE = {"enabled": True, "linked": False, "links": []}


@needs_node
def test_code_card_has_open_button_fallback_and_no_qr_on_phone(tmp_path):
    r = render(tmp_path, "/settings/bridges", replies={
        "/api/bridges": {"zalo": NONE, "whatsapp": NONE},
        "/api/bridges/code": {"channel": "zalo", "code": "ZN-ABC234", "ttl_min": 15, "contact": "0703584425",
                              "contact_copy": "0703584425", "open_url": "https://zalo.me/0703584425",
                              "qr": "data:image/png;base64,AAAA",
                              "texts": {"button": "Mở Zalo", "contact_label": "Số Zalo TrueNest",
                                        "steps": ["Chép mã rồi bấm «Mở Zalo»: Zalo mở trang của TrueNest.",
                                                  "Trong Zalo bấm Nhắn tin, dán mã rồi gửi.", "Nhận tin xong."]}}},
        clicks=["get:zalo"])
    html = r["afters"][0]["html"]
    assert 'data-brg-open="zalo"' in html and "Mở Zalo" in html
    assert 'data-brg-copy="0703584425"' in html and "Sao chép số" in html
    assert 'data-brg-send="zalo"' in html and "Gửi lại link vào Telegram" in html
    assert "<img" not in html, "điện thoại: không hiện QR"
    assert "Trong Zalo bấm Nhắn tin" in scan(html).alltext
