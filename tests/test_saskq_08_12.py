"""SASKQ (Khanh 08/12): «Hoi them ve can» on /s/<token> -- server + broker side. Real db/share_questions,
webapp/api_share_questions and db/send_queue on a temp database; fakes: the clock, the translator, the send function."""
import asyncio
import datetime as dt
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401  (config reads the DB path at import time)

from core import config  # noqa: E402
import db  # noqa: E402
from db import share as share_db, share_questions as sq, send_queue, vntime  # noqa: E402
import api_share_questions as api  # noqa: E402

BROKER = 993001
T0 = 1_800_000_000.0


def cid_of(client):
    return client["id"] if isinstance(client, dict) else client


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_saskq_")
        self.db_patch = patch.object(config, "DB_PATH", os.path.join(self.tmp, "test.db"))
        self.db_patch.start()
        db.init_db()
        db.get_or_create_broker(BROKER, "broker", "Broker One")
        db.update_broker(BROKER, display_name="Trần Hoàng Nam", pronoun="anh")
        api.clear_rate()
        self.n = 0

    def tearDown(self):
        self.db_patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def home(self):
        self.n += 1
        parsed = {"bedrooms": 2, "district": "Sơn Trà", "building_name": "Sea Breeze Tower", "price_vnd": 16_500_000,
                  "property_type": "apartment", "area_m2": 60 + self.n}
        return db.create_listing(BROKER, raw_text="x%d" % self.n, status="submitted", parsed=parsed)

    def link(self, n=1, client_id=None):
        ids = [self.home() for _ in range(n)]
        token = share_db.create_share_page(BROKER, ids, client_id=client_id)
        return token, ids

    def ask(self, token, lid, text=None, preset=None, ip="1.1.1.1", **extra):
        return api.handle_ask(token, dict({"listing_id": lid, "text": text, "preset": preset}, **extra), ip)

    def row(self, qid):
        with closing(share_db.connect()) as conn:
            return dict(conn.execute("SELECT * FROM share_questions WHERE id=?", (qid,)).fetchone())


class CreateAndRead(Base):
    def test_chip_and_text_questions_are_stored_and_readable_by_token(self):
        token, (lid,) = self.link()
        body, st = self.ask(token, lid, preset="Q1")
        self.assertEqual(st, 200)
        self.assertTrue(body["ok"] and body["item"]["id"].startswith("shq:"))
        self.assertEqual(body["item"]["question"], "Cọc mấy tháng?")
        self.assertEqual(body["item"]["status"], "waiting")
        self.assertEqual(body["text"], sq.words("vi", "sent"))
        self.assertEqual(self.ask(token, lid, text="Căn này có chỗ để xe máy trong nhà không?")[1], 200)
        out, st3 = api.handle_questions(token, {"listing_id": lid}, "1.1.1.1")
        self.assertEqual(st3, 200)
        self.assertEqual([i["question"] for i in out["items"]],
                         ["Căn này có chỗ để xe máy trong nhà không?", "Cọc mấy tháng?"])
        self.assertEqual((out["pending"], out["pending_max"]), (2, 3))
        only, _ = api.handle_questions(token, {"ids": [body["item"]["id"]]}, "1.1.1.1")
        self.assertEqual([i["id"] for i in only["items"]], [body["item"]["id"]])
        none, _ = api.handle_questions(token, {"ids": []}, "1.1.1.1")
        self.assertEqual(none["items"], [])

    def test_bad_input_is_refused(self):
        token, (lid,) = self.link()
        other = self.home()
        self.assertEqual(self.ask(token, other, text="Hi")[1], 400)
        self.assertEqual(self.ask(token, lid, text="")[1], 400)
        self.assertEqual(self.ask(token, lid, text="x" * 301)[1], 400)
        self.assertEqual(self.ask(token, lid, preset="Q9")[1], 400)
        self.assertEqual(api.handle_ask("nosuchtoken", {"listing_id": lid, "text": "a"}, "1.1.1.1")[1], 404)
        body, st = self.ask(token, lid, text="Gọi mình số 0905 123 456 nhé")
        self.assertEqual((st, body["error"]), (400, "contact_blocked"))
        self.assertEqual(body["text"], sq.words("vi", "contact"))
        with closing(sq._conn()) as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM share_questions").fetchone()[0], 0)

    def test_same_waiting_question_is_not_doubled(self):
        token, (lid,) = self.link()
        a, _ = self.ask(token, lid, preset="Q2")
        b, st = self.ask(token, lid, preset="Q2")
        self.assertEqual((st, a["item"]["id"]), (200, b["item"]["id"]))

    def test_homes_of_an_earlier_link_of_the_same_client_are_allowed(self):
        cid = cid_of(db.create_client(BROKER, name="Emma Wilson"))
        t1, (a,) = self.link(client_id=cid)
        share_db.confirm_prepared_share_page(t1, BROKER)
        t2, (b,) = self.link(client_id=cid)
        body, st = self.ask(t2, a, preset="Q1")
        self.assertEqual(st, 200, body)


