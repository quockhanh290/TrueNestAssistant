"""FIXPACK acceptance tests (Opus, round 0, 09/11/2026). Spec: .coord/fixpack/spec.md.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here; make the
tests pass in product code. If a test looks wrong, stop and report file:line and the reason.

Real paths only: bot = bot.on_callback / feat_intake / bot jobs with fake Telegram objects
(tests/acceptance/canxem/cx_harness.py), web = a real HTTP server (parity_helpers.web_call),
outbox = feat_match.process_outbox_notifications. Every test gets a fresh temporary SQLite file
(never broker_bot.db). Tests check ideas (words folded, no exact sentences).

Each RED test names, in its docstring, the reason it fails on main 355b811. GUARD tests are green
now and must stay green.
"""
import asyncio
import json
import re
import sys
import time
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))

import db  # noqa: E402
from cx_harness import OWNER, Harness, fold  # noqa: E402

DAY = 86400.0


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _words(text):
    return set(re.findall(r"\w+", fold(text)))


# =============================================================== (a) broker address on Hôm nay
def _hold_one(h):
    old = h.listing()
    h.dup_hold_on_listing(old)


def _canxem_item(items):
    found = [i for i in items if i.get("kind") == "canxem"]
    assert found, ("a held item must give a 'canxem' Hôm nay line", items)
    return found[0]


def test_today_canxem_line_uses_the_chosen_address(h):
    """RED on 355b811: db/today.py:227-228 writes 'bạn' into the canxem line whatever the broker
    chose (scripts/dev/pron_check flags both lines). Spec (a): broker_pronoun / with_pronoun."""
    from db import today
    db.update_broker(OWNER, pronoun="chị")
    _hold_one(h)
    item = _canxem_item(today.today_items(OWNER))
    words = _words(item["label"]) | _words(item["sub"])
    assert "chi" in words, item
    assert "ban" not in words, item


def test_today_canxem_line_unchosen_address_is_ban(h):
    """GUARD: a broker who never chose keeps 'bạn' (db.brokers.broker_pronoun fallback)."""
    from db import today
    db.update_broker(OWNER, pronoun=None)
    _hold_one(h)
    item = _canxem_item(today.today_items(OWNER))
    words = _words(item["label"]) | _words(item["sub"])
    assert "ban" in words, item
    assert not ({"anh", "chi"} & words), item


def test_today_canxem_line_bot_equals_web(h):
    """RED on 355b811 (address part): the bot /menu 'Hôm nay' and GET /api/today show the same
    canxem line, and with 'anh' chosen both say 'anh'."""
    from account import feat_menu
    db.update_broker(OWNER, pronoun="anh")
    _hold_one(h)
    status, body = h.web("GET", "/api/today")
    assert status == 200, (status, body)
    item = _canxem_item(body.get("today_items") or [])
    bot_text = feat_menu.menu_text(OWNER)
    assert item["label"] in bot_text and item["sub"] in bot_text, (item, bot_text)
    assert "anh" in _words(item["label"]) | _words(item["sub"]), item


# =============================================================== (c) helpers for duplicate questions
class EditBot:
    """Telegram bot fake that remembers each message's last text and buttons."""

    def __init__(self, fail_edits=False):
        self.sent, self.edits, self.state = [], [], {}
        self.fail_edits = fail_edits
        self._mid = 90000

    async def send_message(self, chat_id=None, text=None, reply_markup=None, **_kw):
        self._mid += 1
        self.sent.append({"chat_id": chat_id, "message_id": self._mid, "text": text,
                          "markup": reply_markup})
        self.state[(chat_id, self._mid)] = {"text": text, "markup": reply_markup}
        return types.SimpleNamespace(message_id=self._mid, chat_id=chat_id,
                                     chat=types.SimpleNamespace(id=chat_id), text=text)

    async def _edit(self, chat_id, message_id, **change):
        chat_id = int(chat_id) if chat_id is not None else None
        self.edits.append({"chat_id": chat_id, "message_id": message_id, **change})
        if self.fail_edits:
            from telegram.error import BadRequest
            raise BadRequest("Message to edit not found")
        cur = self.state.setdefault((chat_id, message_id), {"text": None, "markup": None})
        cur.update(change)

    async def edit_message_text(self, text=None, chat_id=None, message_id=None,
                                reply_markup=None, **_kw):
        await self._edit(chat_id, message_id, text=text, markup=reply_markup)

    async def edit_message_reply_markup(self, chat_id=None, message_id=None,
                                        reply_markup=None, **_kw):
        await self._edit(chat_id, message_id, markup=reply_markup)

    async def send_chat_action(self, *_a, **_k):
        return None

    async def delete_message(self, *_a, **_k):
        return None


