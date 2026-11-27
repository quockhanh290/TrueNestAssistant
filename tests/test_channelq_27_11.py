"""CHANNELQ (Khanh 27/11): one summary-card slot + queue per channel (telegram / zalo / whatsapp).

Staging trial 27/11: one card held the posts of every channel, and /huy typed on Telegram
dropped a Zalo 3PN 18tr post from the queue. These tests drive the real handlers; each update
first goes through core.confirm_channel.scope_update, exactly as the group -4 TypeHandler does.
"""
import asyncio
import types

import bot
import db
from core import confirm_channel as cc
from core import state_persistence
from intake import feat_intake
from listings import feat_listings
from test_flows import LinhFlowTest, MockCallbackQuery, MockChat, MockContext, MockUpdate, MockUser

TG_POST = "Cho thuê căn hộ 2PN 12tr/tháng An Thượng, full nội thất"
TG_POST2 = "Cho thuê căn hộ 1PN 8tr/tháng Mỹ Khê, có ban công"
ZL_POST = "Cho thuê nhà nguyên căn 3PN 18tr/tháng Sơn Trà, có sân"
ZL_POST2 = "Cho thuê studio 6tr/tháng Hải Châu, gần chợ Hàn"
WA_POST = "Cho thuê villa 4PN 35tr/tháng Ngũ Hành Sơn, có hồ bơi"


def _ids(ud, ch):
    card = ud.get(cc.card_key(ch)) or {}
    return card.get("listing_id"), [i.get("listing_id") for i in ud.get(cc.queue_key(ch)) or []]


class _Base(LinhFlowTest):
    """Handlers called the way the Application calls them: channel scope first."""

    async def _run(self, handler, upd, uid):
        await cc.scope_update(upd, self.ctx(uid))
        await handler(upd, self.ctx(uid))
        await self.drain()

    async def post(self, uid, file_id, caption, channel):
        kw = {}
        if channel == "telegram":
            kw["forward_from_chat"] = MockChat(-100123, title="Kênh BĐS")
        else:
            kw["forward_sender_name"] = cc.source_label(channel)   # what the bridge's forward shows
        upd = MockUpdate(message=self._msg(uid, photo_ids=[file_id], caption=caption, **kw))
        await self._run(feat_intake.on_photo, upd, uid)

    async def typed(self, uid, text, channel="telegram", handler=None):
        upd = MockUpdate(message=self._msg(uid, text=text))
        upd.update_id = 900000 + upd.message.message_id
        if channel != "telegram":
            cc.note_update(upd.update_id, channel)   # feat_bridge.handle_bridge_answer does this
        await self._run(handler or bot.on_text, upd, uid)

    async def huy(self, uid, channel="telegram"):
        await self.typed(uid, "/huy", channel, handler=feat_listings.cmd_cancel_addphoto)

    async def tap(self, uid, data, channel="telegram"):
        q = MockCallbackQuery(self.outbox, data, MockUser(uid), self._msg(uid))
        if channel != "telegram":
            q.id = f"bridge:{channel}:77"
        await self._run(bot.on_callback, MockUpdate(callback_query=q), uid)
        return q

    async def three_channels(self):
        uid = self.broker()
        await self.post(uid, "t1", TG_POST, "telegram")
        await self.post(uid, "z1", ZL_POST, "zalo")
        await self.post(uid, "w1", WA_POST, "whatsapp")
        return uid


