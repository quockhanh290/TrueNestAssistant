"""Chá»¥p 390x844 hai chá»— XBROKER3 (30/11) tá»« code tháº­t, bá»™ mÃ u cl, sÃ¡ng + tá»‘i.

01: mÃ n "YÃªu cáº§u Ä‘ang tÃ¬m" tab Gá»­i tá»›i tÃ´i, nhÃ³m "ÄÃ£ Ä‘á» xuáº¥t": dÃ²ng "ChÆ°a xem" vÃ  dÃ²ng "NgÆ°á»i Ä‘Äƒng Ä‘Ã£ xem lÃºc ...".
02: toast sau khi Ä‘Äƒng tÃ¬m mÃ  chÆ°a cÃ³ mÃ´i giá»›i nÃ o cÃ³ cÄƒn khá»›p (cÃ¹ng cÃ¢u vá»›i bot).

Cháº¡y: python -m pytest ui/mock-xbroker3-2026-11-30/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
import time
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_xb3", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world

POSTER = 790999


_DONE = []


def _seed(world):
    import db
    if _DONE:
        lonely = db.create_client(R.BROKER, name="KhÃ¡ch Láº»", requirements={"bedrooms": 9, "district": "Cáº©m Lá»‡", "max_price": 1_000_000})
        db.touch_contact(lonely, broker_id=R.BROKER)
        return lonely
    db.get_or_create_broker(POSTER, "poster", "Poster")
    db.update_broker(POSTER, name="Chá»‹ Háº¡nh BÃ­ Máº­t", phone="0911000222", status="active")
    mine = db.list_broker_listings(R.BROKER, limit=5)
    real = db.match.settings.get
    db.match.settings.get = lambda key, path=None: (
        0 if key == "BROADCAST_COOLDOWN_HOURS" else 99 if key in ("BROADCAST_DAILY_LIMIT", "BROADCAST_WEEKLY_LIMIT")
        else real(key, path))
    reqs = []
    for i, (name, req) in enumerate((("KhÃ¡ch A", {"bedrooms": 2, "district": "SÆ¡n TrÃ ", "max_price": 14_000_000}),
                                     ("KhÃ¡ch B", {"bedrooms": 1, "district": "Háº£i ChÃ¢u", "max_price": 9_000_000}))):
        cid = db.create_client(POSTER, name=name, requirements=req)
        db.touch_contact(cid, broker_id=POSTER)
        res = db.post_xbroker_request(POSTER, cid, "web")
        assert res["ok"], res
        db.match.add_match_response(res["request_id"], R.BROKER, listing_ids=[mine[i % len(mine)]["id"]])
        reqs.append(res["request_id"])
    # (giá»›i háº¡n ná»›i giá»¯ nguyÃªn cho tá»›i háº¿t phiÃªn chá»¥p: láº§n Ä‘Äƒng cá»§a "KhÃ¡ch Láº»" cÅ©ng cáº§n)
    # yÃªu cáº§u thá»© hai: ngÆ°á»i Ä‘Äƒng Ä‘Ã£ má»Ÿ báº£ng, yÃªu cáº§u thá»© nháº¥t thÃ¬ chÆ°a
    db.xbroker.mark_board_seen(reqs[1], POSTER)
    lonely = db.create_client(R.BROKER, name="KhÃ¡ch Láº»", requirements={"bedrooms": 9, "district": "Cáº©m Lá»‡", "max_price": 1_000_000})
    db.touch_contact(lonely, broker_id=R.BROKER)
    _DONE.append(True)
    return lonely


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_shoot_xbroker3(world, scheme):
    import db
    lonely = _seed(world)
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    tag = "sang" if scheme == "light" else "toi"
    page, ctx = R.open_page(world, "/xbroker", ".tn-sent", scheme=scheme)
    try:
        page.wait_for_timeout(400)
        page.screenshot(path=str(out / ("01-da-de-xuat-%s.png" % tag)))
        txt = page.inner_text("body")
        assert "ChÆ°a xem" in txt and "ÄÃ£ xem lÃºc" in txt
        assert "Háº¡nh" not in txt and "KhÃ¡ch A" not in txt and "0911000222" not in txt
    finally:
        ctx.close()
    page, ctx = R.open_page(world, "/clients/" + lonely, "[data-xpost]", scheme=scheme)
    try:
        page.click("[data-xpost]")
        page.wait_for_selector(".tn-toast, [role=status]", timeout=8000)
        page.wait_for_timeout(300)
        page.screenshot(path=str(out / ("02-toast-chua-co-mg-%s.png" % tag)))
        assert "ChÆ°a cÃ³ mÃ´i giá»›i nÃ o cÃ³ cÄƒn khá»›p" in page.inner_text("body")
    finally:
        ctx.close()