def _ctx(bot):
    return types.SimpleNamespace(bot=bot, user_data={}, chat_data={}, bot_data={},
                                 application=None, job_queue=None, args=[])


def _buttons(markup):
    if not markup:
        return []
    return [b for row in getattr(markup, "inline_keyboard", []) for b in row]


def _ask(h, ctx, old_id, draft_id):
    """The bot's real duplicate question (feat_intake._ask_duplicate_confirm), no timers."""
    from intake import feat_intake
    old = dict(db.get_listing(old_id))
    old["record_kind"] = "listing"

    async def say(text, kb=None):
        return await ctx.bot.send_message(OWNER, text, reply_markup=kb)

    asyncio.run(feat_intake._ask_duplicate_confirm(
        say, ctx, draft_id, old, "anh", OWNER, OWNER, held_kind="listing",
        schedule_timeout=False))
    sent = ctx.bot.sent[-1] if hasattr(ctx.bot, "sent") else None
    return ctx.user_data["dup_check"]["token"], sent


def _hold_row(h, token):
    rows = h.rows("SELECT * FROM listing_duplicate_holds WHERE token=?", (token,))
    assert rows, token
    return rows[0]


def _status(token):
    return db.get_duplicate_hold(OWNER, token)["status"]


# =============================================================== (c1) "Vẫn tạo tin mới" carries the token
def test_keyboard_save_button_carries_the_token():
    """RED on 355b811: feat_intake._duplicate_keyboard sends 'dup:save' without the token
    (feat_intake.py:2751), unlike the update buttons and send_duplicate_notice (dup:save:<token>)."""
    from intake import feat_intake
    kb = feat_intake._duplicate_keyboard({"token": "tok123abc456"}, [{"id": "L1"}])
    save = [b for b in _buttons(kb) if "tao moi" in fold(b.text)]  # L3 label "Vẫn tạo mới"
    assert save, [b.text for b in _buttons(kb)]
    assert save[0].callback_data.split(":")[:3] == ["dup", "save", "tok123abc456"], save[0].callback_data


def test_save_on_older_question_after_restart_handles_the_older_post(h):
    """RED on 355b811: two duplicate questions open; after a bot restart (empty user_data) the
    older question's [Vẫn tạo tin mới] sends bare 'dup:save', dup_action_cb falls back to
    get_duplicate_hold(uid, None) = the NEWEST open question and closes the wrong post."""
    bot = EditBot()
    ctx = _ctx(bot)
    old_a, old_b = h.listing(price_vnd=9_000_000), h.listing(price_vnd=15_000_000)
    draft_a = h.listing(status="draft", price_vnd=9_100_000)
    tok_a, sent_a = _ask(h, ctx, old_a, draft_a)
    h.sql("UPDATE listing_duplicate_holds SET created_at=created_at-60 WHERE token=?", (tok_a,))
    draft_b = h.listing(status="draft", price_vnd=15_100_000)
    tok_b, _ = _ask(h, ctx, old_b, draft_b)
    save = [b for b in _buttons(sent_a["markup"]) if "tao moi" in fold(b.text)]  # L3 label
    assert save, [b.text for b in _buttons(sent_a["markup"])]
    h.ctx(OWNER, fresh=True)                          # bot restart: chat memory gone
    h.tap(OWNER, save[0].callback_data)
    assert _status(tok_a) != "open", "the older question (the one tapped) must be closed"
    assert _status(tok_b) == "open", "the newer question must stay open"


# =============================================================== (c2) old question messages lose their buttons
def test_bot_question_records_its_message(h):
    """RED on 355b811: listing_duplicate_holds has chat_id but no message_id, so the question
    message can never be edited later (spec (c2): migrate a message_id column)."""
    bot = EditBot()
    ctx = _ctx(bot)
    old = h.listing()
    token, sent = _ask(h, ctx, old, h.listing(status="draft", price_vnd=12_500_000))
    row = _hold_row(h, token)
    assert row.get("chat_id") == OWNER, row
    assert row.get("message_id") == sent["message_id"], row


