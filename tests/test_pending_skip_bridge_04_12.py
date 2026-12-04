"""PENDSKIP lượt 3 — cầu Zalo / WhatsApp (Khanh 04/12): test chấp nhận P14–P17.

Đặc tả: docs/spec/pending-question-skip-2026-12-04.md mục 3.4, 3.7 (dòng DUPQNUM), mục 4 «Lượt 3 — cầu» và
mục 6 (thiết kế D1–D6, hợp đồng của tệp này). Câu chữ: docs/spec/pending-question-skip-copy-2026-12-04.md
(C1, C6, C8; chép tay nguyên văn bên dưới).

Đường chạy: luồng thật của bot (LinhFlowTest: feat_intake.on_photo / bot.on_text / bot.on_callback, bot giả
ghi outbox) + mọi tin bot gửi đi qua RelayRequest THẬT (intake.bridge_relay) như trên máy chủ, nên hàng
`bridge_relay_out` (chữ, số, quote_ref) là đúng hàng cầu sẽ gửi sang Zalo/WA. Tin môi giới gõ trên Zalo/WA đi
qua bridge_save.answer_to_bot thật; câu trả lời xếp hàng (bridge_answer) được chạy lại vào bot như
feat_bridge.handle_bridge_answer (callback id «bridge:<kênh>:…», cập nhật gắn kênh). Bài gốc đi vào bot được ghi
`bridge_source` (src_ref «src-<album>-<i>») như feat_bridge._post_original.

  P14  câu hỏi lại qua cầu trích bài CŨ: quote_ref = quote_ref của tin cầu mà câu hỏi lại trả lời vào (D2),
       không bao giờ là src_ref của bài mới. Trường thiếu (Zalo + WA) và câu số căn (sibling, Zalo).
  P15  số nối tiếp trong một đợt hiển thị (D1, D3): thẻ mới 1..k, câu hỏi lại k+1.., «Để sau» (C6) là số cuối;
       gõ số không trích dẫn (D4) chọn đúng tin. Hồi quy: hai thẻ không liên quan vẫn đánh lại từ 1.
  P16  «Để sau» bằng số và bằng chữ (D5): hàng relay đã trả lời, sổ skip_how='button', C8 về đúng kênh;
       2 câu hỏi lại mở cùng lúc thì chữ «để sau» không bị đổi thành callback.
  P17  album 6 ảnh + chữ qua Zalo khi đang chờ = 1 bài: đúng 1 câu hỏi lại C1 (D6). Viết bằng python, không
       node: lớp node (zalo_bridge/core.js) chỉ gom album và chuyển cho bot (feat_bridge._post_original ->
       on_photo từng ảnh, cùng media_group_id); việc đếm «một bài» và gửi câu hỏi lại nằm hết ở python, nên test
       node không kiểm thêm điều gì. Đường python dưới đây đi đúng các bước on_photo + relay đó.

Chạy: python -m pytest tests/test_pending_skip_bridge_04_12.py --timeout=120 -q
"""
import json
import time
from contextlib import closing
from itertools import count
from unittest.mock import patch

import bot
import db
import bridge_save
from core import confirm_channel as cc
from db import bridge as B
from db import whatsapp as wam
from db import zalo as zdb
from intake import bridge_relay, feat_intake
from test_flows import MockBot, MockCallbackQuery, MockChat, MockMessage, MockUpdate, MockUser
from test_pending_skip_04_12 import C1_HEAD, POST_A, POST_B, POST_C, _age_asks, _asks, _Base

# Câu đã duyệt 04/12 (tệp copy), chép tay nguyên văn.
C6_LABEL = "Để sau (em để ở Cần xem)"            # C6 «{n}. Để sau (em để ở Cần xem)» bỏ phần số (D1)
C8 = "Dạ, em để câu này ở Cần xem rồi ạ. Lúc nào rảnh {you} mở Cần xem trả lời sau nhé."
SKIP_WORDS = ("để sau", "de sau", "bỏ qua", "skip")   # spec 3.4 / D5
OLD = 300          # giây: câu hỏi cũ và tin cầu của nó ra đời trước «đợt hiển thị» 120 giây (D3)
_ids = count(1)


