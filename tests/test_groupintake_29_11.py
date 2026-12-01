"""GROUPINTAKE (Khanh 29/11): a listing post in a broker's Telegram group goes into the stock of the person who
SENT it; every card / question / button goes to that person's private chat; the bot says nothing in the group.

Run: python -m pytest tests/test_groupintake_29_11.py -q
"""
import asyncio
import json
import logging
import os
import sys
import time
from types import SimpleNamespace

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402
import bot  # noqa: E402
import db  # noqa: E402
from core.utils import _buffers  # noqa: E402

GROUP = -100_777_001
POST_A = ("Cho thuê căn hộ 2PN Mỹ Khê, Sơn Trà, 12tr/tháng, full nội thất, hồ bơi.\n"
          "Liên hệ: 0905123456")
POST_B = ("Cho thuê nhà nguyên căn 3PN Hải Châu 15tr/tháng, 2WC, có sân để ô tô.\n"
          "Liên hệ: 0935111222")


class _Forbidden(Exception):
    pass


class GroupBot(tf.MockBot):
    """MockBot + the transport rule of core.group_intake.GroupMidRequest (synthetic ids are never quoted)."""

    def __init__(self, outbox, forbidden=()):
        super().__init__(outbox)
        self.forbidden = set(forbidden)
        self.left = []
        self.reactions = []

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None,
                           reply_to_message_id=None, allow_sending_without_reply=None, **kwargs):
        from core import group_intake
        from telegram.error import Forbidden
        if chat_id in self.forbidden:
            raise Forbidden("Forbidden: bot can't initiate conversation with a user")
        if group_intake.is_group_mid(reply_to_message_id):
            reply_to_message_id = None
        return await super().send_message(
            chat_id, text, reply_markup=reply_markup, parse_mode=parse_mode,
            reply_to_message_id=reply_to_message_id,
            allow_sending_without_reply=allow_sending_without_reply, **kwargs)

    async def send_photo(self, chat_id, photo, **kwargs):
        self._outbox.append({"kind": "send", "chat_id": chat_id, "text": kwargs.get("caption"),
                             "markup": kwargs.get("reply_markup"), "reply_to": None})
        return tf.MockMessage(self._outbox, tf.MockChat(chat_id), tf.MockUser(0))

    async def set_message_reaction(self, chat_id, message_id, *a, **k):
        self.reactions.append((chat_id, message_id))

    async def leave_chat(self, chat_id, **k):
        self.left.append(chat_id)


def _group_msg(outbox, uid, *, text=None, caption=None, photo_ids=None, media_group_id=None,
               chat_id=GROUP, sender_chat=None, user_id=None, is_bot=False):
    chat = tf.MockChat(chat_id)
    chat.type = "supergroup"
    user = tf.MockUser(user_id if user_id is not None else uid)
    user.is_bot = is_bot
    msg = tf.MockMessage(outbox, chat, user, text=text, caption=caption,
                         photo_ids=photo_ids, media_group_id=media_group_id)
    msg.sender_chat = sender_chat
    msg.reply_to_message = None
    return tf.MockUpdate(message=msg)


