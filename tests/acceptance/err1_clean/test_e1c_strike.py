"""ERR1-CLEAN acceptance, owner answer Q7 and the Q1 re-decision (23/10).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests.

Owner rule Q7: reaching the hourly listing limit counts as ONE spam strike on
every path, the same as the typed-message bot path today: mini app forms, the
two bot buttons and typed messages. One shared gate decides and records the
strike (bot = web).
Owner rule Q1 (re-decided): the line under the refusal says the data is kept
and gives the real strike level from the same counter, never "không bị phạt".
The levels come from db/spam.py (no new levels): strike 1 warning 1/3 (next
one locks 1 hour), strike 2 locked 1 hour (2/3), strike 3 locked 24 hours
(3/3), strike 4 permanent lock.

Sources (rule R8), measured on f01dfb2:
  db/listing_rules.py:123-133 listing_create_gate: decides, records nothing.
  bot.py:858-866: the typed path records the strike itself after the gate.
  feat_intake.py:104-110, feat_write.py:652-657: the two buttons, no strike.
  webapp/api.py:567-570: POST /api/listings answers 429, no strike.
  db/spam.py:77-133 record_spam_violation, :210-265 spam_violation_message.
Path (rule R7): real handlers and the real server against a real temp
database; strikes are read back with db.get_spam_status.
"""
import asyncio
import re
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

import bot
from intake import feat_intake
from listings import feat_write
import e1c_pron_harness as P
from parity_helpers import web_call

SITES = {"new_listing_button": feat_intake.on_new_listing_prompt,
         "write_new_button": feat_write.on_write_new}
XF = dict(strict=True, raises=AssertionError)


def _press(handler, uid):
    q = SimpleNamespace(answer=AsyncMock(), from_user=SimpleNamespace(id=uid),
                        edit_message_text=AsyncMock(), message=SimpleNamespace(chat_id=uid))
    update = SimpleNamespace(callback_query=q, effective_user=SimpleNamespace(id=uid),
                             effective_chat=SimpleNamespace(id=uid), message=None)
    ctx = SimpleNamespace(user_data={}, bot=SimpleNamespace())
    asyncio.run(handler(update, ctx))
    assert q.edit_message_text.await_count == 1, q.edit_message_text.await_args_list
    call = q.edit_message_text.await_args
    return (call.args[0] if call.args else call.kwargs.get("text")) or ""


def _web_429_banner(tmp_path, uid):
    """The real add-listing page posts its own body; the real server answers it
    for a broker at this hour's limit; the answer is replayed to the page."""
    page = P.add_form_submit(tmp_path, uid)
    assert not page.get("error"), page.get("error")
    body = P.posted_listing_body(page)
    limit = P.fill_hour_limit(uid)
    before = P.strikes(uid)
    status, answer = web_call("POST", "/api/listings", body, uid)
    assert status == 429 and answer.get("error") == "rate_limited", (status, answer)
    page2 = P.add_form_submit(tmp_path, uid, (status, answer))
    assert not page2.get("error"), page2.get("error")
    # tags become spaces so the banner title and the message stay apart
    return before, limit, re.sub(r"<[^>]*>", " ", page2.get("banner") or "")


# ---------------------------------------------------------------- one strike
def test_web_429_records_exactly_one_strike(monkeypatch, tmp_path):
    uid = 7701
    P.fresh_db(monkeypatch, tmp_path, "e1c_strike_web.db")
    P.make_broker(uid, "chị")
    before, limit, text = _web_429_banner(tmp_path, uid)
    assert before == 0, before                       # filling the hour did not strike
    assert str(limit) in text, text                  # guard: the hourly refusal was shown
    assert P.strikes(uid) == 1, P.strikes(uid)


@pytest.mark.parametrize("site", list(SITES))
def test_bot_button_records_exactly_one_strike(monkeypatch, tmp_path, site):
    uid = 7711 if site == "new_listing_button" else 7712
    P.fresh_db(monkeypatch, tmp_path, f"e1c_strike_{site}.db")
    P.make_broker(uid, "anh")
    limit = P.fill_hour_limit(uid)
    assert P.strikes(uid) == 0
    text = _press(SITES[site], uid)
    assert str(limit) in text, text
    assert P.strikes(uid) == 1, P.strikes(uid)


# ---------------------------------------------------------------- the level
LEVELS = [1, 2, 3, 4]


