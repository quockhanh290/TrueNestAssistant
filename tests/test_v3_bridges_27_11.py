"""Cài đặt › Liên kết Zalo / WhatsApp trên mini app v3 (Khanh 27/11/2026, trước đợt mời môi giới thử).

- API /api/bridges (GET), /api/bridges/code, /api/bridges/unlink (POST): luôn theo người ký initData.
- Bot = web: lệnh /linkzalo, /linkwhatsapp, /unlinkzalo, /unlinkwhatsapp và màn web gọi cùng
  db.bridge_links; mã lấy ở bên này làm mã cũ bên kia hết dùng; hủy ở web thì cầu/bot thấy đã hủy.
- WhatsApp chưa bật cầu (không WA_PHONE_NUMBER_ID) thì không cấp mã ở cả hai bề mặt.
- Màn /settings/bridges: bốn trạng thái, ba trạng thái dữ liệu, cổng v3 (không hex, không fetch...).
"""
import _layout  # noqa: F401
import asyncio
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

import db
from core import config
from db import bridge_links as bl
from db import whatsapp as wam
from db import zalo as zdb

from test_v3_n1 import EMPTY_REPLIES, render, scan, is_loading, has_retry, needs_node, _v3_gate_violations

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
A, B = 7_271_101, 7_271_102