class GroupIntakeTest(tf.LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        from core import group_intake
        group_intake._albums.clear()
        group_intake._recent_post.clear()
        bot._broker_flood.clear()

    def ctx(self, uid):
        if uid not in self._ctxs:
            c = tf.MockContext(self.outbox)
            c.bot = GroupBot(self.outbox)
            self._ctxs[uid] = c
        return self._ctxs[uid]

    async def group(self, uid, **kw):
        upd = _group_msg(self.outbox, uid, **kw)
        taken = await bot._group_intake(upd, self.ctx(uid))
        await self.drain()
        return taken

    async def group_album(self, uid, file_ids, caption, mg):
        for i, fid in enumerate(file_ids):
            await self.group(uid, photo_ids=[fid], caption=caption if i == 0 else None,
                             media_group_id=mg)
        await self.drain(30)
        if uid in _buffers:
            await self.fire_flush(uid)

    def group_traffic(self):
        """Anything said into the group: a reply on the group message, or a send to the group id."""
        return [m for m in self.outbox if m["kind"] == "reply" or m.get("chat_id") == GROUP]

    def sends_to(self, uid):
        return [m for m in self.outbox if m["kind"] == "send" and m.get("chat_id") == uid]

    def _card_listing(self, uid):
        cfm = self.ctx(uid).user_data.get("confirming")
        self.assertIsNotNone(cfm, "no summary card: %r" % [m["text"] for m in self.outbox])
        return db.get_listing(cfm["listing_id"])

    async def test_photo_post_in_supergroup_card_goes_private(self):
        uid = self.broker(phone="0905123456")
        await self.group_album(uid, ["g1", "g2"], POST_A, "mgA")
        listing = self._card_listing(uid)
        self.assertEqual(listing["broker_id"], uid)
        self.assertEqual(len(listing["photo_file_ids"]), 2)
        self.assertEqual(self.group_traffic(), [])
        sent = [m["text"] or "" for m in self.sends_to(uid)]
        self.assertTrue(any("Em tóm tắt lại" in t for t in sent), sent)
        self.assertTrue(all(m.get("chat_id") == uid for m in self.outbox if m["kind"] == "send"))
        self.assertEqual(self.ctx(uid).bot.reactions, [])

    async def test_two_brokers_same_group_two_stocks(self):
        a = self.broker(phone="0905123456")
        b = self.broker(phone="0935111222")
        await self.group_album(a, ["a1"], POST_A, "mgA")
        await self.group_album(b, ["b1"], POST_B, "mgB")
        la, lb = self._card_listing(a), self._card_listing(b)
        self.assertEqual((la["broker_id"], lb["broker_id"]), (a, b))
        self.assertEqual(la["photo_file_ids"], ["a1"])
        self.assertEqual(lb["photo_file_ids"], ["b1"])
        self.assertEqual(self.group_traffic(), [])

    async def test_unregistered_sender_is_silent(self):
        stranger = 4_242_001
        taken = await self.group(stranger, photo_ids=["s1"], caption=POST_A, media_group_id="mgS")
        self.assertFalse(taken)
        # SILENCE B1 (01/12): not taken, but the sender hears why in PRIVATE (never in the group)
        self.assertEqual([(m["kind"], m["chat_id"]) for m in self.outbox], [("send", stranger)])
        self.assertIn("chưa có tài khoản", self.outbox[0]["text"])
        self.assertEqual(self.group_traffic(), [])
        self.assertIsNone(db.get_broker(stranger))

    async def test_anonymous_admin_and_bot_are_skipped(self):
        uid = self.broker(phone="0905123456")
        self.assertFalse(await self.group(uid, text=POST_A, user_id=1087968824))
        self.assertFalse(await self.group(uid, text=POST_A,
                                          sender_chat=SimpleNamespace(id=GROUP, type="supergroup")))
        self.assertFalse(await self.group(uid, text=POST_A, is_bot=True))
        self.assertEqual(self.outbox, [])

    async def test_403_does_not_crash(self):
        uid = self.broker(phone="0905123456")
        self.ctx(uid).bot.forbidden.add(uid)
        await self.group_album(uid, ["f1"], POST_A, "mgF")   # must not raise
        self.assertEqual(self.group_traffic(), [])

    async def test_plain_chatter_in_group_no_ai_no_message(self):
        uid = self.broker(phone="0905123456")
        from ai import offtopic_ai
        calls = []
        real = offtopic_ai.classify
        offtopic_ai.classify = lambda *a, **k: calls.append(a) or True
        try:
            for line in ("Chào cả nhà, tối nay đi cafe không?", "Ok anh", "Hôm nay mưa to quá",
                         "Anh nào có khách thuê 2PN không ạ?"):
                self.assertFalse(await self.group(uid, text=line))
            self.assertFalse(await self.group(uid, photo_ids=["meme"]))
        finally:
            offtopic_ai.classify = real
        self.assertEqual(calls, [])
        # SILENCE B1: chatter text stays silent; only the photo (looks like a post) gets one private line
        self.assertEqual([(m["kind"], m["chat_id"]) for m in self.outbox], [("send", uid)])
        self.assertIn("đang giữ ảnh", self.outbox[0]["text"])
        self.assertNotIn(uid, _buffers)

    async def test_group_post_is_never_an_edit_reply(self):
        """L3FIX2: the broker opened "Anh muốn sửa gì?" in private, then posts a short listing in the group
        within the 10-minute window -> the post goes to intake as a new listing, the old one is untouched."""
        from listings import edit_pick
        uid = self.broker(phone="0905123456")
        old = self.listing(uid, price_vnd=9_000_000, bedrooms=1)["id"]
        before = db.get_listing(old)
        ctx = self.ctx(uid)
        await self.cb(uid, f"editpick:{old}")                  # private chat: "Anh muốn sửa gì?"
        self.assertIn("muốn sửa gì", "\n".join(m["text"] or "" for m in self.outbox))
        self.outbox.clear()
        # Today PrivateView's blocked "forward" prefix also masks forward_from_chat, so a relayed group text
        # is routed as forwarded text before the picker is read. Take that route away: the guard must hold alone.
        real_fwd = bot.get_forward_source
        bot.get_forward_source = lambda m: None
        self.addCleanup(setattr, bot, "get_forward_source", real_fwd)
        self.assertFalse(edit_pick.is_post_sized(POST_A))     # short enough to be read as an edit reply
        self.assertTrue(await self.group(uid, text=POST_A))
        await self.drain(30)
        if uid in _buffers:
            await self.fire_flush(uid)
        after = db.get_listing(old)
        self.assertEqual(after.get("parsed"), before.get("parsed"), "group post edited the old listing")
        sent = "\n".join(m["text"] or "" for m in self.sends_to(uid))
        self.assertNotIn("→", sent, "group post was previewed as an edit")
        # Text-only post: intake takes it as a NEW post (acknowledged / kept waiting for a photo).
        self.assertTrue("Em đã giữ bài" in sent or "Em nhận bài" in sent, sent)
        self.assertIsNone(edit_pick.live(ctx) and edit_pick.live(ctx).get("pending"))
        self.assertEqual(self.group_traffic(), [])


def test_added_by_non_broker_bot_leaves_silently():
    from core import group_intake
    outbox = []
    b = GroupBot(outbox)
    upd = SimpleNamespace(my_chat_member=SimpleNamespace(
        chat=SimpleNamespace(id=GROUP, type="supergroup", title="Nhóm thử"),
        from_user=SimpleNamespace(id=4_242_002, is_bot=False),
        old_chat_member=SimpleNamespace(status="left"),
        new_chat_member=SimpleNamespace(status="member")))
    asyncio.run(group_intake.on_my_chat_member(upd, SimpleNamespace(bot=b)))
    assert b.left == [GROUP]
    assert outbox == []


def test_added_by_broker_private_note():
    from core import group_intake
    uid = 4_242_003
    db.init_db()
    db.get_or_create_broker(uid, "gi", "GI")
    outbox = []
    b = GroupBot(outbox)
    upd = SimpleNamespace(my_chat_member=SimpleNamespace(
        chat=SimpleNamespace(id=GROUP, type="supergroup", title="Nhóm thử"),
        from_user=SimpleNamespace(id=uid, is_bot=False),
        old_chat_member=SimpleNamespace(status="left"),
        new_chat_member=SimpleNamespace(status="member")))
    asyncio.run(group_intake.on_my_chat_member(upd, SimpleNamespace(bot=b)))
    assert b.left == []
    assert [m["chat_id"] for m in outbox] == [uid]
    assert "chỉ nhập tin của người đã Start bot" in outbox[0]["text"]
    b.forbidden.add(uid)
    asyncio.run(group_intake.on_my_chat_member(upd, SimpleNamespace(bot=b)))   # 403: no crash


def _app_update(app, uid, *, text, reply=False):
    from telegram import Update
    msg = {"message_id": 7, "date": int(time.time()),
           "chat": {"id": GROUP, "type": "supergroup", "title": "Nhóm"},
           "from": {"id": uid, "is_bot": False, "first_name": "T"}, "text": text}
    if reply:
        msg["reply_to_message"] = {"message_id": 3, "date": int(time.time()),
                                   "chat": msg["chat"], "text": "broadcast"}
    return Update.de_json({"update_id": 11, "message": msg}, app.bot)


def test_application_wiring_relays_post_and_keeps_group_reply(monkeypatch):
    """Through the real handler groups: a post reaches on_text as a PRIVATE update; a reply reaches on_group_reply."""
    from telegram.ext import Application, MessageHandler, filters
    from core import group_intake
    uid = 4_242_004
    db.init_db()
    db.get_or_create_broker(uid, "gw", "GW")
    group_intake._recent_post.clear()
    bot._broker_flood.clear()
    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    seen, calls = [], []

    async def fake_on_text(update, ctx):
        seen.append((update.effective_chat.type, update.effective_chat.id, update.message.message_id,
                     group_intake.is_relayed()))
    monkeypatch.setattr(bot, "on_text", fake_on_text)

    def mk(name):
        async def h(update, ctx):
            calls.append(name)
        return h
    bot.install_early_handlers(app)
    app.add_handler(MessageHandler(filters.ChatType.GROUPS & filters.REPLY, mk("group_reply")))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, mk("text")))

    async def go():
        app._initialized = True
        await app.process_update(_app_update(app, uid, text=POST_A))
        await app.process_update(_app_update(app, uid, text="Còn không anh", reply=True))
    asyncio.run(go())
    assert len(seen) == 1
    ctype, cid, mid, relayed = seen[0]
    assert (ctype, cid, relayed) == ("private", uid, True)
    assert group_intake.is_group_mid(mid)
    assert calls == ["group_reply"]