class Caps(Base):
    def test_three_waiting_then_refused_and_answer_frees_a_slot(self):
        token, (lid,) = self.link()
        ids = [self.ask(token, lid, text="Q%d" % i)[0]["item"]["id"] for i in range(3)]
        body, st = self.ask(token, lid, text="Q4")
        self.assertEqual((st, body["error"], body["text"]), (409, "too_many_pending", sq.words("vi", "pending")))
        self.assertTrue(sq.save_answer(ids[0], BROKER, "Có")["ok"])
        self.assertEqual(self.ask(token, lid, text="Q4")[1], 200)

    def test_ten_a_day_then_refused_and_next_day_is_free(self):
        token, (lid,) = self.link()
        page = db.get_share_page(token, bump_view=False)
        for i in range(10):
            body, st = sq.create(page, lid, None, "câu %d" % i, "vi", now=T0 + i)
            self.assertEqual(st, 200, body)
            sq.save_answer(body["item"]["id"], BROKER, "ok", now=T0 + i)
        body, st = sq.create(page, lid, None, "câu 11", "vi", now=T0 + 20)
        self.assertEqual((st, body["error"], body["text"]), (429, "daily_cap", sq.words("vi", "daily")))
        self.assertEqual(sq.create(page, lid, None, "câu 11", "vi", now=T0 + 86400)[1], 200)

    def test_link_and_ip_rate_limits(self):
        token, (lid,) = self.link()
        with patch.object(api, "RATE_MAX", 2):
            self.assertEqual(self.ask(token, lid, text="a")[1], 200)
            self.assertEqual(self.ask(token, lid, text="b")[1], 200)
            body, st = self.ask(token, lid, text="c")
            self.assertEqual((st, body["error"]), (429, "rate_limited"))
            self.assertEqual(self.ask(token, lid, text="c", ip="2.2.2.2")[1], 429)    # same link, other IP
            token2, (lid2,) = self.link()
            self.assertEqual(self.ask(token2, lid2, text="a")[1], 429)                 # other link, same IP
            self.assertEqual(self.ask(token2, lid2, text="a", ip="3.3.3.3")[1], 200)

    def test_rejected_input_has_its_own_wider_guard(self):
        token, (lid,) = self.link()
        with patch.object(api, "INVALID_RATE_MAX", 3):
            codes = [self.ask(token, lid, text="")[1] for _ in range(5)]
        self.assertEqual(codes, [400, 400, 400, 429, 429])


