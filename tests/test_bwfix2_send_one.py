"""BWFIX2 G (broker-walk 28/11).

"Gửi 1" on a matched home opened the picker with that home already ticked, then "Xong, tạo tin
nhắn" - one step too many: the button now composes the message at once. The /s/ link made for
Lan did not fill her name in the booking form: it does now (a link made for no client stays empty).
"""
import asyncio
import re

import pytest

from core import config
import db
from db import share as share_db
from broker_clients import feat_clients
from parity_helpers import bot_call
from webapp import share as public_share

BROKER = 90871


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "bwfix2_send.db"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://mini.example")
    db.init_db()
    db.get_or_create_broker(BROKER, "bwfix2", "Kevin")
    yield


def _home():
    return db.create_listing(BROKER, status="submitted",
                             parsed={"district": "Sơn Trà", "bedrooms": 2, "price_vnd": 16_000_000},
                             photo_file_ids=["photo"])


def _callbacks(markup):
    return [b.callback_data for row in markup.inline_keyboard for b in row]


def test_send_one_composes_the_message_without_the_picker():
    lan, lid = db.create_client(BROKER, name="Lan"), _home()

    async def routed(update, ctx):
        ctx.user_data = {}
        await feat_clients.client_send_listing(update, ctx)
        routed.state = ctx.user_data

    out = asyncio.run(bot_call(routed, BROKER, callback=f"client:send:{lan}:{lid}"))
    last = out[-1]
    cbs = _callbacks(last["markup"])
    assert "send2client:copy" in cbs                       # the composed message, ready to copy
    assert "send2client:done" not in cbs                   # not the picker
    assert not any(c.startswith("send2client:toggle:") for c in cbs)
    assert "/s/" in last["text"]
    assert routed.state["send2client"]["selected"] == [lid]


def test_share_page_for_a_client_fills_his_name_in_the_booking_form():
    lan, lid = db.create_client(BROKER, name="Lan"), _home()
    token = share_db.create_share_page(BROKER, [lid], title="Căn cho Lan", client_id=lan)
    html, status = public_share.render_share_page(token)
    assert status == 200
    field = re.search(r'<input name="name"[^>]*>', html).group(0)
    assert 'value="Lan"' in field


def test_share_page_without_a_client_leaves_the_name_empty():
    token = share_db.create_share_page(BROKER, [_home()])
    html, status = public_share.render_share_page(token)
    assert status == 200
    field = re.search(r'<input name="name"[^>]*>', html).group(0)
    assert "value=" not in field
