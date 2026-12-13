"""CHANNELQ phần 2 (Khanh 27/11 "cái nào tách được thì tách", "lệnh vào từ kênh nào thì hủy
kênh đó"): the typed steps and the 5 s collect basket are one slot per channel the broker
types in. Text / photos of channel A never land in a step of channel B.

Every handler runs the way the Application runs it (group -4 scope first), on a
ChannelUserData user_data as bot.main installs it.
"""
import asyncio
import types

import bot
import db
from core import confirm_channel as cc
from core import state_persistence
from core.utils import _buffers
from intake import feat_bridge, feat_intake
from test_channelq_27_11 import TG_POST, TG_POST2, ZL_POST, _Base, _ids
from test_flows import MockChat, MockUpdate

ZL_TYPED = "Cho thuê nhà 2PN 9tr/tháng Thanh Khê, gần biển, có chỗ để xe"


class _Base2(_Base):
    def ctx(self, uid):
        c = super().ctx(uid)
        if not isinstance(c.user_data, cc.ChannelUserData):
            c.user_data = cc.ChannelUserData(c.user_data)
        return c

    def raw(self, uid, key):
        return dict.get(self.ctx(uid).user_data, key)

    async def zalo_post_only(self):
        uid = self.broker()
        await self.post(uid, "z1", ZL_POST, "zalo")
        return uid, _ids(self.ctx(uid).user_data, "zalo")[0]

    async def flush(self, uid, key):
        buf = dict.get(_buffers, key)
        self.assertIsNotNone(buf, f"no basket at {key!r}")
        buf["deadline"] = 0
        await self._real_flush(uid, self.ctx(uid), buf)
        await self.drain()


class TestUserDataSlots(_Base2):
    def test_scoped_keys_map_by_origin_and_telegram_keeps_plain_key(self):
        ud = cc.ChannelUserData()
        ud["awaiting"] = {"listing_id": "tg"}
        with cc.origin_scope("zalo"):
            self.assertIsNone(ud.get("awaiting"))
            self.assertNotIn("awaiting", ud)
            ud["awaiting"] = {"listing_id": "zl"}
            ud.setdefault("forward_join", {"kind": "text"})
        with cc.origin_scope("whatsapp"):
            self.assertIsNone(ud.pop("awaiting", None))
        self.assertEqual(ud["awaiting"], {"listing_id": "tg"})
        self.assertEqual(dict.get(ud, "awaiting:zalo"), {"listing_id": "zl"})
        self.assertIn("forward_join:zalo", dict.keys(ud))
        self.assertEqual(ud.get("confirming"), None)            # other keys untouched
        ud["stray_photos"] = [1]
        with cc.origin_scope("zalo"):
            self.assertEqual(ud["stray_photos"], [1])           # shared key stays shared

    def test_persistence_keeps_every_slot_raw_and_restores_the_class(self):
        ud = cc.ChannelUserData()
        ud["awaiting"] = {"listing_id": "tg"}
        with cc.origin_scope("zalo"):
            ud["awaiting"] = {"listing_id": "zl"}
            ud["editing"] = {"listing_id": "zl", "field": "price_vnd"}
            kept = state_persistence.kept_part(ud)              # inside a zalo scope on purpose
        self.assertEqual(kept["awaiting"], {"listing_id": "tg"})
        self.assertEqual(kept["awaiting:zalo"], {"listing_id": "zl"})
        self.assertEqual(kept["editing:zalo"]["field"], "price_vnd")
        import copy
        with cc.origin_scope("whatsapp"):
            dup = copy.deepcopy(ud)                             # PTB deep-copies before saving
        self.assertIsInstance(dup, cc.ChannelUserData)
        self.assertEqual(dict(dict.items(dup)), dict(dict.items(ud)))

    def test_real_application_builds_channel_user_data(self):
        from telegram.ext import Application, ContextTypes
        app = (Application.builder().token("1:x")
               .context_types(ContextTypes(user_data=cc.ChannelUserData)).build())
        self.assertIsInstance(app.user_data[1], cc.ChannelUserData)
        src = open(bot.__file__, encoding="utf-8").read()
        self.assertIn("ContextTypes(user_data=_cc.ChannelUserData)", src)


