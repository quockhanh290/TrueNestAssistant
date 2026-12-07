"""Trang Trợ giúp gom mọi lệnh bot môi giới (HELPPAGE, Khanh 28/11/2026).

- Một bảng lệnh (account/help_commands.py) nuôi cả menu lệnh Telegram và trang /help của mini app v3.
- Mọi lệnh môi giới gõ được trong bot đều có trên trang; lệnh admin/thử không có.
- Từ khoá cầu Zalo/WA trên trang khớp đúng từ khoá cầu thật xử lý.
- GET /api/help cần initData; màn /help đủ bốn trạng thái cho khối lệnh, chạm dòng để chép.
- /help của bot có nút mở thẳng trang này.
"""
import _layout  # noqa: F401
import asyncio
import re
from pathlib import Path

import pytest

from account import feat_menu, help_commands

from test_v3_n1 import render, scan, is_loading, has_retry, needs_node, _v3_gate_violations

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
ADMIN_OR_TEST = {"approve", "testtier", "pilotmode", "metrics", "deallog", "baocao"}
APPROVED_MENU = [  # Khanh duyệt 27/11 (PILOTPREP): 9 lệnh, đúng thứ tự này
    ("menu", "Mở menu chính"), ("clients", "Khách của tôi"), ("viewings", "Lịch xem nhà"),
    ("linkzalo", "Liên kết Zalo"), ("linkwhatsapp", "Liên kết WhatsApp"),
    ("macdinh", "Giá trị mặc định khi đăng căn"), ("thongbao", "Cài đặt thông báo"),
    ("premium", "Gói và nâng cấp"), ("help", "Hướng dẫn"), ("hotro", "Hỏi hoặc báo lỗi cho TrueNest"),  # HOTRO 07/12 (L1)
]


def _items(where=None):
    return [c for g in help_commands.help_payload()["groups"] for c in g["items"]
            if where is None or where in c["where"]]


def _registered_bot_commands():
    src = (ROOT / "bot.py").read_text(encoding="utf-8")
    names = set(re.findall(r'CommandHandler\("(\w+)"', src))
    assert len(names) > 20, "không đọc được danh sách lệnh của bot"
    return names


def test_menu_is_built_from_the_help_table_and_unchanged():
    assert help_commands.menu_commands() == APPROVED_MENU
    assert [tuple(x) for x in feat_menu.MENU_COMMANDS] == APPROVED_MENU
    in_menu = {c["cmd"].lstrip("/") for c in _items() if c["in_menu"]}
    assert in_menu == {c for c, _ in APPROVED_MENU}


def test_every_broker_command_is_on_the_page_and_no_admin_one():
    on_page = {c["cmd"].lstrip("/") for c in _items("tg")}
    registered = _registered_bot_commands()
    missing = registered - ADMIN_OR_TEST - {"start"} - on_page
    assert not missing, "lệnh bot chưa có trên trang Trợ giúp: %s" % sorted(missing)
    assert not on_page & ADMIN_OR_TEST
    assert on_page <= registered, "trang ghi lệnh bot không có: %s" % sorted(on_page - registered)


def test_bridge_keywords_match_what_the_bridges_handle():
    from whatsapp_bridge import bridge as wa_bridge
    core = (ROOT / "zalo_bridge" / "core.js").read_text(encoding="utf-8")
    zalo_kw = set(re.findall(r'"([A-Z ]+)"', re.search(r'isKeyword = [^;]+;', core).group(0)))
    for where, real in (("wa", set(wa_bridge._KEYWORDS)), ("zalo", zalo_kw)):
        page = {c["cmd"] for c in _items(where) if c["cmd"].isupper()}
        assert real <= page, (where, sorted(real - page))
        assert "/huy" in {c["cmd"] for c in _items(where)}
    codes = {c["cmd"][:3] for c in _items() if re.fullmatch(r"[A-Z]{2}-X{6}", c["cmd"])}
    assert codes == {"ZN-", "WA-"}


def test_copy_text_is_the_command_except_patterns():
    for c in _items():
        if c["copy"] is None:
            assert "X" in c["cmd"] or "…" in c["cmd"], c
        else:
            assert c["copy"] == c["cmd"]
        assert c["text"] and c["where_label"]


def _call(path, uid):
    from webapp import server
    for route in server.ROUTES:
        params = route.match("GET", path)
        if params is not None:
            assert not route.public, path + " phải cần initData"
            return route.fn(server.Req(uid, params, {}, {}, auth_user={"id": uid}))[:2]
    raise AssertionError("no route " + path)


def test_api_help_returns_the_same_table():
    data, code = _call("/api/help", 7_281_101)
    assert code == 200 and data == help_commands.help_payload()


def test_bot_help_keyboard_opens_the_help_page():
    import bot
    urls = [b.web_app.url for row in bot._help_keyboard().inline_keyboard for b in row if b.web_app]
    assert any(u.endswith("/help") for u in urls), urls


def test_v3_gates_hold_for_help_files():
    src = (V3 / "pages-settings.js").read_text(encoding="utf-8")
    assert _v3_gate_violations("pages-settings.js", src) == []
    assert _v3_gate_violations("v3.css", (V3 / "v3.css").read_text(encoding="utf-8")) == []
    block = src.split("function helpLoad(", 1)[1].split("App.route('/help/all'", 1)[0]
    assert "API.helpCommands()" in block and "v3-bottombar" not in block
    doc = (ROOT / "docs" / "design" / "v3-page-map-2026-11-23.md").read_text(encoding="utf-8")
    assert "/api/help" in doc


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401"])
def test_help_command_block_four_states(tmp_path, mode):
    html = render(tmp_path, "/help/all", mode=mode)["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html
    else:
        assert not has_retry(html) and re.search(r"mở lại", html, re.I)


@needs_node
def test_help_empty_reply_says_so(tmp_path):
    r = render(tmp_path, "/help/all", replies={"/api/help": {"groups": []}})
    assert "Chưa có lệnh nào" in scan(r["html"]).alltext


@needs_node
def test_help_lists_groups_and_tap_copies(tmp_path):
    r = render(tmp_path, "/help/all", replies={"/api/help": help_commands.help_payload()}, clicks=["/clients"])
    s = scan(r["html"])
    for g in help_commands.help_payload()["groups"]:
        assert g["title"] in s.alltext
    for c in ("/clients", "/linkzalo", "HUY LINK", "LUU", "ZN-XXXXXX"):
        assert c in s.alltext
    assert 'data-copy="/clients"' in r["html"] and 'data-copy="ZN-XXXXXX"' not in r["html"]
    assert "GET /api/help" in r["calls"]
    assert r["clicks"][0] is not None and r["afters"][0]["haptics"], "chạm dòng lệnh phải rung + chép"
