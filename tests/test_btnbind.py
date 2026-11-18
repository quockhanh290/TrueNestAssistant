"""BTNBIND G1: each "Thêm khách" button is bound to the renter message it sits under.

Before: every renter message overwrote one slot (user_data["renter_post_text"]), so the
button under message 3 read message 4 and saved the wrong client.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_flows as tf  # noqa: E402,F401
from test_flows import LinhFlowTest  # noqa: E402

import db  # noqa: E402
from broker_clients import feat_clients  # noqa: E402
from intake import feat_intake  # noqa: E402

POST_A = "Anh Ba cần thuê căn hộ 2PN Sơn Trà, ngân sách 10tr, SĐT 0905111222"
POST_B = "Chị Tư cần thuê căn hộ 1PN Hải Châu, ngân sách 7tr, SĐT 0912333444"
EXPIRED = "Nội dung này không còn nữa"


class TestBtnBind(LinhFlowTest):
    async def _offer(self, uid, text):
        """Send the suggestion the way the intake does; return its Thêm khách callback."""
        mark = len(self.outbox)
        await feat_intake._send_renter_suggestion_to_chat(self.ctx(uid), uid, uid, text)
        for m in self.outbox[mark:]:
            for row in getattr(m.get("markup"), "inline_keyboard", []):
                for b in row:
                    if b.callback_data.startswith("clients:frompost"):
                        return b.callback_data
        raise AssertionError("no Thêm khách button")

    def _clients(self, uid):
        return db.list_clients(uid)

    async def _save(self, uid):
        await self.cb(uid, "clients:pasteok")
        await self.drain()

    async def test_first_button_reads_first_message(self):
        uid = self.broker()
        d1 = await self._offer(uid, POST_A)
        d2 = await self._offer(uid, POST_B)
        self.assertNotEqual(d1, d2)
        self.assertLessEqual(len(d1.encode()), 64)
        await self.cb(uid, d1)
        parsed = self.ud(uid)["adding_client"]["parsed"] if hasattr(self, "ud") else \
            self.ctx(uid).user_data["adding_client"]["parsed"]
        self.assertEqual(parsed["phone"], "0905111222")
        self.assertEqual(parsed["requirements"].get("bedrooms"), 2)
        await self._save(uid)
        made = self._clients(uid)
        self.assertEqual([c["phone"] for c in made], ["0905111222"], made)

    async def test_second_button_reads_second_message(self):
        uid = self.broker()
        d1 = await self._offer(uid, POST_A)
        d2 = await self._offer(uid, POST_B)
        await self.cb(uid, d2)
        parsed = self.ctx(uid).user_data["adding_client"]["parsed"]
        self.assertEqual(parsed["phone"], "0912333444")
        self.assertEqual(parsed["requirements"].get("bedrooms"), 1)
        # The first message is still bound to the first button afterwards.
        self.ctx(uid).user_data.pop("adding_client")
        await self.cb(uid, d1)
        self.assertEqual(self.ctx(uid).user_data["adding_client"]["parsed"]["phone"], "0905111222")

    async def test_used_or_bare_button_expires_and_creates_nothing(self):
        uid = self.broker()
        d1 = await self._offer(uid, POST_A)
        await self._offer(uid, POST_B)
        await self.cb(uid, d1)
        self.ctx(uid).user_data.pop("adding_client")
        q = await self.cb(uid, d1)  # already used
        self.assertIn(EXPIRED, self.last_text("edit"))
        self.assertNotIn("adding_client", self.ctx(uid).user_data)
        await self.cb(uid, "clients:frompost")  # old bare button: no token
        self.assertIn(EXPIRED, self.last_text("edit"))
        self.assertNotIn("adding_client", self.ctx(uid).user_data)
        await self.cb(uid, "clients:frompost:deadbeef")  # unknown token
        self.assertIn(EXPIRED, self.last_text("edit"))
        self.assertNotIn("adding_client", self.ctx(uid).user_data)
        self.assertEqual(self._clients(uid), [])

    async def test_only_last_eight_messages_are_kept(self):
        uid = self.broker()
        first = await self._offer(uid, POST_A)
        for i in range(8):
            await self._offer(uid, f"Khách {i} cần thuê 2PN Sơn Trà 10tr 09051112{i:02d}")
        self.assertLessEqual(len(self.ctx(uid).user_data["renter_posts"]), 8)
        await self.cb(uid, first)
        self.assertIn(EXPIRED, self.last_text("edit"))
        self.assertNotIn("adding_client", self.ctx(uid).user_data)

    async def test_handler_logs_timing(self):
        uid = self.broker()
        d1 = await self._offer(uid, POST_A)
        with self.assertLogs("linh", level="INFO") as cm:
            await self.cb(uid, d1)
            await self.cb(uid, "clients:pastefix")
        joined = "\n".join(cm.output)
        self.assertIn(f"client-from-post timing uid={uid} parse_ms=", joined)
        self.assertIn(f"client-paste-confirm timing uid={uid} data=clients:pastefix total_ms=", joined)


NEW_CLIENT = "Đo Trễ Hai cần thuê căn hộ 2PN Sơn Trà, ngân sách 12tr, SĐT 0905777888"


class TestBtnBindG2(LinhFlowTest):
    """G2: a new-client message typed after "yêu cầu đặc biệt" is asked about, not appended."""

    def _saved_client(self, uid):
        cid = db.create_client(uid, name="Anh Ba", phone="0905111222",
                               requirements_raw="Cần thuê 2PN Sơn Trà 10tr")
        self.ctx(uid).user_data["client_extra_req"] = {"client_id": cid}
        return cid

    def _raw(self, cid):
        return db.get_client(cid)["requirements_raw"]

    def _buttons(self):
        return [b for b in self.buttons("reply")]

    async def test_short_extra_is_appended_directly(self):
        uid = self.broker()
        cid = self._saved_client(uid)
        await self.text(uid, "cần view biển")
        self.assertIn("cần view biển", self._raw(cid))
        self.assertNotIn("extra_req_pending", self.ctx(uid).user_data)
        self.assertEqual([d for _, d in self._buttons() if d.startswith("clients:extrareq:")], [])

    async def test_new_client_looking_message_asks_and_appends_nothing(self):
        uid = self.broker()
        cid = self._saved_client(uid)
        before = self._raw(cid)
        await self.text(uid, NEW_CLIENT)
        self.assertEqual(self._raw(cid), before)
        datas = [d for _, d in self._buttons()]
        self.assertTrue(any(d.startswith("clients:extrareq:more:") for d in datas), datas)
        self.assertTrue(any(d.startswith("clients:extrareq:new:") for d in datas), datas)
        self.assertTrue(all(len(d.encode()) <= 64 for d in datas))
        # the client's name is in the question text; the button label is fixed (BTNFIT)
        self.assertIn("Yêu cầu thêm cho khách này", " ".join(t for t, _ in self._buttons()))

    async def test_new_button_creates_the_new_client_from_that_message(self):
        uid = self.broker()
        cid = self._saved_client(uid)
        before = self._raw(cid)
        await self.text(uid, NEW_CLIENT)
        new = next(d for _, d in self._buttons() if d.startswith("clients:extrareq:new:"))
        await self.cb(uid, new)
        parsed = self.ctx(uid).user_data["adding_client"]["parsed"]
        self.assertEqual(parsed["phone"], "0905777888")
        self.assertNotIn("client_extra_req", self.ctx(uid).user_data)
        await self.cb(uid, "clients:pasteok")
        made = {c["phone"]: c for c in db.list_clients(uid)}
        self.assertEqual(set(made), {"0905111222", "0905777888"}, made.keys())
        self.assertEqual(self._raw(cid), before)  # the first client is untouched
        await self.cb(uid, new)  # token already used
        self.assertIn("không còn nữa", self.last_text("edit"))

    async def test_more_button_appends_to_previous_client(self):
        uid = self.broker()
        cid = self._saved_client(uid)
        await self.text(uid, NEW_CLIENT)
        more = next(d for _, d in self._buttons() if d.startswith("clients:extrareq:more:"))
        await self.cb(uid, more)
        self.assertIn("Đo Trễ Hai", self._raw(cid))
        self.assertEqual(len(db.list_clients(uid)), 1)