class TestBasketPerChannel(_Base2):
    async def test_telegram_text_never_joins_a_zalo_basket_and_each_flushes_to_its_own_card(self):
        uid = self.broker()
        await self.typed(uid, ZL_TYPED, "zalo")
        await self.typed(uid, TG_POST2, "telegram")
        zbuf, tbuf = dict.get(_buffers, (uid, "zalo")), dict.get(_buffers, uid)
        self.assertIsNotNone(zbuf)
        self.assertIsNotNone(tbuf)
        self.assertIsNot(zbuf, tbuf)
        self.assertEqual(zbuf["texts"], [ZL_TYPED])
        self.assertEqual(tbuf["texts"], [TG_POST2])
        await self.flush(uid, (uid, "zalo"))
        await self.flush(uid, uid)
        # text without photos is kept as a draft waiting for its photos: two drafts, one each
        drafts = sorted(d["raw_text"] for d in db.list_paste_drafts(uid))
        self.assertEqual(drafts, sorted([ZL_TYPED, TG_POST2]))

    async def test_huy_on_zalo_stops_only_the_zalo_basket(self):
        uid = self.broker()
        await self.typed(uid, ZL_TYPED, "zalo")
        await self.typed(uid, TG_POST2, "telegram")
        await self.huy(uid, "zalo")
        self.assertIsNone(dict.get(_buffers, (uid, "zalo")))
        self.assertEqual(dict.get(_buffers, uid)["texts"], [TG_POST2])

    async def test_restart_timer_without_context_finds_the_single_open_basket(self):
        uid = self.broker()
        await self.typed(uid, ZL_TYPED, "zalo")
        dict.get(_buffers, (uid, "zalo"))["deadline"] = 0
        with cc.work_scope("telegram"):                         # a timer with no basket named
            await self._real_flush(uid, self.ctx(uid))
        await self.drain()
        self.assertIsNone(dict.get(_buffers, (uid, "zalo")))
        self.assertEqual([d["raw_text"] for d in db.list_paste_drafts(uid)], [ZL_TYPED])


class TestAwaitingPerChannel(_Base2):
    async def _zalo_question(self):
        uid, zl = await self.zalo_post_only()
        dict.__setitem__(self.ctx(uid).user_data, "awaiting:zalo", {
            "listing_id": zl, "field": "electricity_price", "remaining": [],
            "optional_followup": True})
        return uid, zl

    async def test_telegram_text_does_not_answer_the_zalo_question(self):
        uid, zl = await self._zalo_question()
        await self.typed(uid, TG_POST2, "telegram")
        self.assertIsNotNone(self.raw(uid, "awaiting:zalo"))
        self.assertEqual(dict.get(_buffers, uid)["texts"], [TG_POST2])
        self.assertFalse((db.get_listing(zl).get("parsed") or {}).get("electricity_price"))

    async def test_zalo_answer_answers_it(self):
        uid, zl = await self._zalo_question()
        await self.typed(uid, "3500", "zalo")
        self.assertIsNone(self.raw(uid, "awaiting:zalo"))
        self.assertIsNone(dict.get(_buffers, uid))
        self.assertIsNone(dict.get(_buffers, (uid, "zalo")))

    async def test_whatsapp_text_does_not_answer_the_zalo_question(self):
        uid, zl = await self._zalo_question()
        await self.typed(uid, "3500", "whatsapp")
        self.assertIsNotNone(self.raw(uid, "awaiting:zalo"))


