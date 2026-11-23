"""Decisions 48 and 50 through the real buttons and routes. Spec 2.P.

Cases green before the change are CONTROLS: back to available [rented], through both doors.
"""
import asyncio
import html
import re
import time
import types

import pytest

from khorule_harness import A, B, DAY, M, app, world  # noqa: F401

UNSURE = "Đã đánh dấu chưa chắc. Khi chắc căn còn trống, bấm Còn trống."


class Broker:
    """The broker's chat: the reminder job of the bot and the real stale:* handler."""

    def __init__(self, uid):
        self.uid, self.sent, self.answers, self.edits = uid, [], [], []

    async def _send(self, chat_id=None, text=None, reply_markup=None, **_k):
        self.sent.append(types.SimpleNamespace(chat_id=chat_id, text=text, markup=reply_markup))
        return types.SimpleNamespace(message_id=700 + len(self.sent))

    def deliver(self):
        from broker_clients import feat_match
        ctx = types.SimpleNamespace(bot=types.SimpleNamespace(send_message=self._send), bot_data={}, job_queue=None)
        asyncio.run(feat_match.send_outbox_notifications(ctx))
        return [m for m in self.sent if m.chat_id == self.uid]

    def tap(self, data, message_id=701):
        async def answer(text=None, **_k):
            if text:
                self.answers.append(text)

        async def edit(text=None, reply_markup=None, **_k):
            self.edits.append(text)

        async def reply(text=None, reply_markup=None, **_k):
            return types.SimpleNamespace(message_id=message_id + 1)

        chat = types.SimpleNamespace(id=self.uid)
        message = types.SimpleNamespace(message_id=message_id, chat=chat, chat_id=self.uid, text="tin cũ",
                                        reply_markup=None, reply_text=reply)
        user = types.SimpleNamespace(id=self.uid)
        query = types.SimpleNamespace(data=data, from_user=user, message=message, answer=answer, edit_message_text=edit)
        update = types.SimpleNamespace(callback_query=query, effective_user=user, effective_chat=chat)
        ctx = types.SimpleNamespace(bot=types.SimpleNamespace(send_message=self._send), user_data={}, chat_data={},
                                    bot_data={}, job_queue=None)
        from listings import feat_stale
        asyncio.run(feat_stale.stale_action_cb(update, ctx))


def available_today(w, lid):
    row = w.rows("SELECT status, confirmed_at FROM tg_listings WHERE id=?", (lid,))[0]
    assert row["status"] == "submitted", row
    assert row["confirmed_at"] == pytest.approx(time.time(), abs=120), row
    entry = w.one()
    assert entry["id"] == lid and entry["updated_at"] == pytest.approx(time.time(), abs=120)


def test_p_decision_48_still_available_on_the_old_listing_message_brings_it_back(world):
    lid = world.put(A, 12 * M, status="uncertain", days=15)
    chat = Broker(A)
    chat.tap("stale:more:0")                                 # the list of old listings
    assert chat.edits, "fixture: the list was shown"
    chat.tap("stale:ok:" + lid)
    available_today(world, lid)


def test_p_decision_48_still_available_on_the_reminder_after_unsure(world):
    lid = world.put(A, 12 * M, days=14.01)
    world.tick()
    world.tick(2)
    chat = Broker(A)
    assert chat.deliver(), "fixture: the reminder was sent"
    chat.tap("stale:unsure:" + lid)
    assert world.listing(lid)["status"] == "uncertain", "fixture: marked unsure"
    chat.tap("stale:ok:" + lid)
    available_today(world, lid)


def test_p_decision_48_still_available_in_the_app_brings_it_back(app):
    lid = app.world.put(A, 12 * M, status="uncertain", days=15)
    status, body, _ = app.call("POST", "/api/listing/%s/refresh" % lid, uid=A, body={"status": "available"})
    assert status == 200, body
    available_today(app.world, lid)


@pytest.mark.parametrize("before", ["uncertain", "negotiating", "deposited", "rented"])
@pytest.mark.parametrize("door", ["app", "bot"])
def test_p_decision_48_every_change_back_to_available_confirms_today(app, before, door):
    lid = app.world.put(A, 12 * M, status=before, days=15)
    if door == "app":
        status, body, _ = app.call("PUT", "/api/listing/%s/status" % lid, uid=A, body={"status": "submitted"})
        assert status == 200, body
    else:
        from db import listing_rules
        assert listing_rules.change_listing_status(A, lid, "submitted", source="bot")["ok"]
    available_today(app.world, lid)


def test_p_decision_50_the_answer_to_unsure(world):
    lid = world.put(A, 12 * M, days=14.01)
    world.tick()
    world.tick(2)
    chat = Broker(A)
    assert chat.deliver(), "fixture: the reminder was sent"
    chat.tap("stale:unsure:" + lid)
    assert chat.answers[-1] == UNSURE


@pytest.mark.parametrize("count", [1, 2])
def test_p_decision_50_the_reminder(world, count):
    for _ in range(count):
        world.put(A, 12 * M, days=14.01)
    world.tick()
    world.tick(2)
    sent = Broker(A).deliver()
    assert len(sent) == 1, "fixture: one reminder per broker"
    head = html.unescape(re.sub(r"<[^>]+>", "", sent[0].text)).split("\n")[0]
    assert re.fullmatch(r"%d tin của .+ đã quá 14 ngày chưa xác nhận\. Căn còn trống không\?" % count, head), head
