"""DUPEXP acceptance (Opus, 21/11/2026). Spec: .coord/dupexp/spec.md. Mutations: MUTATIONS.md (same folder).

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only (R21).

Owner decisions (Khanh 21/11, popup), one class per decision:
  Q1  a duplicate question unanswered for 3 days never loses the post: it becomes a DRAFT of the broker,
      labelled "có thể trùng căn <old home>", listed in Nháp and Cần xem, decidable there; the 7-day draft
      reminder applies as for any draft.
  Q2  the expiry message says the post went to Nháp and names it; never "đã bỏ" for these items.
  Q3  sending the same post again (question still open, after expiry, or once it is a draft / published)
      NEVER makes another home: the bot asks about / points at the home that exists.
  Q4  (control) a pair the broker answered "Căn khác" ("Vẫn tạo mới") is not asked again on a resend.

Every bot step goes through the real handlers (REFWD/DUPUPDATE harness: temp SQLite, one fake clock,
LISTING_AI=0, real Nha Tot posts). The expiry runs the real bot._expire_duplicate_holds_job; the mini app
is the real HTTP server (parity_helpers.web_call). The one shortcut is marked [shortcut].
The tests read the bot's messages and the DB / HTTP state, never the signature of
review_queue.expire_due / expiry_notice (another lane changes them).

Never import this file outside pytest (importing the app outside pytest wipes the real broker_bot.db).
Run: python -m pytest tests/acceptance/dupexp/test_dupexp.py -q
"""
import datetime
import pathlib
import sys
from contextlib import closing
from types import SimpleNamespace

_HERE = pathlib.Path(__file__).resolve().parent
_REFWD = str(_HERE.parent / "refwd")
if _REFWD not in sys.path:
    sys.path.insert(0, _REFWD)

import refwd_common as rc  # noqa: E402  (DupCase harness, real posts, fake upload hashes)
from parity_helpers import web_call  # noqa: E402

db = rc.db
DAY = 86400.0
HOLD_TTL = 3 * DAY + 60          # intake/review_queue.py:1370 expire_due: duplicate questions close after 3 days
REPEAT_WINDOW = 11 * 60          # db/paste_drafts.py:628 recent_same_intake: cutoff = now - 600
DRAFT_STATUSES = ("draft", "pending_info")   # intake/review_queue.py:31


def _post_name(text):
    """The post's display name, the way every broker-facing label names it
    (db/paste_drafts.py:350 photo_target_label -> listing_display_name)."""
    from intake import parser as listing_parser
    from db import listing_rules
    return listing_rules.listing_display_name(listing_parser.parse_listing(text).get("fields") or {})


def _items(body):
    if not isinstance(body, dict):
        return []
    return list(body.get("items") or body.get("listings") or [])


