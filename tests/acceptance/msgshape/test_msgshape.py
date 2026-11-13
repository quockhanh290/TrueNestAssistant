"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

MSGSHAPE acceptance (3/11). The bot must log the SHAPE of each incoming broker message (which
Telegram fields exist), never its content. Old tests built fake messages from imagination and
missed the forward bug, so messages here are built with telegram.Message.de_json from JSON shaped
like the real Bot API (python-telegram-bot 21.6).
Contract: msg_shape.describe(msg) -> "kind=.. media_group_id=.. forward_origin=.. auto_forward=..
reply=.. text_length=.. caption_length=.. entities=.. photo_sizes=.. via_bot=.." in that order.
Run from the tree root:
    PYTHONUTF8=1 python -m pytest tests/acceptance/msgshape -q -p no:cacheprovider
"""
import logging
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

ROOT = os.path.abspath(os.environ.get("FA_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="msgshape_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import telegram  # noqa: E402

KEYS = ["kind", "media_group_id", "forward_origin", "auto_forward", "reply", "text_length",
        "caption_length", "entities", "photo_sizes", "via_bot"]
TITLE = "Kenh Bi Mat XYZ"
UNAME = "kenhbimat"
PHONE = "0905123456"
FILE_ID = "AgACfileXYZ"
SECRETS = [TITLE, UNAME, PHONE, FILE_ID, "Bi Mat", "Nguyen Van Secret", "secretuser"]
BOT = telegram.Bot("123456:TESTTOKEN")
DATE = 1_900_000_000


def tokens(s):
    """'a=1 b=2' -> ordered list of (key, value)."""
    out = []
    for part in s.split():
        k, _, v = part.partition("=")
        out.append((k, v))
    return out


def shape(s):
    return dict(tokens(s))


def real(**extra):
    d = {"message_id": 10, "date": DATE,
         "chat": {"id": 555, "type": "private", "first_name": "Broker"},
         "from": {"id": 555, "is_bot": False, "first_name": "Broker"}}
    d.update(extra)
    msg = telegram.Message.de_json(d, BOT)
    assert msg is not None
    return msg


CHANNEL_ORIGIN = {"type": "channel", "date": DATE, "message_id": 77,
                  "chat": {"id": -1001234, "type": "channel", "title": TITLE, "username": UNAME}}
PHOTOS = [{"file_id": FILE_ID, "file_unique_id": "u1", "width": 90, "height": 60},
          {"file_id": FILE_ID + "2", "file_unique_id": "u2", "width": 320, "height": 213},
          {"file_id": FILE_ID + "3", "file_unique_id": "u3", "width": 800, "height": 533}]
CAPTION = "Cho thue 2PN My Khe lien he %s" % PHONE


def _describe():
    from tgkit import msg_shape
    return msg_shape.describe


class DescribeTests(unittest.TestCase):
    def d(self, msg):
        s = _describe()(msg)
        self.assertIsInstance(s, str)
        return s

    def test_1_order_and_keys(self):
        s = self.d(real(text="hello"))
        self.assertEqual([k for k, _ in tokens(s)], KEYS, s)

    def test_2_plain_text(self):
        t = shape(self.d(real(text="hello")))
        self.assertEqual((t["kind"], t["media_group_id"], t["forward_origin"], t["auto_forward"],
                          t["reply"], t["text_length"], t["caption_length"], t["entities"],
                          t["photo_sizes"], t["via_bot"]),
                         ("text", "none", "none", "0", "0", "5", "0", "0", "0", "0"))

    def test_3_forward_channel(self):
        t = shape(self.d(real(text="hello", forward_origin=CHANNEL_ORIGIN)))
        self.assertEqual(t["forward_origin"], "channel")
        self.assertEqual(t["kind"], "text")
        self.assertEqual(t["auto_forward"], "0")

    def test_4_forward_user(self):
        o = {"type": "user", "date": DATE,
             "sender_user": {"id": 9, "is_bot": False, "first_name": "Nguyen Van Secret",
                             "username": "secretuser"}}
        s = self.d(real(text="hello", forward_origin=o))
        self.assertEqual(shape(s)["forward_origin"], "user")
        for sec in SECRETS:
            self.assertNotIn(sec, s)

    def test_5_forward_hidden_user(self):
        o = {"type": "hidden_user", "date": DATE, "sender_user_name": "Nguyen Van Secret"}
        s = self.d(real(text="hello", forward_origin=o))
        self.assertEqual(shape(s)["forward_origin"], "hidden_user")
        self.assertNotIn("Secret", s)

    def test_6_forward_chat(self):
        o = {"type": "chat", "date": DATE,
             "sender_chat": {"id": -100999, "type": "supergroup", "title": TITLE, "username": UNAME}}
        s = self.d(real(text="hello", forward_origin=o))
        self.assertEqual(shape(s)["forward_origin"], "chat")
        self.assertNotIn(TITLE, s)

    def test_7_album_photo_with_caption_and_entities(self):
        ents = [{"type": "phone_number", "offset": CAPTION.index(PHONE), "length": len(PHONE)},
                {"type": "bold", "offset": 0, "length": 5}]
        t = shape(self.d(real(photo=PHOTOS, caption=CAPTION, caption_entities=ents,
                              media_group_id="mg-4242", forward_origin=CHANNEL_ORIGIN)))
        self.assertEqual(t["kind"], "photo")
        self.assertEqual(t["media_group_id"], "mg-4242")
        self.assertEqual(t["forward_origin"], "channel")
        self.assertEqual(t["caption_length"], str(len(CAPTION)))
        self.assertEqual(t["text_length"], "0")
        self.assertEqual(t["entities"], "2")
        self.assertEqual(t["photo_sizes"], "3")

    def test_8_photo_without_caption(self):
        t = shape(self.d(real(photo=PHOTOS)))
        self.assertEqual((t["kind"], t["media_group_id"], t["caption_length"], t["entities"],
                          t["photo_sizes"], t["forward_origin"]),
                         ("photo", "none", "0", "0", "3", "none"))

    def test_9_text_entities_counted(self):
        txt = "call 0905123456 now"
        ents = [{"type": "phone_number", "offset": 5, "length": 10},
                {"type": "bold", "offset": 0, "length": 4},
                {"type": "url", "offset": 16, "length": 3}]
        t = shape(self.d(real(text=txt, entities=ents)))
        self.assertEqual(t["entities"], "3")
        self.assertEqual(t["text_length"], str(len(txt)))

    def test_10_reply(self):
        inner = {"message_id": 9, "date": DATE, "chat": {"id": 555, "type": "private"},
                 "text": "earlier"}
        t = shape(self.d(real(text="hello", reply_to_message=inner)))
        self.assertEqual(t["reply"], "1")

    def test_11_automatic_forward(self):
        t = shape(self.d(real(text="hello", forward_origin=CHANNEL_ORIGIN, is_automatic_forward=True)))
        self.assertEqual(t["auto_forward"], "1")
        self.assertEqual(t["forward_origin"], "channel")

    def test_12_via_bot(self):
        t = shape(self.d(real(text="hello", via_bot={"id": 4, "is_bot": True, "first_name": "InlineB",
                                                     "username": "inlineb_bot"})))
        self.assertEqual(t["via_bot"], "1")

    def test_13_contact(self):
        s = self.d(real(contact={"phone_number": PHONE, "first_name": "Nguyen Van Secret"}))
        self.assertEqual(shape(s)["kind"], "contact")
        self.assertNotIn(PHONE, s)
        self.assertNotIn("Secret", s)

    def test_14_fake_with_missing_attributes(self):
        s = self.d(SimpleNamespace(text="hello"))
        t = shape(s)
        self.assertEqual(t["kind"], "text")
        self.assertEqual(t["forward_origin"], "none")
        self.assertEqual(t["text_length"], "5")
        self.assertEqual([k for k, _ in tokens(s)], KEYS)

    def test_15_legacy_forward(self):
        t = shape(self.d(SimpleNamespace(text="hi", forward_sender_name="Someone Hidden")))
        self.assertEqual(t["forward_origin"], "legacy")
        t2 = shape(self.d(SimpleNamespace(text="hi", forward_origin=None,
                                          forward_from_chat=SimpleNamespace(title=TITLE))))
        self.assertEqual(t2["forward_origin"], "legacy")

    def test_16_no_leak(self):
        ents = [{"type": "phone_number", "offset": CAPTION.index(PHONE), "length": len(PHONE)}]
        msgs = [real(photo=PHOTOS, caption=CAPTION, caption_entities=ents, media_group_id="mg-1",
                     forward_origin=CHANNEL_ORIGIN),
                real(text="Lien he %s %s" % (PHONE, TITLE), forward_origin=CHANNEL_ORIGIN)]
        for m in msgs:
            s = self.d(m)
            for sec in SECRETS:
                self.assertNotIn(sec, s, "describe leaks %r" % sec)
            self.assertNotIn(CAPTION, s)


# ---- integration: the real handlers log the shape --------------------------------------------
import test_flows as tf  # noqa: E402


class LogTests(tf.LinhFlowTest):
    def _with_real_origin(self, uid, **kw):
        m = self._msg(uid, **kw)
        m.forward_origin = real(text="x", forward_origin=CHANNEL_ORIGIN).forward_origin
        return tf.MockUpdate(message=m)

    def _lines(self, cm, prefix, uid):
        out = [r.getMessage() for r in cm.records
               if r.levelno == logging.INFO and prefix in r.getMessage()
               and ("uid=%s" % uid) in r.getMessage()]
        self.assertTrue(out, "no INFO line with %r uid=%s; got %r"
                        % (prefix, uid, [r.getMessage()[:80] for r in cm.records]))
        return out

    async def test_17_on_text_logs_shape_not_content(self):
        import bot
        uid = self.broker()
        text = "Cho thue 2PN My Khe lien he %s %s" % (PHONE, TITLE)
        upd = self._with_real_origin(uid, text=text)
        with self.assertLogs(level=logging.INFO) as cm:
            await bot.on_text(upd, self.ctx(uid))
            await self.drain(30)
        line = self._lines(cm, "intake text", uid)[0]
        self.assertIn("forward_origin=channel", line)
        self.assertIn("text_length=%d" % len(text), line)
        self.assertIn("kind=text", line)
        alltxt = "\n".join(r.getMessage() for r in cm.records)
        for sec in (TITLE, UNAME, PHONE, "Bi Mat"):
            self.assertNotIn(sec, alltxt, "log leaks %r" % sec)

    async def test_18_on_photo_logs_shape_not_content(self):
        from intake import feat_intake
        uid = self.broker()
        upd = self._with_real_origin(uid, photo_ids=[FILE_ID], caption=CAPTION, media_group_id="mg-77")
        with self.assertLogs(level=logging.INFO) as cm:
            await feat_intake.on_photo(upd, self.ctx(uid))
            await self.drain(30)
        line = self._lines(cm, "intake photo", uid)[0]
        self.assertIn("forward_origin=channel", line)
        self.assertIn("caption_length=%d" % len(CAPTION), line)
        self.assertIn("media_group_id=mg-77", line)
        self.assertIn("kind=photo", line)
        alltxt = "\n".join(r.getMessage() for r in cm.records)
        for sec in (TITLE, UNAME, PHONE, FILE_ID):
            self.assertNotIn(sec, alltxt, "log leaks %r" % sec)
