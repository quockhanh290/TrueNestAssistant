"""SMALLFIX1: zero client minima and explicit legacy district markers."""

import asyncio

import pytest

import bot
from core import config
import db
import db.clients as clients
from broker_clients import feat_clients
from geo import locations
from parity_helpers import web_call
from test_flows import MockCallbackQuery, MockChat, MockContext, MockMessage, MockUpdate, MockUser


def test_zero_minimum_is_empty_on_create_and_update_and_skips_money_check(
        tmp_path, monkeypatch):
    path = str(tmp_path / "smallfix1.db")
    db.init_db(path)
    db.get_or_create_broker(1, "broker", "Broker", path=path)

    real_money = clients.client_money

    def reject_zero(value, field):
        assert str(value).strip() not in {"0", "00", "0.0"}, \
            "mutation sentinel: zero reached client_money"
        return real_money(value, field)

    monkeypatch.setattr(clients, "client_money", reject_zero)
    bot_id = db.create_client(1, name="Khách bot", path=path,
                              requirements={"min_price": 0,
                                            "max_price": 5_000_000})
    web_id = db.create_client(1, name="Khách web", path=path,
                              requirements={"min_price": 0,
                                            "max_price": 5_000_000})
    db.update_client(web_id, path=path, budget_min=0,
                     budget_max=5_000_000)

    for client_id in (bot_id, web_id):
        row = db.get_client(client_id, path=path)
        assert row["budget_min"] is None
        assert row["budget_max"] == 5_000_000


def test_real_bot_message_reader_matches_web_zero_to_five_million(
        tmp_path, monkeypatch):
    path = str(tmp_path / "smallfix1-bot-web.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    broker_id = 901
    db.get_or_create_broker(broker_id, "broker", "Broker")
    message_text = "Khách 2PN Sơn Trà 0-5tr"

    async def save_from_bot():
        outbox = []
        user = MockUser(broker_id)
        chat = MockChat(broker_id)
        message = MockMessage(outbox, chat, user, text=message_text)
        update = MockUpdate(message=message)
        ctx = MockContext(outbox)
        ctx.user_data["active_text_flow"] = "clients"
        ctx.user_data["adding_client"] = {"step": "paste"}
        await bot.on_text(update, ctx)
        assert ctx.user_data["adding_client"]["step"] == "paste_confirm"
        callback = MockCallbackQuery(outbox, "clients:pasteok", user, message)
        await feat_clients.client_paste_confirm_cb(
            MockUpdate(callback_query=callback), ctx)

    asyncio.run(save_from_bot())
    bot_row = db.list_clients(broker_id)[0]

    status, body = web_call(
        "POST", "/api/clients",
        {"name": "Khách 2PN Sơn Trà", "budget_min": 0,
         "budget_max": 5_000_000, "bedrooms": 2,
         "district": "Sơn Trà", "duplicate_action": "new"},
        broker_id)
    assert status == 201, body
    web_row = db.get_client(body["id"])
    assert (bot_row["budget_min"], bot_row["budget_max"]) == \
           (web_row["budget_min"], web_row["budget_max"]) == (None, 5_000_000)


@pytest.mark.parametrize("zero", ["0", "00", "0.0", "0đ"])
def test_web_create_and_update_accept_zero_strings(tmp_path, monkeypatch, zero):
    path = str(tmp_path / "smallfix1-web.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(1, "broker", "Broker")
    from webapp.api_clients_deals import create_client_api, update_client_api

    created, status = create_client_api(
        1, {"name": "Web zero", "budget_min": zero,
            "budget_max": "5tr", "duplicate_action": "new"})
    assert status == 201
    assert created["client"]["budget_min"] is None
    assert created["client"]["budget_max"] == 5_000_000
    updated, status = update_client_api(
        1, created["id"], {"budget_min": zero, "budget_max": "5tr"})
    assert status == 200
    assert updated["client"]["budget_min"] is None
    assert updated["client"]["budget_max"] == 5_000_000


def test_false_minimum_is_rejected_on_create_and_update(tmp_path):
    path = str(tmp_path / "smallfix1-bool.db")
    db.init_db(path)
    db.get_or_create_broker(1, "broker", "Broker", path=path)
    with pytest.raises(db.FieldError) as caught:
        db.create_client(1, path=path, requirements={"min_price": False})
    assert caught.value.reason == "not_a_number"
    client_id = db.create_client(1, path=path)
    with pytest.raises(db.FieldError) as caught:
        db.update_client(client_id, path=path, budget_min=False)
    assert caught.value.reason == "not_a_number"


@pytest.mark.parametrize("bad", [-1, "-1"])
def test_negative_minimum_is_still_rejected(tmp_path, bad):
    path = str(tmp_path / "smallfix1.db")
    db.init_db(path)
    db.get_or_create_broker(1, "broker", "Broker", path=path)
    with pytest.raises(db.FieldError):
        db.create_client(1, path=path, requirements={"min_price": bad})


def test_maximum_above_client_limit_is_still_rejected(tmp_path):
    path = str(tmp_path / "smallfix1.db")
    db.init_db(path)
    db.get_or_create_broker(1, "broker", "Broker", path=path)
    with pytest.raises(db.FieldError):
        db.create_client(1, path=path,
                         requirements={"min_price": 0,
                                       "max_price": 200_000_001})


def test_explicit_district_marker_wins_over_same_named_ward():
    assert locations.guess_area("quận Liên Chiểu")["district"] == "Liên Chiểu"
    assert locations.guess_area("Q. Liên Chiểu")["district"] == "Liên Chiểu"
    assert locations.guess_area("Lien Chieu district")["district"] == "Liên Chiểu"
    assert locations.guess_area("Liên Chiểu dist.")["district"] == "Liên Chiểu"
    assert locations.guess_area("phường Liên Chiểu")["district"] != "Liên Chiểu"


def test_proximity_district_marker_does_not_override_stated_area():
    result = locations.guess_area("Thanh Khê, giáp quận Hải Châu")
    assert result["district"] == "Thanh Khê"


def test_multiple_explicit_district_markers_do_not_override_main_guess():
    result = locations.guess_area("Thanh Khê, quận Hải Châu, quận Sơn Trà")
    assert result["district"] == "Thanh Khê"


def test_every_old_district_accepts_a_district_marker():
    assert locations.OLD_DISTRICTS
    for district in locations.OLD_DISTRICTS:
        result = locations.guess_area(f"district {district}")
        assert result["district"] == district
