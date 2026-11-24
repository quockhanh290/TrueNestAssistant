"""V3 khung con nap route v2 chua thay (23/11/2026): moi route v2 con song trong khung v3 phai mount khong nem loi, khong man trang.
Danh sach route lay tu v3/index.html: App.route trong v2/*.js nap boi trang tru route da co trong v3/*.js. Id that tu seed."""
import _layout  # reorg: topic dirs on sys.path
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import sync_playwright

STATIC = Path(__file__).resolve().parents[1] / "webapp" / "static"


def live_v2_routes():
    html = (STATIC / "v3" / "index.html").read_text(encoding="utf8")
    srcs = re.findall(r'x-truenest-script" src="(/static/[^"]+)"', html)
    v3, v2 = set(), []
    for s in srcs:
        for r in re.findall(r"App\.route\(\s*'([^']*)'", (STATIC.parent / s.lstrip("/").replace("static/", "static/", 1)).read_text(encoding="utf8")):
            if "/v3/" in s:
                v3.add(r)
            else:
                v2.append(r)
    return sorted({r for r in v2 if r not in v3})


ROUTES = live_v2_routes()


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "webapp"))
    from core import config
    import db
    import server

    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path_factory.mktemp("v2routes") / "v2routes.db")
    server.DEV_MODE = True
    db.init_db()
    b = 790301
    db.get_or_create_broker(b, "v2r", "V2R")
    db.update_broker(b, name="Moi gioi V2R", phone="0901234567", status="active")
    lid = db.create_listing(b, raw_text="V2R 1", status="submitted",
                            parsed={"building_name": "Can V2R", "price_vnd": 12_000_000, "district": "Sơn Trà"})
    cid = db.create_client(b, name="Khach V2R", phone="0912345678", requirements_raw="2PN Son Tra",
                           requirements={"bedrooms": 2, "district": "Sơn Trà"}, urgency="normal", status="new")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield SimpleNamespace(base="http://127.0.0.1:%d" % srv.server_address[1], b=b, lid=lid, cid=cid)
    srv.shutdown(); srv.server_close()
    config.DB_PATH, server.DEV_MODE = old_path, old_dev


def fill(route, w):
    first = [True]

    def sub(m):
        name, ok = m.group(1), first[0]
        first[0] = False
        return {"id": w.lid if ok else w.cid}.get(name, "1") if name == "id" else "1"
    return re.sub(r":(\w+)", sub, route)


def test_route_list_not_empty():
    # 23/11: viết lại 18 màn admin/môi giới sang v3 nên còn 16 route chỉ-v2; ngưỡng cũ >20 không còn đúng. Vẫn đòi danh sách không rỗng (>10) để test duyệt không pass rỗng.
    assert len(ROUTES) > 10, ROUTES


def test_every_live_v2_route_mounts_in_v3_frame_without_error(world):
    bad = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        for r in ROUTES:
            ctx = browser.new_context(viewport={"width": 390, "height": 844})
            page = ctx.new_page()
            errs = []
            page.on("pageerror", lambda e: errs.append("PE " + str(e)[:160]))
            page.on("console", lambda m: m.type == "error" and "Failed to load resource" not in m.text and errs.append("C " + m.text[:160]))
            path = fill(r, world)
            try:
                page.goto("%s/v3%s?demo=1&broker_id=%d" % (world.base, path, world.b), wait_until="networkidle")
                page.wait_for_timeout(500)
                if not page.inner_text("#app").strip():
                    errs.append("MAN TRANG")
            except Exception as e:
                errs.append("GOTO " + str(e)[:100])
            if errs:
                bad.append((r, errs[:2]))
            ctx.close()
        browser.close()
    assert not bad, "%d/%d route v2 ne loi trong khung v3:\n%s" % (len(bad), len(ROUTES), "\n".join(map(str, bad)))
