"""Scratch measurement (read-only on product code): shoots screens at 390 px. Run: pytest -p no:cacheprovider shoot.py -s"""
import os, pathlib, sys, tempfile, json
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="up6_"), "t.db"))
import pytest
ROOT = pathlib.Path(r"D:\TrueNest\TrueNestAssistant")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi")); sys.path.insert(0, str(ROOT / "webapp"))
import db
from mt_harness import Harness, Mini, VIEW
OUT = ROOT / ".coord" / "uipolish6" / "shots"

def test_shoot(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    me = h.broker(9001)
    lids = h.listings(me, 3)
    thin = db.create_listing(me, status="submitted", photo_file_ids=["x"], raw_text="can ho", parsed={"district": "Sơn Trà", "building_name": "Thin"}, missing_fields=["price_vnd"])
    cid = h.client(me, name="Khách Thử 02")
    m = Mini(h, me)
    log = {}
    try:
        paths = {"send_clients_noids": "/send/clients", "welcome": "/welcome", "listing_new": "/listings/new",
                 "listing_edit": f"/listings/{lids[0]}/edit", "listing_edit_thin": f"/listings/{thin}/edit",
                 "listing_detail_thin": f"/listings/{thin}", "post": f"/listings/{lids[0]}/post",
                 "settings": "/settings", "settings_post": "/settings/post", "notif": "/profile/notifications",
                 "upgrade": "/profile/upgrade", "profile_edit": "/profile/edit", "client_new": "/clients/new",
                 "clients": "/clients", "tpl": "/tools/templates", "tpl_new": "/tools/templates/new",
                 "viewing_new": "/viewings/new", "deal_new": "/deals/new", "dashboard": "/dashboard", "shares": "/shares",
                 "send_clients_ids": f"/send/clients?ids={lids[0]}"}
        for k, p in paths.items():
            m.open(p); m.settle(500)
            m.page.screenshot(path=str(OUT / f"{k}.png"), full_page=True)
            log[k] = {"path": m.path(), "text": m.page.inner_text("body")[:1500]}
    finally:
        m.close()
    (OUT / "log.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