class BrokerSide(Base):
    def test_card_names_the_client_and_the_home(self):
        cid = cid_of(db.create_client(BROKER, name="Emma Wilson"))
        token, ids = self.link(3, client_id=cid)
        qid = self.ask(token, ids[0], text="Căn này có chỗ để xe máy trong nhà không?")[0]["item"]["id"]
        text, title = sq.broker_message(qid)
        day = vntime.from_ts(db.get_share_page(token, bump_view=False)["created_at"]).strftime("%d/%m")
        self.assertTrue(text.startswith("❓ Khách hỏi về căn "))
        self.assertIn(" · 16,5 triệu", text.split("\n")[0])
        self.assertIn("Từ link «Căn cho Emma Wilson» (gửi %s · 3 căn)" % day, text)
        self.assertIn("«Căn này có chỗ để xe máy trong nhà không?»", text)
        self.assertIn("Anh trả lời để TrueNest hiện câu trả lời trên trang link của khách. "
                      "Không ghi số điện thoại, Zalo hay link.", text)

    def test_card_of_a_link_without_client_says_link_date_and_count(self):
        token, ids = self.link(2)
        qid = self.ask(token, ids[0], preset="Q5")[0]["item"]["id"]
        text, _ = sq.broker_message(qid)
        day = vntime.from_ts(db.get_share_page(token, bump_view=False)["created_at"]).strftime("%d/%m")
        self.assertIn("Từ link gửi %s · 2 căn" % day, text)
        self.assertNotIn("Căn cho", text)

    def test_reply_reaches_the_guest_and_only_once(self):
        token, (lid,) = self.link()
        qid = self.ask(token, lid, text="Có chỗ để xe không?")[0]["item"]["id"]
        sq.mark_delivered(qid, 555, now=T0)
        self.assertEqual(sq.save_answer(qid, BROKER + 1, "Có"), {"error": "not_found"})
        self.assertEqual(sq.save_answer(qid, BROKER, "Gọi 0905 123 456"), {"error": "contact_blocked"})
        self.assertEqual(sq.save_answer(qid, BROKER, "  "), {"error": "bad_field"})
        self.assertEqual(sq.save_answer(qid, BROKER, "Có, nhà có chỗ để xe máy tầng trệt, miễn phí."), {"ok": True})
        self.assertEqual(sq.save_answer(qid, BROKER, "Khác"), {"error": "answered"})
        out, _ = api.handle_questions(token, {"listing_id": lid}, "1.1.1.1")
        item = out["items"][0]
        self.assertEqual((item["status"], item["answer"]), ("answered", "Có, nhà có chỗ để xe máy tầng trệt, miễn phí."))
        self.assertEqual(item["answer_label"], "Môi giới trả lời:")
        self.assertEqual(out["pending"], 0)

    def test_invite_answers_with_the_canned_line(self):
        token, (lid,) = self.link()
        qid = self.ask(token, lid, preset="Q3")[0]["item"]["id"]
        self.assertEqual(sq.invite(qid, BROKER), {"ok": True})
        self.assertEqual(self.row(qid)["answer_vi"], sq.words("vi", "invite"))

    def test_english_guest_gets_translated_answer_and_vietnamese_card(self):
        token, (lid,) = self.link()
        with patch("ai.translate.translate", side_effect=lambda text, to, source_lang=None: "[%s] %s" % (to, text)):
            body, st = self.ask(token, lid, text="Are pets allowed?", lang="en")
            self.assertEqual(st, 200)
            qid = body["item"]["id"]
            self.assertEqual(sq.dispatch(T0)["queued"], 1)
            self.assertEqual(self.row(qid)["question_vi"], "[vi] Are pets allowed?")
            self.assertIn("«[vi] Are pets allowed?»", sq.broker_message(qid)[0])
            sq.mark_delivered(qid, 9, now=T0)
            sq.save_answer(qid, BROKER, "Được, mèo nhỏ.")
        out, _ = api.handle_questions(token, {"ids": [qid], "lang": "en"}, "1.1.1.1")
        self.assertEqual(out["items"][0]["answer"], "[en] Được, mèo nhỏ.")
        self.assertEqual(out["items"][0]["translation_label"], "Auto-translated")