class TestKeys(LinhFlowTest):
    def test_telegram_keeps_legacy_keys(self):
        self.assertEqual(cc.card_key("telegram"), "confirming")
        self.assertEqual(cc.queue_key("telegram"), "confirming_queue")
        self.assertEqual(cc.card_key("zalo"), "confirming:zalo")
        self.assertEqual(cc.queue_key("whatsapp"), "confirming_queue:whatsapp")
        self.assertEqual(cc.card_key(), "confirming")          # default channel = telegram
        with cc.scope("zalo"):
            self.assertEqual(cc.card_key(), "confirming:zalo")
        self.assertEqual(cc.current(), "telegram")

    def test_every_channel_key_is_persisted(self):
        for key in cc.ALL_KEYS:
            self.assertIn(key, state_persistence.KEPT_KEYS)

    def test_resolve_update_shapes(self):
        uid = self.broker()
        plain = MockUpdate(message=self._msg(uid, text="hi"))
        self.assertEqual(cc.resolve_update(plain, {}), "telegram")
        zalo_fwd = MockUpdate(message=self._msg(uid, text=ZL_POST, forward_sender_name="Zalo"))
        self.assertEqual(cc.resolve_update(zalo_fwd, {}), "zalo")
        wa_typed = MockUpdate(message=self._msg(uid, text="18tr"))
        wa_typed.update_id = 4242
        cc.note_update(4242, "whatsapp")
        self.assertEqual(cc.resolve_update(wa_typed, {}), "whatsapp")
        q = MockCallbackQuery([], "menu:home", MockUser(uid), self._msg(uid))
        q.id = "bridge:zalo:5"
        self.assertEqual(cc.resolve_update(MockUpdate(callback_query=q), {}), "zalo")
        # a Telegram tap naming a listing held in the WhatsApp queue acts on WhatsApp
        ud = {"confirming_queue:whatsapp": [{"listing_id": "tg:0123456789ab"}]}
        q2 = MockCallbackQuery([], "cfm:save:tg:0123456789ab", MockUser(uid), self._msg(uid))
        self.assertEqual(cc.resolve_update(MockUpdate(callback_query=q2), ud), "whatsapp")


class TestParallelQueues(_Base):
    async def test_three_channels_each_show_their_card_at_once(self):
        uid = await self.three_channels()
        ud = self.ctx(uid).user_data
        tg, tq = _ids(ud, "telegram")
        zl, zq = _ids(ud, "zalo")
        wa, wq = _ids(ud, "whatsapp")
        self.assertTrue(tg and zl and wa)
        self.assertEqual(len({tg, zl, wa}), 3)
        self.assertEqual((tq, zq, wq), ([], [], []))
        self.assertFalse(any("xác nhận tin trước xong" in t for t in self.texts()),
                         "a post of one channel waited behind another channel's card")
        self.assertEqual(db.get_listing(zl)["source_channel"], "zalo")
        self.assertEqual(db.get_listing(wa)["source_channel"], "whatsapp")

    async def test_second_post_waits_only_behind_its_own_channel(self):
        uid = await self.three_channels()
        await self.post(uid, "z2", ZL_POST2, "zalo")
        await self.post(uid, "t2", TG_POST2, "telegram")
        ud = self.ctx(uid).user_data
        self.assertEqual(len(_ids(ud, "zalo")[1]), 1)
        self.assertEqual(len(_ids(ud, "telegram")[1]), 1)
        self.assertEqual(_ids(ud, "whatsapp")[1], [])

    async def test_saving_zalo_card_from_telegram_tap_shows_next_zalo_post(self):
        uid = await self.three_channels()
        await self.post(uid, "z2", ZL_POST2, "zalo")
        ud = self.ctx(uid).user_data
        tg_before = _ids(ud, "telegram")
        zl, (zl2,) = _ids(ud, "zalo")
        await self.tap(uid, f"cfm:save:{zl}")                    # tapped in the Telegram chat
        self.assertEqual(_ids(ud, "zalo"), (zl2, []))             # Zalo's next post took the screen
        self.assertEqual(_ids(ud, "telegram"), tg_before)         # Telegram untouched