class DupExpCase(rc.RefwdCase):
    # -- state ------------------------------------------------------------------------------
    def homes(self, uid):
        """Every non-deleted tg_listings row of the broker: {id: status}."""
        with closing(db.connect()) as c:
            return {r["id"]: r["status"] for r in c.execute(
                "SELECT id, status FROM tg_listings WHERE broker_id=? AND status!='deleted'", (uid,))}

    def holds(self, uid):
        with closing(db.connect()) as c:
            return [dict(r) for r in c.execute(
                "SELECT * FROM listing_duplicate_holds WHERE broker_id=? ORDER BY created_at", (uid,))]

    def sent_to(self, uid, mark):
        return [m for m in self.outbox[mark:] if m.get("kind") == "send" and m.get("chat_id") == uid]

    # -- the two kinds of held post (as the probe built them, cb586e39) -----------------------
    async def held_paste_draft(self, uid):
        """Kind (a): old home X saved; POST_P forwarded as an album -> question held on a paste draft."""
        x_id = await self.saved_x(uid)
        await self.forward(uid, door="album", tag="p")
        holds = [h for h in self.holds(uid) if h["held_kind"] == "paste_draft" and h["status"] == "open"]
        self.assertEqual(len(holds), 1, f"fixture: no paste-draft question: {self.holds(uid)} {self.shape(uid)}")
        self.assertEqual(set(self.homes(uid)), {x_id}, "fixture: the held post already made a home")
        return x_id, holds[0]

    async def held_draft_listing(self, uid):
        """Kind (b): old home X saved; POST_P pasted by hand + Lưu -> draft L1 (fields missing); the
        report-after-saving question is written on L1 (held_kind='listing')."""
        x_id = await self.saved_x(uid)
        await self.forward(uid, door="hand_album", tag="p")
        new = [i for i in self.homes(uid) if i != x_id]
        self.assertEqual(len(new), 1, f"fixture: hand paste made {new}")
        l1 = new[0]
        self.assertIn(self.homes(uid)[l1], DRAFT_STATUSES, "fixture: L1 is not a draft")
        # [shortcut] the photo-store event after the hashes land (media/photo_store.py:127 ->
        # review_queue.notice_and_notify), with the notifier the bot registers at start (bot.py:2204).
        from intake import feat_intake, review_queue
        bot = self.ctx(uid).bot

        async def _notifier(broker_id, hold):
            await feat_intake.send_duplicate_notice(bot, broker_id, hold)
        review_queue.set_duplicate_notifier(_notifier)
        self.addCleanup(review_queue.set_duplicate_notifier, None)
        await review_queue.notice_and_notify(uid, l1)
        holds = [h for h in self.holds(uid) if h["held_kind"] == "listing" and h["draft_id"] == l1
                 and h["status"] == "open"]
        self.assertEqual(len(holds), 1, f"fixture: no question on L1: {self.holds(uid)}")
        self.assertIn(x_id, holds[0]["old_ids"], "fixture: the question does not name X")
        return x_id, l1, holds[0]

    async def run_expiry(self, uid, seconds=HOLD_TTL):
        """Move the clock, run the real hourly job (bot.py:200) with the test bot; return what it sent uid."""
        from bot import _expire_duplicate_holds_job
        self.clock.advance(seconds)
        mark = len(self.outbox)
        await _expire_duplicate_holds_job(SimpleNamespace(bot=self.ctx(uid).bot))
        return self.sent_to(uid, mark)

    def draft_for_post(self, uid, x_id):
        """Kind (a) after expiry: the draft made from the held post (Q1)."""
        from db.paste_drafts import _normal_intake_text
        rows = []
        for lid, status in self.homes(uid).items():
            if lid == x_id:
                continue
            row = db.get_listing(lid)
            if _normal_intake_text(row.get("raw_text")) == _normal_intake_text(rc.POST_P):
                rows.append((lid, status))
        return rows

    def assert_parked_notice(self, msgs, uid, name, why):
        """Q2 (spec section 3): one message, pronoun first, says Nháp, names the post, never 'đã bỏ'."""
        from core.utils import get_pronoun
        self.assertEqual(len(msgs), 1, f"{why}: expected one expiry message, got {[m['text'] for m in msgs]}")
        text = msgs[0]["text"] or ""
        self.assertTrue(text.startswith(get_pronoun(uid).capitalize() + " ơi"), f"{why}: pronoun: {text}")
        self.assertIn("để vào Nháp", text, f"{why}: does not say the post went to Nháp: {text}")
        self.assertIn(name, text, f"{why}: the post is not named: {text}")
        self.assertNotIn("đã bỏ", text, f"{why}: still says the post was dropped: {text}")

    def assert_labelled(self, uid, lid, x_id, why):
        """Q1 label (spec section 2): Nháp list item and detail carry possible_duplicate -> X."""
        st, body = web_call("GET", "/api/listings?status=draft&limit=50", None, uid)
        self.assertEqual(st, 200, f"{why}: /api/listings?status=draft -> {st}")
        hit = [i for i in _items(body) if i.get("id") == lid]
        self.assertEqual(len(hit), 1, f"{why}: draft {lid} not in Nháp: {[i.get('id') for i in _items(body)]}")
        pdup = hit[0].get("possible_duplicate") or {}
        self.assertEqual(pdup.get("old_id"), x_id, f"{why}: Nháp item has no label -> X: {hit[0].get('possible_duplicate')}")
        self.assertIn("Có thể trùng căn", pdup.get("label_vi") or "", f"{why}: label text: {pdup}")
        self.assertIn(self.name_of(x_id), pdup.get("label_vi") or "", f"{why}: label does not name X: {pdup}")
        st, detail = web_call("GET", f"/api/listing/{lid}", None, uid)
        self.assertEqual(st, 200, f"{why}: detail -> {st}")
        dd = (detail.get("listing") if isinstance(detail, dict) and "listing" in detail else detail) or {}
        self.assertEqual((dd.get("possible_duplicate") or {}).get("old_id"), x_id,
                         f"{why}: detail has no label -> X: {dd.get('possible_duplicate')}")
        st, cx = web_call("GET", "/api/canxem", None, uid)
        self.assertEqual(st, 200)
        drafts = [i for i in _items(cx) if i.get("kind") == "draft" and i.get("id") == lid]
        self.assertEqual(len(drafts), 1, f"{why}: draft not in Cần xem: {[(i.get('kind'), i.get('id')) for i in _items(cx)]}")
        # intake/review_queue.py:209 draft item: old_id = the old home it may duplicate
        self.assertEqual(drafts[0].get("old_id"), x_id, f"{why}: Cần xem item does not name X: {drafts[0]}")