class Clock(Base):
    def delivered(self):
        token, (lid,) = self.link()
        qid = self.ask(token, lid, text="Có hồ bơi không?")[0]["item"]["id"]
        self.assertEqual(sq.dispatch(T0)["queued"], 1)
        sq.mark_delivered(qid, 77, now=T0)
        return token, qid

    def queued_kinds(self):
        with closing(share_db.connect()) as conn:
            return [r[0] for r in conn.execute("SELECT kind FROM send_queue ORDER BY id")]

    def test_nudge_after_two_hours_ops_after_six_expire_after_48(self):
        token, qid = self.delivered()
        self.assertEqual(self.queued_kinds(), ["share_question"])
        self.assertEqual(sq.dispatch(T0 + 3600)["queued"], 0)
        sq.dispatch(T0 + 2 * 3600 + 1)
        self.assertEqual(self.queued_kinds(), ["share_question", "share_question_nudge"])
        sq.dispatch(T0 + 2 * 3600 + 60)
        self.assertEqual(self.queued_kinds().count("share_question_nudge"), 1)
        self.assertIsNone(self.row(qid)["ops_at"])
        res = sq.dispatch(T0 + 6 * 3600 + 1)
        self.assertEqual(len(res["ops"]), 1)
        self.assertIn("sau 6 giờ", res["ops"][0])
        self.assertEqual(sq.dispatch(T0 + 7 * 3600)["ops"], [])
        out, _ = api.handle_questions(token, {"ids": [qid]}, "1.1.1.1")
        self.assertEqual(out["items"][0]["status_text"], sq.words("vi", "noreply"))
        sq.dispatch(T0 + 48 * 3600 + 1)
        self.assertEqual(self.row(qid)["status"], "expired")
        out, _ = api.handle_questions(token, {"ids": [qid]}, "1.1.1.1")
        self.assertEqual((out["items"][0]["status"], out["items"][0]["status_text"]), ("expired", sq.words("vi", "expired")))

    def test_answered_question_gets_no_nudge(self):
        token, qid = self.delivered()
        sq.save_answer(qid, BROKER, "Có")
        sq.dispatch(T0 + 3 * 3600)
        self.assertEqual(self.queued_kinds(), ["share_question"])

    def test_clock_counts_from_delivery_not_from_the_ask(self):
        token, (lid,) = self.link()
        qid = self.ask(token, lid, text="Có hồ bơi không?")[0]["item"]["id"]
        sq.dispatch(T0)
        sq.dispatch(T0 + 50 * 3600)         # never delivered (broker asleep): not nudged, not expired
        self.assertEqual(self.row(qid)["status"], "queued")
        self.assertEqual(self.queued_kinds(), ["share_question"])

    def test_quiet_hours_hold_the_card_and_the_page_says_when(self):
        db.set_quiet_hours(BROKER, {"mode": "custom", "start": "22:00", "end": "07:00"})
        night = dt.datetime(2027, 1, 15, 23, 30, tzinfo=vntime.VN_TZ).timestamp()
        morning = dt.datetime(2027, 1, 16, 7, 1, tzinfo=vntime.VN_TZ).timestamp()
        token, (lid,) = self.link()
        body, _ = sq.create(db.get_share_page(token, bump_view=False), lid, None, "Có hồ bơi không?", "vi", now=night)
        self.assertEqual(sq.dispatch(night)["queued"], 1)
        self.assertEqual(sq.item(self.row(body["item"]["id"]), "vi", night)["status_text"],
                         sq.words("vi", "offhours", t="07:00"))
        sent = []

        async def fake(chat, payload):
            sent.append(payload["_kind"])
        asyncio.run(send_queue.send_due(fake, now=night))
        self.assertEqual(sent, [])
        asyncio.run(send_queue.send_due(fake, now=morning))
        self.assertEqual(sent, ["share_question"])

    def test_blocked_broker_is_marked_unreachable_and_ops_told(self):
        token, (lid,) = self.link()
        qid = self.ask(token, lid, text="Có hồ bơi không?")[0]["item"]["id"]
        with patch("db.outbox_block.is_blocked", return_value=True):
            res = sq.dispatch(T0)
        self.assertEqual(self.row(qid)["status"], "broker_unreachable")
        self.assertEqual(len(res["ops"]), 1)
        out, _ = api.handle_questions(token, {"ids": [qid]}, "1.1.1.1")
        self.assertEqual(out["items"][0]["status_text"], sq.words("vi", "unreachable"))


class Timeline(Base):
    def renter_client(self):
        cid = cid_of(db.create_client(BROKER, name="Emma Wilson"))
        from db import renter
        renter.migrate()
        with closing(share_db.connect()) as conn:
            conn.execute("INSERT INTO renter_contact_intents(request_id,broker_id,status,created_at,client_id)"
                         " VALUES ('req-1',?, 'pending', ?, ?)", (BROKER, T0, cid))
            conn.commit()
        return cid

    def events(self):
        from db import pair_events
        pair_events.migrate()
        with closing(share_db.connect()) as conn:
            return [(r["kind"], r["actor"], r["request_id"]) for r in conn.execute("SELECT * FROM pair_events ORDER BY id")]

    def test_truenest_renter_link_writes_timeline_events(self):
        token, (lid,) = self.link(client_id=self.renter_client())
        qid = self.ask(token, lid, preset="Q1")[0]["item"]["id"]
        sq.mark_delivered(qid, 1, now=T0)
        sq.save_answer(qid, BROKER, "2 tháng")
        self.assertEqual(self.events(), [("question_asked", "renter", "req-1"), ("question_answered", "broker", "req-1")])
        with closing(share_db.connect()) as conn:
            self.assertEqual(conn.execute("SELECT detail FROM pair_events").fetchone()[0], "{}")   # no question text kept

    def test_brokers_own_client_or_no_client_writes_nothing(self):
        own = cid_of(db.create_client(BROKER, name="Khách riêng"))
        for i, cid in enumerate((own, None)):
            token, (lid,) = self.link(client_id=cid)
            qid = self.ask(token, lid, preset="Q1", ip="9.9.9.%d" % i)[0]["item"]["id"]
            sq.save_answer(qid, BROKER, "ok")
        self.assertEqual(self.events(), [])


