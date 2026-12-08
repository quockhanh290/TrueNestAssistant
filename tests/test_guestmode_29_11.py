"""GUESTMODE 29/11: the broker mentions @bot (or replies to a client's message with it) in a chat the bot is
not in; the bot answers once, with the broker's OWN matching listings only."""
import asyncio
import re
from collections import defaultdict
from types import SimpleNamespace

import pytest
from telegram import Update

import db
from core import config
from broker_clients import feat_guest_wire as tg_guest
from db import guest_reply, share as share_db
from broker_clients import feat_clients, feat_guest
import bot as bot_module
from core import confirm_channel

ME, OTHER, STRANGER = 890101, 890102, 890199
BOT = "truenest_bot"
CLIENT_MSG = "Cần thuê 2pn sơn trà 10tr"


class FakeBot:
    username = BOT

    def __init__(self):
        self.api = []
        self.sent = []

    async def answer_guest_query(self, guest_query_id, result, **kw):
        self.api.append(("answerGuestQuery", {"guest_query_id": guest_query_id, "result": result}))
        return SimpleNamespace(inline_message_id="x")

    async def send_message(self, chat_id, text, reply_markup=None, **kw):
        self.sent.append((chat_id, text, reply_markup))


def make_ctx():
    app = SimpleNamespace(user_data=defaultdict(dict))
    return SimpleNamespace(bot=FakeBot(), application=app)


def guest_update(caller, text="@truenest_bot", reply=None, qid="Q1"):
    """The raw shape Bot API 10.0 sends, parsed by the real Update class (unknown field -> api_kwargs)."""
    msg = {"message_id": 7, "guest_query_id": qid, "date": 1, "text": text,
           "chat": {"id": -100123, "type": "supergroup"},
           "from": {"id": caller, "is_bot": False, "first_name": "B"},
           "guest_bot_caller_user": {"id": caller, "is_bot": False, "first_name": "B"},
           "guest_bot_caller_chat": {"id": -100123, "type": "supergroup"}}
    if reply:
        msg["reply_to_message"] = {"message_id": 6, "date": 1, "text": reply,
                                   "chat": {"id": -100123, "type": "supergroup"},
                                   "from": {"id": 5551, "is_bot": False, "first_name": "Khach"}}
    return Update.de_json({"update_id": 1, "guest_message": msg}, None)


def run(update, ctx=None):
    ctx = ctx or make_ctx()
    try:
        asyncio.run(feat_guest.on_guest_update(update, ctx))
    except Exception as exc:                       # ApplicationHandlerStop is the normal exit
        assert type(exc).__name__ == "ApplicationHandlerStop", exc
    return ctx


def answers(ctx):
    return [kw for ep, kw in ctx.bot.api if ep == "answerGuestQuery"]


def answer_text(ctx):
    (kw,) = answers(ctx)
    return kw["result"].input_message_content.message_text


@pytest.fixture(autouse=True)
def _clock(monkeypatch):
    guest_reply._last.clear()
    now = [1000.0]
    monkeypatch.setattr(guest_reply, "_clock", lambda: now[0])
    return now


@pytest.fixture
def world(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "guest.sqlite"))
    monkeypatch.setattr(config, "WEBAPP_URL", "https://share.example")
    db.init_db()
    for uid in (ME, OTHER):
        db.get_or_create_broker(uid, f"u{uid}", f"B{uid}")
        db.update_broker(uid, tier="pro")
    photo = [{"id": "p1", "telegram_file_id": "AgAC-file", "web_url": "/media/a.jpg"}]

    def mk(uid, photos=photo, **parsed):
        base = {"bedrooms": 2, "district": "Sơn Trà", "price_vnd": 9500000, "area_m2": 70}
        base.update(parsed)
        return db.create_listing(uid, status="submitted", parsed=base, photos=photos)

    return SimpleNamespace(mk=mk, photo=photo)


