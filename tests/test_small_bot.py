"""SMALL-BOT vòng 3: behavioral contracts for the real bot paths."""
from contextlib import closing
import asyncio
import datetime as dt
import sqlite3
from types import SimpleNamespace
import pytest

from core import config
import db
import bot
from listings import feat_listings
from broker_clients import feat_match
from reminders import feat_reminders
from db import match, vntime
from telegram import InlineKeyboardMarkup


NOW = vntime.to_ts(dt.datetime.fromisoformat("2026-10-26T10:00:00+07:00"))
BROKER = 930001


class _Message:
    def __init__(self, chat_type="private"):
        self.calls = []
        self.chat = SimpleNamespace(type=chat_type)
        self.media_group_id = None  # REALCHAN d42e8a8: feat_intake reads msg.media_group_id
        self.caption = None  # LONEVIDEO 8d97d0c: lone video branch reads msg.caption

    async def reply_text(self, text, **kwargs):
        self.calls.append((text, kwargs))


class _Query:
    def __init__(self, data, user_id=BROKER):
        self.data = data
        self.from_user = SimpleNamespace(id=user_id)
        self.calls = []

    async def answer(self, *args, **kwargs):
        self.calls.append(("answer", args, kwargs))

    async def edit_message_text(self, text, **kwargs):
        self.calls.append((text, kwargs))


def _update(message=None, query=None, chat_type="private"):
    message = message or _Message(chat_type)
    return SimpleNamespace(
        effective_message=message,
        message=message,
        callback_query=query,
        effective_user=SimpleNamespace(id=BROKER, username="small", full_name="Small"),
        effective_chat=SimpleNamespace(id=BROKER, type=chat_type),
    )


def _ctx():
    return SimpleNamespace(user_data={}, bot=SimpleNamespace())


