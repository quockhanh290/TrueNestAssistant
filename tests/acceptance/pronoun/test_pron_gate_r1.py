"""PRONOUN-1 part a, gate round 1: deciding tests (rule G1, NEW items of
_gate_pronoun1a_round1.md in the lane worktree).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything here; make the tests pass in product code.

Each behaviour test enters through the real handler or the shared domain
function, loops the three brokers (chose anh, chose chị, never chose), and
compares the exact sentence of main d8ef632 with only the address word
changed (owner 21/10 and 23/10: the word comes from db.brokers.broker_pronoun;
a sentence start is capitalised). Every handler error is turned into an
AssertionError so a NameError in product code fails the test, not the run.

The first three tests are class guards over the product .py files (root, db/,
webapp/): no broken Vietnamese encoding in a string literal, no undefined
name, and the word is never looked up from a word. Each one is 0 on main
d8ef632 (measured by the gate on 24/10).
"""
import _layout  # reorg: topic dirs on sys.path
import ast
import asyncio
import re
import time
from pathlib import Path

import pytest

import bot
from core import config
import db
from reminders import feat_notify
from account import feat_payment
from account import feat_premium
from account import feat_referral
from broker_clients import feat_sendclient
from broker_clients import feat_shares
from broker_clients import feat_viewings
from listings import feat_write
from intake import followup
from core import hints
from core import utils
from listings import write_core
from db import listing_rules
from pron_harness import (FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser,
                          Harness, KINDS, plain, run)

XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="PRONOUN-1 part a gate round 1 item (see _gate_pronoun1a_round1.md)")

ROOT = Path(__file__).resolve().parents[3]


def W(p):
    """The word the owner wants for this broker (23/10: never chosen = bạn)."""
    return p or "bạn"


def C(p):
    return W(p).capitalize()


def product_files():
    files = sorted([*_layout.root_py(ROOT, "*.py"), *ROOT.glob("db/*.py"), *ROOT.glob("webapp/*.py")])
    assert len(files) > 50, files  # never pass on an empty tree
    return files


def _call(coro, where):
    try:
        run(coro)
    except Exception as exc:  # a NameError in a handler must fail the test
        raise AssertionError((where, f"{type(exc).__name__}: {exc}")) from exc


def _collect(bad, where, p, got, want):
    if got != want:
        bad.append((where, W(p), got, want))


# ---------------------------------------------------------------- class guards
# cp1252 read of UTF-8 Vietnamese ("giÃ¡", "â€“", "ðŸ") and the "?" a lost
# character leaves ("Tin c?n thi?u", "?? Copy"). A query string "?lang=" is not one.
_MOJIBAKE = re.compile("Ã[\u0080-¿]|Ä[\u0080-¿]|Æ[°¯]|á»|áº|â€|ðŸ|ï¸")
_LOST_CHAR = re.compile(r"[^\W\d_]\?[^\W\d_]+(?!\w*=)|\?\?")


def test_product_strings_hold_no_broken_vietnamese_encoding():
    bad = []
    for path in product_files():
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                s = node.value
                # Page scripts use the JS ternary "a?b"; only text literals are scanned for "?" loss.
                is_script = "===" in s or "function(" in s or "=>" in s
                # SCRAPEALERT/OPS2 06/12 (edd73cad): ip_tail() masks an unknown address as the literal "????" on purpose;
                # a string made only of "?" is a mask, not a Vietnamese letter lost to encoding.
                if s and set(s) == {"?"}:
                    continue
                if _MOJIBAKE.search(s) or (not is_script and _LOST_CHAR.search(s)):
                    bad.append((path.relative_to(ROOT).as_posix(), node.lineno, s[:50]))
    assert not bad, (len(bad), bad[:40])


def test_product_code_has_no_undefined_name():
    pyflakes_api = pytest.importorskip("pyflakes.api")
    from pyflakes import messages as m

    class Rep:
        rows = []

        def unexpectedError(self, f, msg):
            self.rows.append((f, 0, str(msg)))

        def syntaxError(self, f, msg, line, col, text):
            self.rows.append((f, line, str(msg)))

        def flake(self, msg):
            if isinstance(msg, (m.UndefinedName, m.UndefinedLocal)):
                self.rows.append((msg.filename, msg.lineno, msg.message % msg.message_args))

    rep = Rep()
    for path in product_files():
        pyflakes_api.check(path.read_text(encoding="utf-8-sig"),
                           path.relative_to(ROOT).as_posix(), rep)
    assert not rep.rows, rep.rows


