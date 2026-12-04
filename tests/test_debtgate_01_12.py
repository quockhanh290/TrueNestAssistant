"""DEBTGATE (Khanh 01/12/2026): a broker whose fee is unpaid MORE THAN 7 DAYS after the deal closed cannot publish.

Spec: docs/design/debtgate-spec-2026-12-01.md (approved with ui/mock-debtgate-2026-12-01/), decisions in memory
project-debtgate-01-12 (they win where the spec differs):
- the block is AT PUBLISH (write_core.submit_listing, the one door for bot, group, Zalo/WA bridge and web); intake keeps
  taking text/photos/forwards as drafts;
- the bot answers a blocked "Luu" with C1 + a WebApp button "Da thanh toan" -> /v3/pay; the draft stays a draft;
- exceptions: viewing callbacks (vw:), deals (deal:), rented reports (rented:/qrented:/setstatus:) keep working;
- photos sent into the bot are never a bill any more: no pay:isbill: button, no "co phai bill" question, on any path;
- one bill photo pays ALL overdue fees (one bill group); an AI looks at the photo first:
  bill -> ops; not a bill -> error, nothing sent; AI error/quota -> ops with "AI chua xem duoc";
  the broker's "Day dung la bill, gui admin xem" (manual) -> ops with "AI cho la khong phai bill";
- a bill waiting for review still blocks; approval pays every fee of the group and re-shows the held draft with its
  Luu button (no auto-post); rejection keeps the draft and the block;
- the home API carries the "Phi can thanh toan" line (total + count of overdue fees).

CONTRACT (names the code must provide; everything else reuses what exists):
1. db.deals.overdue_fees(broker_id, now=None, path=None) -> {"count": int, "total_vnd": int,
   "oldest_overdue_days": int, "deal_ids": [ids]}; count 0 when nothing is overdue. Overdue = fee owed
   (db.gate.fee_owed_for_deal) and closed_at older than 7 days. "oldest_overdue_days" = days PAST the 7-day mark.
   A fee whose bill waits for review is still overdue (it still blocks).
2. listings.write_core.submit_listing(...) with overdue fees returns {"ok": False, "kind": "debt_overdue",
   "listing_id": <id>, "submitted": False, "debt": <overdue_fees dict>} and leaves the listing status "draft"
   (a new listing is created as a draft, not discarded).
3. Bot "Luu" (cfm:save:<lid>) blocked -> message with C1 ("Em chua dang tin nay duoc", "<n> khoan", total
   "4.500.000", "quá hạn <d> ngày") + an InlineKeyboardButton "Đã thanh toán" with web_app.url containing "/v3/pay".
4. webapp.api.create_listing blocked -> (body, 402) with body["error"] == "debt_overdue", body["listing_id"] = the kept
   draft, body["error_vi"] containing "Em chưa đăng tin này được".
5. account.bill_vision.classify_bill(photo: bytes) -> "bill" | "not_bill" | "unavailable" (may also raise; a raise
   counts as "unavailable"). Tests replace it; no network.
6. POST /api/pay/bill (raw image body, same auth/content checks as /api/deal/<id>/fee-bill); "?manual=1" = the
   "Day dung la bill" button. 200 {"ok": true, ...} when sent to ops as ONE bill group (db bill_groups "many:" id when
   2+ fees) covering every overdue fee; 422 {"error": "not_bill", "error_vi": ...} when the AI says not a bill;
   409 {"error": "no_fee_due"} when nothing is overdue. The ops caption carries "AI: là bill" /
   "AI chưa xem được" / "AI cho là không phải bill".
7. account.admin_billing.decide_bill (unchanged name) on that group: the notice carries text "Bill đã được duyệt" and
   a "reply_markup" (Telegram JSON dict or InlineKeyboardMarkup) with "cfm:save:<draft id>" for each draft the gate
   held; on reject the notice text has "Bill chưa được duyệt" and a web_app button to /v3/pay.
8. webapp.api.get_today(broker_id) body["fee_due"] = {"count", "total_vnd", "oldest_overdue_days"} when overdue,
   falsy (None/absent) otherwise.
Existing tests that pin the old bill-on-photo behaviour (tests/test_billbtn2_30_11.py, tests/test_albumbill_01_12.py,
DEBTPHOTO/DEBTPHOTO2 tests) are superseded by this file.

ACCEPTANCE FILE: the coder does not edit, rename, skip or xfail tests here.
Run: python -m pytest tests/test_debtgate_01_12.py -q --timeout=120
"""
import http.client
import json
import os
import sys
import threading
import time
import types
import urllib.request
from io import BytesIO
from unittest.mock import AsyncMock, patch

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import bot  # noqa: E402
import db  # noqa: E402
from core import config  # noqa: E402
from db.core import connect  # noqa: E402
from intake import feat_intake  # noqa: E402
import test_fix5_photo_then_text_29_11 as fix5  # noqa: E402  (module import: pytest must not collect its class)
import test_fix5b_real_state_29_11 as b  # noqa: E402

tf = fix5.tf
DAY = 86400
VNG = "Võ Nguyên Giáp, Sơn Trà, 70m2"
C1_HEAD = "Em chưa đăng tin này được"
BILL_PREFIXES = ("pay:isbill:", "pay:receipt_yes", "pay:receipt_no")
BILL_QUESTION = "có phải bill"


# ---------------------------------------------------------------- shared fixtures
def _sql(query, args=()):
    conn = connect()
    try:
        conn.execute(query, args)
        conn.commit()
    finally:
        conn.close()


def fee_deal(broker, *, age_days, fee=1_500_000, commission=5_000_000, name="Lan"):
    """A TrueNest-client deal closed age_days ago, fee charged and unpaid (as test_v3_qa3_server builds one)."""
    closed = time.time() - age_days * DAY - 3600
    did = db.create_deal(broker, client_id=None, client_name=name, commission_vnd=commission, closed_at=closed)
    _sql("UPDATE deals SET source='truenest', fee_reason='charged', fee_rate=0.3, fee_vnd=?, closed_at=? WHERE id=?",
         (fee, closed, did))
    return did


