"""UXFIX 21/11 (review Telegram Web bot khach, REPORT.md): 7 loi giao dien/cau chu cua khach thue.

(1) app theo ngon ngu bot (me.server_lang) + chon ngon ngu trong app ghi sang bot
(2) the xac nhan bo dong trong, dia danh theo ngon ngu
(3) nut the cu gat bo khi bam tra 'stale'
(5) hang 'How was the viewing?' o hub het khi da tra loi
(6) khoa 'sau khi gui gio' khong noi 'chon moi gioi'
(7) ho so khong hien thang truoc thang tao yeu cau
"""
import asyncio
import pathlib
import sys
from types import SimpleNamespace

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_P = str(_HERE.parent / "s9one")
if _P not in sys.path:
    sys.path.insert(0, _P)

from s9one_harness import (L, RENTER_TG, app, get_page, page_ok, phone, rw)  # noqa: E402,F401
from s9one_harness import at_ask, confirm, post_times  # noqa: E402
from cb3_harness import SLOTS, home_keys, page_of, post_shortlist  # noqa: E402

LANGS = ("vi", "en", "ru", "zh", "ko")


# ---------------------------------------------------------------------------------- (2) confirm card
@pytest.mark.parametrize("lang", LANGS)
def test_confirm_sentence_drops_blank_fields_and_folds_the_area(lang):
    from renter import feat_renter
    values = feat_renter._fields({"max_price": 11_000_000, "areas": [{"district": "Sơn Trà"}]}, lang)
    body = feat_renter._summary_text(values, lang)
    assert "—" not in body, body                       # no "move-in —" / "bedrooms —"
    assert ("Sơn Trà" in body) == (lang == "vi"), body  # marks only in Vietnamese
    if lang != "vi":
        assert "Son Tra" in body, body


@pytest.mark.parametrize("lang", LANGS)
def test_confirm_sentence_keeps_filled_fields(lang):
    from renter import feat_renter
    parsed = {"max_price": 11_000_000, "accepted_bedrooms": [1], "areas": [{"district": "Sơn Trà"}],
              "move_in": "2026-12-01"}
    body = feat_renter._summary_text(feat_renter._fields(parsed, lang), lang)
    assert "01/12" in body and "1" in body and "—" not in body, body


# ------------------------------------------------------------------------------- (3) stale old card
def test_stale_draft_button_loses_its_buttons():
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    from renter import feat_renter
    calls = {"alert": [], "markup": []}

    class _Query:
        message = SimpleNamespace(reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("Confirm", callback_data="rb:ok:abcd1234")]]))

        async def answer(self, text=None, **_k):
            calls["alert"].append(text)

        async def edit_message_reply_markup(self, reply_markup=None, **_k):
            calls["markup"].append(reply_markup)

    asyncio.run(feat_renter._stale(_Query(), "en"))
    assert calls["alert"] and calls["markup"] == [None]


def test_stale_on_a_non_draft_message_leaves_it_alone():
    # Intended change 1e44f422 / b735c646 (UX bot khach dot 1, spec docs/specs/ux-renter-bot-2026-11-24.md item 2.1):
    # _stale now strips the keyboard of the tapped message for EVERY card kind, not only drafts. The old "leaves it alone"
    # rule is gone; the stale answer must still be given and the buttons must be removed (exactly once).
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    from renter import feat_renter
    seen = []

    class _Query:
        message = SimpleNamespace(reply_markup=InlineKeyboardMarkup(
            [[InlineKeyboardButton("Close", callback_data="rb:close:rr:x")]]))

        async def answer(self, *_a, **_k):
            return None

        async def edit_message_reply_markup(self, **_k):
            seen.append(1)

    asyncio.run(feat_renter._stale(_Query(), "en"))
    assert seen == [1]


def test_new_draft_card_retires_the_previous_one():
    from renter import feat_renter
    edited = []

    class _Bot:
        async def edit_message_reply_markup(self, chat_id=None, message_id=None, reply_markup=None, **_k):
            edited.append((chat_id, message_id, reply_markup))

    feat_renter._DRAFT_BUBBLE[991] = (991, 5)
    asyncio.run(feat_renter._retire_older_bubble(_Bot(), 991, 991, 9))
    assert edited == [(991, 5, None)]
    edited.clear()
    asyncio.run(feat_renter._retire_older_bubble(_Bot(), 991, 991, 5))   # same bubble edited in place: untouched
    assert edited == []
    feat_renter._DRAFT_BUBBLE.pop(991, None)