class TestEditingPerChannel(_Base2):
    def price(self, lid):
        return (db.get_listing(lid).get("parsed") or {}).get("price_vnd")

    async def _telegram_edit(self):
        uid, zl = await self.zalo_post_only()
        # Quản lý căn on Telegram: "sửa giá" of a Zalo-born listing
        dict.__setitem__(self.ctx(uid).user_data, "editing", {
            "listing_id": zl, "field": "price_vnd", "page": 0, "filt": ""})
        return uid, zl

    async def test_zalo_text_never_lands_in_a_telegram_edit(self):
        uid, zl = await self._telegram_edit()
        before = self.price(zl)
        editing = dict(self.raw(uid, "editing"))
        n = len(self.outbox)
        await self.typed(uid, "25tr", "zalo")
        # the Telegram edit step is not consumed by the Zalo text
        self.assertEqual(self.raw(uid, "editing"), editing)
        self.assertNotEqual(before, 25_000_000)
        # FIXEDIT 13/12 (Khanh «Đổi luôn»): "25tr" is a correction of the Zalo summary card still waiting to be
        # saved (confirming:zalo, same listing), so that card changes at once (it used to ask Đổi/Giữ, price kept);
        # measured 13/12: the change goes through _continue_confirm_correction of the Zalo slot, not the edit step.
        self.assertEqual(self.price(zl), 25_000_000)
        self.assertTrue(any((e.get("text") or "").startswith("Em cập nhật rồi nhé ✓")
                            for e in self.outbox[n:]), self.outbox[n:])

    async def test_telegram_answer_edits(self):
        uid, zl = await self._telegram_edit()
        await self.typed(uid, "25tr", "telegram")
        self.assertIsNone(self.raw(uid, "editing"))
        self.assertEqual(self.price(zl), 25_000_000)


class TestDupCheckPerChannel(_Base2):
    def test_answer_from_another_channel_clears_the_owning_slot(self):
        ud = cc.ChannelUserData()
        ctx = types.SimpleNamespace(user_data=ud)
        z1 = {"forward_source": "Zalo", "draft_id": 1}
        t1 = {"forward_source": "", "draft_id": 2}
        z2 = {"forward_source": "Zalo", "draft_id": 3}
        ud["dup_questions"] = {"1": z1, "2": t1, "3": z2}
        ud["dup_check"] = t1
        with cc.origin_scope("zalo"):
            ud["dup_check"] = z1
            self.assertIs(ud["dup_check"], z1)
        self.assertIs(ud["dup_check"], t1)
        feat_intake._finish_duplicate_decision(ctx, z1)       # tapped on Telegram
        self.assertTrue(z1["answered"])
        self.assertIs(dict.get(ud, "dup_check:zalo"), z2)     # next open Zalo question, not t1
        self.assertIs(ud["dup_check"], t1)                    # Telegram slot untouched
        feat_intake._finish_duplicate_decision(ctx, z2)
        self.assertNotIn("dup_check:zalo", dict.keys(ud))


class TestForwardJoinPerChannel(_Base2):
    async def test_telegram_forward_does_not_overwrite_the_zalo_pairing(self):
        uid = self.broker()
        zmsg = self._msg(uid, text=ZL_POST, forward_sender_name="Zalo")
        await self._run(bot.on_text, MockUpdate(message=zmsg), uid)
        zstate = self.raw(uid, "forward_join:zalo")
        self.assertIsNotNone(zstate)
        tmsg = self._msg(uid, text=TG_POST, forward_from_chat=MockChat(-100123, title="Kênh BĐS"))
        await self._run(bot.on_text, MockUpdate(message=tmsg), uid)
        self.assertEqual(self.raw(uid, "forward_join:zalo"), zstate)
        self.assertIsNotNone(self.raw(uid, "forward_join"))
        self.assertNotEqual(self.raw(uid, "forward_join").get("source"), "Zalo")