def test_transport_drops_quote_and_reaction_on_group_ids():
    from core import group_intake
    from telegram import ReplyParameters
    from telegram.request import RequestData
    from telegram.request._requestparameter import RequestParameter
    seen = []

    class _Delegate:
        read_timeout = 5

        async def initialize(self):
            return None

        async def shutdown(self):
            return None

        async def do_request(self, url, method, request_data=None, **kw):
            seen.append((url.rsplit("/", 1)[-1], dict(request_data.parameters)))
            return 200, b'{"ok":true,"result":true}'
    req = group_intake.GroupMidRequest(_Delegate())
    gmid = group_intake.synthetic_mid(GROUP, 7)

    def data(**params):
        return RequestData([RequestParameter.from_input(k, v) for k, v in params.items()])

    async def go():
        await req.do_request("https://x/bot1:a/sendMessage", "POST",
                             request_data=data(chat_id=5, text="hi",
                                               reply_parameters=ReplyParameters(message_id=gmid)))
        await req.do_request("https://x/bot1:a/sendMessage", "POST",
                             request_data=data(chat_id=5, text="hi",
                                               reply_parameters=ReplyParameters(message_id=12)))
        status, body = await req.do_request("https://x/bot1:a/setMessageReaction", "POST",
                                            request_data=data(chat_id=5, message_id=gmid))
        return json.loads(body)
    body = asyncio.run(go())
    assert body["ok"] is True
    assert [name for name, _ in seen] == ["sendMessage", "sendMessage"]
    assert "reply_parameters" not in seen[0][1]
    assert "reply_parameters" in seen[1][1]



