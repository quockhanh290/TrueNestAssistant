"""Contracts for snippets that must be manually merged into locked files."""
import asyncio
import inspect
import textwrap
import pytest
from unittest.mock import patch

import db
from broker_clients import feat_match
from broker_clients import feat_deals
from broker_clients import feat_sendclient
from broker_clients import feat_clients
from webapp import api_clients_deals
from db import share as share_db
from webapp import share as public_share
from parity_helpers import bot_call

BROKER = 91031
S2C_SOURCE = inspect.getsource(feat_sendclient.s2c_chose)
DATETIME_SOURCE = inspect.getsource(feat_sendclient.handle_s2c_datetime)
ORIGINAL_S2C = feat_sendclient.s2c_chose
ORIGINAL_DATETIME = feat_sendclient.handle_s2c_datetime
REOPEN_SOURCE = inspect.getsource(feat_clients.client_delete_confirm)
ORIGINAL_REOPEN = feat_clients.client_delete_confirm


@pytest.fixture(autouse=True)
def restore_exec_modules():
    feat_sendclient.s2c_chose = ORIGINAL_S2C
    feat_sendclient.handle_s2c_datetime = ORIGINAL_DATETIME
    feat_clients.client_delete_confirm = ORIGINAL_REOPEN
    yield
    feat_sendclient.s2c_chose = ORIGINAL_S2C
    feat_sendclient.handle_s2c_datetime = ORIGINAL_DATETIME
    feat_clients.client_delete_confirm = ORIGINAL_REOPEN


@pytest.fixture(autouse=True)
def db_ready():
    db.init_db()
    with db.connect() as conn:
        conn.execute("DELETE FROM outbox_notifications")
        conn.commit()
    db.get_or_create_broker(BROKER, "merge", "Merge")


def _listing():
    return db.create_listing(BROKER, status="submitted",
                             parsed={"district": "Hai Chau", "bedrooms": 1},
                             photo_file_ids=["p"])


def test_real_bot_and_web_deal_contract_reports_listing_rented():
    client = db.create_client(BROKER, name="Bot")
    lid = _listing()
    replies = []

    class User:
        id = BROKER

    class Message:
        async def reply_text(self, text, **kwargs):
            replies.append(text)

    update = type("Update", (), {"effective_user": User(), "message": Message()})()
    ctx = type("Ctx", (), {"user_data": {}})()
    asyncio.run(feat_deals._handle_add_deal(
        update, ctx, {"client_id": client, "client_name": "Bot",
                      "listing_id": lid}, "2tr"))
    # UX-BROKER-REST item 14: the rented note is the tail of the one saved-deal message.
    expected = " \u0111\u00e3 chuy\u1ec3n sang \u0110\u00e3 cho thu\u00ea."
    assert any(r.startswith("\u0110\u00e3 l\u01b0u giao d\u1ecbch ") and r.endswith(expected)
               for r in replies), replies

    web_client = db.create_client(BROKER, name="Web")
    web_lid = _listing()
    body, status = api_clients_deals.create_deal_api(
        BROKER, {"client_id": web_client, "listing_id": web_lid,
                 "commission_amount": "2tr"})
    assert status == 200
    assert body["listing_rented"] is True

    reply_count = len(replies)
    rented_client = db.create_client(BROKER, name="Rented")
    rented_body, rented_status = api_clients_deals.create_deal_api(
        BROKER, {"client_id": rented_client, "listing_id": lid,
                 "commission_amount": "2tr"})
    assert rented_status == 200 and rented_body["listing_rented"] is False
    assert not any(expected in r for r in replies[reply_count:])


def test_listing_report_dispatcher_sends_and_marks_sent():
    lid = _listing()
    share_db.create_listing_report("t", lid, BROKER, "amenity_wrong")
    sent = []

    class Bot:
        async def send_message(self, chat_id, text, **kwargs):
            sent.append((chat_id, text, kwargs))

    class Ctx:
        bot = Bot()

    asyncio.run(feat_match.process_outbox_notifications(
        Ctx(), _release_expired=False))
    assert sent and sent[0][0] == BROKER
    expected_text = ("\u26a0\ufe0f <b>Kh\u00e1ch b\u00e1o c\u00e1o tin</b>\n\n"
                     "\U0001f3e0 H\u1ea3i Ch\u00e2u\nL\u00fd do: <b>Ti\u1ec7n \u00edch kh\u00f4ng \u0111\u00fang th\u1ef1c t\u1ebf</b>")
    assert sent[0][1] == expected_text
    # feat_match.py:895-898 opens this exact listing in the web app.
    button = sent[0][2]["reply_markup"].inline_keyboard[0][0]
    assert {"mở", "căn"}.issubset(button.text.lower().split())
    assert button.web_app.url.endswith(f"/listings/{lid}")
    assert db.pop_unsent_notifications() == []


