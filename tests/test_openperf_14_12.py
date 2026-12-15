"""OPENPERF 14/12: app tu do thoi gian mo tren may that, gui MOT lan POST /api/perf/open, may chu ghi MOT dong log, khong ghi DB.

Phan 1: may chu that (chu ky initData that, harness PILOTBUG). Phan 2: tools/perf_open_report.py. Phan 3: Chromium that,
may chu that o che do demo, dem so lan app gui (dung 1) va thu tu cac moc.
"""
import json
import logging
import os
import pathlib
import re
import sqlite3
import subprocess
import sys
import threading
import time
from contextlib import closing
from types import SimpleNamespace

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "pilotbug"))
sys.path.insert(0, str(ROOT / "tools"))
from pb_harness import http_call, template_db, pworld, web_server, papp  # noqa: E402,F401

GOOD = {"plat": "ios", "ver": "8.0", "html": 120, "tg": 480, "tgd": 310, "tgsrc": "net", "js": 900, "api1s": 700,
        "api1": 1100, "hub": 1500, "splash": 1650, "res": 70, "cached": 12, "to": 0}


@pytest.fixture
def app(papp):
    import api_perfopen
    api_perfopen._reset_rate()
    return papp


def init_for(uid):
    from adminbrokers_harness import BROKER_TOKEN, sign_init_data
    return sign_init_data(BROKER_TOKEN, uid)


def post(app, body, uid=None, init="auto"):
    from adminbrokers_harness import OTHER
    uid = uid or OTHER
    token = init_for(uid) if init == "auto" else init
    return http_call(app.port, "POST", "/api/perf/open", token, body)[:2]


def perf_lines(caplog):
    return [r.getMessage() for r in caplog.records if r.name == "webapp.perf"]


def table_counts(path):
    with closing(sqlite3.connect(path)) as conn:
        names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")]
        return {n: conn.execute('SELECT COUNT(*) FROM "%s"' % n).fetchone()[0] for n in names}


# ---------------------------------------------------------------- may chu
def test_logs_exactly_one_line_and_writes_nothing_to_the_db(app, caplog):
    caplog.set_level(logging.INFO, logger="webapp.perf")
    before = table_counts(app.world.path)
    st, data = post(app, GOOD)
    assert st == 200 and data == {"ok": True}, (st, data)
    lines = perf_lines(caplog)
    assert len(lines) == 1, lines
    from adminbrokers_harness import OTHER
    assert lines[0] == ("perf-open uid=%d plat=ios ver=8.0 html=120 tg=480(net) tgd=310 js=900 api1s=700 api1=1100 hub=1500 "
                        "splash=1650 res=70 cached=12 to=0" % OTHER), lines[0]
    assert table_counts(app.world.path) == before                      # khong them dong nao o bang nao
    src = (ROOT / "webapp" / "api_perfopen.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(db|sqlite3)\b", src, re.M)   # module khong cham toi DB


def test_missing_fields_are_dashes_and_timeout_flag_is_kept(app, caplog):
    caplog.set_level(logging.INFO, logger="webapp.perf")
    st, _ = post(app, {"plat": "tdesktop", "ver": "", "html": 90, "res": 30, "cached": 0, "to": 1})
    assert st == 200
    assert re.search(r"plat=tdesktop ver=- html=90 tg=-\(none\) tgd=- js=- api1s=- api1=- hub=- splash=- res=30 cached=0 to=1$",
                     perf_lines(caplog)[0]), perf_lines(caplog)


def test_missing_or_wrong_initdata_is_refused_and_logs_nothing(app, caplog):
    caplog.set_level(logging.INFO, logger="webapp.perf")
    assert post(app, GOOD, init=None)[0] == 401
    assert post(app, GOOD, init="user=%7B%22id%22%3A1%7D&hash=deadbeef&auth_date=1")[0] == 401
    from adminbrokers_harness import sign_init_data, OTHER
    assert post(app, GOOD, init=sign_init_data("999999:WRONG_TOKEN", OTHER))[0] == 401
    assert perf_lines(caplog) == []


@pytest.mark.parametrize("patch", [
    {"email": "a@b.c"},                      # truong la
    {"hub": "1500"},                         # chuoi thay vi so
    {"hub": -5}, {"hub": 10 ** 9}, {"hub": True}, {"hub": None},
    {"plat": "iOS 17; DROP"}, {"plat": "x" * 40}, {"ver": "8.0-beta<script>"},
    {"tgsrc": "disk"}, {"to": 2}, {"cached": 9999, "res": 10},
    {"res": 1.5e9},
])
def test_unusable_values_are_refused(app, caplog, patch):
    caplog.set_level(logging.INFO, logger="webapp.perf")
    st, data = post(app, dict(GOOD, **patch))
    assert st == 400 and "error" in data, (patch, st, data)
    assert perf_lines(caplog) == []


def test_oversized_body_is_refused(app, caplog):
    caplog.set_level(logging.INFO, logger="webapp.perf")
    st, data = post(app, dict(GOOD, plat="a" * 3000))
    assert st == 413 and data["error"] == "too_large", (st, data)
    assert perf_lines(caplog) == []


def test_rate_limit_per_user_not_global(app, caplog):
    from adminbrokers_harness import ADMIN, OTHER
    caplog.set_level(logging.INFO, logger="webapp.perf")
    codes = [post(app, GOOD, uid=OTHER)[0] for _ in range(7)]
    assert codes == [200] * 5 + [429] * 2, codes
    assert post(app, GOOD, uid=ADMIN)[0] == 200                         # nguoi khac van gui duoc
    assert len(perf_lines(caplog)) == 6


