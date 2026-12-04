"""PENDSKIP lượt 1 (Khanh 04/12): sổ câu hỏi đang chờ môi giới trả lời + hỏi lại một lần sau thẻ.

Đặc tả: docs/spec/pending-question-skip-2026-12-04.md mục 3.1-3.3, 3.7 và test P1-P8 (mục 4);
câu chữ đã duyệt nguyên văn: docs/spec/pending-question-skip-copy-2026-12-04.md (C1, C4, C7, C8, C10).

Cổng của lượt:
  P1  đang hỏi quận/phòng tắm bài A, gửi bài B -> thẻ B rồi ĐÚNG 1 câu hỏi lại (C1) trả lời vào thẻ A,
      thân câu có tên A, có nút «⏭ Để sau»; không tin nào chen giữa thẻ B và câu hỏi lại. Telegram và Zalo như nhau.
  P2  bài C tới khi A đã được hỏi lại -> không hỏi lại lần 2; thẻ C có dòng C10; pending_asks.skip_how =
      auto_second_post; review_queue.list_items có A với dấu đã để sau.
  P3  đang chờ «số mấy / tầng mấy», dán bài -> bài không bị đọc như số căn; câu số căn được hỏi lại sau thẻ.
  P4  onboarding rút gọn chờ SĐT, dán bài -> bước SĐT giữ nguyên và được hỏi lại (trước đây xoá im lặng).
  P5  câu hỏi còn sau khởi động lại (trường thiếu: sổ trong DB; onboarding: cờ giữ qua persistence).
  P6  album 6 ảnh khi đang chờ -> 1 câu hỏi lại, không phải 6.
  P7  ảnh không chữ ghép vào bài mới nhất không phải bài mới: không hỏi lại, không tự để sau.
  P8  bài mới tới < 60 giây sau câu hỏi -> không hỏi lại ở bài này.
  Thêm: câu «Em tạm gác bước nhập giá…» đã bỏ (Khanh 04/12); nút «Để sau» bấm được (đóng câu, C8 + C7).
"""
import time
from contextlib import closing

import pytest

import bot
import db
from core import confirm_channel as cc
from intake import feat_intake, review_queue
from test_flows import LinhFlowTest, MockChat, MockUpdate

# Bài A thiếu quận + phòng tắm (sau khi lưu bot hỏi hai trường này).
POST_A = "Cho thuê căn hộ 2 phòng ngủ Luxury, giá 12 triệu/tháng, full nội thất, liên hệ 0905123456"
POST_B = ("CHO THUÊ CĂN HỘ 1PN đường Hồ Nghinh, phường Phước Mỹ, quận Sơn Trà, Đà Nẵng\n"
          "Giá 8 triệu/tháng, 1 phòng ngủ 1 phòng tắm, full nội thất, căn hộ, LH 0905123456")
POST_C = ("CHO THUÊ CĂN HỘ 3PN đường Võ Nguyên Giáp, phường Mỹ An, quận Ngũ Hành Sơn, Đà Nẵng\n"
          "Giá 20 triệu/tháng, 3 phòng ngủ 2 phòng tắm, full nội thất, căn hộ, LH 0905123456")
CARD = "Em tóm tắt lại"
# Câu đã duyệt 04/12 (tệp copy): phần cố định của C1, C10 và nhãn nút C4.
C1_HEAD = "Còn câu em hỏi về bài «"
C1_TAIL = "» lúc nãy, {you} trả lời giúp em nhé:\n"
C10_HEAD = "📋 Câu em hỏi về bài «"
C10_TAIL = "» em để ở Cần xem rồi ạ."
C4 = "⏭ Để sau"
C8 = "Dạ, em để câu này ở Cần xem rồi ạ. Lúc nào rảnh {you} mở Cần xem trả lời sau nhé."
C7 = "📋 Mở Cần xem"
SHELVED = "Em tạm gác bước nhập giá"


def _age_asks(uid, seconds=120, kind=None):
    """Câu hỏi được hỏi từ `seconds` giây trước (luật 60 giây, mục 3.2-5)."""
    with closing(db.connect()) as conn:
        conn.execute("UPDATE pending_asks SET asked_at = asked_at - ? WHERE broker_id = ? AND kind = COALESCE(?, kind)",
                     (seconds, uid, kind))
        conn.commit()