def free_deal(broker, *, age_days):
    """An own-client deal: no TrueNest fee (fee_owed_for_deal == False), however old."""
    closed = time.time() - age_days * DAY - 3600
    did = db.create_deal(broker, client_id=None, client_name="Own", commission_vnd=5_000_000, closed_at=closed)
    _sql("UPDATE deals SET source='own', fee_reason='own_client', fee_rate=0, fee_vnd=0, closed_at=? WHERE id=?",
         (closed, did))
    assert not db.unpaid_deals(broker) or all(d["id"] != did for d in db.unpaid_deals(broker)), \
        "premise: a no-fee deal is not a debt"
    return did


def two_overdue(broker):
    """The mock's numbers: oldest closed 26 days ago (19 days past the 7-day mark), total 4.500.000."""
    return [fee_deal(broker, age_days=26, fee=1_500_000, name="Lan"),
            fee_deal(broker, age_days=10, fee=3_000_000, name="Minh")]


def web_fields(**extra):
    value = {"price_vnd": 12_500_000, "district": "Sơn Trà", "street": "Đường Hồ Nghinh",
             "primary_phone": "0905123456", "bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
             "furnishing": "full", "available_from": __import__("datetime").date.today().isoformat(),
             "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"}
    value.update(extra)
    return value


def core_submit(broker, photo="a"):
    from listings import write_core
    from media.listing_photos import add_entry
    return write_core.submit_listing(
        broker, raw_text="Cho thuê căn 2PN Hồ Nghinh 12,5tr", parsed=web_fields(),
        photos=add_entry([], web_url="/media/" + photo * 32 + ".jpg"),
        source="webapp", duplicate_action="new")


def markup_buttons(markup):
    """[(text, callback_data, web_app_url)] of an InlineKeyboardMarkup or a Telegram JSON dict."""
    if markup is None:
        return []
    if isinstance(markup, str):
        markup = json.loads(markup)
    out = []
    if isinstance(markup, dict):
        for row in markup.get("inline_keyboard", []):
            for btn in row:
                out.append((btn.get("text") or "", btn.get("callback_data") or "",
                            ((btn.get("web_app") or {}).get("url")) or ""))
        return out
    for row in getattr(markup, "inline_keyboard", None) or []:
        for btn in row:
            web = getattr(btn, "web_app", None)
            out.append((btn.text or "", btn.callback_data or "", getattr(web, "url", "") or ""))
    return out


