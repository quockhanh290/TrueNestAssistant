"""PILOTTRACK 06/12: v3 screens /admin/pilot and /admin/pilot/:id (same node driver as the ADMINBROKERS screens).

Four states + 403, no bottom buttons, static gate, the hub row, and x/N read from the server's task table."""
import pathlib
import re
import sys

import pytest

_AB = pathlib.Path(__file__).resolve().parent / "acceptance" / "adminbrokers"
if str(_AB) not in sys.path:
    sys.path.insert(0, str(_AB))

import adminbrokers_harness  # noqa: E402,F401  (puts tests/ on sys.path)
import test_v3_admin as va  # noqa: E402
import test_v3_n1 as n1  # noqa: E402
import test_v3_n4a as n4a  # noqa: E402
import test_v3_n5 as n5  # noqa: E402
from test_v3_n2 import FAB, assert_v3_links, text_of, tree  # noqa: E402

V3 = n1.V3
STATIC = V3.parent
NEW = "pages-admin-pilot3.js"
NOW = va.NOW
needs_node = n1.needs_node


def v3_scripts():
    n1._need(NEW, *va.ADMIN_FILES)
    return (n1._v2(*n1.V2_BASE) + [str(V3 / x) for x in ("theme.js", "ui3.js") + n4a.N4A_FILES + n5.N5_FILES
                                   + ("pages-listings.js", "pages-admin-brokers3.js", NEW) + va.ADMIN_FILES]
            + n1._v2(*va.V2_PAGES))


def v3(tmp_path, path, **kw):
    r = va.run(tmp_path, v3_scripts(), path, **kw)
    assert "v3-page" in r["html"], path + ": màn không do v3 dựng"
    return r


TASKS = [{"code": "T%d" % i, "label": "Việc %d" % i, "unit": "lần", "how": "cách đo %d" % i, "measured": i < 8, "short": "ngắn %d" % i,
          "manual": "phần tay %d" % i if i == 3 else ""} for i in range(1, 9)]


def _marks(done):
    out = []
    for t in TASKS:
        if not t["measured"]:
            out.append({"code": t["code"], "status": "unmeasured", "count": None, "first_at": None})
        elif t["code"] in done:
            out.append({"code": t["code"], "status": "done", "count": 3, "first_at": NOW - 86400})
        else:
            out.append({"code": t["code"], "status": "todo", "count": 0, "first_at": None})
    return out


B1 = {"broker_id": 9101, "name": "Nguyễn Thử", "username": "nthu", "opened_at": NOW - 2 * 86400, "checked_at": NOW,
      "done": 2, "all_done": False, "tasks": _marks({"T1", "T3"})}
B2 = {"broker_id": 9102, "name": "Môi giới 102", "username": "", "opened_at": None, "checked_at": NOW,
      "done": 0, "all_done": False, "tasks": [{"code": t["code"], "status": "nodata", "count": None, "first_at": None}
                                               for t in TASKS]}
LIST_BODY = {"tasks": TASKS, "measured_n": 7, "brokers": [B1, B2],
             "totals": {"members_known": 2, "opened": 1, "all_done": 0}, "group": {"state": "on", "member_count": 9},
             "funnel": {"gate_out": 4, "terms_pending": None}}
LIST = {"/api/admin/pilot": LIST_BODY}
EMPTY = {"/api/admin/pilot": dict(LIST_BODY, brokers=[], totals={"members_known": 0, "opened": 0, "all_done": 0})}
DETAIL = {"/api/admin/pilot/9101": {"tasks": TASKS, "measured_n": 7, "broker": B1}}
ALL = va.merged(va.ADMIN_ALL, LIST, DETAIL)
CASES = [("/admin/pilot", "/api/admin/pilot"), ("/admin/pilot/9101", "/api/admin/pilot/9101")]
IDS = [c[0] for c in CASES]


def _src():
    return (V3 / NEW).read_text(encoding="utf-8")


def attr_vals(html, attr):
    return [n.attrs[attr] for n in tree(html).nodes if attr in n.attrs]


