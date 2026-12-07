"""HELPMODES (Khanh duyet mau 29/11): trang Tro giup mo dau bang 4 danh muc, che do 3 buoc + 1 dong gioi han,
"Tat ca lenh" la trang con. Noi dung o account/help_commands.py (bot = web), phuc vu qua GET /api/help.
"""
import _layout  # noqa: F401
import re
from pathlib import Path

import pytest

from account import help_commands

from test_v3_n1 import render, scan, is_loading, has_retry, needs_node, _v3_gate_violations

ROOT = Path(__file__).resolve().parents[1]
V3 = ROOT / "webapp" / "static" / "v3"
TITLES = ["Đăng căn", "Gửi căn cho khách", "Trả lời khách", "Quản lý"]


def test_four_categories_in_order_with_modes_defined():
    p = help_commands.help_payload()
    assert [c["title"] for c in p["categories"]] == TITLES
    for c in p["categories"]:
        for it in c["items"]:
            assert ("mode" in it) != ("cmd" in it)
            if "mode" in it:
                assert it["mode"] in p["modes"], it
    used = [it["mode"] for c in p["categories"] for it in c["items"] if "mode" in it]
    assert sorted(used) == sorted(p["modes"]), "mỗi chế độ nằm đúng một danh mục"


def test_each_mode_has_three_steps_and_one_limit_line():
    for k, m in help_commands.help_payload()["modes"].items():
        assert len(m["steps"]) == 3 and all(s.strip() for s in m["steps"]), k
        assert m["limit"].strip() and m["title"].strip() and m["acc"], k


def test_every_command_appears_exactly_once_in_all_commands_and_category_cmds_exist():
    p = help_commands.help_payload()
    flat = [c for g in p["groups"] for c in g["items"]]
    expected = [c for _, items in help_commands.GROUPS for c in items]
    keys = [(c["cmd"], tuple(c["where"])) for c in flat]
    assert keys == [(c["cmd"], tuple(c["where"])) for c in expected]
    assert len(set(keys)) == len(keys), "lệnh lặp trong Tất cả lệnh"
    names = {c["cmd"] for c in flat}
    in_cat = [it["cmd"]["cmd"] for c in p["categories"] for it in c["items"] if "cmd" in it]
    assert set(in_cat) <= names
    assert len(in_cat) == len(set(in_cat)), "một lệnh không nằm hai danh mục"


def test_coming_soon_flag_is_one_switch():
    p = help_commands.help_payload()
    assert {k for k, m in p["modes"].items() if m["soon"]} == set(help_commands.SOON_MODES) == {"inline", "guest", "secretary"}
    saved = help_commands.SOON_MODES
    try:
        help_commands.SOON_MODES = ()
        assert not any(m["soon"] for m in help_commands.help_payload()["modes"].values())
    finally:
        help_commands.SOON_MODES = saved


def test_no_pronoun_in_modes_and_page_text():
    from scripts.dev import pron_check
    assert [r for r in pron_check.scan_tree(ROOT) if r[0].endswith("help_commands.py")] == []
    text = " ".join(m["title"] + " " + " ".join(m["steps"]) + " " + m["limit"] for m in help_commands.MODES.values())
    assert not re.search(r"\b(bạn|anh|chị|em|mình)\b", text, re.I), text


def test_v3_gates_and_description_clamp_two_lines():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert _v3_gate_violations("v3.css", css) == []
    block = css.split(".v3-hm__cmd span{", 1)[1].split("}", 1)[0]
    assert "line-clamp:2" in block and "nowrap" not in block
    js = (V3 / "pages-settings.js").read_text(encoding="utf-8")
    assert _v3_gate_violations("pages-settings.js", js) == []
    assert "Bốn việc thường làm" not in js
    doc = (ROOT / "docs" / "design" / "v3-page-map-2026-11-23.md").read_text(encoding="utf-8")
    assert "/help/all" in doc


@needs_node
@pytest.mark.parametrize("mode", ["delay", "network", "401"])
def test_help_home_four_states(tmp_path, mode):
    html = render(tmp_path, "/help", mode=mode)["html"]
    if mode == "delay":
        assert is_loading(html) and not has_retry(html)
    elif mode == "network":
        assert "Thử lại" in html
    else:
        assert not has_retry(html) and re.search(r"mở lại", html, re.I)


@needs_node
def test_help_home_empty_reply_says_so(tmp_path):
    r = render(tmp_path, "/help", replies={"/api/help": {"groups": [], "categories": [], "modes": {}}})
    assert "Chưa có hướng dẫn" in scan(r["html"]).alltext
    # PILOTBUG: the empty help page still offers «Báo lỗi» -> HOTRO 07/12: Báo lỗi gộp vào «Hỗ trợ» (/hotro).
    assert "Hỗ trợ" in scan(r["html"]).alltext and "/hotro" in scan(r["html"]).alltext


@needs_node
def test_help_home_lists_categories_modes_soon_labels_and_all_link(tmp_path):
    r = render(tmp_path, "/help", replies={"/api/help": help_commands.help_payload()})
    s = scan(r["html"])
    for t in TITLES:
        assert t in s.alltext
    assert "Tất cả lệnh" in s.alltext and 'data-go="/help/all"' in r["html"]
    assert s.alltext.count("Sắp có") == 3
    assert "Bốn việc thường làm" not in s.alltext
    assert 'data-copy="/macdinh"' in r["html"] and 'data-copy="/clients"' in r["html"]