def test_saved_listing_notice_records_its_message(h):
    """RED on 355b811: the after-save duplicate notice (feat_intake.send_duplicate_notice, the
    durable successor of imgdup, same table) keeps no message id. chat_id stays NULL
    (is_notice_hold depends on it); the notice goes to the broker's own chat."""
    from intake import feat_intake
    bot = EditBot()
    old = h.listing()
    new = h.listing(price_vnd=12_500_000)
    hold = db.create_duplicate_hold(OWNER, new, "listing", [old])
    asyncio.run(feat_intake.send_duplicate_notice(bot, OWNER, hold))
    assert bot.sent, "the notice must be sent"
    row = _hold_row(h, hold["token"])
    assert row.get("chat_id") is None, row
    assert row.get("message_id") == bot.sent[-1]["message_id"], row


def _web_then_outbox(h, action, body=None):
    bot = EditBot()
    ctx = _ctx(bot)
    old = h.listing()
    token, sent = _ask(h, ctx, old, h.listing(status="draft", price_vnd=12_500_000))
    status, out = h.act("dup", token, action, body if body is not None else
                        ({"old_id": old} if action == "update" else {}))
    assert status == 200 and out.get("ok") is True, (status, out)
    assert _status(token) != "open"
    from broker_clients import feat_match
    asyncio.run(feat_match.process_outbox_notifications(_ctx(bot), _release_expired=False))
    return bot, sent


def _assert_closed_message(bot, sent, *needles):
    key = (sent["chat_id"], sent["message_id"])
    mine = [e for e in bot.edits if (e["chat_id"], e["message_id"]) == key]
    assert mine, ("the old question message must be edited", bot.edits)
    final = bot.state[key]
    assert _buttons(final["markup"]) == [], ("every button must be gone", final["markup"])
    assert any("text" in e for e in mine), "a line is added to the message text (edit_message_text)"
    text = fold(final["text"])
    assert "giong" in text, ("the original question stays, one line is added", final["text"])
    for needle in needles:
        assert needle in text, (needle, final["text"])


def test_web_new_closes_the_bot_question_message(h):
    """RED on 355b811: answering on the mini app (source webapp) closes the hold but nothing
    tells the bot, so the chat message keeps live buttons. Owner 09/11: buttons removed + one
    line 'Đã xử lý trên app: Tạo tin mới', delivered through the outbox (webapp cannot call
    Telegram)."""
    bot, sent = _web_then_outbox(h, "new")
    _assert_closed_message(bot, sent, "app", "tao tin moi")


def test_web_update_closes_the_bot_question_message(h):
    """RED on 355b811: same as above for 'Cập nhật căn cũ'."""
    bot, sent = _web_then_outbox(h, "update")
    _assert_closed_message(bot, sent, "app", "cap nhat can cu")


def test_bot_answer_adds_no_outbox_edit(h):
    """GUARD: a question answered on the bot is edited by the callback itself; the outbox must
    not edit it a second time."""
    bot = EditBot()
    ctx = _ctx(bot)
    old = h.listing()
    token, sent = _ask(h, ctx, old, h.listing(status="draft", price_vnd=12_500_000))
    h.tap(OWNER, f"dup:update:{token}:{old}")
    assert _status(token) != "open"
    from broker_clients import feat_match
    asyncio.run(feat_match.process_outbox_notifications(_ctx(bot), _release_expired=False))
    key = (sent["chat_id"], sent["message_id"])
    assert [e for e in bot.edits if (e["chat_id"], e["message_id"]) == key] == []


def _expire(h, fail_edits=False):
    import bot as bot_mod
    asker = EditBot()
    old = h.listing()
    token, sent = _ask(h, _ctx(asker), old, h.listing(status="draft", price_vnd=12_500_000))
    h.sql("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?",
          (time.time() - 4 * DAY, token))
    job_bot = EditBot(fail_edits=fail_edits)
    job_bot.state.update(asker.state)
    asyncio.run(bot_mod._expire_duplicate_holds_job(_ctx(job_bot)))
    return token, sent, job_bot


def test_expired_question_message_loses_its_buttons(h):
    """RED on 355b811: _expire_duplicate_holds_job closes the hold and sends the summary, but
    the question message keeps its buttons. Owner 09/11: buttons removed + 'Câu hỏi đã hết hạn'."""
    token, sent, job_bot = _expire(h)
    assert _status(token) == "expired"
    _assert_closed_message(job_bot, sent, "het han")