# ======================================================================================
# Q1 + Q2, kind (a): the held paste draft becomes a draft at expiry
# ======================================================================================
class TestQ1_PasteDraftKept(DupExpCase):
    async def test_a1_expiry_makes_a_labelled_draft_and_says_so(self):
        uid = self.broker(phone="0905123456")
        x_id, hold = await self.held_paste_draft(uid)
        sent = await self.run_expiry(uid)
        made = self.draft_for_post(uid, x_id)
        self.assertEqual(len(made), 1, f"Q1: the held post did not become ONE home: {made} {self.homes(uid)}")
        lid, status = made[0]
        self.assertEqual(status, "draft", f"Q1: it must be a draft, is {status}")
        self.assertEqual(set(self.homes(uid)), {x_id, lid}, f"Q1: extra homes: {self.homes(uid)}")
        from media import listing_photos
        self.assertEqual(listing_photos.photo_count(listing_photos.list_entries(db.get_listing(lid))), 3,
                         "Q1: the three photos of the post are not on the draft")
        # spec 2.1: the copy now lives in the draft only; the paste-draft row is consumed
        with closing(db.connect()) as c:
            left = c.execute("SELECT COUNT(*) FROM paste_drafts WHERE id=?", (hold["draft_id"],)).fetchone()[0]
        self.assertEqual(left, 0, "Q1: the paste-draft copy is still kept beside the draft")
        self.assert_parked_notice(sent, uid, _post_name(rc.POST_P), "Q2 kind a")
        self.assert_labelled(uid, lid, x_id, "Q1 kind a")
        # the next hourly runs say nothing more and keep the draft (no loop through a new question)
        again = await self.run_expiry(uid, seconds=3 * DAY)
        self.assertEqual([m["text"] for m in again], [], "Q1: the draft was announced again")
        self.assertEqual(set(self.homes(uid)), {x_id, lid}, f"Q1: a later run changed the homes: {self.homes(uid)}")

    async def test_a2_decide_same_home_from_can_xem(self):
        """'Mở ra quyết được': Cần xem -> Cùng căn (draft/update with X) folds the draft into X."""
        uid = self.broker(phone="0905123456")
        x_id, _ = await self.held_paste_draft(uid)
        await self.run_expiry(uid)
        made = self.draft_for_post(uid, x_id)
        self.assertEqual(len(made), 1, f"Q1: no draft to decide on: {self.homes(uid)}")
        lid = made[0][0]
        # webapp/api_canxem.py:16 ACTIONS['draft'] = delete/update/keep; update -> review_queue.draft_update
        st, body = web_call("POST", f"/api/canxem/draft/{lid}/update", {"old_id": x_id}, uid)
        self.assertEqual(st, 200, f"Q1: deciding 'cùng căn' failed: {st} {body}")
        self.assertEqual(set(self.homes(uid)), {x_id}, f"Q1: the draft is still there after 'cùng căn': {self.homes(uid)}")

    async def test_a3_seven_day_draft_reminder_applies(self):
        """spec 2.4: the draft is an ordinary draft; 7 days after it was made the one reminder names it."""
        uid = self.broker(phone="0905123456")
        x_id, _ = await self.held_paste_draft(uid)
        await self.run_expiry(uid)
        self.assertEqual(len(self.draft_for_post(uid, x_id)), 1, f"Q1: no draft: {self.homes(uid)}")
        sent = await self.run_expiry(uid, seconds=7 * DAY + 3600)
        from intake import review_queue
        # intake/review_queue.py:1333 draft_nudge_text
        self.assertTrue(any(review_queue.draft_nudge_text(1) in (m["text"] or "") for m in sent),
                        f"Q1: no 7-day draft reminder: {[m['text'] for m in sent]}")


# ======================================================================================
# Q1 + Q2, kind (b): the held draft listing stays, labelled; the message no longer says 'đã bỏ'
# ======================================================================================
class TestQ1_DraftListingKept(DupExpCase):
    async def test_b1_expiry_keeps_the_draft_labelled_and_says_nhap(self):
        uid = self.broker(phone="0905123456")
        x_id, l1, _ = await self.held_draft_listing(uid)
        sent = await self.run_expiry(uid)
        self.assertIn(self.homes(uid).get(l1), DRAFT_STATUSES, f"Q1: L1 is no longer a draft: {self.homes(uid)}")
        self.assertEqual(set(self.homes(uid)), {x_id, l1})
        self.assert_parked_notice(sent, uid, _post_name(rc.POST_P), "Q2 kind b")
        self.assert_labelled(uid, l1, x_id, "Q1 kind b")