# --------------------------------------------------------------------- (6) lock after sending times
def test_lock_after_sending_times_does_not_claim_an_agent_was_chosen(app, rw):
    rid, _mr, _ids = rw.scene(lang="en", tg=RENTER_TG)
    keys = home_keys(page_of(app, rid), L)
    assert post_shortlist(app, rid, keys[:1])[0] == 200
    status, page = app.call("GET", "/api/renter/request/" + rid, uid=RENTER_TG)
    assert status == 200 and page["request"]["reason"] is None, page["request"]["reason"]
    assert post_times(app, rid)[0] == 200
    status, page = app.call("GET", "/api/renter/request/" + rid, uid=RENTER_TG)
    assert page["request"]["reason"] == "chosen"
    shown = page["texts"]["edit_locked_chosen"]
    assert "choosing an agent" not in shown and "viewing times" in shown, shown


def test_lock_text_exists_in_all_five_languages():
    from renter import renter_text
    seen = {renter_text.get("edit_locked_sent", lang) for lang in LANGS}
    assert len(seen) == 5


# ---------------------------------------------------------------- (5) hub row after the answer
def _booked_and_asked(app, rw):
    from s9_harness import booked_at
    s = booked_at(app, rw)
    at_ask(s, L)
    return s


def _today_kinds(app, rid):
    status, me = app.call("GET", "/api/renter/me?request=" + rid, uid=RENTER_TG)
    assert status == 200
    return [item["kind"] for item in me["today"]]


def test_hub_debrief_row_goes_once_the_viewing_is_answered(app, rw):
    from renter import renter_debrief
    s = _booked_and_asked(app, rw)
    assert "debrief" in _today_kinds(app, s.rid)
    body = page_ok(app, s.rid)
    homes = [h for v in body["viewings"] for h in v["homes"]]
    renter_debrief.record(RENTER_TG, s.rid, homes[0]["key"], "may_close")
    assert "debrief" in _today_kinds(app, s.rid), "one home still unanswered: the row stays"
    for home in homes[1:]:
        renter_debrief.record(RENTER_TG, s.rid, home["key"], "liked")
    assert "debrief" not in _today_kinds(app, s.rid)
    assert renter_debrief.has_due(RENTER_TG, s.rid)          # the page itself (summary) is still reachable


# ------------------------------------------------------------------------------- (1) one language
def test_me_tells_the_app_the_language_the_bot_speaks(app, rw):
    rid, _mr, _ids = rw.scene(lang="vi", tg=RENTER_TG)
    status, me = app.call("GET", "/api/renter/me?request=" + rid, uid=RENTER_TG)
    assert status == 200 and me["server_lang"] == "vi"


def test_language_picked_in_the_app_reaches_the_bot(app, rw):
    from db import renter as renter_db
    rid, _mr, _ids = rw.scene(lang="vi", tg=RENTER_TG)
    status, body = app.call("POST", "/api/renter/language", uid=RENTER_TG, body={"language": "en"})
    assert status == 200 and body["language"] == "en"
    assert renter_db.get_latest_request(RENTER_TG)["language"] == "en"
    status, me = app.call("GET", "/api/renter/me?request=" + rid, uid=RENTER_TG)
    assert me["server_lang"] == "en"
    assert app.call("POST", "/api/renter/language", uid=RENTER_TG, body={"language": "fr"})[0] == 400


# ------------------------------------------------------------------------------------ (7) profile
def test_profile_does_not_show_a_move_in_month_before_the_request_was_made():
    from renter import renter_profile
    made = 1_795_000_000        # 2026-11
    assert renter_profile._move_in_month("2024-12-01", "en", made) == "—"
    assert renter_profile._move_in_month("2026-12-01", "en", made) == "Dec 2026"
    assert renter_profile._move_in_month("2026-12-01", "en") == "Dec 2026"
