"""BOTSTALE: the bot's send picker has the same old-listing switch as the mini app."""
import asyncio
import os
import sqlite3
import time
from contextlib import closing

import pytest

import bot
from core import config
import db
import db.send_rules as send_rules
from parity_helpers import bot_call

BROKER = 7411
DAY = 86400


@pytest.fixture()
def world(tmp_path):
    mp = pytest.MonkeyPatch()
    path = str(tmp_path / "botstale.db")
    mp.setattr(config, "DB_PATH", path)
    mp.setenv("BOT_DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "u", "U")
    db.set_tier(BROKER, "max")
    ids = {}
    for key, days in (("fresh", 2), ("old", 75), ("older", 200)):
        lid = db.create_listing(
            BROKER, status="submitted", photo_file_ids=["ph-" + key],
            raw_text="Cho thue " + key, missing_fields=[],
            parsed={"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
                    "building_name": "BS" + key, "area_m2": 60.0, "furnishing": "full"})
        ts = time.time() - days * DAY
        with closing(sqlite3.connect(path)) as conn:
            conn.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?",
                         (ts, ts, ts, lid))
            conn.commit()
        ids[key] = lid
    cid = db.create_client(BROKER, name="Khách BS", status="new",
                           requirements_raw="2PN Sơn Trà",
                           requirements={"bedrooms": 2.0, "district": "Sơn Trà"})
    yield {"ids": ids, "cid": cid}
    mp.undo()


class Session:
    """One bot conversation: shared user_data across callbacks."""
    def __init__(self):
        self.data = {}
        self.last = None

    def press(self, cb):
        async def routed(update, ctx):
            ctx.user_data = self.data
            await bot.on_callback(update, ctx)
        out = asyncio.run(bot_call(routed, BROKER, callback=cb))
        self.last = out[-1] if out else None
        return out


def _buttons(out):
    last = out[-1]
    kb = last["markup"]
    return [b for row in kb.inline_keyboard for b in row]


def _picker(sess, cid, cb=None):
    out = sess.press(cb or f"send2client:start:{cid}")
    return _buttons(out)


def _toggle_ids(buttons):
    return [b.callback_data.split(":", 2)[2] for b in buttons
            if (b.callback_data or "").startswith("send2client:toggle:")]


def _pages_through(sess, cid, buttons):
    """All listing ids over every page of the picker."""
    seen = []
    while True:
        seen += _toggle_ids(buttons)
        nxt = [b for b in buttons if (b.callback_data or "").startswith("send2client:page:")
               and "Xem thêm" in b.text]
        if not nxt:
            return seen
        buttons = _buttons(sess.press(nxt[0].callback_data))


def _switch(buttons):
    return [b for b in buttons if (b.callback_data or "").endswith((":s0", ":s1"))]


def test_default_hides_old_like_the_api_and_offers_show(world):
    """OLDDEFAULT 10/11 replaces "default shows all": old listings hidden, button offers to show them."""
    cid, ids = world["cid"], world["ids"]
    sess = Session()
    b = _picker(sess, cid)
    api = send_rules.send_listing_options(BROKER, cid)
    assert set(_pages_through(sess, cid, b)) == {x["id"] for x in api["items"]} == {ids["fresh"]}
    sw = _switch(_picker(Session(), cid))
    assert len(sw) == 1 and sw[0].text == "🕰 Hiện cả căn cũ (2)"


def test_hide_matches_api_and_show_restores_and_keeps_ticks(world):
    cid, ids = world["cid"], world["ids"]
    sess = Session()
    _picker(sess, cid)
    sess.press(f"send2client:page:{cid}:s1")   # OLDDEFAULT 10/11: old listings start hidden, show them first
    sess.press(f"send2client:toggle:{ids['fresh']}")
    sess.press(f"send2client:toggle:{ids['old']}")
    b = _buttons(sess.press(f"send2client:page:{cid}:s0"))
    api0 = send_rules.send_listing_options(BROKER, cid, include_stale=False)
    assert set(_pages_through(sess, cid, b)) == {x["id"] for x in api0["items"]} == {ids["fresh"]}
    assert sess.data["send2client"]["selected"] == [ids["fresh"]]   # hidden tick dropped
    sw = _switch(b)
    assert sw and sw[0].text == "🕰 Hiện cả căn cũ (2)"
    b = _buttons(sess.press(f"send2client:page:{cid}:s1"))
    api1 = send_rules.send_listing_options(BROKER, cid, include_stale=True)
    assert set(_pages_through(sess, cid, b)) == {x["id"] for x in api1["items"]}
    assert ids["fresh"] in sess.data["send2client"]["selected"]


def test_no_stale_no_button(world):
    cid, ids = world["cid"], world["ids"]
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?", (time.time(), time.time()))
        conn.commit()
    assert _switch(_picker(Session(), cid)) == []
