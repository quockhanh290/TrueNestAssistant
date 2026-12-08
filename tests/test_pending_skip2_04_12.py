"""PENDSKIP lượt 2 (Khanh 04/12): «Để sau» + Cần xem + hẹn giờ 30 phút + câu gộp.

Đặc tả: docs/spec/pending-question-skip-2026-12-04.md mục 0.1 (K1-K4 + xác nhận sau lượt 1), 3.2-4, 3.4-3.6 và
test P9-P13 (mục 4); câu chữ duyệt nguyên văn 04/12: docs/spec/pending-question-skip-copy-2026-12-04.md
(C3, C3a, C3d, C5, C7, C8, C9, C11, C12, C13, C14, C15).

Cổng của lượt:
  P9   bấm «⏭ Để sau» -> khoá BTNLOCK «✓ Để sau» + «↩ Chọn lại»; chạm ✓ -> «Đã chọn rồi»; «Chọn lại» trong 10 phút
       mở lại câu hỏi (dòng sổ hết dấu để sau); quá 10 phút -> không chọn lại được, câu vẫn ở Cần xem.
  P10  gõ «để sau» / «de sau» khi đang hỏi trường thiếu / số căn / SĐT -> như bấm nút (C8 + C7, hoặc C12).
  P11  K1: 30 phút không trả lời -> hỏi lại một lần (không cần bài mới); thêm 30 phút vẫn im -> tự để sau
       (auto_timeout), câu hỏi lại được gỡ nút và thêm dòng C11, không gửi tin mới; hẹn giờ đọc sổ trong DB nên
       khởi động lại không mất; bot đăng ký hẹn giờ.
  P12  Cần xem: mục đã để sau có nhãn C13 «Để sau lúc HH:MM», nằm đầu nhóm; nháp có dòng phụ C14 «còn hỏi: …»;
       tin trùng có câu số căn thêm C15; trang v3 vẽ nhãn.
  P13  3 câu cùng chờ -> 1 câu gộp C3 (3 dòng, nút từng bài + C5), không gửi 3 câu C1; «Để sau tất cả» -> C9;
       nút một bài mở lại câu đó (C1).
"""
import re
import time
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import bot
import db
from intake import pending_ask, review_queue
from test_flows import MockCallbackQuery, MockChat, MockMessage, MockUpdate, MockUser
from test_pending_skip_04_12 import (C1_HEAD, C4, C7, C8, POST_A, POST_B, POST_C, _age_asks, _asks, _Base)

ROOT = Path(__file__).resolve().parents[1]
# Câu đã duyệt 04/12 (tệp copy), nguyên văn.
C3_HEAD = "Còn {n} câu em hỏi trước đó chưa trả lời ạ:\n"
C3_TAIL = "\n{You} bấm vào bài để trả lời, hoặc để sau, em để ở Cần xem."
C3A = "còn hỏi "
C3D = "số căn / tầng"
C5 = "⏭ Để sau tất cả"
C9 = "Dạ, em để {n} câu này ở Cần xem rồi ạ. Lúc nào rảnh {you} mở Cần xem trả lời sau nhé."
C11 = "Em để câu này ở Cần xem ạ."
C12 = "Dạ ok {you}, để sau cũng được ạ 😊"
C13 = re.compile(r"^Để sau lúc \d\d:\d\d$")
C14_HEAD = "còn hỏi: "
C15 = "còn hỏi số căn / tầng"
LOCK_CHECK = "✓ Để sau"
LOCK_AGAIN = "↩ Chọn lại"
HALF_HOUR = 30 * 60

POST_A2 = ("Cho thuê nhà nguyên căn 3 phòng ngủ Riverside Villa, giá 25 triệu/tháng, nội thất cơ bản, "
           "liên hệ 0905123456")
POST_A3 = ("Cho thuê studio Sunrise Home mới xây, giá 6 triệu/tháng, không nội thất, liên hệ 0905123456")


class _Q(MockCallbackQuery):
    async def edit_message_reply_markup(self, reply_markup=None, **kw):
        self._outbox.append({"kind": "markup", "text": None, "markup": reply_markup, "data": self.data})


def _age(uid, column, seconds, kind=None):
    with closing(db.connect()) as conn:
        conn.execute(f"UPDATE pending_asks SET {column} = {column} - ? WHERE broker_id = ? AND {column} IS NOT NULL"
                     " AND kind = COALESCE(?, kind)", (seconds, uid, kind))
        conn.commit()