def _asks(uid):
    with closing(db.connect()) as conn:
        conn.row_factory = __import__("sqlite3").Row
        return [dict(r) for r in conn.execute(
            "SELECT * FROM pending_asks WHERE broker_id = ? ORDER BY id", (uid,))]


class _Base(LinhFlowTest):
    async def _run(self, handler, upd, uid, channel):
        upd.update_id = 800000 + upd.message.message_id
        if channel != "telegram":
            cc.note_update(upd.update_id, channel)
        await cc.scope_update(upd, self.ctx(uid))
        await handler(upd, self.ctx(uid))
        await self.drain()

    def _fwd(self, channel):
        if channel == "telegram":
            return {}
        return {"forward_sender_name": cc.source_label(channel)}

    async def post(self, uid, caption, mg_id, channel="telegram", n=2):
        for i in range(n):
            upd = MockUpdate(message=self._msg(
                uid, photo_ids=[f"{mg_id}-{i}"], caption=caption if i == 0 else None,
                media_group_id=mg_id, **self._fwd(channel)))
            await self._run(feat_intake.on_photo, upd, uid, channel)

    async def type_text(self, uid, text, channel="telegram"):
        upd = MockUpdate(message=self._msg(uid, text=text, **self._fwd(channel)))
        await self._run(bot.on_text, upd, uid, channel)

    def ready_broker(self):
        uid = self.broker(phone="0905123456")
        from db import listing_defaults
        for field, value in (("deposit_months", "1"), ("min_lease_months", "6"),
                             ("available_from", "now")):
            listing_defaults.set_default(uid, field, value)
        return uid

    def card_index(self, start=0):
        idx = [i for i, m in enumerate(self.outbox) if i >= start and CARD in (m.get("text") or "")]
        return idx[-1] if idx else None

    def buttons_of(self, m):
        kb = m.get("markup")
        rows = getattr(kb, "inline_keyboard", None) or []
        return [(b.text, b.callback_data) for row in rows for b in row]

    def reasks(self, start=0):
        return [(i, m) for i, m in enumerate(self.outbox)
                if i >= start and C1_HEAD in (m.get("text") or "")]

    async def save_card(self, uid, start):
        """Tap «Đúng rồi, lưu tin» on the newest card from outbox[start:]."""
        i = self.card_index(start)
        self.assertIsNotNone(i, "no summary card")
        save = [d for _t, d in self.buttons_of(self.outbox[i]) if d and d.startswith("cfm:save:")]
        self.assertTrue(save, "card has no save button")
        await self.cb(uid, save[0])
        return save[0].split("cfm:save:", 1)[1]

    async def field_question_on_a(self, uid, channel="telegram"):
        """Bài A -> lưu -> bot hỏi quận + phòng tắm. Trả về id căn A."""
        await self.post(uid, POST_A, "mA", channel)
        n = len(self.outbox)
        listing_a = await self.save_card(uid, 0)
        asked = [m for m in self.outbox[n:] if "quận/khu vực" in (m.get("text") or "")]
        self.assertEqual(len(asked), 1, f"field question for A not asked: {[m['text'] for m in self.outbox[n:]]}")
        return listing_a


# ---------------------------------------------------------------- P1
class TestP1FieldQuestionReaskedAfterNewCard(_Base):
    async def _p1(self, channel):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid, channel)
        _age_asks(uid)
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB", channel)
        card_b = self.card_index(start)
        self.assertIsNotNone(card_b, "no card for post B")
        reasks = self.reasks(start)
        self.assertEqual(len(reasks), 1, f"exactly one reask: {[m['text'] for m in self.outbox[start:]]}")
        i, m = reasks[0]
        self.assertEqual(i, card_b + 1, "nothing may sit between card B and the reask")
        pn = bot.get_pronoun(uid)
        self.assertIn(C1_TAIL.format(you=pn), m["text"])
        self.assertIn("2PN", m["text"], "the body names post A")
        self.assertIn("quận/khu vực", m["text"], "the open question is repeated in full")
        link = db.latest_summary_card_link(uid, listing_a)
        self.assertEqual(m.get("reply_to"), link["message_id"], "the reask quotes card A")
        labels = [t for t, _d in self.buttons_of(m)]
        self.assertIn(C4, labels)
        self.assertTrue(any(d and d.startswith(f"editval:{listing_a}:district:") for _t, d in self.buttons_of(m)),
                        "the reask keeps A's answer buttons")
        row = [a for a in _asks(uid) if a["ref_id"] == listing_a][0]
        self.assertIsNotNone(row["reasked_at"])
        self.assertIsNone(row["skipped_at"])

    async def test_field_question_reasked_after_new_card_telegram(self):
        await self._p1("telegram")

    async def test_field_question_reasked_after_new_card_zalo(self):
        await self._p1("zalo")