class TestHuyPerChannel(_Base):
    async def test_huy_on_telegram_leaves_zalo_and_whatsapp(self):
        uid = await self.three_channels()
        await self.post(uid, "z2", ZL_POST2, "zalo")
        await self.post(uid, "t2", TG_POST2, "telegram")
        ud = self.ctx(uid).user_data
        zalo, wa = _ids(ud, "zalo"), _ids(ud, "whatsapp")
        tg_ids = [_ids(ud, "telegram")[0]] + _ids(ud, "telegram")[1]
        await self.huy(uid, "telegram")
        self.assertEqual(_ids(ud, "telegram"), (None, []))
        self.assertEqual(_ids(ud, "zalo"), zalo)
        self.assertEqual(_ids(ud, "whatsapp"), wa)
        for lid in tg_ids:                                        # drafts stay in the DB (DRAFT_STEP_KEYS)
            self.assertEqual(db.get_listing(lid)["status"], "draft")
        self.assertTrue(any("Đã hủy" in t for t in self.texts()))

    async def test_huy_typed_on_zalo_leaves_telegram_and_whatsapp(self):
        uid = await self.three_channels()
        await self.post(uid, "z2", ZL_POST2, "zalo")
        ud = self.ctx(uid).user_data
        tg, wa = _ids(ud, "telegram"), _ids(ud, "whatsapp")
        zl_ids = [_ids(ud, "zalo")[0]] + _ids(ud, "zalo")[1]
        await self.huy(uid, "zalo")
        self.assertEqual(_ids(ud, "zalo"), (None, []))
        self.assertEqual(_ids(ud, "telegram"), tg)
        self.assertEqual(_ids(ud, "whatsapp"), wa)
        for lid in zl_ids:
            self.assertEqual(db.get_listing(lid)["status"], "draft")

    async def test_huy_on_whatsapp_leaves_the_other_two(self):
        uid = await self.three_channels()
        ud = self.ctx(uid).user_data
        tg, zl = _ids(ud, "telegram"), _ids(ud, "zalo")
        await self.huy(uid, "whatsapp")
        self.assertEqual(_ids(ud, "whatsapp"), (None, []))
        self.assertEqual((_ids(ud, "telegram"), _ids(ud, "zalo")), (tg, zl))

    async def test_huy_on_telegram_does_not_stop_a_zalo_post_still_collecting(self):
        uid = self.broker()
        buf = {"texts": [ZL_POST], "photos": [], "chat_id": uid, "forward_source": "Zalo",
               "deadline": 9e12}
        with cc.origin_scope("zalo"):          # phần 2: the Zalo basket has its own slot
            feat_intake._buffers[uid] = buf
        await self.huy(uid, "telegram")
        self.assertIs(dict.get(feat_intake._buffers, (uid, "zalo")), buf)


class TestRestartLegacyState(_Base):
    async def _reborn(self, uid, saved):
        p = state_persistence.IntakeStatePersistence()
        await p.update_user_data(uid, saved)
        loaded = (await state_persistence.IntakeStatePersistence().get_user_data()).get(uid)
        self.assertIsNotNone(loaded)
        new = MockContext(self.outbox)
        new.user_data.update(loaded)
        self._ctxs[uid] = new
        return new.user_data

    async def test_old_single_slot_state_is_split_by_channel(self):
        uid = await self.three_channels()
        await self.post(uid, "t2", TG_POST2, "telegram")
        ud = self.ctx(uid).user_data
        tg, (tg2,) = _ids(ud, "telegram")
        zl, wa = _ids(ud, "zalo")[0], _ids(ud, "whatsapp")[0]
        # what a pre-CHANNELQ bot saved: the Zalo card on screen, everything else in one queue
        legacy = {"confirming": dict(ud["confirming:zalo"]),
                  "confirming_queue": [dict(ud["confirming"]), dict(ud["confirming_queue"][0]),
                                       dict(ud["confirming:whatsapp"])]}
        loaded = await self._reborn(uid, legacy)
        self.assertEqual(_ids(loaded, "zalo"), (zl, []))
        self.assertEqual(_ids(loaded, "whatsapp"), (wa, []))
        self.assertEqual(_ids(loaded, "telegram"), (tg, [tg2]))
        for ch in cc.CHANNELS:                 # every card still open is offered again once
            self.assertTrue(loaded[cc.card_key(ch)].get("restored"))

    async def test_old_state_without_listing_channel_uses_forward_source(self):
        uid = await self.three_channels()
        ud = self.ctx(uid).user_data
        zl = _ids(ud, "zalo")[0]
        with __import__("contextlib").closing(db.connect()) as conn:
            conn.execute("UPDATE tg_listings SET source_channel=NULL WHERE id=?", (zl,))
            conn.commit()
        legacy = {"confirming": dict(ud["confirming"]), "confirming_queue": [dict(ud["confirming:zalo"])]}
        loaded = await self._reborn(uid, legacy)
        self.assertEqual(_ids(loaded, "zalo"), (zl, []))

    async def test_restored_zalo_card_is_resent_once_then_new_zalo_post_queues(self):
        uid = await self.three_channels()
        ud = self.ctx(uid).user_data
        zl = _ids(ud, "zalo")[0]
        tg = _ids(ud, "telegram")[0]
        legacy = {"confirming": dict(ud["confirming:zalo"]), "confirming_queue": [dict(ud["confirming"])]}
        loaded = await self._reborn(uid, legacy)
        self.outbox.clear()
        await self.post(uid, "z2", ZL_POST2, "zalo")
        self.assertEqual(_ids(loaded, "zalo")[0], zl)
        self.assertEqual(len(_ids(loaded, "zalo")[1]), 1)
        self.assertEqual(_ids(loaded, "telegram"), (tg, []))
        restart_notes = [t for t in self.texts() if "trước khi em khởi động lại" in t]
        self.assertEqual(len(restart_notes), 1)
        self.assertTrue(loaded["confirming:zalo"].get("resent"))
        self.assertFalse(loaded["confirming"].get("resent"))