class _Base2(_Base):
    async def tap(self, uid, data, sent):
        """A callback on the very message `sent` (same message id every time: the BTNLOCK key)."""
        msg = sent.get("_msg")
        if msg is None:
            msg = MockMessage(self.outbox, MockChat(uid), MockUser(0), text=sent.get("text"))
            msg.reply_markup = sent.get("markup")
            sent["_msg"] = msg
        q = _Q(self.outbox, data, MockUser(uid), msg)
        await bot.on_callback(MockUpdate(callback_query=q), self.ctx(uid))
        await self.drain()
        return q

    def sends(self, start):
        return [m for m in self.outbox[start:] if m["kind"] == "send"]

    async def tick(self, uid, *, restart=False):
        ud = {} if restart else {uid: self.ctx(uid).user_data}
        context = SimpleNamespace(bot=self.ctx(uid).bot, application=SimpleNamespace(user_data=ud))
        await pending_ask.timer_tick(context)
        await self.drain()

    async def reask_on_a(self, uid):
        listing_a = await self.field_question_on_a(uid)
        _age_asks(uid)
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB")
        reasks = self.reasks(start)
        self.assertEqual(len(reasks), 1)
        return listing_a, reasks[0][1]

    def row_of(self, uid, ref):
        return [a for a in _asks(uid) if a["ref_id"] == str(ref)][-1]


# ---------------------------------------------------------------- P9
class TestP9SkipButtonLockAndChooseAgain(_Base2):
    async def test_skip_button_moves_to_canxem(self):
        uid = self.ready_broker()
        listing_a, m = await self.reask_on_a(uid)
        skip = [d for t, d in self.buttons_of(m) if t == C4][0]
        start = len(self.outbox)
        await self.tap(uid, skip, m)
        pn = bot.get_pronoun(uid)
        conf = [x for x in self.sends(start) if x["text"] == C8.format(you=pn)]
        self.assertEqual(len(conf), 1, [x["text"] for x in self.outbox[start:]])
        self.assertIn(C7, [t for t, _d in self.buttons_of(conf[0])])
        locked = [x for x in self.outbox[start:] if x["kind"] == "markup"]
        self.assertTrue(locked, "the reask message was not locked")
        labels = [t for t, _d in self.buttons_of(locked[-1])]
        self.assertEqual(labels[:2], [LOCK_CHECK, LOCK_AGAIN], labels)
        self.assertEqual(self.row_of(uid, listing_a)["skip_how"], "button")
        # a tap on «✓ Để sau» runs nothing: toast «Đã chọn rồi»
        check_cb = [d for t, d in self.buttons_of(locked[-1]) if t == LOCK_CHECK][0]
        start = len(self.outbox)
        q = await self.tap(uid, check_cb, m)
        self.assertIn("Đã chọn rồi", q.answered)
        self.assertEqual(self.sends(start), [])

    async def test_choose_again_reopens_the_question(self):
        uid = self.ready_broker()
        listing_a, m = await self.reask_on_a(uid)
        skip = [d for t, d in self.buttons_of(m) if t == C4][0]
        await self.tap(uid, skip, m)
        self.assertIsNotNone(self.row_of(uid, listing_a)["skipped_at"])
        start = len(self.outbox)
        await self.tap(uid, bot.CHOICE_UNLOCK_CALLBACK, m)
        back = [x for x in self.outbox[start:] if x["kind"] == "edit"]
        self.assertTrue(back, "choose again did not restore the question")
        self.assertIn(C1_HEAD, back[-1]["text"])
        self.assertIn(C4, [t for t, _d in self.buttons_of(back[-1])])
        row = self.row_of(uid, listing_a)
        self.assertIsNone(row["skipped_at"], "choose again must take the question out of Cần xem")
        self.assertIsNone(row["closed_at"])
        self.assertNotIn(listing_a, review_queue_skipped(uid))

    async def test_choose_again_after_10_minutes_refused(self):
        uid = self.ready_broker()
        listing_a, m = await self.reask_on_a(uid)
        skip = [d for t, d in self.buttons_of(m) if t == C4][0]
        await self.tap(uid, skip, m)
        with closing(db.connect()) as conn:
            conn.execute("UPDATE choice_locks SET locked_at = locked_at - 700")
            conn.commit()
        q = await self.tap(uid, bot.CHOICE_UNLOCK_CALLBACK, m)
        self.assertTrue(any("10 phút" in (a or "") for a in q.answered), q.answered)
        self.assertIsNotNone(self.row_of(uid, listing_a)["skipped_at"])