_WORD_NAMES = {"pn", "Pn", "PN", "p", "pronoun", "word", "address"}


def test_the_word_is_never_looked_up_from_a_word():
    """get_pronoun("anh") looks up a broker whose id is "anh" and always
    answers "bạn" (utils.py:833, feat_payment.py:265 and 293 at round 1)."""
    bad = []
    for path in product_files():
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            f = node.func
            name = f.id if isinstance(f, ast.Name) else (f.attr if isinstance(f, ast.Attribute) else "")
            arg = node.args[0]
            if name in ("get_pronoun", "broker_pronoun") and isinstance(arg, ast.Name) \
                    and arg.id in _WORD_NAMES:
                bad.append((path.relative_to(ROOT).as_posix(), node.lineno, arg.id))
    assert not bad, bad


# ---------------------------------------------------------------- bot handlers
class CapQuery(FakeQuery):
    """A callback on a photo message (payment screens edit the caption)."""

    async def edit_message_caption(self, caption=None, **_kw):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id,
                               "text": caption, "markup": None})


def _query(h, uid, data, cls=FakeQuery, caption=None):
    msg = FakeMessage(h, FakeChat(uid), FakeUser(uid))
    msg.caption = caption
    return FakeUpdate(callback_query=cls(h, data, FakeUser(uid), msg))


def test_referral_copy_link_names_the_brokers_link(monkeypatch, tmp_path):
    # main feat_referral.py:92 "📋 <b>Link mời của anh</b> (chạm giữ để copy):"
    h = Harness(monkeypatch, tmp_path)
    monkeypatch.setattr(config, "BOT_USERNAME", "truenest_test_bot", raising=False)
    ids = h.three(9100)
    bad = []
    for p, uid in ids.items():
        since = len(h.outbox)
        _call(feat_referral.handle_referral_callback(_query(h, uid, "referral:copylink"), h.ctx(uid)),
              ("copylink", p))
        got = h.texts_to(uid, since)
        assert got, (p, "no reply")
        _collect(bad, "copylink", p, got[-1].split("\n")[0],
                 f"📋 <b>Link mời của {W(p)}</b> (chạm giữ để copy):")
    h.close()
    assert not bad, bad


def test_send_flow_expired_lines_use_the_word(monkeypatch, tmp_path):
    # main feat_sendclient.py:375 and :428
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9110)
    bad = []
    for p, uid in ids.items():
        for handler, data, want in (
                (feat_sendclient.s2c_lang, "send2client:lang:vi", f"Phiên gửi tin hết hạn, {W(p)} làm lại nhé."),
                (feat_sendclient.s2c_copy, "send2client:copy", f"Tin nhắn hết hạn, {W(p)} làm lại nhé.")):
            h.ctx(uid).user_data.clear()
            since = len(h.outbox)
            _call(handler(_query(h, uid, data), h.ctx(uid)), (handler.__name__, p))
            got = h.texts_to(uid, since)
            assert got, (handler.__name__, p, "no reply")
            _collect(bad, handler.__name__, p, got[-1], want)
    h.close()
    assert not bad, bad


def test_share_cancel_refusal_uses_only_the_word(monkeypatch, tmp_path):
    # main feat_shares.py:54 "... không thuộc về anh/chị." -> the broker's word alone
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9120)
    bad = []
    for p, uid in ids.items():
        since = len(h.outbox)
        _call(feat_shares.share_confirm_cb(_query(h, uid, "share:confirm:no_such_token"), h.ctx(uid)),
              ("share_confirm_cb", p))
        got = h.texts_to(uid, since)
        assert got, (p, "no reply")
        _collect(bad, "share cancel", p, got[-1],
                 f"Link không còn hiệu lực hoặc không thuộc về {W(p)}.")
    h.close()
    assert not bad, bad