# ---------------------------------------------------------------- RelayRequest thật quanh bot giả
class _Deleg:
    """Mạng giả: trả message_id của tin bot giả vừa ghi, để hàng relay khớp outbox."""
    read_timeout = 5

    def __init__(self):
        self.next_mid = None

    async def initialize(self):
        pass

    async def shutdown(self):
        pass

    async def do_request(self, url, method, request_data=None, **kw):
        mid = self.next_mid or ((request_data.parameters.get("message_id") if request_data else None))
        return 200, json.dumps({"ok": True, "result": {"message_id": mid}}).encode()


def _rd(params):
    from telegram.request import RequestData
    from telegram.request._requestparameter import RequestParameter
    return RequestData([RequestParameter.from_input(k, v) for k, v in params.items() if v is not None])


class _RelayBot(MockBot):
    """Bot giả của LinhFlowTest + RelayRequest thật: mỗi sendMessage cũng qua bridge_relay như bot thật."""

    def __init__(self, outbox):
        super().__init__(outbox)
        self._deleg = _Deleg()
        self._rr = bridge_relay.RelayRequest(self._deleg)

    async def send_message(self, chat_id, text, reply_markup=None, parse_mode=None, reply_to_message_id=None,
                           allow_sending_without_reply=None, **kwargs):
        msg = await super().send_message(chat_id, text, reply_markup=reply_markup, parse_mode=parse_mode,
                                         reply_to_message_id=reply_to_message_id,
                                         allow_sending_without_reply=allow_sending_without_reply, **kwargs)
        self._outbox[-1]["mid"] = msg.message_id
        if reply_to_message_id is None and kwargs.get("reply_parameters") is not None:
            rp = kwargs["reply_parameters"]
            reply_to_message_id = getattr(rp, "message_id", None) or (rp.get("message_id") if isinstance(rp, dict)
                                                                       else None)
        markup = reply_markup.to_dict() if hasattr(reply_markup, "to_dict") else reply_markup
        self._deleg.next_mid = msg.message_id
        await self._rr.do_request("https://api.telegram.org/bot1:x/sendMessage", "POST", request_data=_rd(
            {"chat_id": chat_id, "text": text, "reply_markup": markup, "reply_to_message_id": reply_to_message_id}))
        self._deleg.next_mid = None
        return msg

    async def edit_message_reply_markup(self, chat_id=None, message_id=None, reply_markup=None, **kwargs):
        """settle_question / BTNLOCK đổi nút: bot thật gọi editMessageReplyMarkup, cũng qua relay."""
        self._outbox.append({"kind": "markup", "text": None, "markup": reply_markup, "chat_id": chat_id,
                             "mid": message_id})
        markup = reply_markup.to_dict() if hasattr(reply_markup, "to_dict") else reply_markup
        await self._rr.do_request("https://api.telegram.org/bot1:x/editMessageReplyMarkup", "POST", request_data=_rd(
            {"chat_id": chat_id, "message_id": message_id, "reply_markup": markup or {"inline_keyboard": []}}))
        return True


class _Q(MockCallbackQuery):
    def __init__(self, *a, qid="cbq1", **kw):
        super().__init__(*a, **kw)
        self.id = qid

    relay_bot = None

    async def edit_message_reply_markup(self, reply_markup=None, **kw):
        self._outbox.append({"kind": "markup", "text": None, "markup": reply_markup, "data": self.data})

    async def edit_message_text(self, text, reply_markup=None, parse_mode=None, **kwargs):
        """Bot thật: CallbackQuery.edit_message_text = editMessageText của chính tin đó, cũng qua relay."""
        self._outbox.append({"kind": "edit", "text": text, "markup": reply_markup, "data": self.data,
                             "mid": self.message.message_id})
        if self.relay_bot is not None:
            markup = reply_markup.to_dict() if hasattr(reply_markup, "to_dict") else reply_markup
            await self.relay_bot._rr.do_request(
                "https://api.telegram.org/bot1:x/editMessageText", "POST", request_data=_rd(
                    {"chat_id": self.message.chat.id, "message_id": self.message.message_id, "text": text,
                     "reply_markup": markup}))