def test_listing_report_dispatcher_respects_booking_preference():
    lid = _listing()
    db.set_notify_pref(BROKER, "notify_booking", False)
    share_db.create_listing_report("t", lid, BROKER, "amenity_wrong")
    sent = []

    class Bot:
        async def send_message(self, chat_id, text, **kwargs):
            sent.append((chat_id, text, kwargs))

    class Ctx:
        bot = Bot()

    errors = []
    with patch.object(feat_match.log, "error",
                      side_effect=lambda *args: errors.append(args)):
        asyncio.run(feat_match.process_outbox_notifications(
            Ctx(), _release_expired=False))
    assert sent == []
    assert errors == []
    assert db.pop_unsent_notifications() == []


def test_sendclient_status_snippets_are_monotonic():
    lid = _listing()
    client = db.create_client(BROKER, name="Client", status="rented")

    class Query:
        data = "send2client:chosen:" + lid
        from_user = type("User", (), {"id": BROKER})()

        async def answer(self):
            pass

        async def edit_message_text(self, *args, **kwargs):
            pass

    ctx = type("Ctx", (), {"user_data": {"send2client": {"client_id": client}}})()
    update = type("Update", (), {"callback_query": Query()})()
    asyncio.run(feat_sendclient.s2c_chose(update, ctx))
    assert db.get_client(client)["status"] == "rented"

    new_client = db.create_client(BROKER, name="New", status="new")
    ctx.user_data = {"send2client": {"client_id": new_client,
                                      "awaiting_dt": lid}}
    class Message:
        async def reply_text(self, *args, **kwargs):
            pass
    update = type("Update", (), {"effective_user": Query.from_user,
                                  "message": Message()})()
    from listings import write_core
    with pytest.MonkeyPatch.context() as changed:
        changed.setattr(write_core, "schedule_viewing",
                        lambda *args, **kwargs: {"ok": True, "viewing_id": "v"})
        changed.setattr(feat_sendclient, "parse_vn_datetime",
                        lambda text: 4102444800)
        asyncio.run(feat_sendclient.handle_s2c_datetime(
            update, ctx, ctx.user_data["send2client"], "mai 9h"))
    assert db.get_client(new_client)["status"] == "scheduled"


def test_cancelled_s2c_snippet_applied_to_real_handler():
    source = inspect.getsource(feat_sendclient.s2c_chose)
    needle = "    l = db.get_listing(listing_id)\n"
    snippet = textwrap.indent(textwrap.dedent('''
        status_result = send_rules.raise_client_status(
            uid, client_id, "pending_viewing")
        if status_result.get("kind") == "client_cancelled":
            await q.edit_message_text(
                "Khách này đã hủy.",
                reply_markup=InlineKeyboardMarkup([[
                    InlineKeyboardButton(
                        "Mở lại khách",
                        callback_data=f"client:delconfirm:{client_id}:reopen")]]))
            return
    '''), "    ")
    assert needle in source
    if "client_cancelled" not in source:
        merged = source.replace(needle, snippet + needle, 1)
        exec(textwrap.dedent(merged), feat_sendclient.__dict__)

    client = db.create_client(BROKER, name="Closed", status="cancelled")
    lid = _listing()
    messages = []

    class Query:
        data = "send2client:chosen:" + lid
        from_user = type("User", (), {"id": BROKER})()

        async def answer(self):
            pass

        async def edit_message_text(self, text, **kwargs):
            messages.append((text, kwargs))

    ctx = type("Ctx", (), {"user_data": {"send2client": {"client_id": client}}})()
    update = type("Update", (), {"callback_query": Query()})()
    asyncio.run(feat_sendclient.s2c_chose(update, ctx))
    # _manual_merge_e2efix1.md / feat_sendclient.py:639-653: exact refusal.
    assert db.get_client(client)["status"] == "cancelled"
    # feat_sendclient.py: a cancelled client is refused with a visible warning.
    assert "hủy" in messages[0][0].lower()
    button = messages[0][1]["reply_markup"].inline_keyboard[0][0]
    # feat_sendclient.py: the cancelled card exposes the reopen action.
    assert "mở lại" in button.text.lower()
    assert button.callback_data == f"client:delconfirm:{client}:reopen"