class TestPhotoStepsPerChannel(_Base2):
    """[TB] in the state table: Telegram photo steps swallowing bridge photos."""

    async def test_zalo_photo_is_not_added_to_a_telegram_add_photo_step(self):
        uid = self.broker()
        await self.post(uid, "t1", TG_POST, "telegram")
        tg = _ids(self.ctx(uid).user_data, "telegram")[0]
        before = list(db.get_listing(tg).get("photo_file_ids") or [])
        dict.__setitem__(self.ctx(uid).user_data, "adding_photos", {"listing_id": tg})
        msg = self._msg(uid, photo_ids=["zloose"], forward_sender_name="Zalo")
        await self._run(feat_intake.on_photo, MockUpdate(message=msg), uid)
        self.assertEqual(list(db.get_listing(tg).get("photo_file_ids") or []), before)
        self.assertIsNotNone(self.raw(uid, "adding_photos"))

    async def test_zalo_photo_is_not_taken_by_a_mini_app_photo_handoff(self):
        uid = self.broker()
        await self.post(uid, "t1", TG_POST, "telegram")
        tg = _ids(self.ctx(uid).user_data, "telegram")[0]
        import time
        dict.__setitem__(self.ctx(uid).user_data, "web_photo_target",
                         {"listing_id": tg, "expires_at": time.time() + 600})
        msg = self._msg(uid, photo_ids=["zloose"], forward_sender_name="Zalo")
        await self._run(feat_intake.on_photo, MockUpdate(message=msg), uid)
        tbuf = dict.get(_buffers, uid)
        self.assertFalse(tbuf and "zloose" in tbuf.get("photos", []))
        self.assertIsNotNone(self.raw(uid, "web_photo_target"))

    async def test_zalo_album_is_not_taken_by_a_mini_app_photo_handoff(self):
        uid = self.broker()
        await self.post(uid, "t1", TG_POST, "telegram")
        tg = _ids(self.ctx(uid).user_data, "telegram")[0]
        before = list(db.get_listing(tg).get("photo_file_ids") or [])
        import time
        dict.__setitem__(self.ctx(uid).user_data, "web_photo_target",
                         {"listing_id": tg, "expires_at": time.time() + 600})
        for fid in ("za1", "za2"):
            msg = self._msg(uid, photo_ids=[fid], media_group_id="zmg",
                            forward_sender_name="Zalo")
            await self._run(feat_intake.on_photo, MockUpdate(message=msg), uid)
        await self.drain(20)
        for key in list(dict.keys(_buffers)):
            dict.get(_buffers, key)["deadline"] = 0
            await self._real_flush(uid, self.ctx(uid), dict.get(_buffers, key))
        await self.drain(20)
        after = list(db.get_listing(tg).get("photo_file_ids") or [])
        self.assertEqual(after, before)


class TestBridgeHuyCommand(_Base2):
    async def _answer(self, uid, text):
        queue = asyncio.Queue()
        ctx = types.SimpleNamespace(application=types.SimpleNamespace(update_queue=queue),
                                    bot=self.ctx(uid).bot)
        ctx.bot.username = "linh_test_bot"   # CommandHandler compares the @bot suffix
        await feat_bridge.handle_bridge_answer(ctx, {
            "broker_id": uid, "channel": "zalo", "kind": "text", "text": text,
            "tg_message_id": 55})
        return queue.get_nowait()

    async def test_slash_huy_typed_on_zalo_is_the_huy_command(self):
        from telegram.ext import CommandHandler
        uid = self.broker()
        handler = CommandHandler("huy", lambda u, c: None)
        for typed in ("/huy", " /Huy ", "/HUY"):
            upd = await self._answer(uid, typed)
            self.assertEqual(upd.message.text, "/huy")
            self.assertTrue(handler.check_update(upd), typed)
            self.assertEqual(cc.resolve_update(upd, {}), "zalo")
            self.assertEqual(cc.resolve_origin(upd), "zalo")
        for other in ("huy", "/huy đi", "18tr"):
            upd = await self._answer(uid, other)
            self.assertFalse(handler.check_update(upd), other)
            self.assertEqual(upd.message.text, other)

    async def test_slash_huy_from_zalo_cancels_only_zalo(self):
        uid = self.broker()
        await self.post(uid, "t1", TG_POST, "telegram")
        await self.post(uid, "z1", ZL_POST, "zalo")
        await self.typed(uid, ZL_TYPED, "zalo")
        upd = await self._answer(uid, "/huy")
        ctx = self.ctx(uid)
        await cc.scope_update(upd, ctx)
        from listings import feat_listings
        await feat_listings.cmd_cancel_addphoto(upd, ctx)
        await self.drain()
        ud = ctx.user_data
        self.assertIsNone(_ids(ud, "zalo")[0])
        self.assertIsNone(dict.get(_buffers, (uid, "zalo")))
        self.assertTrue(_ids(ud, "telegram")[0])