@pytest.mark.parametrize("level", LEVELS, ids=[f"strike{n}" for n in LEVELS])
@pytest.mark.parametrize("channel", ["web", "new_listing_button", "write_new_button"])
def test_line_shows_the_strike_level(monkeypatch, tmp_path, channel, level):
    uid = 7720 + 10 * level + ["web", "new_listing_button", "write_new_button"].index(channel)
    P.fresh_db(monkeypatch, tmp_path, f"e1c_level_{channel}_{level}.db")
    P.make_broker(uid, None)                         # never chose: "bạn" (owner example)
    P.seed_strikes(uid, level - 1)
    if channel == "web":
        _before, limit, text = _web_429_banner(tmp_path, uid)
    else:
        limit = P.fill_hour_limit(uid)
        text = _press(SITES[channel], uid)
    assert str(limit) in text, text
    P.assert_strike_line(text, "anh/chị", level)
    P.assert_pronoun(text, None)
    assert P.strikes(uid) == level, (P.strikes(uid), level)


# ---------------------------------------------------------------- bot = web
@pytest.mark.parametrize("site", list(SITES))
@pytest.mark.parametrize("level", [1, 3], ids=["strike1", "strike3"])
@pytest.mark.parametrize("pronoun", ["chị", None], ids=["chi", "unset"])
def test_bot_text_equals_web_text(monkeypatch, tmp_path, pronoun, level, site):
    web_uid, bot_uid = 7781, 7782
    P.fresh_db(monkeypatch, tmp_path, f"e1c_same_{site}_{level}_{pronoun is None}.db")
    for uid in (web_uid, bot_uid):
        P.make_broker(uid, pronoun)
        P.seed_strikes(uid, level - 1)
    _before, _limit, web_text = _web_429_banner(tmp_path, web_uid)
    P.fill_hour_limit(bot_uid)
    bot_text = _press(SITES[site], bot_uid)
    word = "chị" if pronoun == "chị" else "anh/chị"
    P.assert_strike_line(web_text, word, level)
    # the banner may carry its own title before the message (forms.js); the
    # message itself, sentence and line, is the bot text word for word
    b, w = P.norm_text(bot_text), P.norm_text(web_text)
    assert b and w.endswith(b), (bot_text, web_text)
    title = w[: len(w) - len(b)].lower()
    assert P.kept_line(word) not in title and "/3" not in title, web_text


# ---------------------------------------------------------------- typed path
TYPED = "Cho thuê căn hộ 2 phòng ngủ đường Võ Nguyên Giáp, Sơn Trà, giá 9 triệu/tháng, full nội thất, liên hệ 0905123456"


def _typed(uid, text, forwarded_from=None):
    msg = SimpleNamespace(text=text, caption=None, photo=None, media_group_id=None,
                          forward_from_chat=None, forward_from=None, forward_sender_name=forwarded_from,
                          forward_origin=None, chat_id=uid, message_id=1,
                          reply_text=AsyncMock(), set_reaction=AsyncMock())
    update = SimpleNamespace(message=msg, effective_user=SimpleNamespace(id=uid),
                             effective_chat=SimpleNamespace(id=uid, send_action=AsyncMock()),
                             callback_query=None)
    ctx = SimpleNamespace(user_data={}, bot=SimpleNamespace())
    asyncio.run(bot.on_text(update, ctx))
    assert msg.reply_text.await_count == 1, msg.reply_text.await_args_list
    call = msg.reply_text.await_args
    return (call.args[0] if call.args else call.kwargs.get("text")) or ""


def test_typed_text_at_the_limit_records_exactly_one_strike(monkeypatch, tmp_path):
    """Regression guard (passes on f01dfb2 and must stay green): the typed path
    already records one strike (bot.py:861). When the strike moves into the
    shared gate, the early banned-only check (bot.py:629) and the old record at
    bot.py:861 must not add a second one."""
    uid = 7801
    P.fresh_db(monkeypatch, tmp_path, "e1c_strike_typed.db")
    P.make_broker(uid, "anh")
    monkeypatch.setattr(bot, "natural_delay", AsyncMock())
    P.fill_hour_limit(uid)
    assert P.strikes(uid) == 0
    text = _typed(uid, TYPED)
    assert P.strikes(uid) == 1, (P.strikes(uid), text)
    low = text.lower()
    assert "1/3" in low, text
    assert P.NOT_PENALISED not in low, text


# Owner Q9 (23/10): the typed text is refused and NOT saved; the line states
# the strike level and asks to resend later, never "vẫn còn".
# Owner Q10 (23/10): a forwarded text is one strike like a typed one, and its
# line follows Q9 for the same reason.
@pytest.mark.parametrize("level", LEVELS, ids=[f"strike{n}" for n in LEVELS])
def test_typed_text_line_says_not_saved_with_the_level(monkeypatch, tmp_path, level):
    uid = 7820 + level
    P.fresh_db(monkeypatch, tmp_path, f"e1c_typed_{level}.db")
    P.make_broker(uid, None)
    P.seed_strikes(uid, level - 1)
    monkeypatch.setattr(bot, "natural_delay", AsyncMock())
    P.fill_hour_limit(uid)
    text = _typed(uid, TYPED)
    assert P.strikes(uid) == level, (P.strikes(uid), text)
    P.assert_unsaved_line(text, None, level, uid)