def _listing(uid, building):
    lid = db.create_listing(uid, raw_text=f"Cho thuê căn hộ 2PN tòa {building}",
                            photo_file_ids=["p1"])
    l = db.get_listing(lid)
    parsed = dict(l.get("parsed") or {})
    parsed.update(building_name=building, district="Sơn Trà", price_vnd=12_000_000, bedrooms=2)
    db.update_listing(lid, parsed=parsed, status="submitted")
    return lid


def test_false_amenity_warning_reaches_the_broker_with_the_word(monkeypatch, tmp_path):
    # main feat_notify.py:381 'Tin "{title}" của {pn} bị khách báo'
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9130)
    bad = []

    class Bot:
        sent = []

        async def send_message(self, chat_id, text, **_kw):
            self.sent.append((chat_id, text))

    ctx = type("Ctx", (), {"bot": Bot()})()
    for p, uid in ids.items():
        lid = _listing(uid, f"Gate{uid}")
        _call(feat_notify.penalize_false_amenity(ctx, lid), ("penalize_false_amenity", p))
        got = [t for c, t in Bot.sent if c == uid]
        assert got, (p, "broker was not warned")
        line = plain(got[-1])
        # LISTNAME 29/10: the title comes from the shared display name; this test checks the pronoun.
        from db import listing_rules
        title = listing_rules.listing_display_name(db.get_listing(lid).get("parsed"))
        want = f'Tin "{title}" của {W(p)} bị khách báo tiện ích không đúng thực tế .'
        if want not in line:
            bad.append((p, line[:200]))
    h.close()
    assert not bad, bad


def test_payment_confirm_and_reject_messages_use_the_word(monkeypatch, tmp_path):
    # main feat_payment.py:262-263 and :289-291
    h = Harness(monkeypatch, tmp_path)
    admin = 9149
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", admin)
    ids = h.three(9140)
    bad = []
    for p, uid in ids.items():
        for data, handler, want in (
                ("pay:reject:{d}.z", feat_payment.pay_reject_cb,
                 f"{C(p)} kiểm tra lại giúp em nhé, em chưa thấy tiền về 😅\n{C(p)} up lại bill giúp em 📸"),
                ("pay:confirm:{d}.z", feat_payment.pay_confirm_cb,
                 f"✅ Đã xác nhận thanh toán, cảm ơn {W(p)}!\nCông nợ đã được xóa. {C(p)} tiếp tục nhé 🎉")):
            deal = db.create_deal(uid, client_name="Khách gate", commission_vnd=5_000_000)
            deal_id = deal["id"] if isinstance(deal, dict) else deal
            db.set_deal_bill_sent(deal_id, 0.035)  # mark z; OPSBOT2b 15.2: rejecting needs a bill that was sent
            since = len(h.outbox)
            upd = _query(h, admin, data.format(d=deal_id), cls=CapQuery, caption="bill")
            _call(handler(upd, h.ctx(admin)), (handler.__name__, p))
            got = h.texts_to(uid, since)
            assert got, (handler.__name__, p, "broker was not told")
            _collect(bad, handler.__name__, p, got[-1], want)
    h.close()
    assert not bad, bad


def test_premium_activation_uses_the_receivers_word(monkeypatch, tmp_path):
    # main feat_premium.py:314: the message goes to the target broker, not to
    # the admin who typed /approve; the admin here chose a different word.
    h = Harness(monkeypatch, tmp_path)
    admin = h.broker(9159, "chị")
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", admin)
    ids = h.three(9150)
    bad = []
    for p, uid in ids.items():
        since = len(h.outbox)
        _call(h.call(feat_premium.cmd_approve, admin, text=f"/approve {uid} pro",
                     args=[str(uid), "pro"]), ("cmd_approve", p))
        got = h.texts_to(uid, since)
        assert got, (p, "target was not told")
        first = got[-1].split("\n")[0]
        want = f"🎉 Gói <b>{feat_premium.TIER_LABEL.get('pro')}</b> của {W(p)} đã được kích hoạt!"
        _collect(bad, "approve", p, first, want)
    h.close()
    assert not bad, bad