def test_failed_edit_never_blocks_closing(h):
    """RED on 355b811 (no edit is attempted yet). A message deleted or older than 48 h makes the
    edit fail: the question is still closed, the summary still sent, no exception escapes."""
    token, sent, job_bot = _expire(h, fail_edits=True)
    assert [e for e in job_bot.edits
            if (e["chat_id"], e["message_id"]) == (sent["chat_id"], sent["message_id"])], \
        "the job must try to edit the question message"
    assert _status(token) == "expired"
    assert any(m["chat_id"] == OWNER for m in job_bot.sent), "the 3-day summary is still sent"


def test_legacy_hold_without_message_expires_quietly(h):
    """GUARD: rows made before the migration (no message id) expire with no edit and no error."""
    import bot as bot_mod
    old = h.listing()
    token, _ = h.dup_hold_on_listing(old)
    h.sql("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?",
          (time.time() - 4 * DAY, token))
    job_bot = EditBot()
    asyncio.run(bot_mod._expire_duplicate_holds_job(_ctx(job_bot)))
    assert _status(token) == "expired"
    assert job_bot.edits == []


# =============================================================== (c3) parser junk names
RID = json.loads((ROOT / "tests" / "data" / "fixpack_rid50.json").read_text(encoding="utf-8"))
JUNK_BUILDING = {"RID-622e2e1461", "RID-1608b219da", "RID-11f024a4a4"}
JUNK_STREET = {"RID-cbecea0cd5"}
ROOM_WORDS = re.compile(r"\b(bed|bath)rooms?\b|\bbr\b|\bwc\b|\bking\b|\bqueen\b", re.I)
NHA_N = re.compile(r"^\s*nha\s+\d+\s*$")


def _parse(text, photos=0):
    from intake import parser
    return parser.parse_listing(text, photo_count=photos)["fields"]


@pytest.mark.parametrize("text", [
    "CHO THUÊ NHÀ 2 TẦNG MT AN HẢI BẮC",
    "Kết cấu: Nhà 3 tầng, 3PN, 4WC, phòng khách",
    "Nhà 3 tầng | Mới 100%",
])
def test_nha_n_tang_is_not_a_building(h, text):
    """RED on 355b811: parser.parse_building reads 'Nhà 2' / 'Nhà 3' as a building name.
    Rule: 'Nhà N' followed by 'tầng' is the house's floor count, never a building."""
    building = _parse(text).get("building_name")
    assert not (building and NHA_N.match(fold(building))), building


def test_english_room_words_are_not_a_street(h):
    """RED on 355b811: '4 King Bedrooms' becomes street 'King Bedrooms'.
    Rule: English room words (bedroom/bathroom/BR/WC...) are never a street name."""
    street = _parse("🛏️ 4 King Bedrooms | 🚿 5 Bathrooms").get("street")
    assert not (street and ROOM_WORDS.search(street)), street


def test_room_words_rule_keeps_a_real_street(h):
    """GUARD: the room-word rule must not drop a real street written next to it."""
    street = _parse("Villa 4 Bedrooms | 5 Bathrooms, đường Lê Văn Quý, Ngũ Hành Sơn").get("street")
    assert street and "le van quy" in fold(street), street


@pytest.mark.parametrize("case", [c for c in RID if c["id"] in JUNK_BUILDING | JUNK_STREET],
                         ids=lambda c: c["id"])
def test_rid_junk_names_gone(h, case):
    """RED on 355b811 for the four real RID50 posts named in spec (c3)."""
    fields = _parse(case["text"], case["photo_count"])
    building, street = fields.get("building_name"), fields.get("street")
    assert not (building and NHA_N.match(fold(building))), (case["id"], building)
    assert not (street and ROOM_WORDS.search(street)), (case["id"], street)


@pytest.mark.parametrize("case", [c for c in RID if c["id"] not in JUNK_BUILDING | JUNK_STREET],
                         ids=lambda c: c["id"])
def test_rid_other_posts_unchanged(h, case):
    """GUARD: street and building of the other 46 RID50 posts equal the values measured on
    355b811 (tests/data/fixpack_rid50.json, made by the spec author from
    .coord/tgtrial/rid50/cases.jsonl with LISTING_AI=0)."""
    fields = _parse(case["text"], case["photo_count"])
    assert (fields.get("street"), fields.get("building_name")) == (case["street"], case["building_name"])


# =============================================================== owner decisions 09/11 (spec "Quyết định")
def _ask_and_remind(h, bot):
    """The first question plus the bot's own 10-minute reminder (feat_intake._dup_check_timeout)."""
    from intake import feat_intake
    ctx = _ctx(bot)
    old = h.listing()
    draft = h.listing(status="draft", price_vnd=12_500_000)
    token, first = _ask(h, ctx, old, draft)
    dc = ctx.user_data["dup_check"]
    asyncio.run(feat_intake._dup_check_timeout(OWNER, draft, OWNER, ctx, delay=0, decision=dc))
    reminder = bot.sent[-1]
    assert reminder["message_id"] != first["message_id"] and _buttons(reminder["markup"]), \
        "the reminder is a new message with the same buttons"
    return token, old, first, reminder