def test_reply_to_client_message_returns_own_matching_listing(world):
    mine = world.mk(ME, building_name="Monarchy")
    ctx = run(guest_update(ME, reply=CLIENT_MSG))
    text = answer_text(ctx)
    assert "Monarchy" in text and "9,5tr" in text and "2PN·70m²·Sơn Trà" in text
    link = [w for w in text.split() if w.startswith("https://share.example/s/")]
    assert len(link) == 1
    page = db.get_share_page(link[0].rsplit("/", 1)[-1], bump_view=False)
    assert page["listing_ids"] == [mine] and page["broker_id"] == ME
    conn = share_db.connect()
    try:
        raw = conn.execute("SELECT lang, prepared_at FROM share_pages WHERE token = ?", (link[0].rsplit("/", 1)[-1],)).fetchone()
    finally:
        conn.close()
    assert raw["lang"] == "" and raw["prepared_at"]  # follows the visitor's language; prepared page
    (kw,) = answers(ctx)
    assert kw["guest_query_id"] == "Q1" and kw["result"].type == "article"
    assert len(ctx.bot.api) == 1 and ctx.bot.sent == []


def test_at_most_three_listings_best_first(world):
    for i in range(5):
        world.mk(ME, building_name=f"Tower{i}")
    ctx = run(guest_update(ME, text=f"@{BOT} {CLIENT_MSG}"))
    text = answer_text(ctx)
    # FIX4-6 (Khanh 30/11): one /s/ link per client chat, the three listings are on that one page
    (token,) = re.findall(r"https://share\.example/s/([\w-]+)", text)
    assert len(db.get_share_page(token, bump_view=False)["listing_ids"]) == 3


def test_other_brokers_listing_never_leaks(world):
    world.mk(OTHER, building_name="OtherSecretTower")
    mine = world.mk(ME, building_name="Monarchy")
    ctx = run(guest_update(ME, reply=CLIENT_MSG))
    text = answer_text(ctx)
    assert "OtherSecretTower" not in text and "Monarchy" in text
    conn = share_db.connect()
    try:
        rows = conn.execute("SELECT broker_id, listing_ids FROM share_pages").fetchall()
    finally:
        conn.close()
    assert [(r["broker_id"], r["listing_ids"]) for r in rows] == [(ME, f'["{mine}"]')]


def test_only_other_broker_has_it_means_no_match(world):
    world.mk(OTHER, building_name="OtherSecretTower")
    ctx = run(guest_update(ME, reply=CLIENT_MSG))
    text = answer_text(ctx)
    assert "OtherSecretTower" not in text and "https://" not in text
    assert "chưa tìm được căn nào phù hợp" in text


def test_unregistered_person_gets_pointer_and_no_listing(world):
    world.mk(ME, building_name="Monarchy")
    ctx = run(guest_update(STRANGER, reply=CLIENT_MSG))
    text = answer_text(ctx)
    assert "@truenest_bot" in text and "đăng ký" in text
    assert "Monarchy" not in text and "https://share" not in text
    assert ctx.bot.sent == []


def test_no_match_answers_short_and_tells_broker_privately(world):
    world.mk(ME, building_name="Monarchy", district="Hải Châu")     # wrong area
    ctx = run(guest_update(ME, reply=CLIENT_MSG))
    assert answer_text(ctx) == "Hiện em chưa tìm được căn nào phù hợp với nhu cầu của anh/chị."
    ((chat, text, markup),) = ctx.bot.sent
    assert chat == ME and CLIENT_MSG in text
    button = markup.inline_keyboard[0][0]
    assert button.text == "Lưu khách này" and button.callback_data.startswith("clients:frompost:")
    token = button.callback_data.rsplit(":", 1)[-1]
    assert ctx.application.user_data[ME]["renter_posts"][token] == CLIENT_MSG
    # the button runs the existing "add client" flow with exactly this request
    shown = []

    class Q:
        data = button.callback_data
        from_user = SimpleNamespace(id=ME)

        async def answer(self, *a, **k):
            pass

        async def edit_message_text(self, text, **k):
            shown.append(text)

    uctx = SimpleNamespace(user_data=ctx.application.user_data[ME])
    asyncio.run(feat_clients.client_from_post_cb(SimpleNamespace(callback_query=Q()), uctx))
    assert uctx.user_data["adding_client"]["parsed"]["requirements"].get("bedrooms") == 2
    assert shown and "2" in shown[0]


def test_listing_without_photo_is_hidden(world):
    world.mk(ME, building_name="NoPhotoTower", photos=[])
    ctx = run(guest_update(ME, reply=CLIENT_MSG))
    text = answer_text(ctx)
    assert "NoPhotoTower" not in text and "chưa tìm được căn nào phù hợp" in text