@pytest.fixture
def env(tmp_path, monkeypatch):
    path = str(tmp_path / "bridges.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setenv("WA_PHONE_NUMBER_ID", "1234567890123")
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


class _Upd:
    def __init__(self, uid):
        self.replies = []

        async def reply_text(text, **kw):
            self.replies.append(text)

        async def reply_photo(photo=None, caption="", **kw):  # LINKQR: có link thì ảnh QR + nút
            self.replies.append(caption)
        self.effective_user = SimpleNamespace(id=uid)
        self.message = SimpleNamespace(reply_text=reply_text, reply_photo=reply_photo)


def bot(cmd, uid=A):
    from intake import feat_whatsapp, feat_zalo
    fn = getattr(feat_zalo, cmd, None) or getattr(feat_whatsapp, cmd)
    u = _Upd(uid)
    asyncio.run(fn(u, None))
    return u.replies[-1]


def code_in(text):
    m = re.search(r"\b(ZN|WA)-[A-Z2-9]{6}\b", text)
    return m.group(0) if m else None


# ------------------------------------------------------------------ API
def _st(c):
    return {k: c[k] for k in ("enabled", "linked", "links")}


def test_status_starts_unlinked_for_both_channels(env):
    code, d = call("GET", "/api/bridges")
    assert code == 200
    # LINKQR 28/11: kênh bật còn kèm contact/open_url/qr/texts; trạng thái là ba khoá này.
    assert _st(d["zalo"]) == {"enabled": True, "linked": False, "links": []}
    assert _st(d["whatsapp"]) == {"enabled": True, "linked": False, "links": []}


def test_code_then_redeem_shows_masked_link_only_to_owner(env):
    code, r = call("POST", "/api/bridges/code", {"channel": "whatsapp"})
    assert code == 200 and r["code"].startswith("WA-") and r["ttl_min"] == 15
    assert wam.redeem_wa_pairing_code(r["code"], "84905222555", "Chi Thu")["ok"]
    _, d = call("GET", "/api/bridges")
    link = d["whatsapp"]["links"][0]
    assert d["whatsapp"]["linked"] and link["handle"] == "+84 90•••555" and link["name"] == "Chi Thu"
    assert "84905222555" not in str(d), "số đầy đủ không được ra web"
    assert link["linked_at"] > 0
    _, other = call("GET", "/api/bridges", uid=B)
    assert other["whatsapp"]["linked"] is False


def test_profile_carries_the_same_status(env):
    zdb.redeem_pairing_code(bl.issue_code(A, "zalo")["code"], "zalo-A-1234", "A")
    code, p = call("GET", "/api/profile")
    assert code == 200 and p["bridges"] == {k: _st(v) for k, v in call("GET", "/api/bridges")[1].items()
                                          if k != "tier"}  # BRIDGETIER 04/12: khoá tier là trạng thái gói, không phải kênh
    assert p["bridges"]["zalo"]["linked"] is True


def test_reads_never_create_tables(env):
    """GET /api/bridges và /api/profile không ghi DB (test_api_reads): chưa có bảng thì coi như chưa liên kết."""
    def tables():
        conn = db.connect()
        try:
            return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            conn.close()
    before = tables()
    assert not {"zalo_links", "wa_links"} & before
    assert call("GET", "/api/bridges")[1]["zalo"]["linked"] is False
    call("GET", "/api/profile")
    assert tables() == before


def test_bad_channel_is_400(env):
    assert call("POST", "/api/bridges/code", {"channel": "viber"})[0] == 400
    assert call("POST", "/api/bridges/unlink", {})[0] == 400


def test_whatsapp_off_gives_no_code_on_web_or_bot(env, monkeypatch):
    monkeypatch.delenv("WA_PHONE_NUMBER_ID", raising=False)
    code, r = call("POST", "/api/bridges/code", {"channel": "whatsapp"})
    assert code == 409 and r["error"] == "not_enabled"
    assert call("GET", "/api/bridges")[1]["whatsapp"]["enabled"] is False
    assert "kết nối WhatsApp chưa được bật" in bot("cmd_linkwhatsapp") and code_in(bot("cmd_linkwhatsapp")) is None
    conn = db.connect()
    try:
        # Đường đọc không tạo bảng (test_api_reads), nên bảng có thể chưa có; có thì phải rỗng.
        has = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='wa_pairing_codes'").fetchone()
        assert not has or conn.execute("SELECT COUNT(*) FROM wa_pairing_codes").fetchone()[0] == 0
    finally:
        conn.close()
    # Zalo vẫn cấp được
    assert call("POST", "/api/bridges/code", {"channel": "zalo"})[0] == 200


def test_unlink_removes_only_the_callers_links(env):
    zdb.redeem_pairing_code(zdb.create_pairing_code(A), "zalo-A-1234", "A")
    zdb.redeem_pairing_code(zdb.create_pairing_code(B), "zalo-B-9876", "B")
    code, r = call("POST", "/api/bridges/unlink", {"channel": "zalo"}, uid=A)
    assert code == 200 and r["removed"] == 1 and r["status"]["zalo"]["linked"] is False
    assert zdb.get_telegram_id("zalo-A-1234") is None
    assert zdb.get_telegram_id("zalo-B-9876") == B
    # hủy lần nữa: không có gì, không lỗi
    assert call("POST", "/api/bridges/unlink", {"channel": "zalo"}, uid=A)[1]["removed"] == 0


# ------------------------------------------------------------------ bot = web
@pytest.mark.parametrize("channel,cmd", [("zalo", "cmd_linkzalo"), ("whatsapp", "cmd_linkwhatsapp")])
def test_new_code_on_one_surface_kills_the_other(env, channel, cmd):
    redeem = (lambda c: zdb.redeem_pairing_code(c, "zx-1", "x")) if channel == "zalo" else \
        (lambda c: wam.redeem_wa_pairing_code(c, "84905000111", "x"))
    web_code = call("POST", "/api/bridges/code", {"channel": channel})[1]["code"]
    bot_code = code_in(bot(cmd))
    assert bot_code and bot_code != web_code
    assert redeem(web_code)["ok"] is False, "mã web cũ phải hết dùng sau khi bot cấp mã mới"
    # ngược lại: bot cấp trước, web cấp sau
    bot_code2 = code_in(bot(cmd))
    web_code2 = call("POST", "/api/bridges/code", {"channel": channel})[1]["code"]
    assert redeem(bot_code2)["ok"] is False
    assert redeem(web_code2)["ok"] is True
    assert call("GET", "/api/bridges")[1][channel]["linked"] is True


def test_web_unlink_is_seen_by_bridge_and_bot(env):
    wam.redeem_wa_pairing_code(bl.issue_code(A, "whatsapp")["code"], "84905222555", "x")
    call("POST", "/api/bridges/unlink", {"channel": "whatsapp"})
    assert wam.get_telegram_id_by_phone("84905222555") is None
    assert "chưa liên kết với tài khoản WhatsApp" in bot("cmd_unlinkwhatsapp")


def test_bot_unlink_is_seen_by_web(env):
    zdb.redeem_pairing_code(bl.issue_code(A, "zalo")["code"], "zalo-A-1234", "A")
    assert call("GET", "/api/bridges")[1]["zalo"]["linked"] is True
    assert "Đã hủy liên kết Zalo" in bot("cmd_unlinkzalo")
    assert call("GET", "/api/bridges")[1]["zalo"]["linked"] is False


# ------------------------------------------------------------------ màn v3
def test_gate_and_page_map():
    src = (V3 / "pages-settings.js").read_text(encoding="utf-8")
    assert _v3_gate_violations("pages-settings.js", src) == []
    assert _v3_gate_violations("v3.css", (V3 / "v3.css").read_text(encoding="utf-8")) == []
    assert "App.route('/settings/bridges'" in src
    doc = (ROOT / "docs" / "design" / "v3-page-map-2026-11-23.md").read_text(encoding="utf-8")
    assert "/settings/bridges" in doc
    api = (ROOT / "webapp" / "static" / "v2" / "api2.js").read_text(encoding="utf-8")
    for p in ("'/api/bridges'", "'/api/bridges/code'", "'/api/bridges/unlink'"):
        assert p in api


ON = {"enabled": True, "linked": True, "links": [{"handle": "•••1234", "name": "Chi Thu", "linked_at": 1764200000}]}
NONE = {"enabled": True, "linked": False, "links": []}
OFF = {"enabled": False, "linked": False, "links": []}


@needs_node
def test_settings_row_shows_short_status(tmp_path):
    prof = dict(EMPTY_REPLIES.get("/api/profile") or {}, bridges={"zalo": ON, "whatsapp": OFF})
    r = render(tmp_path, "/settings", replies={"/api/profile": prof})
    assert "GET /api/bridges" not in r["calls"], "Cài đặt chỉ gọi profile + listings (test_v3_n1fix)"
    goes = dict(scan(r["html"]).goes)
    assert "/settings/bridges" in goes
    assert "Liên kết Zalo / WhatsApp" in goes["/settings/bridges"], "Khanh 27/11 (lần 2): chữ là «Liên kết», khớp lệnh menu"
    assert "Zalo đã liên kết · WhatsApp chưa bật" in goes["/settings/bridges"]


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401"])
def test_bridges_four_states(tmp_path, mode):
    r = render(tmp_path, "/settings/bridges", mode=mode)
    html = r["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html
    else:
        assert not has_retry(html) and re.search(r"mở lại", html, re.I)


@needs_node
def test_bridges_empty_reply_says_so(tmp_path):
    r = render(tmp_path, "/settings/bridges", replies={"/api/bridges": {}})
    assert "Chưa có kênh liên kết" in scan(r["html"]).alltext


@needs_node
def test_bridges_states_linked_none_off(tmp_path):
    r = render(tmp_path, "/settings/bridges", replies={"/api/bridges": {"zalo": ON, "whatsapp": OFF}})
    s = scan(r["html"])
    vals = {v for _k, v in s.data_values}
    assert "•••1234" in s.alltext and "Liên kết lúc" in s.alltext
    assert {"get:zalo", "off:zalo"} <= vals
    assert "get:whatsapp" not in vals and "chưa bật cầu WhatsApp" in s.alltext
    r2 = render(tmp_path, "/settings/bridges", replies={"/api/bridges": {"zalo": NONE, "whatsapp": NONE}})
    vals2 = {v for _k, v in scan(r2["html"]).data_values}
    assert "get:whatsapp" in vals2 and "off:zalo" not in vals2 and "off:whatsapp" not in vals2


@needs_node
def test_get_code_shows_code_copy_and_three_steps(tmp_path):
    r = render(tmp_path, "/settings/bridges", replies={
        "/api/bridges": {"zalo": NONE, "whatsapp": NONE},
        "/api/bridges/code": {"channel": "zalo", "code": "ZN-ABC234", "ttl_min": 15}}, clicks=["get:zalo"])
    assert "POST /api/bridges/code" in r["calls"]
    html = r["afters"][0]["html"]
    assert "ZN-ABC234" in html and 'data-brg-copy="ZN-ABC234"' in html
    assert len(re.findall(r"<li", html.split("v3-brg__steps", 1)[1].split("</ol>", 1)[0])) == 3


@needs_node
def test_unlink_asks_then_calls_api(tmp_path):
    r = render(tmp_path, "/settings/bridges", replies={
        "/api/bridges": {"zalo": ON, "whatsapp": NONE},
        "/api/bridges/unlink": {"channel": "zalo", "removed": 1, "status": {"zalo": NONE, "whatsapp": NONE}}},
        clicks=["off:zalo"])
    assert "POST /api/bridges/unlink" in r["calls"]
    assert "off:zalo" not in r["afters"][0]["html"]


def test_palette_names_have_no_claude_word():
    """Khanh 27/11: «bỏ chữ Claude trong theme đi» — tên hiện cho môi giới, mã cl/clm/clo/clb giữ nguyên."""
    src = (V3 / "theme.js").read_text(encoding="utf-8")
    names = re.findall(r"code: '(\w+)', name: '([^']+)'", src)
    assert names[:4] == [("cl", "Kem cam"), ("clm", "Kem mực"), ("clo", "Olive"), ("clb", "Xanh khói")], names