def review_queue_skipped(uid):
    return [str(i["id"]) for i in review_queue.list_items(uid) if i.get("skipped_at")]


# ---------------------------------------------------------------- P10
class TestP10SkipWord(_Base2):
    async def test_skip_word_on_typed_field_step(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        self.assertTrue(self.ctx(uid).user_data.get("awaiting"))
        start = len(self.outbox)
        await self.type_text(uid, "để sau")
        pn = bot.get_pronoun(uid)
        conf = [x for x in self.outbox[start:] if x["text"] == C8.format(you=pn)]
        self.assertEqual(len(conf), 1, [x["text"] for x in self.outbox[start:]])
        self.assertIn(C7, [t for t, _d in self.buttons_of(conf[0])])
        self.assertEqual(self.row_of(uid, listing_a)["skip_how"], "button")
        self.assertFalse(self.ctx(uid).user_data.get("awaiting"), "the typed step is closed")
        self.assertIn(listing_a, review_queue_skipped(uid))

    async def test_skip_word_without_accent_after_reask(self):
        uid = self.ready_broker()
        listing_a, _m = await self.reask_on_a(uid)
        start = len(self.outbox)
        await self.type_text(uid, "De sau")
        pn = bot.get_pronoun(uid)
        self.assertTrue(any(x["text"] == C8.format(you=pn) for x in self.outbox[start:]),
                        [x["text"] for x in self.outbox[start:]])
        self.assertIsNotNone(self.row_of(uid, listing_a)["skipped_at"])

    async def test_skip_word_on_sibling_question_and_c15(self):
        uid = self.ready_broker()
        await self.post(uid, POST_B, "mB1")
        await self.save_card(uid, 0)
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB2")
        sib = [d for m in self.outbox[start:] for _t, d in self.buttons_of(m) if d and d.startswith("dup:sibling")]
        self.assertTrue(sib)
        await self.cb(uid, sib[0])
        token = self.ctx(uid).user_data["same_post_sibling"]["token"]
        start = len(self.outbox)
        await self.type_text(uid, "để sau")
        pn = bot.get_pronoun(uid)
        self.assertTrue(any(x["text"] == C8.format(you=pn) for x in self.outbox[start:]),
                        [x["text"] for x in self.outbox[start:]])
        self.assertFalse(self.ctx(uid).user_data.get("same_post_sibling"))
        self.assertFalse(any("Em chưa đọc được số căn" in (x["text"] or "") for x in self.outbox[start:]))
        items = [i for i in review_queue.list_items(uid) if str(i["id"]) == token]
        self.assertTrue(items, "the held post is in Cần xem")
        self.assertIn(C15, items[0]["sub"])
        self.assertRegex(items[0]["skipped_label"], C13)

    async def test_skip_word_on_onboarding_phone(self):
        uid = self.broker()
        db.update_broker(uid, pronoun="anh")
        self.ctx(uid).user_data["onboarding2"] = {"step": "phone"}
        start = len(self.outbox)
        await self.type_text(uid, "để sau")
        self.assertTrue(any(x["text"] == C12.format(you="anh") for x in self.outbox[start:]),
                        [x["text"] for x in self.outbox[start:]])
        self.assertFalse(self.ctx(uid).user_data.get("onboarding2"))
        self.assertEqual([a["skip_how"] for a in _asks(uid) if a["kind"] == "onboarding"], ["button"])

    async def test_skip_word_without_open_question_is_plain_text(self):
        uid = self.ready_broker()
        start = len(self.outbox)
        await self.type_text(uid, "để sau")
        self.assertFalse(any(x["text"] in (C8.format(you=bot.get_pronoun(uid)),) for x in self.outbox[start:]))
        self.assertEqual(_asks(uid), [])


# ---------------------------------------------------------------- P11
class TestP11Timer30Min(_Base2):
    async def test_reask_after_30_min_then_auto_timeout(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        _age(uid, "asked_at", HALF_HOUR - 120)
        start = len(self.outbox)
        await self.tick(uid)
        self.assertEqual(self.sends(start), [], "nothing before 30 minutes")
        _age(uid, "asked_at", 180)
        await self.tick(uid)
        sent = self.sends(start)
        self.assertEqual(len(sent), 1, [x["text"] for x in sent])
        self.assertTrue(sent[0]["text"].startswith(C1_HEAD), sent[0]["text"])
        self.assertIn(C4, [t for t, _d in self.buttons_of(sent[0])])
        self.assertIsNotNone(self.row_of(uid, listing_a)["reasked_at"])
        # asked again once only
        await self.tick(uid)
        self.assertEqual(len(self.sends(start)), 1)
        # 30 more minutes of silence -> left for later, no new message, the reask gets the C11 line
        _age(uid, "reasked_at", HALF_HOUR + 60)
        n_edits = len(self.ctx(uid).bot.edits)
        start = len(self.outbox)
        await self.tick(uid, restart=True)
        self.assertEqual(self.sends(start), [], "auto timeout sends nothing new")
        row = self.row_of(uid, listing_a)
        self.assertEqual(row["skip_how"], "auto_timeout")
        edits = self.ctx(uid).bot.edits[n_edits:]
        self.assertEqual(len(edits), 1, edits)
        self.assertTrue(edits[0][0].startswith(sent[0]["text"]), edits[0][0])
        self.assertTrue(edits[0][0].endswith(C11), edits[0][0])
        self.assertIn(listing_a, review_queue_skipped(uid))

    async def test_timer_reask_survives_restart(self):
        uid = self.ready_broker()
        listing_a = await self.field_question_on_a(uid)
        self.ctx(uid).user_data.clear()
        _age(uid, "asked_at", HALF_HOUR + 60)
        start = len(self.outbox)
        await self.tick(uid, restart=True)
        sent = self.sends(start)
        self.assertEqual(len(sent), 1, [x["text"] for x in sent])
        self.assertTrue(any(d and d.startswith(f"editval:{listing_a}:") for _t, d in self.buttons_of(sent[0])))

    async def test_state_question_timer(self):
        """Onboarding SĐT: hỏi lại bằng câu dẫn GATEFIX (C2) sau 30 phút; 30 phút nữa thì gỡ nút, im (xác nhận (2))."""
        uid = self.broker()
        db.update_broker(uid, pronoun="anh")
        self.ctx(uid).user_data["onboarding2"] = {"step": "phone"}
        await self.tick(uid)                      # the timer sees the open question
        start = len(self.outbox)
        await self.tick(uid)
        self.assertEqual(self.sends(start), [])
        _age(uid, "asked_at", HALF_HOUR + 60)
        await self.tick(uid)
        sent = self.sends(start)
        self.assertEqual(len(sent), 1, [x["text"] for x in sent])
        self.assertIn("Số điện thoại", sent[0]["text"])
        _age(uid, "reasked_at", HALF_HOUR + 60)
        start = len(self.outbox)
        await self.tick(uid)
        self.assertEqual(self.sends(start), [])
        self.assertEqual([a["skip_how"] for a in _asks(uid)], ["auto_timeout"])
        self.assertFalse(self.ctx(uid).user_data.get("onboarding2"), "K3: never asked again")
        self.assertFalse(any(C11 in (e[0] or "") for e in self.ctx(uid).bot.edits),
                         "a question not tied to a home does not go to Cần xem")

    def test_timer_job_registered(self):
        app = MagicMock()
        bot.register_jobs(app)
        names = [c.kwargs.get("name") for c in app.job_queue.run_repeating.call_args_list]
        self.assertIn("pending_ask_timer", names)


# ---------------------------------------------------------------- P12
class TestP12CanxemLabel(_Base2):
    async def test_canxem_shows_skipped_label(self):
        uid = self.ready_broker()
        listing_a, m = await self.reask_on_a(uid)
        skip = [d for t, d in self.buttons_of(m) if t == C4][0]
        await self.tap(uid, skip, m)
        items = review_queue.list_items(uid)
        mine = [i for i in items if str(i["id"]) == listing_a]
        self.assertEqual(len(mine), 1)
        item = mine[0]
        self.assertRegex(item["skipped_label"], C13)
        self.assertTrue(item["sub"].startswith(C14_HEAD), item["sub"])
        self.assertIn("quận", item["sub"])
        same_group = [i for i in items if i["group"] == item["group"]]
        self.assertGreaterEqual(len(same_group), 2, "post B is a newer item of the same group")
        self.assertEqual(str(same_group[0]["id"]), listing_a, "the item left for later is first in its group")
        others = [i for i in items if str(i["id"]) != listing_a]
        self.assertFalse(any(i.get("skipped_label") for i in others))

    def test_v3_page_draws_the_label(self):
        js = (ROOT / "webapp/static/v3/pages-canxem.js").read_text(encoding="utf-8")
        self.assertIn("skipped_label", js)
        # Khanh 04/12 (popup lượt 2): dòng đầu trang chỉ «{n} mục bot đang giữ», bỏ «mới nhất trên cùng»
        # BROKER-EN: chuỗi nay đi qua TN('{n} mục bot đang giữ', n); chữ Việt hiện ra vẫn «{n} mục bot đang giữ»
        self.assertIn("{n} mục bot đang giữ'", js)
        self.assertRegex(js, r"cx-sum\">' \+ esc\(TN\('\{n\} mục bot đang giữ'")
        self.assertNotIn("mới nhất trên cùng", js)
        css = (ROOT / "webapp/static/v3/v3.css").read_text(encoding="utf-8")
        rule = re.search(r"\.cx-later\{[^}]*\}", css)
        self.assertTrue(rule, "no .cx-later rule")
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,6}", rule.group(0)), "colours only through tokens")


# ---------------------------------------------------------------- P13
class TestP13GroupedReask(_Base2):
    async def _three_open(self, uid):
        ids = []
        for post, mg in ((POST_A, "mA1"), (POST_A2, "mA2"), (POST_A3, "mA3")):
            start = len(self.outbox)
            await self.post(uid, post, mg)
            ids.append(await self.save_card(uid, start))
        open_fields = [a for a in _asks(uid) if a["kind"] == "field" and a["closed_at"] is None]
        self.assertEqual(sorted(a["ref_id"] for a in open_fields), sorted(ids),
                         f"three open field questions: {[(a['ref_id'], a['question_text'][:30]) for a in _asks(uid)]}")
        self.assertEqual(self.reasks(0), [], "posts sent within 60 s are not asked again")
        _age_asks(uid)
        return ids

    async def test_multi_pending_one_grouped_reask(self):
        uid = self.ready_broker()
        ids = await self._three_open(uid)
        start = len(self.outbox)
        await self.post(uid, POST_C, "mC")
        self.assertIsNotNone(self.card_index(start))
        self.assertEqual(self.reasks(start), [], "no single C1 when several questions wait")
        pn = bot.get_pronoun(uid)
        head = C3_HEAD.format(n=3)
        grouped = [x for x in self.outbox[start:] if (x["text"] or "").startswith(head)]
        self.assertEqual(len(grouped), 1, [x["text"] for x in self.outbox[start:]])
        g = grouped[0]
        self.assertTrue(g["text"].endswith(C3_TAIL.format(You=pn.capitalize())), g["text"])
        lines = [ln for ln in g["text"].split("\n") if ln.startswith("• «")]
        self.assertEqual(len(lines), 3, g["text"])
        self.assertTrue(all("»: " + C3A in ln for ln in lines), lines)
        buttons = self.buttons_of(g)
        self.assertEqual([t for t, _d in buttons][-1], C5)
        opens = [d for _t, d in buttons if d and d.startswith("pask:open:")]
        self.assertEqual(len(opens), 3)
        self.assertTrue(all(a["reasked_at"] for a in _asks(uid) if a["ref_id"] in ids))
        # one post's button opens that question (C1, answer buttons, «Để sau»)
        start = len(self.outbox)
        await self.cb(uid, opens[0])
        one = self.reasks(start)
        self.assertEqual(len(one), 1)
        self.assertIn(C4, [t for t, _d in self.buttons_of(one[0][1])])
        # «Để sau tất cả» -> C9 + C7, every row left for later
        all_cb = [d for t, d in buttons if t == C5][0]
        start = len(self.outbox)
        await self.tap(uid, all_cb, g)
        conf = [x for x in self.sends(start) if x["text"] == C9.format(n=3, you=pn)]
        self.assertEqual(len(conf), 1, [x["text"] for x in self.outbox[start:]])
        self.assertIn(C7, [t for t, _d in self.buttons_of(conf[0])])
        self.assertEqual(sorted(a["skip_how"] for a in _asks(uid) if a["ref_id"] in ids), ["button"] * 3)
        locked = [x for x in self.outbox[start:] if x["kind"] == "markup"]
        self.assertEqual([t for t, _d in self.buttons_of(locked[-1])][:2], [LOCK_CHECK, LOCK_AGAIN])