def test_sendclient_status_snippets_apply_and_run_real_handlers():
    s2c = S2C_SOURCE
    needle = '    db.update_client(client_id, broker_id=uid, status="pending_viewing")\n'
    if needle in s2c:
        s2c = s2c.replace(
            needle,
            '    send_rules.raise_client_status(uid, client_id, "pending_viewing")\n', 1)
    exec(textwrap.dedent(s2c), feat_sendclient.__dict__)

    dt_source = DATETIME_SOURCE
    needle = '    db.update_client(client_id, broker_id=uid, status="scheduled")\n'
    if needle in dt_source:
        dt_source = dt_source.replace(
            needle,
            '    send_rules.raise_client_status(uid, client_id, "scheduled")\n', 1)
    exec(textwrap.dedent(dt_source), feat_sendclient.__dict__)

    lid = _listing()
    for status in ("rented", "deposited", "new"):
        client = db.create_client(BROKER, name=status, status=status)
        messages = []

        class Query:
            data = "send2client:chosen:" + lid
            from_user = type("User", (), {"id": BROKER})()

            async def answer(self):
                pass

            async def edit_message_text(self, *args, **kwargs):
                messages.append(args)

        ctx = type("Ctx", (), {"user_data": {"send2client": {"client_id": client}}})()
        asyncio.run(feat_sendclient.s2c_chose(
            type("Update", (), {"callback_query": Query()})(), ctx))
        # _manual_merge_e2efix1.md:54-64 monotonic status; UXFLOW A5 (24/11): tapping a home writes nothing,
        # pending_viewing is set by "Chưa có giờ" (s2c_choose_later) or a typed time.
        expected = status
        assert db.get_client(client)["status"] == expected

    client = db.create_client(BROKER, name="Scheduled", status="new")
    ctx = type("Ctx", (), {"user_data": {
        "send2client": {"client_id": client, "awaiting_dt": lid}}})()
    class Message:
        async def reply_text(self, *args, **kwargs):
            pass

    update = type("Update", (), {
        "effective_user": type("User", (), {"id": BROKER})(),
        "message": Message()})()
    from listings import write_core
    def fake_schedule(*args, **kwargs):
        return {"ok": True, "viewing_id": "v"}

    def fake_parse(text):
        return 4102444800

    with pytest.MonkeyPatch.context() as changed:
        changed.setattr(write_core, "schedule_viewing", fake_schedule)
        changed.setattr(feat_sendclient, "parse_vn_datetime", fake_parse)
        asyncio.run(feat_sendclient.handle_s2c_datetime(
            update, ctx, ctx.user_data["send2client"], "mai 9h"))
    assert db.get_client(client)["status"] == "scheduled"


def test_existing_reopen_button_is_idempotent_and_owned():
    client = db.create_client(BROKER, name="Closed", status="cancelled")

    class Query:
        from_user = type("User", (), {"id": BROKER})()
        data = f"client:delconfirm:{client}:reopen"
        messages = []

        async def answer(self):
            pass

        async def edit_message_text(self, text, **kwargs):
            self.messages.append((text, kwargs))

    q = Query()
    ctx = type("Ctx", (), {})()
    update = type("Update", (), {"callback_query": q})()
    asyncio.run(feat_clients.client_delete_confirm(update, ctx))
    assert db.get_client(client)["status"] == "new"
    # feat_clients.py:2108: the real first-tap success sentence.
    assert q.messages[-1][0] == "Em \u0111\u00e3 m\u1edf l\u1ea1i kh\u00e1ch r\u1ed3i \u1ea1."
    asyncio.run(feat_clients.client_delete_confirm(update, ctx))
    assert db.get_client(client)["status"] == "new"

    db.get_or_create_broker(91032, "other", "Other")
    other_client = db.create_client(91032, name="Other", status="cancelled")
    q2 = type("Query", (), {
        "from_user": type("User", (), {"id": BROKER})(),
        "data": f"client:delconfirm:{other_client}:reopen",
        "answer": Query.answer,
        "edit_message_text": Query.edit_message_text,
        "messages": []})()
    asyncio.run(feat_clients.client_delete_confirm(
        type("Update", (), {"callback_query": q2})(), ctx))
    assert db.get_client(other_client)["status"] == "cancelled"