def _relays(uid, channel="zalo"):
    with closing(db.connect()) as conn:
        conn.row_factory = __import__("sqlite3").Row
        rows = [dict(r) for r in conn.execute(
            "SELECT * FROM bridge_relay_out WHERE broker_id=? AND channel=? ORDER BY id", (uid, channel))]
    for r in rows:
        r["options"] = json.loads(r.get("options_json") or "[]")
    return rows


def _bridge_answers():
    with closing(db.connect()) as conn:
        return [json.loads(r[0]) for r in conn.execute(
            "SELECT payload FROM outbox_notifications WHERE ntype='bridge_answer' ORDER BY id")]


def _age_relays(uid, seconds=OLD):
    with closing(db.connect()) as conn:
        conn.execute("UPDATE bridge_relay_out SET created_at = created_at - ? WHERE broker_id = ?", (seconds, uid))
        conn.execute("UPDATE bridge_source SET created_at = created_at - ? WHERE broker_id = ?", (seconds, uid))
        conn.commit()


def _age_all_asks(uid, seconds=OLD):
    with closing(db.connect()) as conn:
        conn.execute("UPDATE pending_asks SET asked_at = asked_at - ? WHERE broker_id = ?", (seconds, uid))
        conn.commit()


class _BridgeBase(_Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        zdb.init_zalo_tables()
        wam.init_whatsapp_tables()
        test = self

        async def reply_text(msg, text, reply_markup=None, parse_mode=None, **kw):
            # Bot thật: Message.reply_text = bot.send_message cùng chat -> cũng qua relay như mọi tin.
            quote = {k: v for k, v in kw.items() if k in ("reply_to_message_id", "allow_sending_without_reply")}
            return await test.ctx(msg.chat.id).bot.send_message(
                msg.chat.id, text, reply_markup=reply_markup, parse_mode=parse_mode, **quote)

        self._p_reply = patch.object(MockMessage, "reply_text", reply_text)
        self._p_reply.start()

    async def asyncTearDown(self):
        self._p_reply.stop()
        await super().asyncTearDown()

    def ctx(self, uid):
        fresh = uid not in self._ctxs
        c = super().ctx(uid)
        if fresh:
            c.bot = _RelayBot(self.outbox)
        return c

    def bridge_broker(self, channels=("zalo", "whatsapp")):
        uid = self.ready_broker()
        db.update_broker(uid, pronoun="anh")
        for ch in channels:
            B.open_session(uid, ch)
        return uid

    async def post(self, uid, caption, mg_id, channel="zalo", n=2):
        """Bài qua cầu: album n ảnh, chữ ở ảnh đầu; mỗi tin gốc có bridge_source như feat_bridge._post_original."""
        for i in range(n):
            msg = self._msg(uid, photo_ids=[f"{mg_id}-{i}"], caption=caption if i == 0 else None,
                            media_group_id=mg_id, **self._fwd(channel))
            if channel != "telegram":
                B.add_source(uid, channel, msg.message_id, f"src-{mg_id}-{i}")
            await self._run(feat_intake.on_photo, MockUpdate(message=msg), uid, channel)

    async def bridge_tap(self, uid, channel, data, tg_message_id):
        """Một callback đến từ cầu, như feat_bridge.handle_bridge_answer dựng (id «bridge:<kênh>:…»)."""
        msg = MockMessage(self.outbox, MockChat(uid), MockUser(0), text="")
        msg.message_id = int(tg_message_id or 0)
        q = _Q(self.outbox, data, MockUser(uid), msg, qid=f"bridge:{channel}:{next(_ids)}")
        q.relay_bot = self.ctx(uid).bot
        upd = MockUpdate(callback_query=q)
        upd.update_id = 900000 + next(_ids)
        cc.note_update(upd.update_id, channel)
        await cc.scope_update(upd, self.ctx(uid))
        await bot.on_callback(upd, self.ctx(uid))
        await self.drain()
        return q

    async def bridge_type(self, uid, text, channel="zalo", quote_ids=None, run=True):
        """Môi giới gõ trên Zalo/WA: answer_to_bot thật, rồi câu trả lời xếp hàng chạy vào bot."""
        before = len(_bridge_answers())
        out = bridge_save.answer_to_bot(uid, text, channel, quote_ids=quote_ids)
        queued = _bridge_answers()[before:]
        payload = queued[-1] if queued else None
        if run and payload:
            if payload["kind"] == "callback":
                await self.bridge_tap(uid, channel, payload["data"], payload.get("tg_message_id"))
            else:
                msg = self._msg(uid, text=payload["text"])
                upd = MockUpdate(message=msg)
                await self._run(bot.on_text, upd, uid, channel)
        return out, payload

    async def save_card_via(self, uid, channel, start):
        i = self.card_index(start)
        self.assertIsNotNone(i, f"no summary card: {[m['text'] for m in self.outbox[start:]]}")
        m = self.outbox[i]
        save = [d for _t, d in self.buttons_of(m) if d and d.startswith("cfm:save:")]
        self.assertTrue(save, "card has no save button")
        await self.bridge_tap(uid, channel, save[0], m["mid"])
        return save[0].split("cfm:save:", 1)[1]

    async def field_question_via(self, uid, channel):
        """Bài A qua cầu -> lưu (gõ số trên cầu) -> bot hỏi quận + phòng tắm. Trả về (id căn A, mid thẻ A)."""
        start = len(self.outbox)
        await self.post(uid, POST_A, "mA", channel)
        card_a = self.card_index(start)
        n = len(self.outbox)
        listing_a = await self.save_card_via(uid, channel, start)
        asked = [m for m in self.outbox[n:] if "quận/khu vực" in (m.get("text") or "")]
        self.assertEqual(len(asked), 1, f"field question for A not asked: {[m['text'] for m in self.outbox[n:]]}")
        return listing_a, self.outbox[card_a]["mid"]

    async def reask_scene(self, channel="zalo"):
        """Câu trường thiếu của A chờ đủ lâu, rồi bài B qua cầu -> thẻ B + câu hỏi lại về A.
        Trả về dict: uid, listing_a, card_a_mid, card_b (outbox), reask (outbox), relay rows của chúng."""
        uid = self.bridge_broker()
        listing_a, card_a_mid = await self.field_question_via(uid, channel)
        _age_all_asks(uid)
        _age_relays(uid)
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB", channel)
        card_b = self.card_index(start)
        self.assertIsNotNone(card_b, f"no card for B: {[m['text'] for m in self.outbox[start:]]}")
        reasks = self.reasks(start)
        self.assertEqual(len(reasks), 1, f"exactly one reask: {[m['text'] for m in self.outbox[start:]]}")
        rows = _relays(uid, channel)
        by_mid = {}
        for r in rows:
            by_mid[r["tg_message_id"]] = r          # newest version of each message
        card_b_row = by_mid.get(self.outbox[card_b]["mid"])
        reask_row = by_mid.get(reasks[0][1]["mid"])
        self.assertIsNotNone(card_b_row, "card B was not relayed to the bridge")
        self.assertIsNotNone(reask_row, "the reask was not relayed to the bridge")
        card_a_row = by_mid.get(card_a_mid)
        return {"uid": uid, "listing_a": listing_a, "card_a_row": card_a_row, "card_b": self.outbox[card_b],
                "card_b_row": card_b_row, "reask": reasks[0][1], "reask_row": reask_row, "channel": channel}

    def skip_option(self, row):
        skip = [o for o in row["options"] if str(o.get("data") or "").startswith("pask:skip:")]
        self.assertEqual(len(skip), 1, f"D1: the reask has no typed «Để sau» choice over the bridge; "
                                       f"options={[(o['n'], o['label'], o['data']) for o in row['options']]}")
        return skip[0]


# ---------------------------------------------------------------- P14
class TestP14BridgeReaskQuotesOriginalPost(_BridgeBase):
    async def _p14_field(self, channel):
        s = await self.reask_scene(channel)
        reask, card_a = s["reask_row"], s["card_a_row"]
        self.assertIsNotNone(card_a, "card A was not relayed")
        self.assertTrue(str(card_a["quote_ref"] or "").startswith("src-mA-"),
                        f"card A quotes post A on the bridge: {card_a['quote_ref']!r}")
        self.assertFalse(str(reask["quote_ref"] or "").startswith("src-mB-"),
                         f"the reask quotes the NEW post B: {reask['quote_ref']!r}")
        self.assertEqual(reask["quote_ref"], card_a["quote_ref"], "D2: the reask quotes old post A")

    async def test_bridge_reask_quotes_original_post_zalo(self):
        await self._p14_field("zalo")

    async def test_bridge_reask_quotes_original_post_whatsapp(self):
        await self._p14_field("whatsapp")

    async def test_bridge_reask_quotes_original_post_sibling_zalo(self):
        """Câu số căn (sibling) hiện gửi kind `card` nên lùi về latest_source = bài mới (mục 6, đã xác minh)."""
        uid = self.bridge_broker()
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB1")
        await self.save_card_via(uid, "zalo", start)
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB2")
        dup = [(m, d) for m in self.outbox[start:] for _t, d in self.buttons_of(m) if d and d.startswith("dup:")]
        sib = [(m, d) for m, d in dup if d.startswith("dup:sibling")]
        self.assertTrue(sib, f"no 'other unit' button: {[d for _m, d in dup]}")
        dup_msg, sib_data = sib[0]
        n = len(self.outbox)
        await self.bridge_tap(uid, "zalo", sib_data, dup_msg["mid"])
        unit_q = [m for m in self.outbox[n:] if "số mấy hoặc tầng mấy" in (m.get("text") or "")]
        self.assertTrue(unit_q, f"unit/floor question not asked: {[m['text'] for m in self.outbox[n:]]}")
        unit_rows = [r for r in _relays(uid) if r["tg_message_id"] == unit_q[-1]["mid"]]
        self.assertTrue(unit_rows, "the unit/floor question was not relayed to Zalo")
        unit_quote = unit_rows[-1]["quote_ref"]
        self.assertTrue(str(unit_quote or "").startswith("src-mB2-"),
                        f"the unit/floor question quotes post B2 on Zalo: {unit_quote!r}")
        _age_asks(uid, OLD, kind="sibling")    # chỉ câu số căn đủ tuổi hỏi lại (như P3); câu thiếu của B1 thì chưa
        _age_relays(uid)
        start = len(self.outbox)
        await self.post(uid, POST_C, "mC")
        reasks = self.reasks(start)
        self.assertEqual(len(reasks), 1, f"unit question asked again once: {[m['text'] for m in self.outbox[start:]]}")
        self.assertIn("số mấy hoặc tầng mấy", reasks[0][1]["text"])
        rows = [r for r in _relays(uid) if r["tg_message_id"] == reasks[0][1]["mid"]]
        self.assertTrue(rows, "the sibling reask was not relayed to Zalo")
        quote = rows[-1]["quote_ref"]
        self.assertFalse(str(quote or "").startswith("src-mC-"),
                         f"D2: the sibling reask quotes the NEW post C ({quote!r}), not the old one")
        self.assertEqual(quote, unit_quote, "D2: quote_ref = quote_ref of the relay the reask answers")


# ---------------------------------------------------------------- P15
class TestP15BridgeNumbersUniqueAcrossCardAndReask(_BridgeBase):
    def numbers(self, s):
        card_n = [o["n"] for o in s["card_b_row"]["options"]]
        reask_n = [o["n"] for o in s["reask_row"]["options"]]
        return card_n, reask_n

    async def test_bridge_numbers_unique_across_card_and_reask(self):
        s = await self.reask_scene()
        card_n, reask_n = self.numbers(s)
        k = len(card_n)
        self.assertGreaterEqual(k, 1, "card B has numbered choices")
        self.assertEqual(card_n, list(range(1, k + 1)), "card B numbers from 1")
        self.assertEqual(reask_n, list(range(k + 1, k + 1 + len(reask_n))),
                         f"D3: the reask numbers continue after card B (1..{k}); got {reask_n}")
        skip = self.skip_option(s["reask_row"])
        self.assertEqual(skip["n"], max(reask_n), "D1: «Để sau» is the last number")
        self.assertEqual(skip["label"], C6_LABEL)
        self.assertIn(f"{C6_LABEL}", s["reask_row"]["text"])

    async def test_bridge_unquoted_card_number_picks_new_card(self):
        s = await self.reask_scene()
        first = s["card_b_row"]["options"][0]
        out, payload = await self.bridge_type(s["uid"], str(first["n"]), run=False)
        self.assertTrue(out.get("ok"), out)
        self.assertEqual((payload or {}).get("data"), first["data"],
                         f"D4: typed {first['n']} (no quote) must pick card B's choice {first['data']!r}; "
                         f"got {payload!r} / {out!r}")

    async def test_bridge_unquoted_reask_number_picks_reask(self):
        s = await self.reask_scene()
        k = len(s["card_b_row"]["options"])
        answer = [o for o in s["reask_row"]["options"] if not str(o["data"]).startswith("pask:")][0]
        self.assertEqual(answer["n"], k + 1, f"D3: first reask choice is number {k + 1}; got {answer['n']}")
        out, payload = await self.bridge_type(s["uid"], str(answer["n"]), run=False)
        self.assertEqual((payload or {}).get("data"), answer["data"], f"{out!r} / {payload!r}")
        self.assertTrue(answer["data"].startswith(f"editval:{s['listing_a']}:"), answer)

    async def test_bridge_unquoted_last_number_skips(self):
        s = await self.reask_scene()
        skip = self.skip_option(s["reask_row"])
        out, payload = await self.bridge_type(s["uid"], str(skip["n"]), run=False)
        self.assertTrue(str((payload or {}).get("data") or "").startswith("pask:skip:"), f"{out!r} / {payload!r}")


def test_unrelated_cards_without_reask_keep_old_numbering(tmp_path, monkeypatch):
    """Hồi quy DUPQNUM/F1: hai thẻ không liên quan, không có câu hỏi lại -> số đánh lại từ 1; gõ số không có
    trong tin mới nhất -> nhắc trích dẫn như cũ."""
    from test_bridgefix_25_11 import UID, _call, _cb, _relay, _rows  # noqa: F401
    from core import config
    path = str(tmp_path / "pendskip_bridge.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "pendskip_br", "Anh Pend")
    db.update_broker(UID, pronoun="anh", phone="0905123456")
    B.open_session(UID, "zalo")
    rr, _ = _relay()
    for key in ("aaaaaaaaaaaa", "bbbbbbbbbbbb"):
        _call(rr, "sendMessage", {"chat_id": UID, "text": f"Em tóm tắt lại tin {key}", "reply_markup": {
            "inline_keyboard": [[_cb("✅ Đúng rồi, lưu tin", f"cfm:save:tg:{key}")],
                                [_cb("🔄 Cập nhật tất cả", f"dup:update:tok{key}:l:old")]]}}, kind="card")
    first, second = _rows()[-2:]
    assert [o["n"] for o in first["options"]] == [1, 2]
    assert [o["n"] for o in second["options"]] == [1, 2], "unrelated card numbers restart at 1"
    out = bridge_save.answer_to_bot(UID, "1", "zalo")
    assert out["ok"] and out["kind"] == "callback"
    assert _bridge_answers()[-1]["data"] == "cfm:save:tg:bbbbbbbbbbbb", "typed 1 = newest message, as before"
    out = bridge_save.answer_to_bot(UID, "3", "zalo")
    assert out.get("kind") != "callback", f"a number in no open message is not a choice: {out!r}"


# ---------------------------------------------------------------- P16
class TestP16BridgeSkipNumberAndWord(_BridgeBase):
    def assert_skipped(self, s, channel):
        uid = s["uid"]
        row = [a for a in _asks(uid) if a["ref_id"] == s["listing_a"]][-1]
        self.assertEqual(row["skip_how"], "button", f"the question is left for later in the book: {row}")
        relay = [r for r in _relays(uid, channel) if r["id"] == s["reask_row"]["id"]][0]
        self.assertIsNotNone(relay["answered_at"], "BTNLOCK (bridge): the reask relay row is marked answered")
        c8 = C8.format(you=bot.get_pronoun(uid))
        other = "whatsapp" if channel == "zalo" else "zalo"
        self.assertTrue(any(c8 in (r["text"] or "") for r in _relays(uid, channel)),
                        f"C8 goes back to {channel}: {[r['text'][:60] for r in _relays(uid, channel)][-4:]}")
        self.assertFalse(any(c8 in (r["text"] or "") for r in _relays(uid, other)), f"C8 leaked to {other}")

    async def test_bridge_skip_number(self):
        s = await self.reask_scene()
        skip = self.skip_option(s["reask_row"])
        out, payload = await self.bridge_type(s["uid"], str(skip["n"]))
        self.assertEqual((payload or {}).get("kind"), "callback", f"{out!r} / {payload!r}")
        self.assert_skipped(s, "zalo")

    async def _word(self, word, channel="zalo"):
        s = await self.reask_scene(channel)
        out, payload = await self.bridge_type(s["uid"], word, channel=channel)
        self.assertEqual((payload or {}).get("kind"), "callback",
                         f"D5: typed «{word}» with one open reask = its «Để sau» choice; got {out!r} / {payload!r}")
        self.assertTrue(str(payload.get("data") or "").startswith("pask:skip:"), payload)
        self.assert_skipped(s, channel)

    async def test_bridge_skip_word_de_sau(self):
        await self._word("để sau")

    async def test_bridge_skip_word_de_sau_no_accent(self):
        await self._word("de sau")

    async def test_bridge_skip_word_bo_qua(self):
        await self._word("bỏ qua")

    async def test_bridge_skip_word_skip_whatsapp(self):
        await self._word("skip", channel="whatsapp")

    async def test_bridge_skip_word_two_open_reasks_stays_text(self):
        """D5: chỉ khi có ĐÚNG MỘT câu mở mang lựa chọn pask:skip: — hai câu thì chữ đi đường cũ."""
        s = await self.reask_scene()
        uid = s["uid"]
        B.add_relay(uid, "zalo", "Câu hỏi lại khác", [{"n": 1, "label": C6_LABEL, "data": "pask:skip:999999"}],
                    s["reask_row"]["tg_message_id"] + 50, keep_numbers=True)
        rows = [r for r in B.open_relays(uid, "zalo")
                if any(str(o.get("data") or "").startswith("pask:skip:") for o in r["options"])]
        if len(rows) < 2:
            # Hôm nay câu hỏi lại chưa có số «Để sau» (D1 chưa code): dựng câu thứ hai bằng tay cũng như vậy.
            B.add_relay(uid, "zalo", "Câu hỏi lại thứ ba", [{"n": 1, "label": C6_LABEL, "data": "pask:skip:999998"}],
                        s["reask_row"]["tg_message_id"] + 51, keep_numbers=True)
        out, payload = await self.bridge_type(uid, "để sau", run=False)
        self.assertNotEqual((payload or {}).get("kind"), "callback",
                            f"two open «Để sau» choices: the word must not pick one: {out!r} / {payload!r}")


# ---------------------------------------------------------------- P17
class TestP17BridgeAlbumOneReask(_BridgeBase):
    async def test_bridge_album_one_reask(self):
        uid = self.bridge_broker()
        listing_a, _mid = await self.field_question_via(uid, "zalo")
        _age_all_asks(uid, 90)          # đang chờ >= 60 giây (3.2-5)
        _age_relays(uid)
        before = len(_relays(uid))
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB6", "zalo", n=6)
        self.assertIsNotNone(self.card_index(start), [m["text"] for m in self.outbox[start:]])
        self.assertEqual(len(self.reasks(start)), 1, f"{[m['text'] for m in self.outbox[start:]]}")
        relayed = [r for r in _relays(uid)[before:] if C1_HEAD in (r["text"] or "")]
        self.assertEqual(len(relayed), 1, f"exactly one C1 to Zalo: {[r['text'][:50] for r in relayed]}")
        row = [a for a in _asks(uid) if a["ref_id"] == listing_a][0]
        self.assertIsNone(row["skipped_at"], "six photos of one album are not six posts")