def test_english_message_gets_english_reply(world, _clock):
    world.mk(ME, building_name="Monarchy")
    ctx = run(guest_update(ME, reply="Hi, I am looking for a 2 bedroom apartment in Son Tra, budget 10tr"))
    text = answer_text(ctx)
    assert text.startswith("Here are 1 matching place") or text.startswith("Here are")
    assert "Monarchy" in text and "Em " not in text
    _clock[0] += 5
    ctx2 = run(guest_update(ME, reply="I want a 5 bedroom house in Hai Chau", qid="Q2"))
    assert "I could not find a place matching your request" in answer_text(ctx2)


def test_rate_cap_one_per_three_seconds_per_broker(world, _clock):
    world.mk(ME, building_name="Monarchy")
    ctx = make_ctx()
    run(guest_update(ME, reply=CLIENT_MSG, qid="A"), ctx)
    _clock[0] += 2.9
    run(guest_update(ME, reply=CLIENT_MSG, qid="B"), ctx)
    assert [kw["guest_query_id"] for kw in answers(ctx)] == ["A"]
    run(guest_update(OTHER, reply=CLIENT_MSG, qid="C"), ctx)                    # another broker is not capped
    _clock[0] += 0.2
    run(guest_update(ME, reply=CLIENT_MSG, qid="D"), ctx)
    assert [kw["guest_query_id"] for kw in answers(ctx)] == ["A", "C", "D"]


def test_empty_summon_asks_for_the_request(world):
    ctx = run(guest_update(ME))
    assert "khu vực" in answer_text(ctx) and ctx.bot.sent == []


def test_wire_layer_only_matches_guest_updates():
    handler = tg_guest.GuestHandler(lambda u, c: None)
    normal = Update.de_json({"update_id": 2, "message": {"message_id": 1, "date": 1, "text": "hi",
                                                         "chat": {"id": 1, "type": "private"}}}, None)
    assert handler.check_update(normal) is False
    assert handler.check_update(guest_update(ME)) is True
    assert tg_guest.GUEST_UPDATE in tg_guest.ALLOWED_UPDATES and "message" in tg_guest.ALLOWED_UPDATES


def test_register_puts_guest_handler_before_the_group_gate():
    seen = []
    app = SimpleNamespace(add_handler=lambda h, group=0: seen.append((type(h).__name__, group)))
    feat_guest.register(app)
    assert seen == [("GuestHandler", -6)]





def test_broker_filter_holds_even_if_the_store_returned_other_rows(world, monkeypatch):
    """Defence in depth: the broker_id filter in own_matches is what keeps B's listing out."""
    world.mk(OTHER, building_name="OtherSecretTower")
    world.mk(ME, building_name="Monarchy")
    real = db.list_broker_listings
    monkeypatch.setattr(db, "list_broker_listings",
                        lambda uid, **kw: real(ME, **kw) + real(OTHER, **kw))
    text = answer_text(run(guest_update(ME, reply=CLIENT_MSG)))
    assert "OtherSecretTower" not in text and "Monarchy" in text


def test_early_typehandlers_survive_a_guest_only_update(world):
    """Groups -4 (scope_update) and -1 (apologize_for_late_update -> record_last_seen) see every update."""
    update = guest_update(ME, reply=CLIENT_MSG)
    assert update.message is None and update.guest_message is not None
    ctx = make_ctx()
    ctx.user_data = None
    asyncio.run(confirm_channel.scope_update(update, ctx))
    asyncio.run(bot_module.apologize_for_late_update(update, ctx))
    assert ctx.bot.sent == []                                    # no apology, nothing written anywhere


def test_polling_asks_for_guest_message_and_keeps_the_old_defaults():
    allowed = {str(t.value if hasattr(t, "value") else t) for t in tg_guest.ALLOWED_UPDATES}
    assert {"message", "edited_message", "callback_query", "inline_query", "chosen_inline_result",
            "my_chat_member", "guest_message"} <= allowed
    assert "chat_member" in allowed                                       # GROUPJOIN 08/12: asked for on purpose
    assert not allowed & {"message_reaction", "message_reaction_count"}   # Telegram's default left them out