class TestLatePhotoSameChannel(_Base):
    """NOCROSSJOIN: a bridge photo arriving while cards of other channels wait goes to
    its own channel only; the other channels' cards are untouched."""

    async def test_zalo_photo_never_targets_the_telegram_or_whatsapp_card(self):
        uid = await self.three_channels()
        ud = self.ctx(uid).user_data
        tg, wa = _ids(ud, "telegram"), _ids(ud, "whatsapp")
        tg_photos = list(db.get_listing(tg[0]).get("photo_file_ids") or [])
        self.outbox.clear()
        before = cc.current()
        # the bridge job calls this without an update (feat_bridge.handle_bridge_forward)
        await feat_intake._route_bridge_photos(self.ctx(uid), uid, uid, ["zlate"], "Zalo", None)
        await self.drain()
        self.assertEqual(cc.current(), before)                     # the scope was left again
        self.assertEqual(_ids(ud, "telegram"), tg)
        self.assertEqual(_ids(ud, "whatsapp"), wa)
        self.assertEqual(list(db.get_listing(tg[0]).get("photo_file_ids") or []), tg_photos)
        for msg in self.outbox:
            blob = repr(msg.get("markup")) + str(msg.get("text"))
            self.assertNotIn(tg[0], blob)
            self.assertNotIn(wa[0], blob)

    async def test_summary_photo_targets_see_only_the_photos_channel(self):
        uid = await self.three_channels()
        await self.post(uid, "t2", TG_POST2, "telegram")
        ud = self.ctx(uid).user_data
        zl = _ids(ud, "zalo")[0]
        with cc.scope("zalo"):
            card = ud.get(cc.card_key())
            targets = feat_intake._summary_photo_targets(self.ctx(uid), uid, card)
        names = repr(targets)
        self.assertIn(zl, names)
        for lid in [_ids(ud, "telegram")[0]] + _ids(ud, "telegram")[1] + [_ids(ud, "whatsapp")[0]]:
            self.assertNotIn(lid, names)


class TestDropListingEverywhere(LinhFlowTest):
    def test_drop_listing_and_split_helpers(self):
        ud = {"confirming:zalo": {"listing_id": "tg:aaaaaaaaaaaa"},
              "confirming_queue": [{"listing_id": "tg:aaaaaaaaaaaa"}, {"listing_id": "tg:bbbbbbbbbbbb"}]}
        self.assertEqual(cc.drop_listing(ud, "tg:aaaaaaaaaaaa"), ["zalo"])
        self.assertNotIn("confirming:zalo", ud)
        self.assertEqual(ud["confirming_queue"], [{"listing_id": "tg:bbbbbbbbbbbb"}])
        self.assertEqual(cc.channel_holding(ud, "tg:bbbbbbbbbbbb"), "telegram")