def test_stale_digest_keeps_the_count(monkeypatch, tmp_path):
    # main feat_notify.py:251 "📅 <b>{n} tin của anh đã cũ (&gt;14 ngày)</b>"
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9160)
    bad = []

    class Bot:
        sent = []

        async def send_message(self, chat_id=None, text=None, **_kw):
            self.sent.append((chat_id, text))

    ctx = type("Ctx", (), {"bot": Bot()})()
    for p, uid in ids.items():
        _call(feat_notify.notify_stale_listings(ctx, uid, [(1, "A", 20), (2, "B", 30)]),
              ("notify_stale_listings", p))
        got = [t for c, t in Bot.sent if c == uid]
        assert got, (p, "no digest")
        _collect(bad, "stale", p, got[-1].split("\n")[0],
                 f"📅 <b>2 tin của {W(p)} đã cũ (&gt;14 ngày)</b>")
    h.close()
    assert not bad, bad


def test_referral_screen_keeps_the_count(monkeypatch, tmp_path):
    # main feat_referral.py:41 f"→ đủ <b>{n} người</b>, anh được tặng"
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9170)
    bad = []
    for p, uid in ids.items():
        text = feat_referral._moi_text(uid)
        text = text[0] if isinstance(text, tuple) else text
        n = db.get_referral_progress(uid)["needed"]
        want = f"→ đủ <b>{n} người</b>, {W(p)} được tặng"
        if want not in text:
            bad.append((p, want, text[:300]))
    h.close()
    assert not bad, bad


def test_viewing_card_new_booking_button_keeps_its_callback(monkeypatch, tmp_path):
    # main feat_viewings.py:817 callback_data=f"vw:c:{client_id}"
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9180)
    bad = []
    for p, uid in ids.items():
        cid = db.create_client(uid, name="Khách gate")
        cid = cid["id"] if isinstance(cid, dict) else cid
        vid = db.create_viewing(uid, client_id=cid, scheduled_at=time.time() + 86400)
        vid = vid["id"] if isinstance(vid, dict) else vid
        since = len(h.outbox)
        _call(feat_viewings.vw_card(_query(h, uid, f"vw:card:{vid}"), h.ctx(uid)), ("vw_card", p))
        got = h.to(uid, since)
        assert got and got[-1]["markup"] is not None, (p, "no card")
        datas = {b.text: b.callback_data for row in got[-1]["markup"].inline_keyboard for b in row}
        _collect(bad, "Đặt lịch mới", p, datas.get("Đặt lịch mới"), f"vw:c:{cid}")
    h.close()
    assert not bad, bad


def test_english_language_buttons_still_say_anh(monkeypatch, tmp_path):
    # main feat_write.py:823: "🇬🇧 Anh" means English (spec section 0), never the address
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9190)
    bad = []
    for p, uid in ids.items():
        lid = _listing(uid, f"Lang{uid}")
        since = len(h.outbox)
        _call(feat_write.on_write_lang(_query(h, uid, f"writelpage:{lid}:0"), h.ctx(uid)),
              ("on_write_lang", p))
        got = h.to(uid, since)
        assert got and got[-1]["markup"] is not None, (p, "no language menu")
        labels = [b.text for row in got[-1]["markup"].inline_keyboard for b in row]
        if "🇬🇧 Anh" not in labels:
            bad.append((p, labels))
    h.close()
    assert not bad, bad


def test_onboarding_question_is_capitalised_and_keeps_its_options(monkeypatch, tmp_path):
    # main bot.py:231 'Anh xưng hô với em là "anh" hay "chị" ạ?', :405 and :478-479.
    # Only a broker who never chose is asked, so the word is "bạn"; the question itself is the
    # approved sentence with no address word (Khanh 05/12).
    h = Harness(monkeypatch, tmp_path)
    uid = h.broker(9200, None)
    bad = []
    since = len(h.outbox)
    _call(h.call(bot._onboard2_start, uid, text="/start"), "_onboard2_start")
    got = h.texts_to(uid, since)
    assert got, "no welcome"
    _collect(bad, "_onboard2_start", None, got[-1].split("\n")[-1],
             'Em gọi anh hay chị ạ?')
    since = len(h.outbox)
    _call(h.call(bot._onboard_ask_pronoun_msg, uid, text="x"), "_onboard_ask_pronoun_msg")
    got = h.texts_to(uid, since)
    assert got, "no question"
    _collect(bad, "_onboard_ask_pronoun_msg", None, got[-1], "Em gọi anh hay chị ạ?")
    since = len(h.outbox)
    _call(bot.onboard_skip_phone(_query(h, uid, "onboard:skipphone"), h.ctx(uid)), "onboard_skip_phone")
    got = h.texts_to(uid, since)
    assert got, "no reply"
    _collect(bad, "onboard_skip_phone", None, got[-1],
             "Dạ ok bạn, để sau cũng được ạ 😊\n\nEm gọi anh hay chị ạ?")
    h.close()
    assert not bad, bad