class Migration(unittest.TestCase):
    def test_old_table_gets_new_columns_and_keeps_rows(self):
        conn = sqlite3.connect(":memory:")
        conn.execute("CREATE TABLE share_questions (id TEXT PRIMARY KEY, token TEXT NOT NULL, broker_id INTEGER NOT NULL,"
                     " listing_id TEXT NOT NULL, client_id TEXT, lang TEXT NOT NULL DEFAULT 'vi', preset TEXT,"
                     " question_src TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'queued', answer_vi TEXT,"
                     " created_at REAL NOT NULL, delivered_at REAL, broker_msg_id INTEGER)")
        conn.execute("INSERT INTO share_questions(id,token,broker_id,listing_id,question_src,created_at) VALUES ('a','t',1,'l','q',1)")
        sq.migrate(conn)
        sq.migrate(conn)
        cols = {r[1] for r in conn.execute("PRAGMA table_info(share_questions)")}
        self.assertTrue({"request_id", "prompt_msg_id", "reminded_at", "ops_at", "answered_at", "answer_tr", "question_vi"} <= cols)
        self.assertEqual(conn.execute("SELECT id FROM share_questions").fetchone()[0], "a")

    def test_routes_and_bot_wiring_exist(self):
        import server
        flat = " ".join(str(vars(r)) for r in server.ROUTES)
        self.assertIn("/s/{token}/ask", flat)
        self.assertIn("/s/{token}/questions", flat)
        from broker_clients import feat_share_questions as f
        self.assertTrue(all(callable(x) for x in (f.callback, f.on_text, f.send, f.tick)))


class BotText(Base):
    def test_typed_reply_to_the_card_answers_the_guest(self):
        from broker_clients import feat_share_questions as f
        token, (lid,) = self.link()
        qid = self.ask(token, lid, preset="Q1")[0]["item"]["id"]
        sq.mark_delivered(qid, 4242, now=T0)
        said = []

        async def reply_text(text, **kw):
            said.append(text)
            return SimpleNamespace(message_id=9)
        update = SimpleNamespace(effective_user=SimpleNamespace(id=BROKER),
                                 message=SimpleNamespace(reply_to_message=SimpleNamespace(message_id=4242), reply_text=reply_text))
        self.assertTrue(asyncio.run(f.on_text(update, None, "2 tháng")))
        self.assertEqual(said, [f.DONE_TEXT])
        self.assertEqual(self.row(qid)["answer_vi"], "2 tháng")
        plain = SimpleNamespace(effective_user=SimpleNamespace(id=BROKER),
                                message=SimpleNamespace(reply_to_message=None, reply_text=reply_text))
        self.assertFalse(asyncio.run(f.on_text(plain, None, "xin chào")))


class InviteButton(Base):
    def test_invite_button_callback_answers_the_guest_with_the_approved_line(self):
        from broker_clients import feat_share_questions as f
        token, (lid,) = self.link()
        qid = self.ask(token, lid, preset="Q3")[0]["item"]["id"]
        sent, answered = [], []

        async def send_message(**kw):
            sent.append(kw["text"])
        async def answer():
            answered.append(1)
        query = SimpleNamespace(data="shq:invite:" + qid, from_user=SimpleNamespace(id=BROKER), answer=answer)
        ctx = SimpleNamespace(bot=SimpleNamespace(send_message=send_message))
        asyncio.run(f.callback(SimpleNamespace(callback_query=query), ctx))
        self.assertEqual(sent, [f.DONE_TEXT])
        self.assertEqual(self.row(qid)["answer_vi"], "Câu này môi giới sẽ trả lời trực tiếp khi bạn xem nhà. "
                         "Bạn thêm căn này vào danh sách xem và đặt giờ nhé.")
        sent.clear()
        asyncio.run(f.callback(SimpleNamespace(callback_query=query), ctx))     # second press: already answered
        self.assertEqual(sent, [f.ALREADY_TEXT])
        out, _ = api.handle_questions(token, {"ids": [qid], "lang": "en"}, "1.1.1.1")
        self.assertEqual(out["items"][0]["status"], "answered")


if __name__ == "__main__":
    unittest.main()