def _fixture_db(monkeypatch, tmp_path):
    path = str(tmp_path / "small-bot.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(BROKER, "small", "Small")
    return path


def _buttons(markup):
    return [b for row in (markup.inline_keyboard if markup else []) for b in row]


def test_z9_unsupported_media_is_one_menu_message_private_and_silent_group():
    """bot.py:352-360 is the registered private unsupported-media handler."""
    for field in ("sticker", "voice", "document", "location", "video_note", "video"):
        private = _Message("private")
        update = _update(private, chat_type="private")
        setattr(private, field, object())
        asyncio.run(bot.on_unsupported_message(update, _ctx()))
        assert len(private.calls) == 1
        text, kwargs = private.calls[0]
        # bot.py:357-359 defines the acknowledgement and its menu markup.
        # A lone video has its own note since LONEVIDEO 8d97d0c (owner popup 07/11): asks for photos.
        assert ("ảnh" in text) and (field == "video" or "chữ" in text)
        assert _buttons(kwargs["reply_markup"])

        group = _Message("group")
        asyncio.run(bot.on_unsupported_message(_update(group, chat_type="group"), _ctx()))
        assert group.calls == []


def test_z9_mutation_of_private_menu_dependency_turns_contract_red(monkeypatch):
    monkeypatch.setattr(bot, "menu_button_keyboard", lambda: InlineKeyboardMarkup([]))
    message = _Message("private")
    asyncio.run(bot.on_unsupported_message(_update(message), _ctx()))
    with pytest.raises(AssertionError):
        assert _buttons(message.calls[0][1]["reply_markup"])


def test_o7_help_and_all_topics_fit_lines_buttons_and_back_navigation(monkeypatch, tmp_path):
    """bot.py:123-150 and 308-349 define the help text and four topics."""
    _fixture_db(monkeypatch, tmp_path)
    message = _Message()
    asyncio.run(bot.cmd_help(_update(message), _ctx()))
    text, kwargs = message.calls[-1]
    assert len(text.splitlines()) <= 20
    topic_buttons = _buttons(kwargs["reply_markup"])
    assert {b.callback_data for b in topic_buttons if b.callback_data and b.callback_data.startswith("help:topic:")} == {
        "help:topic:listings", "help:topic:clients", "help:topic:send", "help:topic:premium"
    }
    assert len(topic_buttons) <= 6

    for topic in ("listings", "clients", "send", "premium"):
        query = _Query(f"help:topic:{topic}")
        asyncio.run(bot.show_help_topic(_update(query=query), _ctx()))
        topic_text, topic_kwargs = query.calls[-1]
        assert len(topic_text.splitlines()) <= 20
        buttons = _buttons(topic_kwargs["reply_markup"])
        assert any(b.callback_data == "menu:help" for b in buttons)
        assert len(buttons) <= 6


def test_o7_mutated_help_text_turns_contract_red(monkeypatch, tmp_path):
    _fixture_db(monkeypatch, tmp_path)
    monkeypatch.setattr(bot, "HELP_TEXT", "\n".join(f"line {i}" for i in range(21)))
    message = _Message()
    asyncio.run(bot.cmd_help(_update(message), _ctx()))
    with pytest.raises(AssertionError):
        assert len(message.calls[-1][0].splitlines()) <= 20


def _match_request(path, requester=1):
    db.get_or_create_broker(requester, "requester", "Requester")
    client_id = db.create_client(requester, "Client", requirements={
        "bedrooms": 1, "district": "Sơn Trà", "min_price": 8_000_000,
        "max_price": 15_000_000,
    })
    db.create_listing(BROKER, status="submitted", parsed={
        "price_vnd": 10_000_000, "bedrooms": 1, "district": "Sơn Trà",
        "primary_phone": "0901234567", "area_m2": 40,
    }, photo_file_ids=["p1"])
    request_id = match.create_match_request(requester, client_id, "1PN", path=path)
    return request_id


def test_x3_expired_old_hold_is_expired_after_release_but_never_held_is_no_slot(monkeypatch, tmp_path):
    path = _fixture_db(monkeypatch, tmp_path)
    request_id = _match_request(path)
    held = match.hold_slot(request_id, BROKER, now=NOW, path=path)
    assert held["kind"] == "held"
    expired_now = NOW + match.SLOT_HOLD_SECONDS + 1
    assert match.release_expired_slots(now=expired_now, path=path)
    request = match.get_match_request(request_id, path=path)
    # db/match.py:1175-1179 distinguishes durable history from never-held.
    refusal = match.propose_refusal(BROKER, request, [], now=expired_now, path=path)
    assert refusal["kind"] == "slot_expired"
    assert "hết giờ" in refusal["text_vi"].lower()

    other_request = _match_request(path, requester=2)
    never = match.propose_refusal(BROKER, match.get_match_request(other_request, path=path), [],
                                  now=NOW, path=path)
    assert never["kind"] == "no_slot"
    assert "chưa giữ" in never["text_vi"].lower()


def test_x3_mutated_history_reader_turns_expired_contract_red(monkeypatch, tmp_path):
    path = _fixture_db(monkeypatch, tmp_path)
    request_id = _match_request(path)
    match.hold_slot(request_id, BROKER, now=NOW, path=path)
    expired_now = NOW + match.SLOT_HOLD_SECONDS + 1
    match.release_expired_slots(now=expired_now, path=path)
    monkeypatch.setattr(match, "_has_slot_history", lambda *a, **k: False)
    refusal = match.propose_refusal(BROKER, match.get_match_request(request_id, path=path), [],
                                    now=expired_now, path=path)
    with pytest.raises(AssertionError):
        assert refusal["kind"] == "slot_expired"


class _Bot:
    def __init__(self):
        self.calls = []

    async def send_message(self, *args, **kwargs):
        if args:
            kwargs = {"chat_id": args[0], "text": args[1], **kwargs}
        self.calls.append(kwargs)


def test_p6_expiry_notifies_once_with_plans_button_and_respects_window_and_pilot(monkeypatch, tmp_path):
    path = _fixture_db(monkeypatch, tmp_path)
    exp = NOW - 3600
    db.update_broker(BROKER, tier="pro", tier_expires_at=exp)
    assert db.premium.expired_pro_brokers(now=vntime.from_ts(NOW), path=path)
    sender = feat_reminders.ReminderSender(_Bot())
    asyncio.run(feat_reminders.premium_expiry(sender, vntime.from_ts(NOW)))
    asyncio.run(feat_reminders.premium_expiry(sender, vntime.from_ts(NOW + 60)))
    assert len(sender.bot.calls) == 1
    call = sender.bot.calls[0]
    assert call["chat_id"] == BROKER
    assert "hết hạn" in call["text"].lower()
    assert any(b.callback_data == "premium:plans" for b in _buttons(call["reply_markup"]))

    db.update_broker(BROKER, tier="pro", tier_expires_at=NOW - 10 * 86400)
    assert db.premium.expired_pro_brokers(now=vntime.from_ts(NOW), path=path) == []

    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("INSERT OR REPLACE INTO pilot_mode(id, enabled, round_no) VALUES (1, 1, 1)")
        conn.commit()
    db.update_broker(BROKER, tier="pro", tier_expires_at=NOW - 3600)
    before = len(sender.bot.calls)
    asyncio.run(feat_reminders.premium_expiry(sender, vntime.from_ts(NOW + 120)))
    assert len(sender.bot.calls) == before


def test_p6_mutated_pilot_gate_turns_one_hour_contract_red(monkeypatch, tmp_path):
    _fixture_db(monkeypatch, tmp_path)
    db.update_broker(BROKER, tier="pro", tier_expires_at=NOW - 3600)
    monkeypatch.setattr(db.premium, "premium_expiry_suppressed", lambda: True)
    sender = feat_reminders.ReminderSender(_Bot())
    asyncio.run(feat_reminders.premium_expiry(sender, vntime.from_ts(NOW)))
    with pytest.raises(AssertionError):
        assert sender.bot.calls


def _make_listing(path, owner=BROKER, n=0):
    return db.create_listing(owner, status="submitted", parsed={
        "price_vnd": 10_000_000 + n, "bedrooms": 1,
        "district": "Sơn Trà", "bathrooms": 1,
    })


def test_edit_flow_caps_buttons_keeps_old_field_callback_and_opens_app_for_more(monkeypatch, tmp_path):
    path = _fixture_db(monkeypatch, tmp_path)
    listing_ids = [_make_listing(path, n=i) for i in range(12)]
    message = _Message()
    update = _update(message)
    asyncio.run(feat_listings.cmd_edit(update, _ctx()))
    markup = message.calls[-1][1]["reply_markup"]
    buttons = _buttons(markup)
    pick_ids = [b.callback_data.split(":", 1)[1] for b in buttons
                if b.callback_data and b.callback_data.startswith("editpick:")]
    assert len(pick_ids) == 5
    assert set(pick_ids).issubset(set(listing_ids))
    assert len(buttons) <= 6
    # feat_listings.py:1458-1461 defines the overflow web_app route.
    more = next(b for b in buttons if b.web_app is not None)
    assert more.text == "📱 Xem đầy đủ trong app"  # BTNFIT: shared hint row
    assert more.web_app.url.endswith("/listings")

    query = _Query(f"edit:{listing_ids[0]}:0:s:a")
    asyncio.run(feat_listings.edit_from_detail(_update(query=query), _ctx()))
    detail = query.calls[-1][1]["reply_markup"]
    assert len(_buttons(detail)) <= 6
    web = next(b for b in _buttons(detail) if b.web_app is not None)
    # feat_listings.py:961-963 is the authoritative edit deep-link route.
    assert web.web_app.url.endswith(f"/listings/{listing_ids[0]}/edit")

    old = _Query(f"editfield:{listing_ids[0]}:bathrooms:0:s:a")
    ctx = _ctx()
    asyncio.run(feat_listings.edit_field_cb(_update(query=old), ctx))
    assert any(call[0] == "answer" for call in old.calls)
    assert ctx.user_data["editing"]["field"] == "bathrooms"


def test_edit_flow_mutated_web_app_route_turns_overflow_contract_red(monkeypatch, tmp_path):
    _fixture_db(monkeypatch, tmp_path)
    for i in range(6):
        _make_listing(str(tmp_path), n=i)
    monkeypatch.setattr(feat_listings, "webapp_url", lambda path: "/wrong")
    message = _Message()
    asyncio.run(feat_listings.cmd_edit(_update(message), _ctx()))
    more = next(b for b in _buttons(message.calls[-1][1]["reply_markup"])
                if b.web_app is not None)
    with pytest.raises(AssertionError):
        assert more.web_app.url.endswith("/listings")


def test_edit_mutated_picker_cap_turns_contract_red(monkeypatch, tmp_path):
    _fixture_db(monkeypatch, tmp_path)
    listing_id = _make_listing(str(tmp_path))
    async def too_many(q, lid, page, filt, ctx=None):
        await q.edit_message_text("bad", reply_markup=InlineKeyboardMarkup([
            [SimpleNamespace(text=str(i), callback_data=str(i))] for i in range(7)
        ]))

    monkeypatch.setattr(feat_listings, "_show_edit_picker", too_many)
    query = _Query(f"edit:{listing_id}:0:s:a")
    asyncio.run(feat_listings.edit_from_detail(_update(query=query), _ctx()))
    with pytest.raises(AssertionError):
        assert len(_buttons(query.calls[-1][1]["reply_markup"])) <= 6