def test_routes_index_and_static_gate():
    s = _src()
    assert set(re.findall(r"App\.route\(\s*'([^']*)'", s)) == {"/admin/pilot", "/admin/pilot/:id"}
    idx = (V3 / "index.html").read_text(encoding="utf-8")
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', idx)
    assert srcs.index("/static/v3/" + NEW) < srcs.index("/static/v3/pages-admin3.js"), "trước /admin/:group"
    assert "'pages-admin-pilot3'" in re.search(r"var BROKER_ONLY = \[(.*?)\];", idx, re.S).group(1)
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", s)
    assert "fetch(" not in s and "window.Telegram" not in s and not re.search(r"\blocation\b", s)
    assert not re.search(r"\bfab\b|tabbar|bottom-nav", s, re.I)
    css = (V3 / "adminbrokers3.css").read_text(encoding="utf-8")
    pilot_css = "\n".join(line for line in css.splitlines() if "adm-pilot" in line)
    assert pilot_css and not re.search(r"#[0-9a-fA-F]{3,6}\b", pilot_css)
    api = (STATIC / "v2" / "api2.js").read_text(encoding="utf-8")
    assert re.search(r"\badminPilot\s*:", api) and re.search(r"\badminPilotOne\s*:", api)


def test_no_task_code_hardcoded_in_the_screen():
    """The list of tasks comes from the server table: the screen never names T1..T8 nor a fixed 8."""
    s = _src()
    assert not re.search(r"'T[1-9]'", s) and "/8" not in s


@needs_node
def test_hub_has_pilot_row(tmp_path):
    r = v3(tmp_path, "/admin", replies=ALL)
    assert "Nhóm thử nghiệm" in text_of(r["html"])
    assert "/admin/pilot" in attr_vals(r["html"], "data-go")


@needs_node
def test_list_data(tmp_path):
    r = v3(tmp_path, "/admin/pilot", replies=ALL)
    t = text_of(r["html"])
    for must in ("Trong nhóm", "Đã mở Daisy", "Làm đủ 7 việc", "Nguyễn Thử", "2/7", "Chưa có dữ liệu bot",
                 "Còn: ngắn 2, ngắn 4, ngắn 5, ngắn 6, ngắn 7", "không tính vào 7 việc: Việc 8", "Kẹt ở cổng nhóm",
                 "Chưa đồng ý Điều khoản", "Không áp dụng"):
        assert must in t, (must, t[:800])
    assert "ngắn 8" not in t, "việc không đo được không nằm trong «Còn»"
    assert not re.search(r"\bT\d+\b", t), "không hiện mã việc cho người đọc"
    assert "/admin/pilot/9101" in attr_vals(r["html"], "data-go")
    assert not FAB.search(r["html"]) and r["buttons"] == {}
    assert_v3_links(r["html"], "/admin/pilot")


@needs_node
def test_list_empty(tmp_path):
    t = text_of(v3(tmp_path, "/admin/pilot", replies=va.merged(ALL, EMPTY))["html"])
    assert "Chưa có thành viên nào mở Daisy" in t


@needs_node
def test_detail_each_task(tmp_path):
    r = v3(tmp_path, "/admin/pilot/9101", replies=ALL)
    t = text_of(r["html"])
    assert "Nguyễn Thử" in t and "Đã làm" in t and "Chưa" in t and "Không đo được tự động" in t, t[:800]
    assert "lần đầu" in t and "phần tay 3" in t
    assert not re.search(r"\bT\d+\b", t), "không hiện mã việc cho người đọc"
    assert sorted(attr_vals(r["html"], "data-task")) == sorted(x["code"] for x in TASKS)
    assert r["buttons"] == {}
    assert "/api/admin/pilot/9101" in n5.get_paths(r)


@needs_node
@pytest.mark.parametrize("path,api", CASES, ids=IDS)
def test_loading(tmp_path, path, api):
    r = v3(tmp_path, path, replies=ALL, mode="delay")
    assert n1.is_loading(r["html"]) and r["buttons"] == {}


@needs_node
@pytest.mark.parametrize("path,api", CASES, ids=IDS)
def test_network_error(tmp_path, path, api):
    r = v3(tmp_path, path, replies=ALL, mode="network")
    assert n1.has_retry(r["html"]) and 'role="alert"' in r["html"] and r["buttons"] == {}


@needs_node
@pytest.mark.parametrize("path,api", CASES, ids=IDS)
def test_401(tmp_path, path, api):
    r = v3(tmp_path, path, replies=ALL, mode="401")
    t = text_of(r["html"])
    assert "hết hạn" in t or "hết phiên" in t or "mở lại" in t, t[:300]
    assert not n1.has_retry(r["html"])


@needs_node
@pytest.mark.parametrize("path,api", CASES, ids=IDS)
def test_403(tmp_path, path, api):
    r = v3(tmp_path, path, replies=va.with_reply(ALL, api, va.status(403, error="not_admin")))
    t = text_of(r["html"])
    assert "chỉ dành cho quản trị" in t and not n1.has_retry(r["html"])