# ======================================================================================
# Q3: sending the same post again never makes another home (root cause: spec section 1)
# ======================================================================================
class TestQ3_NoSecondHome(DupExpCase):
    async def resend_by_hand(self, uid, target, why, tag="q"):
        before = self.homes(uid)
        mark = await self.forward(uid, door="hand_album", tag=tag)
        after = self.homes(uid)
        self.assertEqual(set(after), set(before),
                         f"{why}: the hand-pasted repeat made a home: new={sorted(set(after) - set(before))} "
                         f"texts={[(m.get('text') or '')[:90] for m in self.messages(mark)]}")
        self.assertTrue(self.message_with_button_for(mark, target),
                        f"{why}: nothing points at the home that exists ({target}): "
                        f"{[(m.get('text') or '')[:90] for m in self.messages(mark)]}")

    async def test_c1_hand_resend_after_expiry_kind_b(self):
        """The probe's bug (c): held draft L1 expired, the same post pasted by hand again."""
        uid = self.broker(phone="0905123456")
        x_id, l1, _ = await self.held_draft_listing(uid)
        await self.run_expiry(uid)
        await self.resend_by_hand(uid, l1, "Q3 after expiry")

    async def test_c2_hand_resend_while_question_open_past_ten_minutes(self):
        """Same bug without any expiry: the trigger is the 10-minute repeat window, not the job."""
        uid = self.broker(phone="0905123456")
        x_id, l1, _ = await self.held_draft_listing(uid)
        self.clock.advance(REPEAT_WINDOW)
        await self.resend_by_hand(uid, l1, "Q3 question open, +11 min")

    async def test_c3_held_draft_published_then_hand_resend(self):
        """Held draft L1 expired, the broker opens it in the mini app and taps Đăng (decides 'căn khác'),
        then pastes the same post again: it points at L1, no second home."""
        uid = self.broker(phone="0905123456")
        x_id, l1, _ = await self.held_draft_listing(uid)
        await self.run_expiry(uid)
        fields = dict(rc.FULL_FIELDS, available_from=datetime.date.today().isoformat())
        # webapp/server.py:561 PUT /api/listing/{id}; webapp/api.py:775 a complete draft is submitted;
        # duplicate_action 'new' = the broker answered the app's duplicate question with 'still publish'.
        st, body = web_call("PUT", f"/api/listing/{l1}", {"fields": fields, "duplicate_action": "new"}, uid)
        self.assertEqual(st, 200, f"fixture: Đăng failed: {st} {body}")
        self.assertEqual(self.homes(uid).get(l1), "submitted", f"fixture: L1 not published: {self.homes(uid)}")
        self.clock.advance(DAY)
        await self.resend_by_hand(uid, l1, "Q3 published draft")

    async def test_c4_resend_after_expiry_kind_a_points_at_the_draft(self):
        """Kind (a) after expiry is a draft D (Q1): forwarding or pasting the post again points at D."""
        for door in ("album", "hand_album"):
            uid = self.broker(phone="0905123456")
            x_id, _ = await self.held_paste_draft(uid)
            await self.run_expiry(uid)
            made = self.draft_for_post(uid, x_id)
            self.assertEqual(len(made), 1, f"Q1 ({door}): no draft after expiry: {self.homes(uid)}")
            d = made[0][0]
            before = self.homes(uid)
            mark = await self.forward(uid, door=door, tag="q")
            self.assertEqual(set(self.homes(uid)), set(before),
                             f"Q3 ({door}): a second home: {sorted(set(self.homes(uid)) - set(before))}")
            self.assertTrue(self.message_with_button_for(mark, d),
                            f"Q3 ({door}): nothing points at the draft {d}: "
                            f"{[(m.get('text') or '')[:90] for m in self.messages(mark)]}")


# ======================================================================================
# Q4 (CONTROL, green on main): an answered 'Căn khác' pair is not asked again on a resend
# ======================================================================================
class TestQ4_AnsweredPairNotReasked(DupExpCase):
    async def assert_x_not_reasked(self, door):
        uid = self.broker(phone="0905123456")
        # refwd_common.x_and_n1: X saved, POST_P forwarded, 'Vẫn tạo mới' (feat_intake.py:3589) = 'Căn khác' -> N1
        x_id, n1 = await self.x_and_n1(uid)
        mark = await self.forward(uid, door=door, tag="q")
        carrying_x = self.message_with_button_for(mark, x_id)
        self.assertEqual(carrying_x, [],
                         f"Q4 ({door}): the answered pair (post, X) is asked again: "
                         f"{[(m.get('text') or '')[:120] for m in carrying_x]} {self.dup_buttons(mark)}")
        self.assertTrue(self.message_with_button_for(mark, n1),
                        f"Q4 ({door}): the resend is not tied to N1 at all: "
                        f"{[(m.get('text') or '')[:90] for m in self.messages(mark)]}")

    async def test_d1_forwarded_resend_does_not_reask_x(self):
        await self.assert_x_not_reasked("album")

    async def test_d2_hand_resend_does_not_reask_x(self):
        await self.assert_x_not_reasked("hand_album")