def test_onboarding_phone_retry_uses_the_chosen_word(monkeypatch, tmp_path):
    # main bot.py:305: step 2 comes after the choice, so anh and chị are kept
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9210, phone=None)
    bad = []
    for p, uid in ids.items():
        since = len(h.outbox)
        upd = FakeUpdate(message=FakeMessage(h, FakeChat(uid), FakeUser(uid), text="12ab"))
        _call(bot._handle_onboarding2(upd, h.ctx(uid), {"step": "phone"}, "12ab"),
              ("_handle_onboarding2", p))
        got = h.texts_to(uid, since)
        assert got, (p, "no reply")
        _collect(bad, "phone retry", p, got[-1],
                 f"SĐT này chưa đúng định dạng, {W(p)} kiểm tra lại giúp em nhé? 📱\n(10 số, VD: 0905123456)")
    h.close()
    assert not bad, bad


def test_error_reply_starts_the_sentence_with_a_capital(monkeypatch, tmp_path):
    # main bot.py:1472 "... 😥 Anh thử lại giúp em, hoặc gõ /menu ..."
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9220)
    bad = []
    for p, uid in ids.items():
        ctx = h.ctx(uid)
        ctx.error = RuntimeError("gate probe")
        since = len(h.outbox)
        upd = FakeUpdate(message=FakeMessage(h, FakeChat(uid), FakeUser(uid), text="x"))
        _call(bot.on_error(upd, ctx), ("on_error", p))
        got = h.texts_to(uid, since)
        assert got, (p, "no apology")
        _collect(bad, "on_error", p, got[-1],
                 f"Em gặp trục trặc khi xử lý thao tác này 😥 {C(p)} thử lại giúp em,"
                 " hoặc gõ /menu để quay về menu nhé.")
    h.close()
    assert not bad, bad


def test_help_keeps_anh_for_english(monkeypatch, tmp_path):
    # main bot.py:142 "- Free: Việt, Anh" (Anh = English, spec section 0)
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9230)
    bad = []
    for p, uid in ids.items():
        since = len(h.outbox)
        _call(h.call(bot.cmd_help, uid, text="/help"), ("cmd_help", p))
        got = h.texts_to(uid, since)
        assert got, (p, "no help")
        if "soạn tin tiếng Việt và tiếng Anh;" not in got[-1] or f"Nguồn nhà của {W(p)} là" not in got[-1]:
            bad.append((p, got[-1][:400]))
    h.close()
    assert not bad, bad


def test_selling_points_prompt_uses_the_word(monkeypatch, tmp_path):
    # main utils.py:830 "✨ Anh có muốn thêm điểm nào để thu hút khách không?"
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9240)
    bad = []
    for p, uid in ids.items():
        lid = _listing(uid, f"Hl{uid}")
        try:
            text, _kb = utils._confirm_summary(db.get_listing(lid), hl_stage=True)
        except Exception as exc:
            raise AssertionError((p, f"{type(exc).__name__}: {exc}")) from exc
        want = f"✨ {C(p)} có muốn thêm điểm nào để thu hút khách không?"
        if want not in text.split("\n"):
            bad.append((p, want, text[-300:]))
    h.close()
    assert not bad, bad