@pytest.mark.parametrize("pronoun", ["chị", "anh"], ids=["chi", "anh"])
def test_typed_text_line_follows_the_pronoun(monkeypatch, tmp_path, pronoun):
    uid = 7831 if pronoun == "chị" else 7832
    P.fresh_db(monkeypatch, tmp_path, f"e1c_typed_p_{uid}.db")
    P.make_broker(uid, pronoun)
    monkeypatch.setattr(bot, "natural_delay", AsyncMock())
    P.fill_hour_limit(uid)
    text = _typed(uid, TYPED)
    P.assert_unsaved_line(text, pronoun, 1)


def test_forwarded_text_at_the_limit_records_one_strike_and_shows_the_line(monkeypatch, tmp_path):
    """Owner Q7/Q10: a forwarded listing text (bot.py:655-660) is one message,
    one attempt, one strike; it is not saved, so its line follows Q9."""
    uid = 7811
    P.fresh_db(monkeypatch, tmp_path, "e1c_strike_fwd.db")
    P.make_broker(uid, "chị")
    monkeypatch.setattr(bot, "natural_delay", AsyncMock())
    limit = P.fill_hour_limit(uid)
    text = _typed(uid, TYPED, forwarded_from="Chủ nhà Sơn Trà")
    assert str(limit) in text, text
    assert P.strikes(uid) == 1, (P.strikes(uid), text)
    P.assert_unsaved_line(text, "chị", 1)
    P.assert_pronoun(text, "chị")


@pytest.mark.parametrize("level", [1, 3], ids=["strike1", "strike3"])
def test_typed_and_forwarded_lines_are_the_same_text(monkeypatch, tmp_path, level):
    """One domain source for the not-saved line: same broker form, same level,
    same line on both paths."""
    typed_uid, fwd_uid = 7841, 7842
    P.fresh_db(monkeypatch, tmp_path, f"e1c_typed_fwd_{level}.db")
    monkeypatch.setattr(bot, "natural_delay", AsyncMock())
    for uid in (typed_uid, fwd_uid):
        P.make_broker(uid, None)
        P.seed_strikes(uid, level - 1)
        P.fill_hour_limit(uid)
    t = P.assert_unsaved_line(_typed(typed_uid, TYPED), None, level, typed_uid)
    f = P.assert_unsaved_line(_typed(fwd_uid, TYPED, forwarded_from="Chủ nhà Sơn Trà"), None, level, fwd_uid)
    assert P.norm_text(t) == P.norm_text(f), (t, f)


# ---------------------------------------------------------------- photos (Q8, Q11)
# Owner Q8 (23/10): an album at the hourly limit is ONE strike per album
# (media group), not per photo; a single photo is one strike. Sites:
# feat_intake.py:1655-1657 (forwarded photo) and :1735-1737 (manual photo).
# Owner Q11 (23/10): ONE reply per album (a single photo: one reply), with the
# same not-saved line as typed messages, e.g. "Đây là cảnh báo 1/3. Ảnh chưa
# được lưu, bạn gửi lại sau ... nhé.", from the same single domain source.
def photo_ctx():
    return SimpleNamespace(user_data={}, bot=AsyncMock())


def _photo(uid, n, mg_id=None, forwarded_from=None, ctx=None):
    """One photo update through the real feat_intake.on_photo. Returns every
    text the bot sent for it (reply_text and bot.send_message)."""
    msg = SimpleNamespace(text=None, caption="", photo=[SimpleNamespace(file_id=f"ph{uid}_{n}")],
                          media_group_id=mg_id, forward_from_chat=None, forward_from=None,
                          forward_sender_name=forwarded_from, forward_origin=None,
                          chat=SimpleNamespace(id=uid), chat_id=uid, message_id=100 + n,
                          reply_text=AsyncMock(), set_reaction=AsyncMock())
    update = SimpleNamespace(message=msg, effective_user=SimpleNamespace(id=uid),
                             effective_chat=SimpleNamespace(id=uid, send_action=AsyncMock()),
                             callback_query=None)
    ctx = ctx or photo_ctx()
    before = len(ctx.bot.send_message.await_args_list)
    asyncio.run(feat_intake.on_photo(update, ctx))
    out = [((c.args[0] if c.args else c.kwargs.get("text")) or "") for c in msg.reply_text.await_args_list]
    for c in ctx.bot.send_message.await_args_list[before:]:
        out.append(c.kwargs.get("text") or (c.args[1] if len(c.args) > 1 else ""))
    return out