def test_decision1_web_answer_closes_question_and_reminder(h):
    """RED on 355b811. Owner 09/11 (1): buttons are removed from BOTH the first question and the
    10-minute reminder; the reminder's message id is stored too."""
    bot = EditBot()
    token, _old, first, reminder = _ask_and_remind(h, bot)
    status, out = h.act("dup", token, "new")
    assert status == 200 and out.get("ok") is True, (status, out)
    from broker_clients import feat_match
    asyncio.run(feat_match.process_outbox_notifications(_ctx(bot), _release_expired=False))
    for sent in (first, reminder):
        key = (sent["chat_id"], sent["message_id"])
        assert [e for e in bot.edits if (e["chat_id"], e["message_id"]) == key], (key, bot.edits)
        final = bot.state[key]
        assert _buttons(final["markup"]) == [], (key, final["markup"])
        assert "tao tin moi" in fold(final["text"]), (key, final["text"])


def test_decision1_expiry_closes_question_and_reminder(h):
    """RED on 355b811. Owner 09/11 (1): the 3-day expiry edits the reminder as well."""
    import bot as bot_mod
    bot = EditBot()
    token, _old, first, reminder = _ask_and_remind(h, bot)
    h.sql("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?",
          (time.time() - 4 * DAY, token))
    asyncio.run(bot_mod._expire_duplicate_holds_job(_ctx(bot)))
    assert _status(token) == "expired"
    for sent in (first, reminder):
        final = bot.state[(sent["chat_id"], sent["message_id"])]
        assert _buttons(final["markup"]) == [], (sent["message_id"], final["markup"])
        assert "het han" in fold(final["text"]), (sent["message_id"], final["text"])


def test_decision2_tap_on_overdue_question_edits_that_message(h):
    """RED on 355b811: a tap on a question older than 3 days only shows an alert and leaves the
    buttons. Owner 09/11 (2): also edit that message: no buttons + the same 'Câu hỏi đã hết hạn'."""
    bot = EditBot()
    old = h.listing()
    token, _ = _ask(h, _ctx(bot), old, h.listing(status="draft", price_vnd=12_500_000))
    h.sql("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?",
          (time.time() - 4 * DAY, token))
    out = h.tap(OWNER, f"dup:save:{token}")
    assert _status(token) == "expired"
    edits = [e for e in out if e["kind"] == "edit"]
    assert edits, ("the tapped message must be edited", out)
    assert _buttons(edits[-1]["markup"]) == [], edits[-1]
    assert "het han" in fold(edits[-1]["text"]), edits[-1]


def _notice_on_draft(h):
    from intake import feat_intake
    bot = EditBot()
    old = h.listing(status="draft")
    new = h.listing(price_vnd=12_500_000)
    hold = db.create_duplicate_hold(OWNER, new, "listing", [old])
    asyncio.run(feat_intake.send_duplicate_notice(bot, OWNER, hold))
    assert bot.sent, "the notice must be sent"
    labels = fold(" ".join(b.text for b in _buttons(bot.sent[-1]["markup"])))
    assert "gop vao nhap kia" in labels and "giu rieng" in labels, labels
    return bot, hold["token"], old, bot.sent[-1]


@pytest.mark.parametrize("action,needle", [("update", "gop vao nhap kia"), ("new", "giu rieng")])
def test_decision3_notice_line_uses_the_chosen_button_words(h, action, needle):
    """RED on 355b811 (no edit at all). Owner 09/11 (3): the after-save notice whose old listing
    is a draft gets 'Đã xử lý trên app: <words of the button chosen>' ('Gộp vào nháp kia' /
    'Giữ riêng'); ordinary duplicate questions keep 'Cập nhật căn cũ' / 'Tạo tin mới'."""
    bot, token, old, sent = _notice_on_draft(h)
    status, out = h.act("dup", token, action, {"old_id": old} if action == "update" else {})
    assert status == 200 and out.get("ok") is True, (status, out)
    from broker_clients import feat_match
    asyncio.run(feat_match.process_outbox_notifications(_ctx(bot), _release_expired=False))
    _assert_closed_message(bot, sent, "app", needle)