# ---------------------------------------------------------------- domain
def test_listing_rate_limit_refusal_uses_the_word(monkeypatch, tmp_path):
    # main db/listing_rules.py:173
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9250)
    monkeypatch.setattr(db, "count_recent_listings", lambda *_a, **_k: 10 ** 6)
    bad = []
    for p, uid in ids.items():
        try:
            r = listing_rules.listing_create_gate(uid, source="bot")
        except Exception as exc:
            raise AssertionError((p, f"{type(exc).__name__}: {exc}")) from exc
        assert r and r["kind"] == "rate_limited", (p, r)
        _collect(bad, "rate limit", p, r["text_vi"],
                 f"{C(p)} đã gửi đủ {r['limit']} tin trong giờ này rồi, nghỉ một chút rồi gửi tiếp nhé.")
    h.close()
    assert not bad, bad


def test_deal_by_typed_name_texts_use_the_word(monkeypatch, tmp_path):
    # main write_core.py:423 and :426
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9260)
    bad = []
    for p, uid in ids.items():
        db.create_client(uid, name="Lan Gate")
        try:
            match = write_core.record_deal(uid, client_name="Lan Gate", commission_vnd=5_000_000)
            unknown = write_core.record_deal(uid, client_name="Không Có Ai", commission_vnd=5_000_000)
        except Exception as exc:
            raise AssertionError((p, f"{type(exc).__name__}: {exc}")) from exc
        _collect(bad, "client_match", p, match.get("text_vi"),
                 f"Em tìm thấy hồ sơ khách “Lan Gate”. {C(p)} chọn hồ sơ này nhé?")
        _collect(bad, "client_profile_required", p, unknown.get("text_vi"),
                 f"Chưa có hồ sơ khách này. {C(p)} tạo hồ sơ trước rồi tiếp tục giao dịch nhé?")
    h.close()
    assert not bad, bad


def test_viewing_confirm_and_reschedule_refusals_use_the_word(monkeypatch, tmp_path):
    # main write_core.py:360 and :379 drop broker_id, so every broker read
    # "Bạn chọn giờ" at round 1; base said "Anh"; the owner wants each word.
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9270)
    bad = []
    past = time.time() - 86400
    for p, uid in ids.items():
        vid = db.create_viewing(uid, client_name="Khách", scheduled_at=past)
        vid = vid["id"] if isinstance(vid, dict) else vid
        db.update_viewing(vid, status="pending")
        want = f"Giờ hẹn đã qua rồi ạ. {C(p)} chọn giờ khác giúp em nhé."
        _collect(bad, "confirm", p, write_core.confirm_viewing(uid, vid, source="bot").get("text_vi"), want)
        _collect(bad, "reschedule", p,
                 write_core.reschedule_viewing(uid, vid, past, source="bot").get("text_vi"), want)
    h.close()
    assert not bad, bad


def test_empty_post_edit_has_no_placeholder(monkeypatch, tmp_path):
    # main db/listing_rules.py:21 "Anh gửi nội dung bài đăng cho em nhé."
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9280)
    bad = []
    for p, uid in ids.items():
        lid = _listing(uid, f"Post{uid}")
        r = listing_rules.save_post_edit(uid, lid, "vi", "   ")
        _collect(bad, "empty post", p, r.get("error_vi"), f"{C(p)} gửi nội dung bài đăng cho em nhé.")
    h.close()
    assert not bad, bad


_LOWER_START = re.compile(r"(?:^|\n|[.!?]\s+)(anh|chị|bạn)(?!\w)")


def test_followups_and_hints_start_sentences_with_a_capital(monkeypatch, tmp_path):
    # main followup.py:136-162 "Anh ơi, ..." and hints.py:30 "Anh thêm khách ..."
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9290)
    bad = []
    for p, uid in ids.items():
        lid = _listing(uid, f"Fu{uid}")
        listing = db.get_listing(lid)
        for field in followup.FIELD_TEMPLATES:
            text, _buttons = followup.build_followup_message(listing, field)
            if not text.startswith(f"{C(p)} ơi, ") or _LOWER_START.search(text):
                bad.append(("followup", field, W(p), text[:160]))
        for key in hints.HINTS:
            text = hints.get_hint_text(key, pronoun=W(p)) or ""
            for line in text.split("\n"):
                if _LOWER_START.search(line):
                    bad.append(("hint", key, W(p), line))
    h.close()
    assert not bad, bad