# ---------------------------------------------------------------- cong cu doc log
def _sample_log(tmp_path):
    def line(uid, plat, tgsrc, tg, tgd, hub, splash=1700, to=0):
        return ("2026-12-14 20:00:01 INFO webapp.perf perf-open uid=%d plat=%s ver=8.0 html=100 tg=%s(%s) tgd=%s js=800 "
                "api1s=600 api1=900 hub=%s splash=%s res=60 cached=%d to=%d\n" % (
                    uid, plat, tg, tgsrc, tgd, hub, splash, 0 if tgsrc == "net" else 20, to))
    text = ("noise line\n" + line(1, "ios", "net", 400, 300, 3000) + line(2, "ios", "net", 500, 380, 1000)
            + line(3, "ios", "net", 450, 330, 2000) + line(4, "ios", "cache", 60, 2, 900)
            + line(5, "android", "opaque", 80, 10, 1100) + line(6, "android", "opaque", 900, 700, 4000, to=0)
            + "2026-12-14 20:00:02 INFO webapp.perf perf-open garbage\n")
    path = tmp_path / "webapp.log"
    path.write_text(text, encoding="utf-8")
    return path


def test_report_groups_by_platform_and_warmth(tmp_path):
    import perf_open_report as rep
    rows = rep.read_rows([str(_sample_log(tmp_path))])
    assert len(rows) == 6                                              # dong rac bi bo
    by = {(e["plat"], e["warm"]): e for e in rep.summarize(rows)}
    assert set(by) == {("ios", "lanh"), ("ios", "am"), ("android", "am~"), ("android", "lanh~")}
    ios = by[("ios", "lanh")]
    assert ios["n"] == 3 and ios["m"]["hub"] == (2000, 1000, 3000, 3) and ios["m"]["tg"] == (450, 400, 500, 3)
    assert by[("ios", "am")]["m"]["tg"][0] == 60


def test_report_script_runs_as_a_command(tmp_path):
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "perf_open_report.py"), str(_sample_log(tmp_path))],
                         capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    assert "6 lan mo, 6 nguoi dung" in out.stdout and "ios / lanh  (n=3" in out.stdout and "hub" in out.stdout
    empty = tmp_path / "empty.log"
    empty.write_text("nothing\n", encoding="utf-8")
    out = subprocess.run([sys.executable, str(ROOT / "tools" / "perf_open_report.py"), str(empty)], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0 and "Khong co dong perf-open" in out.stdout


# ---------------------------------------------------------------- trinh duyet that
playwright = pytest.importorskip("playwright.sync_api")
BROKER = 790777


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    os.environ["WEBAPP_MIN"] = "0"
    sys.path.insert(0, str(ROOT / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("openperf") / "b.db")
    server.DEV_MODE = True
    db.init_db()
    db.get_or_create_broker(BROKER, "openperf", "Kevin Do")
    db.update_broker(BROKER, name="Kevin Do", phone="0901234567", status="active")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    pw = playwright.sync_playwright().start()
    browser = pw.chromium.launch(headless=True)
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], browser=browser)
    browser.close(); pw.stop()
    srv.shutdown(); srv.server_close(); thread.join(timeout=2)
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def test_app_sends_exactly_one_report_per_open(world):
    from test_v3fix_post import FAKE_TG
    import api_perfopen
    api_perfopen._reset_rate()
    seen = []

    class Grab(logging.Handler):
        def emit(self, record):
            seen.append(record.getMessage())
    grab = Grab()
    logging.getLogger("webapp.perf").addHandler(grab)
    logging.getLogger("webapp.perf").setLevel(logging.INFO)
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, device_scale_factor=1)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG))
    page = ctx.new_page()
    sent = []
    page.on("request", lambda req: sent.append(json.loads(req.post_data)) if req.url.split("?")[0].endswith("/api/perf/open") else None)
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    try:
        t0 = time.time()
        page.goto("%s/v3/?demo=1&broker_id=%d" % (world.base, BROKER), wait_until="domcontentloaded")
        deadline = time.time() + 15
        while not seen and time.time() < deadline:
            page.wait_for_timeout(100)
        page.wait_for_timeout(1500)                                        # du thoi gian de neu co lan gui thu hai
        assert len(sent) == 1, sent
        assert len(seen) == 1, seen
        body = sent[0]
        assert body["plat"] == "android" and body["ver"] == "8.0" and body["to"] == 0, body
        assert set(body) <= {"plat", "ver", "html", "tg", "tgd", "tgsrc", "js", "api1s", "api1", "hub", "splash", "res", "cached", "to"}, body
        assert body["res"] > 5 and 0 <= body["cached"] <= body["res"], body
        assert 0 < body["js"] and body["api1s"] <= body["api1"], body        # lenh API dau tien di truoc khi nhan tra loi
        assert body["js"] <= body["api1s"] + 3000 and "hub" in body, body
        assert body["hub"] >= body["api1"], body                              # trang chinh ve sau khi co tra loi dau tien
        assert "splash" in body and body["splash"] > 0, body
        assert not errs, errs
        assert time.time() - t0 < 25
    finally:
        logging.getLogger("webapp.perf").removeHandler(grab)
        ctx.close()
