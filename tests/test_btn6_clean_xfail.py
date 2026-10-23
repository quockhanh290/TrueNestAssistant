"""BTN6 leftovers kept as strict xfail for the BTN6-CLEAN lane (gate round 7)."""
import asyncio
import datetime

import pytest

import bot
import config
import db
from db import vntime
from parity_helpers import bot_call


def _router_cb(data, user_data, uid=1):
    def handler(update, ctx):
        ctx.user_data = user_data
        return bot.on_callback(update, ctx)
    return asyncio.run(bot_call(handler, uid, callback=data))


def _time_picker_text(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "btn6-clean.db"))
    db.init_db()
    db.get_or_create_broker(1, "b1", "Broker 1")
    db.update_broker(1, tier="pro")
    cid = db.create_client(1, name="Khách Hạnh")
    state = {}
    _router_cb(f"vw:c:{cid}", state)
    day = vntime.today() + datetime.timedelta(days=1)
    out = _router_cb(f"vw:date:{day:%Y%m%d}", state)
    return out[-1]["text"], day


@pytest.mark.xfail(strict=True, reason="BTN6-CLEAN: time picker must name the client (round 6 item 1)")
def test_time_picker_names_client_and_keeps_date(tmp_path, monkeypatch):
    text, day = _time_picker_text(tmp_path, monkeypatch)
    # feat_viewings.py:738 keeps main's "Ngày {date} — chọn giờ:".
    assert f"{day.day}/{day.month} — chọn giờ:" in text
    assert "Khách Hạnh" in text


def test_time_picker_keeps_chosen_date(tmp_path, monkeypatch):
    text, day = _time_picker_text(tmp_path, monkeypatch)
    # feat_viewings.py:738; red when the time picker drops the chosen date.
    assert f"{day.day}/{day.month} — chọn giờ:" in text