def album(uid, mg_id, forwarded_from=None, count=10, ctx=None):
    ctx = ctx or photo_ctx()
    replies = []
    for n in range(count):
        replies += _photo(uid, n, mg_id=mg_id, forwarded_from=forwarded_from, ctx=ctx)
    return replies


def assert_photo_line(text, pronoun, level, uid):
    line = P.assert_unsaved_line(text, pronoun, level, uid)
    assert "ảnh" in line.lower(), line                 # owner example: "Ảnh chưa được lưu"
    return line


PHOTO_KINDS = {"manual": None, "forwarded": "Chủ nhà Sơn Trà"}


@pytest.mark.parametrize("kind", list(PHOTO_KINDS))
def test_album_of_ten_photos_at_the_limit_is_one_strike(monkeypatch, tmp_path, kind):
    uid = 7851 if kind == "manual" else 7852
    P.fresh_db(monkeypatch, tmp_path, f"e1c_album_{kind}.db")
    P.make_broker(uid, "chị")
    P.fill_hour_limit(uid)
    replies = album(uid, f"mg{uid}", PHOTO_KINDS[kind])
    assert replies, "guard: the album was refused"
    assert all(P.NOT_PENALISED not in r.lower() and P.KEPT not in r.lower() for r in replies), replies
    assert P.strikes(uid) == 1, (P.strikes(uid), replies)


@pytest.mark.parametrize("kind", list(PHOTO_KINDS))
def test_album_of_ten_photos_at_the_limit_gets_one_reply_with_the_line(monkeypatch, tmp_path, kind):
    uid = 7855 if kind == "manual" else 7856
    P.fresh_db(monkeypatch, tmp_path, f"e1c_album_reply_{kind}.db")
    P.make_broker(uid, None)
    P.fill_hour_limit(uid)
    replies = album(uid, f"mg{uid}", PHOTO_KINDS[kind])
    assert len(replies) == 1, replies                  # Q11: one reply per album
    assert P.strikes(uid) == 1, P.strikes(uid)
    assert_photo_line(replies[0], None, 1, uid)


@pytest.mark.parametrize("kind", list(PHOTO_KINDS))
def test_two_single_photos_at_the_limit_are_two_strikes(monkeypatch, tmp_path, kind):
    uid = 7861 if kind == "manual" else 7862
    P.fresh_db(monkeypatch, tmp_path, f"e1c_single_{kind}.db")
    P.make_broker(uid, "chị")
    P.fill_hour_limit(uid)
    first = _photo(uid, 1, forwarded_from=PHOTO_KINDS[kind])
    assert first, "guard: the photo was refused"
    assert P.strikes(uid) == 1, (P.strikes(uid), first)
    # the first strike is a warning (no mute), so the second photo reaches the limit again
    second = _photo(uid, 2, forwarded_from=PHOTO_KINDS[kind])
    assert second, "guard: the photo was refused"
    assert P.strikes(uid) == 2, (P.strikes(uid), second)


@pytest.mark.parametrize("kind", list(PHOTO_KINDS))
def test_single_photo_at_the_limit_gets_one_reply_with_the_line(monkeypatch, tmp_path, kind):
    uid = 7865 if kind == "manual" else 7866
    P.fresh_db(monkeypatch, tmp_path, f"e1c_single_reply_{kind}.db")
    P.make_broker(uid, "anh")
    P.fill_hour_limit(uid)
    first = _photo(uid, 1, forwarded_from=PHOTO_KINDS[kind])
    assert len(first) == 1, first
    assert_photo_line(first[0], "anh", 1, uid)
    second = _photo(uid, 2, forwarded_from=PHOTO_KINDS[kind])
    assert len(second) == 1, second
    assert_photo_line(second[0], "anh", 2, uid)        # strike 2: muted 1 hour, wait from the lock


def test_photo_and_typed_lines_share_one_source(monkeypatch, tmp_path):
    """Same broker form, same level: after "chưa được lưu" the photo line and
    the typed line are the same words (only the subject before it differs,
    Ảnh / Tin này; both carry the level markers, checked separately)."""
    P.fresh_db(monkeypatch, tmp_path, "e1c_photo_typed_same.db")
    monkeypatch.setattr(bot, "natural_delay", AsyncMock())
    for uid in (7871, 7872):
        P.make_broker(uid, None)
        P.fill_hour_limit(uid)
    ph = assert_photo_line(_photo(7871, 1)[0], None, 1, 7871)
    ty = P.assert_unsaved_line(_typed(7872, TYPED), None, 1, 7872)
    cut = lambda line: P.norm_text(line.lower().split("chưa được lưu", 1)[1])
    assert cut(ph) == cut(ty), (ph, ty)                # same tail: pronoun, resend, wait