# ================================================================ 1-2. the threshold and the core gate
@pytest.fixture
def core_db(monkeypatch, tmp_path):
    # FEETOGGLE 04/12: nợ chỉ chặn/nhắc khi đang thu phí (Q1 «treo»)
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")
    path = str(tmp_path / "debtgate.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(77501, "77501", "Broker A")
    db.update_broker(77501, phone="0905123456", tier="free")
    return 77501


def test_overdue_fees_counts_only_fees_past_seven_days(core_db):
    from db import deals
    me = core_db
    fee_deal(me, age_days=6)
    assert deals.overdue_fees(me)["count"] == 0
    fee_deal(me, age_days=7)      # 7 days and 1 hour: not yet past the mark (the mark is "more than 7 days")
    got = deals.overdue_fees(me)
    assert got["count"] == 0, got
    two_overdue(me)
    got = deals.overdue_fees(me)
    assert got["count"] == 2 and got["total_vnd"] == 4_500_000, got
    assert got["oldest_overdue_days"] == 19, "days past the 7-day mark, not days since the deal: %r" % (got,)


def test_seven_day_old_fee_does_not_block(core_db):
    me = core_db
    fee_deal(me, age_days=7)
    result = core_submit(me)
    assert result.get("submitted") is True, result
    assert db.get_listing(result["listing_id"])["status"] == "submitted"


def test_eight_day_old_fee_blocks_and_keeps_the_draft(core_db):
    me = core_db
    fee_deal(me, age_days=8)
    result = core_submit(me)
    assert result.get("kind") == "debt_overdue" and result.get("ok") is False, result
    assert result.get("submitted") is False
    assert db.get_listing(result["listing_id"])["status"] == "draft", "the post is kept as a draft, not dropped"
    assert result["debt"]["count"] == 1


def test_no_fee_deal_never_blocks(core_db):
    me = core_db
    free_deal(me, age_days=40)
    result = core_submit(me)
    assert result.get("submitted") is True, result


def test_web_create_listing_is_refused_with_a_clear_code(core_db):
    from webapp import api
    me = core_db
    two_overdue(me)
    body, status = api.create_listing(me, {"fields": web_fields(photo_add_urls=["/media/" + "c" * 32 + ".jpg"])})
    assert status == 402 and body.get("error") == "debt_overdue", (status, body)
    assert C1_HEAD in (body.get("error_vi") or ""), body
    assert db.get_listing(body["listing_id"])["status"] == "draft"


def test_web_create_listing_without_debt_posts_as_before(core_db):
    from webapp import api
    me = core_db
    fee_deal(me, age_days=3)
    body, status = api.create_listing(me, {"fields": web_fields(photo_add_urls=["/media/" + "d" * 32 + ".jpg"])})
    assert status == 201 and body.get("status") == "submitted", (status, body)


# ================================================================ 7. home line "Phi can thanh toan"
def test_home_api_carries_the_fee_due_line(core_db):
    from webapp import api
    me = core_db
    body, status = api.get_today(me)
    assert status == 200 and not body.get("fee_due"), body.get("fee_due")
    fee_deal(me, age_days=4)                     # not overdue yet: no line
    body, _ = api.get_today(me)
    assert not body.get("fee_due"), body.get("fee_due")
    two_overdue(me)
    body, _ = api.get_today(me)
    due = body.get("fee_due") or {}
    assert due.get("count") == 2 and due.get("total_vnd") == 4_500_000, due
    assert due.get("oldest_overdue_days") == 19, due


# ================================================================ 2-4. the bot: Luu, exceptions, photos
class DebtGateBotTest(tf.LinhFlowTest):
    """Real handlers (bot.on_callback, feat_intake.on_photo) on a real temp DB; debts are real deals rows."""

    async def asyncSetUp(self):
        await super().asyncSetUp()
        from core import group_intake
        group_intake._albums.clear()
        group_intake._recent_post.clear()
        getattr(group_intake, "_held_photos", {}).clear()
        getattr(feat_intake, "_quiet_photos", {}).clear()
        bot._broker_flood.clear()
        # FEETOGGLE 04/12: nợ chỉ chặn/nhắc khi đang thu phí (Q1 «treo»)
        self._p_fee = patch.dict(os.environ, {"TRUENEST_FEE_ENABLED": "true"})
        self._p_fee.start()
        self._p_url = patch.object(config, "WEBAPP_URL", "https://app.test")
        self._p_url.start()
        # DEFAULTS1's one-time "4 usual terms" question would stop the first save; it is not under test here.
        from intake import defaults_onboard
        self._p_defaults = patch.object(defaults_onboard, "maybe_ask", AsyncMock(return_value=False))
        self._p_defaults.start()

    async def asyncTearDown(self):
        self._p_defaults.stop()
        self._p_url.stop()
        self._p_fee.stop()
        quiet = getattr(feat_intake, "_quiet_photos", {})
        for entry in list(quiet.values()):
            if entry.get("timer"):
                entry["timer"].cancel()
        quiet.clear()
        await super().asyncTearDown()

    # borrowed real-path helpers (FIX5 / FIX5b harness)
    ctx = fix5.Fix5PhotoThenTextTest.ctx
    finish = fix5.Fix5PhotoThenTextTest.finish
    private_photo = fix5.Fix5PhotoThenTextTest.private_photo
    said = fix5.Fix5PhotoThenTextTest.said
    mark = b.Fix5bRealStateTest.mark
    buttons_since = b.Fix5bRealStateTest.buttons_since
    listing_with = b.Fix5bRealStateTest.listing_with
    keep = b.Fix5bRealStateTest.keep
    open_card = b.Fix5bRealStateTest.open_card

    def card_id(self, uid):
        """The waiting card's draft, completed (the TEST7 post lacks 4 required terms; the gate, not the missing-field
        questions, is under test)."""
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        parsed = dict(db.get_listing(lid).get("parsed") or {})
        for k, v in (("bathrooms", 1.0), ("available_from", __import__("datetime").date.today().isoformat()),
                     ("min_lease_months", 1), ("deposit_months", 1), ("pet_policy", "ask")):
            parsed.setdefault(k, v)
            if parsed.get(k) in (None, ""):
                parsed[k] = v
        db.update_listing(lid, parsed=parsed, missing_fields=[])
        return lid

    def messages_since(self, mark):
        return [m for m in self.outbox[mark:] if m["kind"] in ("send", "edit")]

    def all_buttons_since(self, mark):
        out = []
        for m in self.outbox[mark:]:
            out.extend(markup_buttons(m.get("markup")))
        return out

    async def save(self, uid, lid):
        m = self.mark()
        await self.cb(uid, f"cfm:save:{lid}")
        await self.drain(30)
        return m

    # -------- 2. Luu while overdue
    async def test_save_while_overdue_keeps_the_draft_and_asks_for_the_fee(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        two_overdue(uid)
        lid = self.card_id(uid)
        m = await self.save(uid, lid)
        self.assertEqual(db.get_listing(lid)["status"], "draft")
        texts = [x.get("text") or "" for x in self.messages_since(m)]
        c1 = [t for t in texts if C1_HEAD in t]
        self.assertTrue(c1, texts)
        self.assertIn("2 khoản", c1[-1])
        self.assertIn("4.500.000", c1[-1])
        self.assertIn("19 ngày", c1[-1], "days past the 7-day mark of the oldest fee")
        pay = [btn for btn in self.all_buttons_since(m) if "/v3/pay" in btn[2]]
        self.assertTrue(pay, self.all_buttons_since(m))
        self.assertEqual(pay[0][0], "Đã thanh toán")

    async def test_save_without_overdue_fee_posts_as_before(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        fee_deal(uid, age_days=5)                    # owes, but not past 7 days
        lid = self.card_id(uid)
        m = await self.save(uid, lid)
        self.assertEqual(db.get_listing(lid)["status"], "submitted", [x.get("text") for x in self.messages_since(m)])
        self.assertFalse([x for x in self.messages_since(m) if C1_HEAD in (x.get("text") or "")])

    async def test_after_fees_are_paid_the_held_draft_saves(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        deals = two_overdue(uid)
        lid = self.card_id(uid)
        await self.save(uid, lid)
        self.assertEqual(db.get_listing(lid)["status"], "draft")
        for did in deals:
            db.mark_deal_paid(did)
        self.ctx(uid).user_data.clear()      # the re-shown card arrives later, from the approval notice
        await self.save(uid, lid)
        self.assertEqual(db.get_listing(lid)["status"], "submitted")

    async def test_bill_waiting_for_review_still_blocks(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        for did in two_overdue(uid):
            db.set_deal_bill_sent(did, time.time())
        lid = self.card_id(uid)
        m = await self.save(uid, lid)
        self.assertEqual(db.get_listing(lid)["status"], "draft")
        self.assertTrue([x for x in self.messages_since(m) if C1_HEAD in (x.get("text") or "")])

    # -------- 3. exceptions: viewing, deal, rented
    def _home(self, uid, status="submitted"):
        return self.listing(uid, status=status)["id"]

    async def test_viewing_callback_works_while_overdue(self):
        uid = self.broker(phone="0905123456")
        two_overdue(uid)
        lid = self._home(uid)
        vid = db.create_viewing(uid, client_name="Khách", listing_id=lid, scheduled_at=time.time() + 3 * DAY,
                                status="pending")
        m = self.mark()
        await self.cb(uid, f"vw:dc:{vid}")
        self.assertNotEqual(db.get_viewing(vid)["status"], "pending")
        self.assertFalse([x for x in self.messages_since(m) if C1_HEAD in (x.get("text") or "")])

    async def test_deal_callback_works_while_overdue(self):
        uid = self.broker(phone="0905123456")
        two_overdue(uid)
        m = self.mark()
        await self.cb(uid, "deal:new")
        out = self.messages_since(m)
        self.assertTrue(out, "deal:new answered nothing")
        self.assertFalse([x for x in out if C1_HEAD in (x.get("text") or "")], out)

    async def test_rented_reports_work_while_overdue(self):
        uid = self.broker(phone="0905123456")
        two_overdue(uid)
        a, b2, c = self._home(uid), self._home(uid), self._home(uid)
        await self.cb(uid, f"rented:{a}:0:s:a")
        await self.cb(uid, f"qrented:{b2}")
        await self.cb(uid, f"setstatus:{c}:rented:0:s:a")
        self.assertEqual([db.get_listing(x)["status"] for x in (a, b2, c)], ["rented"] * 3)

    # -------- 4. photos are never a bill
    def assert_no_bill_offer(self, m):
        datas = self.buttons_since(m)
        self.assertFalse([d for d in datas if d.startswith(BILL_PREFIXES)], datas)
        texts = [x.get("text") or "" for x in self.messages_since(m)]
        self.assertFalse([t for t in texts if BILL_QUESTION in t], texts)

    async def test_photo_with_caption_while_overdue_opens_the_card_without_bill_question(self):
        uid = self.broker(phone="0905123456")
        two_overdue(uid)
        m = self.mark()
        await self.private_photo(uid, "card0", caption=b.POST_VNG)
        await self.finish(uid)
        self.assert_no_bill_offer(m)
        self.assertIsNotNone(self.ctx(uid).user_data.get("confirming"), "intake keeps working: the draft card opens")

    async def test_loose_photo_without_card_has_no_bill_offer(self):
        uid = self.broker(phone="0905123456")
        two_overdue(uid)
        m = self.mark()
        await self.private_photo(uid, "lone1")
        await self.finish(uid)
        held = getattr(feat_intake, "_quiet_photos", {}).get(uid)
        if held:
            await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
            await self.drain(30)
        self.assert_no_bill_offer(m)

    async def test_photo_into_waiting_card_has_no_bill_offer(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        two_overdue(uid)
        m = self.mark()
        await self.private_photo(uid, "one1")
        self.assert_no_bill_offer(m)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "one1"],
                         "the photo still goes to the draft")

    async def test_photo_into_card_being_edited_has_no_bill_offer(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        two_overdue(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        await self.cb(uid, "cfm:edit:" + self.card_id(uid))
        m = self.mark()
        await self.private_photo(uid, "s1")
        self.assert_no_bill_offer(m)
        self.assertEqual(self.listing_with(uid, VNG)["photo_file_ids"], ["card0", "s1"])

    async def test_which_post_question_has_no_bill_offer(self):
        uid = self.broker(phone="0905123456")
        await self.open_card(uid)
        two_overdue(uid)
        self.keep(uid, [b.KEPT_1, b.KEPT_3])
        m = self.mark()
        await self.private_photo(uid, "c1")
        held = feat_intake._quiet_photos[uid]
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain(30)
        self.assertTrue(any(d.startswith("paste:new:") for d in self.buttons_since(m)), self.buttons_since(m))
        self.assert_no_bill_offer(m)

    async def test_album_has_no_bill_offer(self):
        uid = self.broker(phone="0905123456")
        two_overdue(uid)
        m = self.mark()
        gid = "mgDG"
        for fid in ("al1", "al2"):
            msg = fix5._real_private_msg(uid, photo_ids=[fid], media_group_id=gid)
            msg.set_bot(self.ctx(uid).bot)
            await feat_intake.on_photo(tf.MockUpdate(message=msg), self.ctx(uid))
        entry = feat_intake._media_groups.get(f"{uid}:{gid}")
        if entry is not None and entry.get("processed_at") is None:
            await feat_intake._flush_media_group(f"{uid}:{gid}", self.ctx(uid))
            await self.drain(30)
        self.assert_no_bill_offer(m)


# ================================================================ 5-6. /api/pay/bill, AI, ops, approval
A = 77601
ADMIN = 99011
AUTH = {"tok-a": A}
PAY_ROUTE = "/api/pay/bill"


def _jpeg(color="red"):
    from PIL import Image
    out = BytesIO()
    Image.new("RGB", (40, 30), color).save(out, "JPEG")
    return out.getvalue()


@pytest.fixture
def w(monkeypatch, tmp_path):
    # FEETOGGLE 04/12: nợ chỉ chặn/nhắc khi đang thu phí (Q1 «treo»)
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")
    from tgkit import admin_notify
    from webapp import server
    path = str(tmp_path / "paybill.db")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db()
    db.get_or_create_broker(A, str(A), "Broker A")
    db.update_broker(A, phone="0905123456", tier="free")
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN, raising=False)
    monkeypatch.setenv("ADMIN_TELEGRAM_ID", str(ADMIN))
    monkeypatch.setenv("OPS_BOT_TOKEN", "ops-token")
    monkeypatch.setenv("TRUENEST_ENV", "staging")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "broker-token")
    monkeypatch.setattr(config, "BOT_TOKEN", "broker-token", raising=False)
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.test", raising=False)

    state = types.SimpleNamespace(sent=[], ai_calls=0)

    def fake_post_photo(token, payload, photo):
        state.sent.append({"token": token, "payload": payload, "photo": bytes(photo)})
        return {"ok": True}

    def no_network(*_a, **_k):
        raise AssertionError("no real network in tests")

    monkeypatch.setattr(admin_notify, "_post_photo", fake_post_photo)
    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    monkeypatch.setattr(server, "validate_init_data", lambda value, token: {"id": AUTH[value]} if value in AUTH else None)

    def set_ai(verdict):
        """verdict: "bill" | "not_bill" | "unavailable" | an Exception instance (raised)."""
        from account import bill_vision   # contract 5

        def fake(photo):
            state.ai_calls += 1
            if isinstance(verdict, Exception):
                raise verdict
            return verdict
        monkeypatch.setattr(bill_vision, "classify_bill", fake)

    state.set_ai = set_ai
    state.monkeypatch = monkeypatch
    monkeypatch.setattr(server, "_manual_bill_sends", {})
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    state.port = srv.server_address[1]
    try:
        yield state
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def post_pay_bill(w, data, manual=False, auth="tok-a"):
    c = http.client.HTTPConnection("127.0.0.1", w.port, timeout=15)
    h = {"Content-Type": "image/jpeg"}
    if auth:
        h["X-Telegram-Init-Data"] = auth
    try:
        c.request("POST", PAY_ROUTE + ("?manual=1" if manual else ""), data, h)
        r = c.getresponse()
        raw = r.read()
    finally:
        c.close()
    try:
        return r.status, json.loads(raw or b"{}")
    except ValueError:
        return r.status, raw.decode("utf-8", "replace")


def ops_sends(w):
    return [s for s in w.sent if s["token"] == "ops-token"]


def ops_decision(sent, action):
    """(bill id, token) from the ops message's confirm/reject button: bill:<env>:<action>:<id>.<token>."""
    datas = [d for _t, d, _u in markup_buttons(sent["payload"].get("reply_markup"))]
    mine = [d for d in datas if d.startswith("bill:staging:%s:" % action)]
    assert mine, datas
    target = mine[0].split(":", 3)[3]
    bill_id, _dot, token = target.rpartition(".")
    return bill_id, token


def deal_row(did):
    return db.get_deal(did)


def test_ai_bill_goes_to_ops_as_one_bill_for_all_unpaid_fees(w):
    # PRIVACYBILL A (Khanh 04/12): /v3/pay takes every unpaid fee, overdue or not.
    w.set_ai("bill")
    deals = two_overdue(A)
    fresh = fee_deal(A, age_days=3, fee=900_000, name="Hoa")     # not overdue: still part of this bill
    status, body = post_pay_bill(w, _jpeg())
    assert status == 200, (status, body)
    assert w.ai_calls == 1
    sends = ops_sends(w)
    assert len(sends) == 1, "one photo, one ops message: %r" % [s["payload"].get("caption") for s in w.sent]
    caption = sends[0]["payload"].get("caption") or ""
    assert "3 khoản" in caption and "5.400.000" in caption and "AI: là bill" in caption, caption
    bill_id, _token = ops_decision(sends[0], "confirm")
    assert bill_id.startswith("many:"), "3 fees = one bill group: %r" % bill_id
    assert all(deal_row(d).get("bill_sent_at") for d in deals + [fresh]), "every unpaid fee waits for review"


def test_ai_not_a_bill_refuses_and_sends_nothing(w):
    w.set_ai("not_bill")
    deals = two_overdue(A)
    status, body = post_pay_bill(w, _jpeg())
    assert status == 422 and body.get("error") == "not_bill", (status, body)
    assert "không phải bill chuyển khoản" in (body.get("error_vi") or ""), body
    assert not ops_sends(w) and not w.sent
    assert all(deal_row(d).get("bill_sent_at") is None for d in deals)


@pytest.mark.parametrize("verdict", ["unavailable", RuntimeError("quota exceeded")])
def test_ai_failure_still_sends_to_ops_marked_unseen(w, verdict):
    w.set_ai(verdict)
    deals = two_overdue(A)
    status, body = post_pay_bill(w, _jpeg())
    assert status == 200, (status, body)
    sends = ops_sends(w)
    assert len(sends) == 1
    assert "AI chưa xem được" in (sends[0]["payload"].get("caption") or ""), sends[0]["payload"].get("caption")
    assert all(deal_row(d).get("bill_sent_at") for d in deals)


def test_manual_send_after_ai_refusal_goes_to_ops_marked(w):
    w.set_ai("not_bill")
    deals = two_overdue(A)
    status, _ = post_pay_bill(w, _jpeg())
    assert status == 422
    status, body = post_pay_bill(w, _jpeg(), manual=True)
    assert status == 200, (status, body)
    sends = ops_sends(w)
    assert len(sends) == 1
    assert "AI cho là không phải bill" in (sends[0]["payload"].get("caption") or ""), sends[0]["payload"]
    assert all(deal_row(d).get("bill_sent_at") for d in deals)


def test_pay_bill_with_nothing_owed_is_refused(w):
    # PRIVACYBILL A (Khanh 04/12): a fee that is not overdue yet is payable (tests/test_privacy_bill_04_12.py);
    # only "nothing unpaid at all" is refused.
    w.set_ai("bill")
    status, body = post_pay_bill(w, _jpeg())
    assert status == 409 and body.get("error") == "no_fee_due", (status, body)
    assert not w.sent


def test_pay_bill_needs_auth(w):
    w.set_ai("bill")
    two_overdue(A)
    status, _ = post_pay_bill(w, _jpeg(), auth=None)
    assert status == 401
    assert not w.sent


def test_pending_bill_blocks_then_approval_pays_all_and_reshows_the_draft(w):
    from account import admin_billing
    w.set_ai("bill")
    deals = two_overdue(A)
    held = core_submit(A)
    assert held.get("kind") == "debt_overdue", held
    lid = held["listing_id"]
    status, _ = post_pay_bill(w, _jpeg())
    assert status == 200
    again = core_submit(A, photo="e")
    assert again.get("kind") == "debt_overdue", "a bill waiting for review still blocks: %r" % (again,)
    bill_id, token = ops_decision(ops_sends(w)[0], "confirm")
    res = admin_billing.decide_bill("confirm", bill_id, token)
    assert res["ok"], res
    assert all(deal_row(d).get("paid") for d in deals)
    notice = res.get("notice") or {}
    assert notice.get("broker_id") == A
    assert "Bill đã được duyệt" in (notice.get("text") or ""), notice
    datas = [d for _t, d, _u in markup_buttons(notice.get("reply_markup"))]
    assert f"cfm:save:{lid}" in datas, "the held draft comes back with its Luu button: %r" % datas
    assert db.get_listing(lid)["status"] == "draft", "approval never posts by itself"
    from listings import write_core
    done = write_core.submit_listing(A, lid, source="bot", duplicate_action="new")
    assert done.get("submitted") is True, done


def test_rejection_keeps_the_draft_and_the_block(w):
    from account import admin_billing
    w.set_ai("bill")
    deals = two_overdue(A)
    held = core_submit(A)
    lid = held["listing_id"]
    status, _ = post_pay_bill(w, _jpeg())
    assert status == 200
    bill_id, token = ops_decision(ops_sends(w)[0], "reject")
    res = admin_billing.decide_bill("reject", bill_id, token)
    assert res["ok"], res
    assert not any(deal_row(d).get("paid") for d in deals)
    notice = res.get("notice") or {}
    assert "Bill chưa được duyệt" in (notice.get("text") or ""), notice
    urls = [u for _t, _d, u in markup_buttons(notice.get("reply_markup"))]
    assert any("/v3/pay" in u for u in urls), urls
    assert db.get_listing(lid)["status"] == "draft"
    from listings import write_core
    again = write_core.submit_listing(A, lid, source="bot", duplicate_action="new")
    assert again.get("kind") == "debt_overdue", again


# ================================================================ round 2 (gate review 01/12): refresh / re-publication holes
def _live(me, status="submitted", photo="f"):
    from listings import write_core
    from media.listing_photos import add_entry
    item = write_core.submit_listing(me, raw_text="Cho thuê căn 2PN Hồ Nghinh", parsed=web_fields(),
                                     photos=add_entry([], web_url="/media/" + photo * 32 + ".jpg"),
                                     source="webapp", duplicate_action="new")
    assert item.get("submitted") is True, item
    if status != "submitted":
        db.set_listing_status(item["listing_id"], status)
    return item["listing_id"]


def _draft(me, *, complete=True):
    from media.listing_photos import add_entry
    parsed = web_fields() if complete else {"price_vnd": 12_500_000, "district": "Sơn Trà"}
    return db.create_listing(me, raw_text="Cho thuê căn 2PN", parsed=parsed, missing_fields=[],
                             photos=add_entry([], web_url="/media/" + "9" * 32 + ".jpg"),
                             status="draft" if complete else "pending_info")


def test_refresh_of_a_draft_passes_the_debt_gate(core_db):
    """Hole 1: POST /api/listing/<id>/refresh used to write status='submitted' on a draft with no gate."""
    from webapp import api
    me = core_db
    lid = _draft(me)
    two_overdue(me)
    body, status = api.refresh_listing(me, lid, "available")
    assert status == 402 and body.get("error") == "debt_overdue", (status, body)
    assert db.get_listing(lid)["status"] == "draft"


def test_refresh_of_an_incomplete_draft_checks_missing_fields(core_db):
    from webapp import api
    me = core_db
    lid = _draft(me, complete=False)
    body, status = api.refresh_listing(me, lid, "available")
    assert status == 400 and body.get("error") == "missing_info", (status, body)
    assert db.get_listing(lid)["status"] in ("draft", "pending_info")


def test_refresh_of_a_complete_draft_without_debt_publishes_it(core_db):
    from webapp import api
    me = core_db
    lid = _draft(me)
    body, status = api.refresh_listing(me, lid, "available")
    assert status == 200, (status, body)
    assert db.get_listing(lid)["status"] == "submitted"


@pytest.mark.parametrize("old", ["rented", "expired"])
def test_republishing_a_rented_or_expired_home_passes_the_debt_gate(core_db, old):
    """Khanh 01/12: re-posting is blocked too (status back to submitted, refresh 'still available')."""
    from webapp import api
    me = core_db
    lid = _live(me, status=old)
    two_overdue(me)
    body, status = api.set_status(me, lid, "submitted")
    assert status == 402 and body.get("error") == "debt_overdue", (status, body)
    body, status = api.refresh_listing(me, lid, "available")
    assert status == 402 and body.get("error") == "debt_overdue", (status, body)
    assert db.get_listing(lid)["status"] == old


def test_republishing_without_debt_works_as_before(core_db):
    from webapp import api
    me = core_db
    lid = _live(me, status="rented")
    body, status = api.refresh_listing(me, lid, "available")
    assert status == 200, (status, body)
    assert db.get_listing(lid)["status"] == "submitted"


def test_rented_report_and_live_refresh_are_never_blocked(core_db):
    from webapp import api
    me = core_db
    live, other = _live(me, photo="1"), _live(me, photo="2")
    two_overdue(me)
    body, status = api.refresh_listing(me, live, "available")
    assert status == 200, "a live home confirmed available is not a new publication: %r" % (body,)
    body, status = api.set_status(me, other, "rented")
    assert status == 200, body
    assert db.get_listing(other)["status"] == "rented"


def test_dupupdate_of_a_live_home_is_not_blocked(core_db):
    """'Cập nhật căn cũ' on a home that is still posted only edits it: allowed while owing."""
    from db import listing_dupupdate
    me = core_db
    lid = _live(me)
    two_overdue(me)
    res = listing_dupupdate.update_listing_from_duplicate(
        me, lid, parsed=web_fields(price_vnd=13_000_000), source="webapp", accept_fields="all")
    assert res.get("ok"), res
    row = db.get_listing(lid)
    assert row["status"] == "submitted"
    assert row["parsed"].get("price_vnd") == 13_000_000


def test_dupupdate_reopening_a_rented_home_is_blocked(core_db):
    from db import listing_dupupdate
    me = core_db
    lid = _live(me, status="rented")
    two_overdue(me)
    res = listing_dupupdate.update_listing_from_duplicate(
        me, lid, parsed=web_fields(price_vnd=13_000_000), source="webapp")
    assert not res.get("reactivated"), res
    assert db.get_listing(lid)["status"] == "rented"


# ---------------------------------------------------------------- C18 reminder + bridge pay link
def test_fee_reminder_uses_c18_and_opens_the_pay_screen(core_db, monkeypatch):
    from account import ops_signals_money
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.test", raising=False)
    me = core_db
    two_overdue(me)
    res = ops_signals_money._remind_fee({"broker_id": me, "amount": 4_500_000, "days": 26}, ADMIN, time.time(), None)
    notice = res["notice"]
    assert "Nhắc phí chưa thanh toán" in notice["text"], notice
    buttons = markup_buttons(notice.get("reply_markup"))
    assert any(t == "Thanh toán phí" and "/v3/pay" in u for t, _d, u in buttons), buttons


def test_bridge_keeps_the_pay_entry_as_a_mini_app_link(monkeypatch):
    from account import debt_text
    from intake import bridge_relay
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.test", raising=False)
    monkeypatch.setattr(config, "BOT_USERNAME", "tn_test_bot", raising=False)
    links = bridge_relay.relay_links({"reply_markup": debt_text.pay_markup_dict()})
    assert any("startapp=pay" in line for line in links), links


# ---------------------------------------------------------------- /api/pay/bill: twice, manual cap, AI actor
def test_second_bill_while_one_waits_is_refused(w):
    w.set_ai("bill")
    two_overdue(A)
    status, _ = post_pay_bill(w, _jpeg())
    assert status == 200
    status, body = post_pay_bill(w, _jpeg("blue"))
    assert status == 409 and body.get("error") == "already_sent", (status, body)
    assert len(ops_sends(w)) == 1


def test_manual_send_is_capped_at_three_an_hour(w):
    from account import fee_bill
    w.monkeypatch.setattr(fee_bill, "send_overdue_bill", lambda *a, **k: "send_failed")  # nothing gets "waiting"
    w.set_ai("not_bill")
    two_overdue(A)
    codes = [post_pay_bill(w, _jpeg(), manual=True)[0] for _ in range(4)]
    assert codes[:3] != [429, 429, 429] and codes[3] == 429, codes
    assert len(ops_sends(w)) <= 3


def test_ai_call_is_counted_for_the_broker(w):
    from ai import ai_budget
    seen = []
    from account import bill_vision

    def fake(photo):
        seen.append(ai_budget.current_actor())
        return "bill"
    import pytest as _pt  # noqa: F401
    w.monkeypatch.setattr(bill_vision, "classify_bill", fake)
    two_overdue(A)
    status, _ = post_pay_bill(w, _jpeg())
    assert status == 200
    assert seen and seen[0] and seen[0][0] == A and seen[0][1] == "broker", seen


# ---------------------------------------------------------------- Premium exemption (Khanh 01/12)
def test_active_premium_broker_publishes_while_owing(core_db):
    me = core_db
    db.set_tier(me, "premium", days=30)
    two_overdue(me)
    res = core_submit(me)
    assert res.get("submitted") is True, res
    from webapp import api
    lid = _live(me, status="rented", photo="3")
    body, status = api.refresh_listing(me, lid, "available")
    assert status == 200, (status, body)


def test_expired_premium_is_blocked_like_free(core_db):
    me = core_db
    db.set_tier(me, "premium", days=30)
    db.update_broker(me, tier_expires_at=time.time() - 86400)
    two_overdue(me)
    res = core_submit(me)
    assert res.get("kind") == "debt_overdue" and not res.get("submitted"), res

def test_pilot_mode_does_not_exempt_a_free_broker(core_db):
    """Pilot mode makes everyone 'premium' in effective_tier; the debt gate reads the paid tier only."""
    from db import gate
    me = core_db
    gate.set_pilot_mode(ADMIN, True)
    two_overdue(me)
    res = core_submit(me)
    assert res.get("kind") == "debt_overdue" and not res.get("submitted"), res


def test_trial_broker_is_blocked(core_db):
    me = core_db
    db.update_broker(me, tier="free", trial_ends_at=time.time() + 7 * 86400)
    two_overdue(me)
    res = core_submit(me)
    assert res.get("kind") == "debt_overdue" and not res.get("submitted"), res

# ---------------------------------------------------------------- B8: GET /api/pay shows a rejection (spec 2)
def test_get_pay_reports_a_rejected_bill_until_a_new_one_is_sent(w):
    from account import admin_billing
    from webapp import api
    w.set_ai("bill")
    two_overdue(A)
    assert api.get_pay(A)[0]["state"] == "due"
    assert post_pay_bill(w, _jpeg())[0] == 200
    assert api.get_pay(A)[0]["state"] == "pending"
    bill_id, token = ops_decision(ops_sends(w)[0], "reject")
    assert admin_billing.decide_bill("reject", bill_id, token)["ok"]
    body, status = api.get_pay(A)
    assert status == 200 and body["state"] == "rejected", body
    assert post_pay_bill(w, _jpeg("blue"))[0] == 200, "a rejected bill can be replaced"
    assert api.get_pay(A)[0]["state"] == "pending"

# ================================================================ round 3 (gate review of 17de17a7)
def _dup_hold_on(me, old_id):
    from db import listing_dupupdate
    draft = _draft(me)
    return listing_dupupdate.create_duplicate_hold(me, draft, "listing", [old_id])["token"]


@pytest.mark.parametrize("old", ["rented", "expired"])
def test_keep_old_still_available_passes_the_debt_gate(core_db, old):
    """Hole: dup_keep_old ignored change_listing_status's refusal and db.refresh_listing wrote 'submitted'."""
    from intake import review_queue
    me = core_db
    lid = _live(me, status=old, photo="4")
    token = _dup_hold_on(me, lid)
    two_overdue(me)
    res = review_queue.dup_keep_old(me, token, lid, still_available=True, source="webapp")
    assert not res.get("ok") and res.get("reason") == "debt_overdue", res
    assert db.get_listing(lid)["status"] == old
    assert (db.get_duplicate_hold(me, token) or {}).get("status") == "open", "the question stays open"


def test_keep_old_marked_rented_is_never_blocked(core_db):
    from intake import review_queue
    me = core_db
    lid = _live(me, photo="5")
    token = _dup_hold_on(me, lid)
    two_overdue(me)
    res = review_queue.dup_keep_old(me, token, lid, still_available=False, source="webapp")
    assert res.get("ok"), res
    assert db.get_listing(lid)["status"] == "rented"


def test_canxem_keep_old_answers_402(core_db):
    from webapp import api_canxem
    me = core_db
    lid = _live(me, status="expired", photo="6")
    token = _dup_hold_on(me, lid)
    two_overdue(me)
    body, status = api_canxem.act_api(me, "dup", token, "keepold", {"old_id": lid, "available": True})
    assert status == 402 and body.get("error") == "debt_overdue", (status, body)


@pytest.mark.parametrize("mid", ["negotiating", "deposited", "uncertain"])
def test_no_two_step_relist_through_a_halfway_status(core_db, mid):
    from webapp import api
    me = core_db
    lid = _live(me, status="rented", photo="7")
    two_overdue(me)
    body, status = api.set_status(me, lid, mid)
    assert status == 200, (status, body)
    body, status = api.set_status(me, lid, "submitted")
    assert status == 402 and body.get("error") == "debt_overdue", (status, body)
    body, status = api.refresh_listing(me, lid, "available")
    assert status == 402, (status, body)
    assert db.get_listing(lid)["status"] == mid


def test_live_home_can_still_go_halfway_while_owing(core_db):
    from webapp import api
    me = core_db
    lid = _live(me, photo="8")
    two_overdue(me)
    for st in ("negotiating", "deposited"):
        body, status = api.set_status(me, lid, st)
        assert status == 200, (st, status, body)


def test_rejected_single_fee_bill_shows_rejected(w):
    from account import admin_billing
    from webapp import api
    w.set_ai("bill")
    fee_deal(A, age_days=26)
    assert post_pay_bill(w, _jpeg())[0] == 200
    assert api.get_pay(A)[0]["state"] == "pending"
    bill_id, token = ops_decision(ops_sends(w)[0], "reject")
    assert not str(bill_id).startswith("many:"), bill_id
    assert admin_billing.decide_bill("reject", bill_id, token)["ok"]
    assert api.get_pay(A)[0]["state"] == "rejected"
    assert post_pay_bill(w, _jpeg("blue"))[0] == 200
    assert api.get_pay(A)[0]["state"] == "pending"


def test_already_sent_does_not_spend_a_manual_try(w):
    w.set_ai("bill")
    two_overdue(A)
    assert post_pay_bill(w, _jpeg())[0] == 200
    codes = [post_pay_bill(w, _jpeg(), manual=True)[0] for _ in range(4)]
    assert codes == [409, 409, 409, 409], codes
    from webapp import server
    assert not server._manual_bill_sends.get(A), server._manual_bill_sends


def test_pay_screen_has_no_subtitle_line():
    """Khanh 01/12: the line 'Thanh toán xong, em đăng tiếp tin đang chờ.' is gone from /v3/pay."""
    import pathlib
    js = (pathlib.Path(__file__).resolve().parents[1] / "webapp/static/v3/pages-pay.js").read_text(encoding="utf-8")
    assert "em đăng tiếp tin đang chờ" not in js

# ================================================================ UX round (01/12): reminder buttons answer the debt
class _BotQuery:
    def __init__(self, data, uid):
        from types import SimpleNamespace
        self.data, self.from_user = data, SimpleNamespace(id=uid)
        self.edits, self.answers, self.replies = [], [], []
        q = self

        async def reply_text(text, **kw):
            q.replies.append((text, kw.get("reply_markup")))
        self.message = SimpleNamespace(message_id=1, chat_id=uid, reply_text=reply_text)

    async def answer(self, *a, **kw):
        self.answers.append((a, kw))

    async def edit_message_text(self, text, **kw):
        self.edits.append((text, kw.get("reply_markup")))

    def said(self):
        return [t for t, _m in self.edits + self.replies] + [str(a[0]) for a, _k in self.answers if a]

    def pay_button(self):
        for _t, m in self.edits + self.replies:
            for row in getattr(m, "inline_keyboard", None) or []:
                for b in row:
                    if getattr(getattr(b, "web_app", None), "url", "").endswith("/v3/pay"):
                        return True
        return False


def _call(handler, q):
    import asyncio
    from types import SimpleNamespace
    asyncio.run(handler(SimpleNamespace(callback_query=q, effective_user=q.from_user), SimpleNamespace(user_data={}, bot=None)))


def _assert_debt_answer(q):
    text = " | ".join(q.said())
    assert "phí quá 7 ngày" in text and "đã xác nhận" not in text.lower() and "không còn tồn tại" not in text, text
    assert q.pay_button(), text


def test_reminder_renew_button_tells_the_debt(core_db, monkeypatch):
    from listings import feat_refresh
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.test", raising=False)
    me = core_db
    lid = _live(me, status="expired", photo="a")
    two_overdue(me)
    q = _BotQuery("rf:renew:" + lid, me)
    _call(feat_refresh.rf_action, q)
    _assert_debt_answer(q)
    assert db.get_listing(lid)["status"] == "expired"


def test_stale_rewrite_button_tells_the_debt(core_db, monkeypatch):
    from listings import feat_stale
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.test", raising=False)
    monkeypatch.setattr(feat_stale.feat_premium, "requires_tier", lambda uid, tier: True)
    monkeypatch.setattr(feat_stale.feat_write, "generate_post", lambda l, lang="vi": "BAI DANG MOI")
    me = core_db
    lid = _live(me, status="uncertain", photo="b")
    two_overdue(me)
    q = _BotQuery("stale:rewrite:" + lid, me)
    _call(feat_stale.stale_action_cb, q)
    _assert_debt_answer(q)
    assert not any("BAI DANG MOI" in t for t in q.said()), q.said()
    assert db.get_listing(lid)["status"] == "uncertain"


def test_stale_available_on_an_uncertain_home_tells_the_debt(core_db, monkeypatch):
    from listings import feat_stale
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.test", raising=False)
    me = core_db
    lid = _live(me, status="uncertain", photo="c")
    monkeypatch.setattr(feat_stale, "_stale_for_broker", lambda uid, path=None, now=None: [db.get_listing(lid)])
    two_overdue(me)
    q = _BotQuery("stale:ok:" + lid, me)
    _call(feat_stale.stale_action_cb, q)
    _assert_debt_answer(q)
    assert db.get_listing(lid)["status"] == "uncertain"