def _real_group_msg(uid, *, caption=None, photo_ids=(), media_group_id=None, forward_origin=None, text=None):
    """A real telegram.Message (PTB 21.x), as production hands it to the relay: attributes the mock does not have
    (forward_date, edit_date, reply_markup, ...) behave like the real thing."""
    import datetime
    from telegram import Chat, Message, PhotoSize, User
    tf.MockMessage._mid += 1
    photos = tuple(PhotoSize(file_id=f, file_unique_id="u" + f, width=800, height=600) for f in photo_ids)
    return Message(message_id=tf.MockMessage._mid, date=datetime.datetime.now(datetime.timezone.utc),
                   chat=Chat(GROUP, "supergroup", title="Nhom MG"),
                   from_user=User(uid, "Linh", False), text=text, caption=caption, photo=photos or None,
                   media_group_id=media_group_id, forward_origin=forward_origin)


class Fix4GroupPhotoTest(tf.LinhFlowTest):
    """FIX4 (thử thật 29/11): a real Message relayed from a group behaves like the same post in the private chat."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        from core import group_intake
        group_intake._albums.clear()
        group_intake._recent_post.clear()
        bot._broker_flood.clear()

    def ctx(self, uid):
        if uid not in self._ctxs:
            c = tf.MockContext(self.outbox)
            c.bot = GroupBot(self.outbox)
            self._ctxs[uid] = c
        return self._ctxs[uid]

    async def relay_real(self, uid, **kw):
        upd = tf.MockUpdate(message=_real_group_msg(uid, **kw))
        taken = await bot._group_intake(upd, self.ctx(uid))
        await self.drain(30)
        if uid in _buffers:
            await self.fire_flush(uid)
        return taken

    def card(self, uid):
        cfm = self.ctx(uid).user_data.get("confirming")
        sent = [m.get("text") for m in self.outbox]
        self.assertIsNotNone(cfm, "no summary card: %r" % sent)
        return db.get_listing(cfm["listing_id"])

    def private_texts(self, uid):
        return [m.get("text") or "" for m in self.outbox if m.get("chat_id") in (uid, None)]

    async def test_fix4_loi1_group_post_takes_the_private_path(self):
        """Lỗi 1: a post the broker writes in the group is NOT a forward.  Before FIX4 the relayed view answered
        every ``forward_*`` attribute with a (truthy) function, so a group post went down the forward branch:
        a text-only post was shelved at once as a waiting post ("Em đã giữ bài ... gửi ít nhất 1 ảnh") and a
        photo post set the forward-join state with the fake source "kênh/chat"."""
        uid = self.broker(phone="0905123456")
        self.assertTrue(await self.relay_real(uid, photo_ids=["s1"], caption=POST_A))
        listing = self.card(uid)
        self.assertEqual(listing["photo_file_ids"], ["s1"])
        self.assertIsNone(self.ctx(uid).user_data.get("forward_join"),
                          "a hand-written group photo post went down the forward branch")
        self.assertEqual([m for m in self.outbox if m.get("chat_id") == GROUP], [])

        other = self.broker(phone="0935111222")
        self.assertTrue(await self.relay_real(other, text=POST_B))
        said = self.private_texts(other)
        self.assertFalse(any("Em đã giữ bài" in t for t in said),
                         "a group text post was shelved as a forwarded waiting post: %r" % said)
        self.assertTrue(await self.relay_real(other, photo_ids=["b9"]))
        self.assertEqual(self.card(other)["photo_file_ids"], ["b9"])

    async def test_fix4_loi3_forward_label_only_on_real_forwards(self):
        """Lỗi 3: "(chuyển tiếp từ kênh/chat)" sat on every group post.  A post written in the group has no
        label; a real channel forward names its channel."""
        import datetime
        from telegram import Chat, MessageOriginChannel
        uid = self.broker(phone="0905123456")
        await self.relay_real(uid, photo_ids=["h1"], caption=POST_A)
        own = [t for t in self.private_texts(uid) if "Em tóm tắt lại" in t]
        self.assertTrue(own, self.private_texts(uid))
        self.assertNotIn("chuyển tiếp từ", own[-1])

        fwd_uid = self.broker(phone="0935111222")
        origin = MessageOriginChannel(date=datetime.datetime(2026, 11, 20, tzinfo=datetime.timezone.utc),
                                      chat=Chat(-100_900_1, "channel", title="Kênh BĐS Đà Nẵng"), message_id=7)
        await self.relay_real(fwd_uid, photo_ids=["f1"], caption=POST_B, forward_origin=origin)
        fwd = [t for t in self.private_texts(fwd_uid) if "Em tóm tắt lại" in t]
        self.assertTrue(fwd, self.private_texts(fwd_uid))
        self.assertIn("chuyển tiếp từ Kênh BĐS Đà Nẵng", fwd[-1])
