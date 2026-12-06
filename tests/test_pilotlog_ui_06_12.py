"""PILOTLOG 06/12: «Lỗi gần đây» and «Bot đã trả lời» on /admin/pilot/:id (same node driver as PILOTTRACK).
Data, empty, unreadable part (null), and the page-level loading / network / 401 states stay those of PILOTTRACK."""
import re

import pytest

import test_pilottrack_ui_06_12 as pt  # noqa: E402  (puts tests/ and the adminbrokers harness on sys.path)
from test_pilottrack_ui_06_12 import B1, TASKS, NOW, needs_node, text_of, v3, va  # noqa: E402

pytestmark = pytest.mark.timeout(120)
PATH = "/admin/pilot/9101"
API = "/api/admin/pilot/9101"
ERRORS = [{"at": NOW - 60, "source": "webapp", "step": "POST /api/listings", "kind": "500", "detail": "RuntimeError: x"},
          {"at": NOW - 3600, "source": "bot", "step": "nút dup", "kind": "BadRequest", "detail": ""}]
REPLIES = [{"at": NOW - 30, "kind": "edit", "text": "<b>Đã lưu</b> căn &amp; ảnh"},
           {"at": NOW - 90, "kind": "send_photo", "text": ""}]


def detail(errors, replies):
    return va.merged(pt.ALL, {API: {"tasks": TASKS, "measured_n": 7, "broker": B1, "errors": errors, "replies": replies}})


@needs_node
def test_detail_shows_errors_and_replies(tmp_path):
    r = v3(tmp_path, PATH, replies=detail(ERRORS, REPLIES))
    t = text_of(r["html"])
    for must in ("Lỗi gần đây · 2", "POST /api/listings", "Mini app · 500", "RuntimeError: x", "nút dup", "Bot · BadRequest",
                 "Bot đã trả lời · 2", "Sửa tin", "Đã lưu căn & ảnh", "Gửi ảnh"):
        assert must in t, (must, t[-900:])
    assert "<b>" not in t and "&amp;" not in t, "Telegram HTML is shown as plain text"
    assert len(re.findall(r"data-err\b", r["html"])) == 2 and len(re.findall(r"data-reply\b", r["html"])) == 2
    assert t.index("POST /api/listings") < t.index("nút dup"), "newest first, as the server sends"
    assert r["buttons"] == {}


@needs_node
def test_detail_empty_logs(tmp_path):
    t = text_of(v3(tmp_path, PATH, replies=detail([], []))["html"])
    assert "Chưa ghi lỗi nào của môi giới này." in t and "Bot chưa gửi tin nào cho môi giới này." in t


@needs_node
def test_detail_unreadable_part(tmp_path):
    r = v3(tmp_path, PATH, replies=detail(None, REPLIES))
    t = text_of(r["html"])
    assert "Không đọc được nhật ký lỗi." in t and "Đã lưu căn & ảnh" in t
    assert 'role="alert"' in r["html"]


def test_new_css_and_js_use_tokens_only():
    s = (pt.V3 / pt.NEW).read_text(encoding="utf-8")
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", s) and "fetch(" not in s
    css = (pt.V3 / "adminbrokers3.css").read_text(encoding="utf-8")
    lines = [line for line in css.splitlines() if "adm-pilot__log" in line or "adm-pilot__when" in line
             or "adm-pilot__lt" in line or "adm-pilot__empty" in line or "adm-pilot__said" in line]
    assert len(lines) >= 8 and not re.search(r"#[0-9a-fA-F]{3,6}\b", "\n".join(lines))