class TestRelayOnlyToTheWorksChannel(_Base2):
    """Telegram's card now shows at once beside a Zalo card: its messages must not be
    mirrored into the open Zalo session (test_bridgefix2 test_3 caught it)."""

    def test_relay_channel_hint(self):
        self.assertIsNone(cc.relay_channel_hint())                 # bare job: old fallback
        with cc.work_scope("telegram"):
            self.assertEqual(cc.relay_channel_hint(), "telegram")  # Telegram's own work
        with cc.work_scope("zalo"):
            self.assertEqual(cc.relay_channel_hint(), "zalo")
        with cc.work_scope("telegram"), cc.scope("whatsapp"):    # Telegram tap on a WA card
            self.assertEqual(cc.relay_channel_hint(), "whatsapp")
        self.assertIsNone(cc.relay_channel_hint())

    def test_relay_code_uses_the_hint_before_the_open_session(self):
        from intake import bridge_relay
        src = open(bridge_relay.__file__, encoding="utf-8").read()
        block = src[src.index("BRIDGEFIX3: each message goes back"):]
        block = block[:block.index("if channel is None:\n                return result")]
        self.assertIn("relay_channel_hint()", block)
        self.assertIn("if hint is None:\n                    channel = bridge_db.active_channel(broker_id)", block)


from db import bridge as bridge_db  # noqa: E402


class TestTelegramReplyToBridgeCopy(_Base2):
    """Khanh 27/11 (A): gõ thẳng ở Telegram -> tin Telegram, câu Zalo vẫn mở; reply vào bản sao
    câu hỏi Zalo -> trả lời bên Zalo và câu đó đóng; nút trên bản sao -> kênh Zalo."""

    def _setup(self):
        from types import SimpleNamespace as NS
        uid = self.broker()
        bridge_db.open_session(uid, "zalo")
        bridge_db.add_relay(uid, "zalo", "Quận nào ạ?", [{"label": "Sơn Trà", "data": "x"}], 555)
        user = NS(id=uid)
        copy = NS(message_id=555)
        return uid, user, copy, NS

    def _open(self, uid):
        return [r for r in bridge_db.pending_relays("zalo")
                if r["broker_id"] == uid and r.get("answered_at") is None]

    def test_typed_straight_stays_telegram_and_question_stays_open(self):
        uid, user, copy, NS = self._setup()
        upd = NS(callback_query=None, update_id=None,
                 message=NS(text="Sơn Trà", from_user=user, reply_to_message=None))
        self.assertEqual(cc.resolve_origin(upd), "telegram")
        cc.close_replied_copy(upd)
        self.assertEqual(len(self._open(uid)), 1)

    def test_reply_to_the_copy_answers_zalo_and_closes_it(self):
        uid, user, copy, NS = self._setup()
        upd = NS(callback_query=None, update_id=None,
                 message=NS(text="Sơn Trà", from_user=user, reply_to_message=copy))
        self.assertEqual(cc.resolve_origin(upd), "zalo")
        cc.close_replied_copy(upd)
        self.assertEqual(self._open(uid), [])

    def test_command_reply_stays_telegram(self):
        uid, user, copy, NS = self._setup()
        upd = NS(callback_query=None, update_id=None,
                 message=NS(text="/huy", from_user=user, reply_to_message=copy))
        self.assertEqual(cc.resolve_origin(upd), "telegram")
        cc.close_replied_copy(upd)
        self.assertEqual(len(self._open(uid)), 1)

    def test_button_on_the_copy_is_zalo(self):
        uid, user, copy, NS = self._setup()
        upd = NS(callback_query=NS(id="123", from_user=user, message=copy), update_id=None)
        self.assertEqual(cc.resolve_origin(upd), "zalo")
        other = NS(callback_query=NS(id="124", from_user=user, message=NS(message_id=999)),
                   update_id=None)
        self.assertEqual(cc.resolve_origin(other), "telegram")