def test_real_application_runs_every_later_handler_in_the_updates_channel():
    """The group -4 TypeHandler sets the channel for the handlers of every later group."""
    from telegram import Update
    from telegram.ext import Application, TypeHandler

    app = Application.builder().token("123456:TEST-not-a-real-token").build()
    bot.install_flood_gate(app)
    bot.install_early_handlers(app)
    seen = []

    async def record(update, ctx):
        seen.append(cc.current())
    app.add_handler(TypeHandler(Update, record), group=0)
    user = {"id": 222, "is_bot": False, "first_name": "T"}
    chat = {"id": 222, "type": "private"}

    def message(update_id, text):
        return Update.de_json({"update_id": update_id, "message": {
            "message_id": update_id, "date": 1700000000, "text": text,
            "chat": chat, "from": user}}, app.bot)

    async def go():
        app._initialized = True
        cc.note_update(9101, "whatsapp")
        await app.process_update(message(9101, "giá 18tr"))
        await app.process_update(message(9102, "giá 18tr"))
        await app.process_update(Update.de_json({"update_id": 9103, "callback_query": {
            "id": "bridge:zalo:9", "from": user, "chat_instance": "bridge", "data": "menu:home",
            "message": {"message_id": 5, "date": 1700000000, "chat": chat, "text": "x"}}}, app.bot))
    asyncio.run(go())
    assert seen == ["whatsapp", "telegram", "zalo"]


class TestTelegramAnswerClosesBridge(_Base):
    """Whichever side answers first closes the other (bridge spec 23/11, BRIDGEREPLY R2)."""

    async def _relayed(self, uid, options, channel="zalo"):
        from db import bridge as bridge_db
        mid = 880000 + len(options) + int(uid)
        bridge_db.open_session(uid, channel)
        bridge_db.add_relay(uid, channel, "câu hỏi", options, mid)
        return mid

    async def _tap_on(self, uid, data, mid, channel="telegram"):
        q = MockCallbackQuery(self.outbox, data, MockUser(uid), self._msg(uid))
        q.message.message_id = mid
        if channel != "telegram":
            q.id = f"bridge:{channel}:78"
        await self._run(bot.on_callback, MockUpdate(callback_query=q), uid)

    async def test_card_saved_on_telegram_closes_zalo_row_and_a_later_number_does_not_replay(self):
        import bridge_save
        from db import bridge as bridge_db
        uid = await self.three_channels()
        zl = _ids(self.ctx(uid).user_data, "zalo")[0]
        mid = await self._relayed(uid, [{"n": 1, "label": "Đúng rồi, lưu tin", "data": f"cfm:save:{zl}"}])
        self.assertEqual(len(bridge_db.open_relays(uid, "zalo")), 1)
        await self._tap_on(uid, f"cfm:save:{zl}", mid)
        self.assertEqual(bridge_db.open_relays(uid, "zalo"), [])
        out = bridge_save.answer_to_bot(uid, "1", "zalo")
        self.assertNotEqual(out.get("kind"), "callback")

    async def test_field_answer_on_telegram_closes_whatsapp_row(self):
        from db import bridge as bridge_db
        uid = await self.three_channels()
        wa = _ids(self.ctx(uid).user_data, "whatsapp")[0]
        data = f"editval:{wa}:bedrooms:2:0"
        mid = await self._relayed(uid, [{"n": 1, "label": "2PN", "data": data},
                                        {"n": 2, "label": "3PN", "data": f"editval:{wa}:bedrooms:3:0"}],
                                  channel="whatsapp")
        await self._tap_on(uid, data, mid)
        self.assertEqual(bridge_db.open_relays(uid, "whatsapp"), [])

    async def test_grouped_question_stays_open_while_another_field_is_unanswered(self):
        from db import bridge as bridge_db
        uid = await self.three_channels()
        zl = _ids(self.ctx(uid).user_data, "zalo")[0]
        data = f"editval:{zl}:bedrooms:2:0"
        mid = await self._relayed(uid, [{"n": 1, "label": "2PN", "data": data},
                                        {"n": 2, "label": "Có", "data": f"editval:{zl}:pets:yes:0"}])
        await self._tap_on(uid, data, mid)
        self.assertEqual(len(bridge_db.open_relays(uid, "zalo")), 1)

    async def test_tap_that_is_not_one_of_the_relayed_options_leaves_the_row(self):
        from db import bridge as bridge_db
        uid = await self.three_channels()
        zl = _ids(self.ctx(uid).user_data, "zalo")[0]
        mid = await self._relayed(uid, [{"n": 1, "label": "Đúng rồi", "data": f"cfm:save:{zl}"}])
        await self._tap_on(uid, "menu:home", mid)
        self.assertEqual(len(bridge_db.open_relays(uid, "zalo")), 1)