# ---------------------------------------------------------------- P2
class TestP2ReaskOnlyOnceSecondPostSkips(_Base):
    async def test_reask_only_once_second_post_skips(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        _age_asks(uid)
        start_b = len(self.outbox)
        await self.post(uid, POST_B, "mB")
        self.assertEqual(len(self.reasks(start_b)), 1)
        await self.save_card(uid, start_b)       # B is complete: saving frees the card slot for C
        start_c = len(self.outbox)
        await self.post(uid, POST_C, "mC")
        card_c = self.card_index(start_c)
        self.assertIsNotNone(card_c, f"no card for C: {[m['text'] for m in self.outbox[start_c:]]}")
        self.assertEqual(self.reasks(start_c), [], "A is never asked a second time")
        text_c = self.outbox[card_c]["text"]
        last = text_c.rstrip().splitlines()[-1]
        self.assertTrue(last.startswith(C10_HEAD) and last.endswith(C10_TAIL),
                        f"card C ends with the C10 line: {text_c!r}")
        self.assertIn("2PN", last)
        row = [a for a in _asks(uid) if a["ref_id"] == listing_a][0]
        self.assertEqual(row["skip_how"], "auto_second_post")
        self.assertIsNotNone(row["skipped_at"])
        items = [it for it in review_queue.list_items(uid) if it["id"] == listing_a]
        self.assertEqual(len(items), 1, "A is listed in Cần xem")
        self.assertTrue(items[0].get("skipped_at"), "A carries the 'left for later' mark")


# ---------------------------------------------------------------- P3
class TestP3SiblingQuestionDoesNotEatPost(_Base):
    async def test_sibling_question_does_not_eat_post(self):
        await self._p3(drop_flag=False)

    async def test_sibling_flag_restored_with_the_reask(self):
        """Two unreadable answers drop the flag (feat_intake.handle_same_post_sibling_answer) but the hold is still
        open: the reask puts the flag back so the next typed unit number lands."""
        await self._p3(drop_flag=True)

    async def _p3(self, drop_flag):
        uid = self.ready_broker()
        await self.post(uid, POST_B, "mB1")
        await self.save_card(uid, 0)
        # the same post again -> duplicate question -> "căn khác cùng toà" -> unit / floor question
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB2")
        dup = [(t, d) for m in self.outbox[start:] for t, d in self.buttons_of(m) if d and d.startswith("dup:")]
        sib = [d for _t, d in dup if ":sibling" in d or d.startswith("dup:sibling")]
        self.assertTrue(sib, f"no 'other unit' button: {dup}")
        await self.cb(uid, sib[0])
        self.assertTrue(self.ctx(uid).user_data.get("same_post_sibling"), "unit/floor question not open")
        self.assertTrue(any("số mấy hoặc tầng mấy" in (m.get("text") or "") for m in self.outbox[start:]))
        _age_asks(uid, kind="sibling")   # only the unit question is old enough to be asked again
        if drop_flag:
            self.ctx(uid).user_data.pop("same_post_sibling")
        start = len(self.outbox)
        await self.type_text(uid, POST_C)
        said = [m["text"] for m in self.outbox[start:]]
        self.assertFalse(any("Em chưa đọc được số căn" in (t or "") for t in said),
                         f"the post was read as a unit number: {said}")
        self.assertFalse(any("Em đã tạo căn khác cùng toà" in (t or "") for t in said))
        await self.post(uid, None, "mC", n=1)     # the photo of post C
        await self.fire_flush(uid)                # the collection window ends -> card of post C
        reasks = self.reasks(start)
        self.assertEqual(len(reasks), 1, f"unit question asked again once: {[m['text'] for m in self.outbox[start:]]}")
        self.assertIn("số mấy hoặc tầng mấy", reasks[0][1]["text"])
        self.assertTrue(self.ctx(uid).user_data.get("same_post_sibling"), "the typed answer still lands")


# ---------------------------------------------------------------- P4
class TestP4Onboarding2PhoneReasked(_Base):
    async def test_onboarding2_phone_reasked(self):
        uid = self.broker()                              # no phone
        db.update_broker(uid, pronoun="anh")
        self.ctx(uid).user_data["onboarding2"] = {"step": "phone"}   # bot.onboard2_pronoun_cb
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB")
        self.assertIsNotNone(self.card_index(start), "post B reached no card")
        texts = [m["text"] for m in self.outbox[start:]]
        self.assertTrue(any("Số điện thoại của anh là gì ạ?" in (t or "") for t in texts),
                        f"the phone step is asked again: {texts}")
        self.assertEqual(self.ctx(uid).user_data.get("onboarding2"), {"step": "phone"})

    async def test_onboarding2_text_post_keeps_phone_step(self):
        """bot.on_text step 0a used to pop onboarding2 silently when a post was pasted."""
        uid = self.broker()
        db.update_broker(uid, pronoun="anh")
        self.ctx(uid).user_data["onboarding2"] = {"step": "phone"}
        await self.type_text(uid, POST_B)
        self.assertEqual(self.ctx(uid).user_data.get("onboarding2"), {"step": "phone"},
                         "the phone step was dropped without a word")
        self.assertIsNone((db.get_broker(uid) or {}).get("phone"), "the post was taken as the phone")


# ---------------------------------------------------------------- P5
class TestP5PendingSurvivesRestart(_Base):
    async def test_field_question_survives_restart(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        _age_asks(uid)
        self.ctx(uid).user_data.clear()             # restart: every in-memory flag is gone
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB")
        reasks = self.reasks(start)
        self.assertEqual(len(reasks), 1, f"{[m['text'] for m in self.outbox[start:]]}")
        self.assertIn("quận/khu vực", reasks[0][1]["text"])
        self.assertTrue(any(d and d.startswith(f"editval:{listing_a}:") for _t, d in self.buttons_of(reasks[0][1])))

    async def test_onboarding_phone_survives_restart(self):
        from core.state_persistence import IntakeStatePersistence
        uid = self.broker()
        pn = bot.get_pronoun(uid)
        question, _kb = feat_intake.onboarding_phone_question(pn)
        ud = self.ctx(uid).user_data
        ud["onboarding"] = {"step": "phone"}         # bot.cmd_start, broker without a phone
        ud["pending_question"] = question
        store = IntakeStatePersistence()
        await store.update_user_data(uid, ud)
        ud.clear()                                   # restart
        ud.update((await store.get_user_data()).get(uid) or {})
        self.assertEqual(ud.get("onboarding"), {"step": "phone"}, "the phone step is lost on restart")
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB")
        texts = [m["text"] for m in self.outbox[start:]]
        self.assertEqual(sum(question in (t or "") for t in texts), 1, f"asked again once: {texts}")


# ---------------------------------------------------------------- P6
class TestP6AlbumCountsAsOnePost(_Base):
    async def test_album_counts_as_one_post(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        _age_asks(uid)
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB6", n=6)
        self.assertEqual(len(self.reasks(start)), 1, f"{[m['text'] for m in self.outbox[start:]]}")
        row = [a for a in _asks(uid) if a["ref_id"] == listing_a][0]
        self.assertIsNone(row["skipped_at"], "six photos of one album are not six posts")


# ---------------------------------------------------------------- P7
class TestP7PhotoToLatestPostIsNotNewPost(_Base):
    async def test_photo_to_latest_post_is_not_new_post(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        _age_asks(uid)
        await self.post(uid, POST_B, "mB")
        start = len(self.outbox)
        upd = MockUpdate(message=self._msg(uid, photo_ids=["late-1"]))   # loose photo, no caption
        await self._run(feat_intake.on_photo, upd, uid, "telegram")
        self.assertEqual(self.reasks(start), [], f"{[m['text'] for m in self.outbox[start:]]}")
        self.assertFalse(any(C10_HEAD in (m.get("text") or "") for m in self.outbox[start:]))
        row = [a for a in _asks(uid) if a["ref_id"] == listing_a][0]
        self.assertIsNone(row["skipped_at"])


# ---------------------------------------------------------------- P8
class TestP8NoReaskWithin60s(_Base):
    async def test_no_reask_within_60s(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB")          # straight after the question: the broker is mid-burst
        self.assertIsNotNone(self.card_index(start))
        self.assertEqual(self.reasks(start), [])
        row = [a for a in _asks(uid) if a["ref_id"] == listing_a][0]
        self.assertIsNone(row["reasked_at"])
        self.assertIsNone(row["skipped_at"])


# ---------------------------------------------------------------- extra gates of lượt 1
class TestShelvedPriceLineGone(_Base):
    async def test_new_post_during_price_question_has_no_shelved_line(self):
        uid = self.ready_broker()
        listing = self.listing(uid, status="draft", price_vnd=None)
        ctx = self.ctx(uid)
        ctx.user_data["awaiting"] = {"listing_id": listing, "field": "price_vnd", "remaining": [],
                                     "prompt_fields": ["price_vnd"]}
        await self.type_text(uid, POST_C)
        self.assertFalse(any(SHELVED in (t or "") for t in self.texts()), self.texts())


class TestPricePasteReleasedThenAskedAgain(_Base):
    """Gộp lượt 1 (điều phối 04/12): REDFIX2 cũ mong câu «vừa dán bài mới»; luật mới bỏ câu đó.
    Bài dán khi đang chờ giá phải được nhả và xử lý (có thẻ tóm tắt), rồi câu giá hỏi lại bằng C1."""
    async def test_pasted_post_during_price_question_gets_card_then_c1(self):
        uid = self.ready_broker()
        listing = self.listing(uid, status="pending_info", price_vnd=None)["id"]
        ctx = self.ctx(uid)
        await feat_intake._ask_missing(uid, uid, listing, "price_vnd", ctx, [])
        self.assertEqual((ctx.user_data.get("awaiting") or {}).get("field"), "price_vnd")
        price_q = self.outbox[-1]["text"]
        _age_asks(uid)
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB")
        card_b = self.card_index(start)
        self.assertIsNotNone(card_b, f"the pasted post is processed: {[m['text'] for m in self.outbox[start:]]}")
        self.assertFalse(any(SHELVED in (m.get("text") or "") for m in self.outbox[start:]))
        self.assertFalse(((db.get_listing(listing) or {}).get("parsed") or {}).get("price_vnd"),
                         "the post is not read as a price")
        reasks = self.reasks(start)
        self.assertEqual(len(reasks), 1, [m["text"] for m in self.outbox[start:]])
        i, m = reasks[0]
        self.assertEqual(i, card_b + 1)
        self.assertIn(price_q.splitlines()[0].split(": ", 1)[-1], m["text"], "C1 repeats the price question")
        self.assertIn(C4, [t for t, _d in self.buttons_of(m)])


class TestSkipButton(_Base):
    async def test_skip_button_closes_question_and_points_to_canxem(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        _age_asks(uid)
        start_b = start = len(self.outbox)
        await self.post(uid, POST_B, "mB")
        _i, m = self.reasks(start)[0]
        skip = [d for t, d in self.buttons_of(m) if t == C4][0]
        start = len(self.outbox)
        await self.cb(uid, skip)
        pn = bot.get_pronoun(uid)
        sent = [x for x in self.outbox[start:] if x["kind"] == "send"]
        self.assertTrue(any(x["text"] == C8.format(you=pn) for x in sent), [x["text"] for x in sent])
        conf = [x for x in sent if x["text"] == C8.format(you=pn)][0]
        self.assertIn(C7, [t for t, _d in self.buttons_of(conf)])
        row = [a for a in _asks(uid) if a["ref_id"] == listing_a][0]
        self.assertEqual(row["skip_how"], "button")
        # K3: left for later = never asked again
        _age_asks(uid)
        await self.save_card(uid, start_b)
        start = len(self.outbox)
        await self.post(uid, POST_C, "mC")
        self.assertIsNotNone(self.card_index(start))
        self.assertEqual(self.reasks(start), [])
        self.assertFalse(any(C10_HEAD in (x.get("text") or "") for x in self.outbox[start:]),
                         "a question left for later is not mentioned again")