def test_reopen_callback_through_bot_handles_repeat_old_message_and_foreign():
    client = db.create_client(BROKER, name="Closed", status="cancelled")
    callback = f"client:delconfirm:{client}:reopen"
    first = asyncio.run(bot_call(__import__("bot").on_callback, BROKER,
                                 callback=callback))
    second = asyncio.run(bot_call(__import__("bot").on_callback, BROKER,
                                  callback=callback))
    # feat_clients.py:2108 and 2102: first/repeat callback templates.
    assert first[-1]["text"] == "Em \u0111\u00e3 m\u1edf l\u1ea1i kh\u00e1ch r\u1ed3i \u1ea1."
    assert second[-1]["text"] == "Kh\u00e1ch \u0111\u00e3 \u0111\u01b0\u1ee3c m\u1edf l\u1ea1i r\u1ed3i \u1ea1."
    assert db.get_client(client)["status"] == "new"

    db.update_client(client, broker_id=BROKER, status="scheduled")
    old_message = asyncio.run(bot_call(__import__("bot").on_callback, BROKER,
                                       callback=callback))
    # An old message cannot regress scheduled; it still receives the repeat reply.
    assert old_message[-1]["text"] == "Kh\u00e1ch \u0111\u00e3 \u0111\u01b0\u1ee3c m\u1edf l\u1ea1i r\u1ed3i \u1ea1."
    assert db.get_client(client)["status"] == "scheduled"

    other = 91032
    db.get_or_create_broker(other, "other", "Other")
    other_client = db.create_client(other, name="Other", status="cancelled")
    foreign = asyncio.run(bot_call(
        __import__("bot").on_callback, BROKER,
        callback=f"client:delconfirm:{other_client}:reopen"))
    # feat_clients.py:60: ownership failures use CLIENT_MISSING_TEXT.
    assert foreign[-1]["text"] == "Kh\u00e1ch n\u00e0y kh\u00f4ng c\u00f2n n\u1eefa."
    assert db.get_client(other_client)["status"] == "cancelled"


def test_reopen_callback_exact_texts_through_bot():
    client = db.create_client(BROKER, name="Closed", status="cancelled")
    callback = f"client:delconfirm:{client}:reopen"
    first = asyncio.run(bot_call(__import__("bot").on_callback, BROKER,
                                 callback=callback))
    second = asyncio.run(bot_call(__import__("bot").on_callback, BROKER,
                                  callback=callback))
    # feat_clients.py:2024 contains both callback response templates.
    assert first[-1]["text"] == "Em \u0111\u00e3 m\u1edf l\u1ea1i kh\u00e1ch r\u1ed3i \u1ea1."
    assert second[-1]["text"] == "Kh\u00e1ch \u0111\u00e3 \u0111\u01b0\u1ee3c m\u1edf l\u1ea1i r\u1ed3i \u1ea1."
    assert db.get_client(client)["status"] == "new"


def test_reopen_idempotence_snippet_applies_to_real_callback():
    source = REOPEN_SOURCE
    old = '''        if not result["ok"]:
            await q.edit_message_text(CLIENT_MISSING_TEXT, reply_markup=menu_button_keyboard())
            return
'''
    new = '''        if not result["ok"]:
            if result.get("kind") == "not_cancelled":
                c = db.get_client(client_id, broker_id=uid)
                await q.edit_message_text(
                    "Khách đã được mở lại rồi ạ.",
                    reply_markup=_client_detail_kb(c, 0, "a", "a"))
                return
            await q.edit_message_text(CLIENT_MISSING_TEXT,
                                      reply_markup=menu_button_keyboard())
            return
'''
    if old in source:
        exec(textwrap.dedent(source.replace(old, new, 1)), feat_clients.__dict__)
    client = db.create_client(BROKER, name="Closed", status="cancelled")

    class Query:
        from_user = type("User", (), {"id": BROKER})()
        data = f"client:delconfirm:{client}:reopen"
        messages = []

        async def answer(self):
            pass

        async def edit_message_text(self, text, **kwargs):
            self.messages.append((text, kwargs))

    q = Query()
    update = type("Update", (), {"callback_query": q})()
    asyncio.run(feat_clients.client_delete_confirm(update, type("Ctx", (), {})()))
    asyncio.run(feat_clients.client_delete_confirm(update, type("Ctx", (), {})()))
    # _manual_merge_e2efix1.md / feat_clients.py:2019-2022.
    assert db.get_client(client)["status"] == "new"
    assert q.messages[-1][0] == "Khách đã được mở lại rồi ạ."


def test_real_public_amenity_reports_fold_into_one_listing_notice():
    lid = _listing()
    token = share_db.create_share_page(BROKER, [lid])
    for _ in range(3):
        body, status = public_share.handle_report(
            token, {"listing_id": lid, "reason": "amenity_wrong"},
            client_ip=None)
        assert status == 200 and body["ok"] is True
    rows = db.pop_unsent_notifications()
    assert sum(n["ntype"] == "listing_report" for n in rows) == 1
    assert sum(n["ntype"] == "booking_created" for n in rows) == 0
