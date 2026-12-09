"""ACCEPTANCE FILE (rule R21): do not edit, rename, skip or xfail anything here. If a test looks wrong, stop and
report file:line and the reason.

TEXTFIX4 (Khanh popup 11/11). Spec: _spec_textfix4.md (tree root). Source: _backtranslate.md (soát 11/11).
Renter-facing English copy only (renter_text.py, webapp/share_text.py, offtopic_text.py, ai_budget_text.py renter_cap).
Owner rules:
  - English may be OVERWRITTEN only for the keys listed in TABLE below; every other key, and every non-English
    language, stays byte-identical to main 12ecd0a (read through `git show 12ecd0a:<file>`).
  - Words: "agent" (never "broker"), "offers" (never "proposals"), "homes"; "TrueNest stock" -> "More homes on TrueNest".
  - Counted nouns: "{n} homes"-style copy becomes a label ("Homes: {n}", "Edits left: {left}"); no new _one keys.
Tests assert meaning (G10): required keywords, forbidden words, slots kept, n=1 never reads "1 homes".
TABLE values are the recommended wording; the tests do not demand them word for word.
Run from the tree root:
    python -m pytest -q -p no:cacheprovider tests/acceptance/textfix4
"""
import glob
import os
import re
import string
import subprocess
import sys
import tempfile
import types

ROOT = os.path.abspath(os.environ.get("TX4_ROOT") or os.getcwd())
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="textfix4_"), "scratch.db"))
sys.path.insert(0, ROOT)

import pytest  # noqa: E402

from ai import ai_budget_text  # noqa: E402
from moderation import offtopic_text  # noqa: E402
from renter import renter_text  # noqa: E402
from webapp import share_text  # noqa: E402
from tx4_guard import RENTERINTAKEA_CHANGED  # noqa: E402

BASE = "12ecd0a"
LANGS = ("vi", "en", "ru", "zh", "ko")

# file -> key -> recommended new English (spec table "en mới").
TABLE = {
    "renter/renter_text.py": {
        # Heavy (meaning missing)
        "contacts_empty_body": "An agent sees your contact only after confirming a viewing time with you. "
                               "Once that happens, their name and the time will show here.",
        "hub_today_keep_sub": "Choose which homes to keep after your request closes",
        "debrief_hint_autoclose": "Closes automatically after 2 minutes if you don't tap anything. "
                                  "Your note is not sent to the agent.",
        # Counted nouns -> label form
        "contacts_homes_n": "Homes: {n}",
        "hub_today_viewing_sub": "Homes: {n} · {time}",
        "booked_waiting_line": "Homes: {homes} · Time slots sent: {n}",
        "schedule_send_count": "Send time slots ({n})",
        "offer_filter_apply": "Show results ({n})",
        "offer_skipped_count": "Skipped: {n}",
        "btn_schedule_n": "Book viewings ({n})",
        "offer_block_meta": "Homes: {n} · from {price}",
        "schedule_summary": "Homes: {n} · Agents: {x}",
        "pick_available_count": "Open time slots: {n}",
        "debrief_done_count": "All homes answered: {n}.",
        "notice_proposals": "New home offers for you: {n}.",
        "edit_edits_left": "Edits left: {left} ({used} used)",
        "edit_days_left": "Days left: {days}",
        "my_request": "Your open request: budget {budget}, bedrooms {bedrooms}, area {area}. Days left: {days}.",
        "profile_viewings_sub": "Viewings: {viewings} · Answers: {answers}",
        "kho_sort": "Homes: {n} · lowest price first, best price per home",
        "offer_deposit_months": "{n} mo",
        # Booking words: "free hours" -> "time slots", "fix a time" -> "confirm"
        "booked_empty_body": "Pick the times you're free so an agent can confirm one.",
        "booked_go_schedule": "Choose time slots",
        "booked_subtitle_waiting": "No time is confirmed yet. Agents pick one of your time slots.",
        # Medium / light
        "contacts_phone_note": "Phone {phone} · shared when an agent confirms a time",
        "debrief_verdict_may_close": "Might take it",
        "offer_cheaper": "Another agent lists it {gap} cheaper; you can negotiate.",
        "offer_cheaper_short": "Negotiate {gap} off",
        "offer_row_negotiate": "Room to negotiate",
        "edit_property_commercial": "Commercial space",
        "debrief_tag_damp": "Damp or musty smell",
        "offer_intent_saved": "Your choice was recorded. The next step is to confirm your phone number to share "
                              "your contact; no agent has been notified yet.",
        "schedule_telegram_account": "We'll use {name} from your Telegram account.",
        "notice_slots_gone": "Your selected times are now too soon to book; please pick new ones.",
        "profile_pets": "Has pets",
        "contacts_session_body": "Close this page and reopen it from the bot to see the list.",
        # Word rule: broker -> agent
        "greeting": "Hello! TrueNest's renter service is free. Contact details go only to the agent you choose.",
        "edit_locked_chosen": "This request is locked after choosing an agent.",
        "offer_view_brokers": "By agent",
        "offer_pill_brokers": "Agents",
        "offer_section_hint": "Select any agents you would like to contact.",
        "offer_row_broker": "Agent",
        "offer_confirm_body": "You selected these agents:",
        "offer_broker_fallback": "TrueNest agent",
        "offer_broker_unavailable": "This agent no longer has an available home. Your selection was kept.",
        "schedule_broker_one": "{n} agent",
        "schedule_broker_many": "{n} agents",
        "schedule_subtitle": "Choose every time that works. Agents will confirm one.",
        "schedule_contact_note": "Agents only receive this contact after a viewing is confirmed.",
        "contacts_count": "agents received your contact",
        "contacts_hint": "An agent keeps your number only while a confirmed viewing stands. Cancelling takes it "
                         "back. This list is read-only.",
        "schedule_share_note": "When an agent confirms a time, your contact {contact} is shared only with that "
                               "person: {names}. Until then they cannot see it.",
        "contacts_removed": "This agent no longer has your number",
        "contacts_ended": "This request has ended: no agent keeps your number. The list stays as a record.",
        "notice_declined": "An agent declined the viewing request.",
        "notice_broker_silent": "An agent has not answered your viewing request.",
        "schedule_error_no_broker": "No selected agent is available.",
        "schedule_rebook_limit": "This agent cannot be asked again.",
        "offer_viewing_pending": "Awaiting agent",
        "offer_viewing_declined": "Declined by agent",
        "request_more_done": "Five more agents can now send you offers.",
        "notice_round_full": "This round has received enough agent replies. You can request more.",
        "debrief_tag_broker_helpful": "Helpful agent",
        "debrief_reason_broker_moved": "Agent cancelled/rescheduled",
        "privacy_never": "Agents never see",
        "profile_delete_note": "Deleting closes open requests and removes your renter-side data. "
                               "Agent records are anonymised.",
        "contacts_head_sub": "A record of agents who received your number",
        # Word rule: proposals -> offers
        "cannot_answer": "I cannot answer this question yet. I can take your rental request, show offers and book "
                         "viewings with agents. Send /my to see your open request.",
        "offer_title": "Compare offers",
        "btn_offers": "Compare offers",
        "offer_loading": "Loading offers…",
        "offer_empty": "No offers yet. Open this screen again later.",
        "notice_no_offer": "No new home offer is available yet.",
        "deal_check_empty_body": "This home is no longer in your request. Open your offers to see the current homes.",
        # Word rule: TrueNest stock -> More homes on TrueNest
        "hub_row_kho": "Homes that fit your request",
        # Khanh popup 11/11: drop the repeated "More homes" under the title
        "hub_row_kho_sub": "Matching your request",
        "hub_today_kho_sub": "Browse more homes on TrueNest",
        "kho_page_title": "Homes that fit your request",
        "kho_loading": "Looking through more homes on TrueNest…",
        "kho_empty_body": "No home on TrueNest fits your budget, area and bedrooms yet. Raising the budget or "
                          "adding an area usually helps.",
        "kho_error_title": "Couldn’t load more homes",
        "notice_no_offer_stock": "No agent has sent you an offer yet. More homes on TrueNest already match your "
                                 "request.",
    },
    "webapp/share_text.py": {
        "move_in": "Move-in",
        "r_band_hint": "The agent will confirm the exact time within the part of day you choose.",
        "r_sent_body": "The agent will contact you to confirm the exact time. Nothing is booked until then.",
        "r_state_exp_body": "Ask the agent who sent it for a new link.",
        "r_state_nf_body": "The link may have expired or be mistyped. Ask the agent who sent it for a new link.",
        "r_state_empty_body": "The agent updated the list. Contact the agent directly for new suggestions.",
    },
    "moderation/offtopic_text.py": {
        "others_data": "I can't share other people's contact details. Your agent's contact will appear once your "
                       "viewing is confirmed.",
    },
    "ai/ai_budget_text.py": {
        "renter_cap": "Today's smart reading limit is used up. Until midnight (Vietnam time) I use the standard reader.",
    },
}

# Meaning (G10): every fragment must appear in the new English (case-insensitive).
REQUIRED = {
    "contacts_empty_body": ["agent", "contact", "confirm", "name", "time"],
    "hub_today_keep_sub": ["keep", "close"],
    "debrief_hint_autoclose": ["2 minutes", "tap", "not sent", "agent"],
    "contacts_homes_n": ["homes"],
    "hub_today_viewing_sub": ["homes"],
    "booked_waiting_line": ["homes", "time slot", "sent"],
    "schedule_send_count": ["send", "time slot"],
    "offer_filter_apply": [],
    "offer_skipped_count": ["skipped"],
    "btn_schedule_n": ["book", "viewing"],
    "offer_block_meta": ["homes", "from"],
    "schedule_summary": ["homes", "agent"],
    "pick_available_count": ["time"],
    "debrief_done_count": ["answered"],
    "notice_proposals": ["new", "offer"],
    "edit_edits_left": ["edits left", "used"],
    "edit_days_left": ["days left"],
    "my_request": ["budget", "bedrooms", "area", "days left"],
    "profile_viewings_sub": ["viewings", "answers"],
    "kho_sort": ["homes", "lowest price first"],
    "offer_deposit_months": [],
    "booked_empty_body": ["agent", "confirm"],
    "booked_go_schedule": ["time slot"],
    "booked_subtitle_waiting": ["confirmed", "agents", "time slot"],
    "contacts_phone_note": ["phone", "agent", "confirm"],
    "debrief_verdict_may_close": ["take"],
    "offer_cheaper": ["agent", "cheaper", "negotiate"],
    "offer_cheaper_short": ["negotiate", "off"],
    "offer_row_negotiate": ["negotiat"],
    "edit_property_commercial": ["commercial", "space"],
    "debrief_tag_damp": ["damp", "smell"],
    "offer_intent_saved": ["recorded", "phone number", "agent", "notified"],
    "schedule_telegram_account": ["telegram account"],
    "notice_slots_gone": ["soon", "pick"],
    "profile_pets": ["has pets"],
    "contacts_session_body": ["close", "reopen", "bot", "list"],
    "greeting": ["free", "agent"],
    "edit_locked_chosen": ["locked", "agent"],
    "offer_view_brokers": ["agent"],
    "offer_pill_brokers": ["agents"],
    "offer_section_hint": ["agents", "contact"],
    "offer_row_broker": ["agent"],
    "offer_confirm_body": ["agents"],
    "offer_broker_fallback": ["truenest", "agent"],
    "offer_broker_unavailable": ["agent", "selection was kept"],
    "schedule_broker_one": ["agent"],
    "schedule_broker_many": ["agents"],
    "schedule_subtitle": ["agents", "confirm"],
    "schedule_contact_note": ["agents", "confirmed"],
    "contacts_count": ["agents", "contact"],
    "contacts_hint": ["agent", "number", "read-only"],
    "schedule_share_note": ["agent", "confirm"],
    "contacts_removed": ["agent", "number"],
    "contacts_ended": ["ended", "agent", "record"],
    "notice_declined": ["agent", "declined"],
    "notice_broker_silent": ["agent", "not answered"],
    "schedule_error_no_broker": ["agent"],
    "schedule_rebook_limit": ["agent"],
    "offer_viewing_pending": ["agent"],
    "offer_viewing_declined": ["declined", "agent"],
    "request_more_done": ["five", "agents"],
    "notice_round_full": ["agent", "request more"],
    "debrief_tag_broker_helpful": ["helpful", "agent"],
    "debrief_reason_broker_moved": ["agent", "cancel"],
    "privacy_never": ["agents", "never"],
    "profile_delete_note": ["agent", "anonymi"],
    "contacts_head_sub": ["agents", "number"],
    "cannot_answer": ["offers", "agents", "/my"],
    "offer_title": ["compare", "offers"],
    "btn_offers": ["compare", "offers"],
    "offer_loading": ["offers"],
    "offer_empty": ["offers"],
    "notice_no_offer": ["offer"],
    "deal_check_empty_body": ["offers"],
    "hub_row_kho": ["homes that fit your request"],  # KHOINVITE 09/12 (Khanh duyệt): tên mới
    "hub_row_kho_sub": ["matching your request"],
    "hub_today_kho_sub": ["more homes on truenest"],
    "kho_page_title": ["homes that fit your request"],
    "kho_loading": ["more homes on truenest"],
    "kho_empty_body": ["truenest", "budget", "area", "bedrooms"],
    "kho_error_title": ["load", "homes"],
    "notice_no_offer_stock": ["agent", "offer", "more homes on truenest"],
    "move_in": ["move-in"],
    "r_band_hint": ["agent", "confirm"],
    "r_sent_body": ["agent", "confirm"],
    "r_state_exp_body": ["agent", "new link"],
    "r_state_nf_body": ["agent", "new link"],
    "r_state_empty_body": ["agent"],
    "others_data": ["agent", "contact", "confirmed"],
    "renter_cap": ["midnight", "vietnam time"],
}

# Phrases that must be gone from the new English of that key (case-insensitive).
GONE = {
    "hub_row_kho_sub": ["more homes"],
    "contacts_empty_body": [" sees it "],
    "hub_today_keep_sub": ["what to keep after your request"],
    "debrief_hint_autoclose": ["by itself"],
    "booked_waiting_line": ["free hour"],
    "schedule_send_count": ["free hour"],
    "booked_empty_body": ["free hour", "fix a time"],
    "booked_go_schedule": ["free hour"],
    "booked_subtitle_waiting": ["free hour", "fixed"],
    "contacts_phone_note": ["revealed", "contact {phone}"],
    "debrief_verdict_may_close": ["could close"],
    "offer_cheaper_short": ["negotiate by"],
    "offer_intent_saved": ["open contact"],
    "notice_slots_gone": ["too close"],
    "schedule_share_note": ["revealed"],
    "move_in": ["available from"],
    "renter_cap": ["0:00"],
}

FORBIDDEN = re.compile(r"\b(brokers?|proposals?|stock)\b", re.I)
SLOT = re.compile(r"\{[^{}]*\}")
COUNT_PLURAL = re.compile(r"(?<![\d.,])1 (?!is\b|was\b|has\b)[A-Za-z]+s\b")


def _package_imports(text):
    """The base commit predates the package layout (import post_template, from utils import ...):
    rewrite only those import lines to their package home so the old tables still load."""
    home = {}
    for pkg in __import__('_layout').TOPIC_DIRS:
        for f in glob.glob(os.path.join(ROOT, pkg, "*.py")):
            stem = os.path.splitext(os.path.basename(f))[0]
            if stem != "__init__" and not os.path.exists(os.path.join(ROOT, stem + ".py")):
                home.setdefault(stem, pkg)

    def fix(m):
        indent, kind, mod, rest = m.groups()
        if mod not in home or (kind == "import" and "," in rest):
            return m.group(0)
        if kind == "import":
            return "%sfrom %s import %s%s" % (indent, home[mod], mod, rest)
        return "%sfrom %s.%s%s" % (indent, home[mod], mod, rest)

    return re.sub(r"(?m)^([ \t]*)(import|from)[ \t]+(\w+)(?![\w.])(.*)$", fix, text)


def _load_base(rel, name):
    src = subprocess.run(["git", "-C", ROOT, "show", f"{BASE}:{rel.split(chr(47), 1)[1] if rel.split(chr(47), 1)[0] in __import__('_layout').TOPIC_DIRS else rel}"], capture_output=True, check=True).stdout
    mod = types.ModuleType(name)
    mod.__file__ = os.path.join(ROOT, rel)
    exec(compile(_package_imports(src.decode("utf-8")), f"{BASE}:{rel}", "exec"), mod.__dict__)
    return mod


def _flat(rel, mod):
    """(lang, key) -> text for every customer-visible table the file holds."""
    out = {}
    if rel == "renter/renter_text.py":
        for lang, table in mod._TEXT.items():
            for key, value in table.items():
                out[(lang, key)] = value
        for key, value in mod.BROKER_VIEWING_TEXT.items():
            out[("broker_vi", key)] = value
    elif rel == "webapp/share_text.py":
        for lang, table in mod.TEXT.items():
            for key, value in table.items():
                out[(lang, key)] = value
    else:  # offtopic_text.py, ai_budget_text.py
        for key, table in mod._TEXTS.items():
            for lang, value in table.items():
                out[(lang, key)] = value
    return out


CURRENT = {
    "renter/renter_text.py": renter_text,
    "webapp/share_text.py": share_text,
    "moderation/offtopic_text.py": offtopic_text,
    "ai/ai_budget_text.py": ai_budget_text,
}
BASE_MODS = {rel: _load_base(rel, "tx4_base_" + re.sub(r"\W", "_", rel)) for rel in CURRENT}
NOW = {rel: _flat(rel, mod) for rel, mod in CURRENT.items()}
OLD = {rel: _flat(rel, mod) for rel, mod in BASE_MODS.items()}
ROWS = [(rel, key) for rel, keys in TABLE.items() for key in keys]


def _slots(text):
    return sorted(SLOT.findall(text))


def _render_with_one(text):
    names = {f for _, f, _, _ in string.Formatter().parse(text) if f}
    return text.format(**{n: "1" for n in names})


def _skip_renter_copy_0707(rel, key):
    """RENTERCOPY 07/12: Khanh approved new vi/en lines for these keys (review-renter-copy-2026-12-07.md, "Duyệt cả
    bảng"); their hour/day numbers are slots filled from the settings (never 1), so the TEXTFIX4 wording no longer
    applies to them."""
    if rel == "renter/renter_text.py" and key in renter_text.COPY0707_CHANGED_KEYS:
        pytest.skip("superseded by RENTERCOPY 07/12 (Khanh approved copy)")


# ---------- table self-checks (guard the spec itself) ----------

def test_table_rows_exist_on_main_and_keep_slots():
    for rel, key in ROWS:
        assert ("en", key) in OLD[rel], f"{rel}:{key} is not an English key on {BASE}"
        assert _slots(TABLE[rel][key]) == _slots(OLD[rel][("en", key)]), (rel, key)
        assert not FORBIDDEN.search(SLOT.sub("", TABLE[rel][key])), (rel, key)
    assert set(REQUIRED) == {key for _, key in ROWS}, "REQUIRED and TABLE must list the same keys"
    assert set(GONE) <= set(REQUIRED)


def test_recommended_wording_meets_its_own_meaning_checks():
    for rel, key in ROWS:
        low = TABLE[rel][key].lower()
        for frag in REQUIRED[key]:
            assert frag in low, (key, frag)
        for frag in GONE.get(key, []):
            assert frag not in low, (key, frag)


# ---------- (1) every table key carries the new meaning ----------

@pytest.mark.parametrize("rel,key", ROWS, ids=[f"{r}:{k}" for r, k in ROWS])
def test_en_rewritten(rel, key):
    _skip_renter_copy_0707(rel, key)
    new = NOW[rel].get(("en", key))
    old = OLD[rel][("en", key)]
    assert new is not None, f"{rel}:{key} English missing"
    assert new != old, f"{rel}:{key} English unchanged: {old!r}"
    assert _slots(new) == _slots(old), f"{rel}:{key} slots changed: {_slots(old)} -> {_slots(new)}"
    assert not FORBIDDEN.search(SLOT.sub("", new)), f"{rel}:{key} still says broker/proposal/stock: {new!r}"
    low = new.lower()
    missing = [frag for frag in REQUIRED[key] if frag not in low]
    assert not missing, f"{rel}:{key} lacks {missing}: {new!r}"
    stale = [frag for frag in GONE.get(key, []) if frag in low]
    assert not stale, f"{rel}:{key} still has {stale}: {new!r}"


@pytest.mark.parametrize("rel,key", [r for r in ROWS if r[1] != "schedule_broker_many"],
                         ids=[f"{r}:{k}" for r, k in ROWS if k != "schedule_broker_many"])
def test_count_of_one_reads_singular(rel, key):
    """With every slot = 1 the English never reads "1 homes", "1 edits", "1 days", "1 agents"."""
    _skip_renter_copy_0707(rel, key)
    rendered = _render_with_one(NOW[rel][("en", key)])
    assert not COUNT_PLURAL.search(rendered), f"{rel}:{key} renders {rendered!r}"


def test_renter_get_renders_singular_for_counted_family():
    """Through the real renderer (html-escaped slots), n=1 for the counted family."""
    family = ("contacts_homes_n hub_today_viewing_sub booked_waiting_line schedule_send_count offer_filter_apply "
              "offer_skipped_count btn_schedule_n offer_block_meta schedule_summary pick_available_count "
              "debrief_done_count notice_proposals edit_edits_left edit_days_left my_request profile_viewings_sub "
              "kho_sort offer_deposit_months").split()
    one = {s: "1" for s in ("n", "x", "homes", "left", "used", "days", "viewings", "answers", "time", "price")}
    for key in family:
        out = renter_text.get(key, "en", **one)
        assert not COUNT_PLURAL.search(out), (key, out)
    assert not COUNT_PLURAL.search(renter_text.notice_proposals_text(1, "en"))
    assert not COUNT_PLURAL.search(renter_text.offer_block_meta(1, "en", "10 million"))


# ---------- (2) canary: nothing else moves ----------

# Keys changed AFTER TEXTFIX4 by a later, deliberate round; each key was attributed with `git log -S` (19/11), none added blind.
_LATER_ROUNDS = {
    "renter/renter_text.py": {
        # f8601e8f (17/11) "Xoa->Xoa, Huy->Huy" display spelling round: ten vi strings
        *(("vi", k) for k in ("offer_confirm_cancel contacts_cancelled contacts_hint debrief_reason_broker_moved "
                              "offer_filter_clear profile_keep_until profile_delete_note profile_delete "
                              "profile_delete_confirm profile_deleted").split()),
        # 6ee5fefb (18/11) RWFIX 4+7+8+9+11: shorter ru label
        ("ru", "btn_schedule_n"),
        # RENTERMSG2 (Khanh approved 02/12): "request saved ✅" headline, five languages
        *((lg, "saved") for lg in ("vi", "en", "ru", "zh", "ko")),
        # BEDS4 (Khanh 09/12): the chip label "4+" in all five languages (the choice opens a sub-row 4 / 5 / 6 / 7+)
        *((lg, "edit_bedroom_4plus") for lg in ("vi", "en", "ru", "zh", "ko")),
        # RCREATE (Khanh 09/12): the bot's mode button "Write your request" (vi + en are in COPY0707_CHANGED_KEYS)
        ("zh", "btn_mode_text"), ("ko", "btn_mode_text"),
    },
    "webapp/share_text.py": {
        # c6d38581 (18/11) MARKETWORDS: market lines say median of the same district, bedrooms, type (5 languages)
        *((lg, k) for lg in ("vi", "en", "ko", "zh", "ru")
          for k in ("market_lower", "market_higher", "market_equal", "market_based_on")),
    },
}

# Exact (file, (lang, key)) -> OLD text that a later Khanh-approved round replaced. A change passes only when the BASE
# text equals the recorded one, so a different old text (or any other key) stays red.
# SHAREFIX / VICOPY (Khanh 05/12): the /s/ page header, footer and "sent" lines (commits 905a0884, ad71c77c,
# de613633, 7a87520d), vi and en.
_APPROVED_OLD = {
    ("webapp/share_text.py", ("vi", "top")): 'Thuê nhà Đà Nẵng tin cậy',
    ("webapp/share_text.py", ("vi", "sent")): '✅ Đã gửi! Môi giới sẽ liên hệ lại sớm.',
    ("webapp/share_text.py", ("vi", "foot")): 'Nền tảng thuê nhà tin cậy tại Đà Nẵng',
    ("webapp/share_text.py", ("vi", "js_sent")): '✅ Đã gửi! Môi giới sẽ liên hệ lại sớm.',
    ("webapp/share_text.py", ("en", "top")): 'Trusted Da Nang rentals',
    ("webapp/share_text.py", ("en", "sent")): '✅ Sent! The agent will contact you soon.',
    ("webapp/share_text.py", ("en", "foot")): 'Trusted rental platform in Da Nang',
    ("webapp/share_text.py", ("en", "js_sent")): '✅ Sent! The agent will contact you soon.',
    # UX bot khach dot 2 (Khanh 25/11, commit 5d2c959b; 5865e229/06945274 repeat it): stale, debrief and ru deposit wording.
    ('renter/renter_text.py', ('vi', 'stale')): 'Nút này không còn hiệu lực.',
    ('renter/renter_text.py', ('vi', 'debrief_ask')): 'Buổi xem lúc {at} với {broker} xong chưa bạn? Cho mình biết cảm nhận từng căn nhé, mỗi căn một chạm.',
    ('renter/renter_text.py', ('vi', 'debrief_stop')): 'Dừng ở đây',
    ('renter/renter_text.py', ('en', 'stale')): 'This button is no longer active.',
    ('renter/renter_text.py', ('en', 'debrief_ask')): 'Is your {at} viewing with {broker} finished? Tell us how each home felt, one tap per home.',
    ('renter/renter_text.py', ('en', 'debrief_stop')): 'Stop here',
    ('renter/renter_text.py', ('ru', 'stale')): 'Эта кнопка больше не действует.',
    ('renter/renter_text.py', ('ru', 'debrief_verdict_not_viewed')): 'Не удалось посмотреть',
    ('renter/renter_text.py', ('ru', 'debrief_ask')): 'Просмотр в {at} с {broker} уже закончился? Оцените каждый вариант одним нажатием.',
    ('renter/renter_text.py', ('ru', 'debrief_stop')): 'Закончить',
    ('renter/renter_text.py', ('ru', 'followup_deposited')): 'Внесён залог / подписан договор',
    ('renter/renter_text.py', ('ru', 'answer_deposited_signed')): 'Залог внесён / договор подписан',
    ('renter/renter_text.py', ('zh', 'stale')): '这个按钮已经失效。',
    ('renter/renter_text.py', ('zh', 'debrief_ask')): '您与 {broker} 在 {at} 的看房结束了吗？请一键评价每套房。',
    ('renter/renter_text.py', ('zh', 'debrief_stop')): '到此为止',
    ('renter/renter_text.py', ('ko', 'stale')): '더 이상 사용할 수 없는 버튼입니다.',
    ('renter/renter_text.py', ('ko', 'debrief_ask')): '{at}에 {broker}님과 본 집은 어떠셨나요? 집마다 한 번씩 눌러 알려 주세요.',
    ('renter/renter_text.py', ('ko', 'debrief_stop')): '여기서 끝내기',
    # RENTERINTAKE A (Khanh 03/12, commit 38cd000c): vi ask_text old value (tx4_guard writes it as [[You]]).
    ('renter/renter_text.py', ('vi', 'ask_text')): 'Bạn hãy viết đầy đủ nhu cầu thuê trong một tin nhắn.',
    # PRODFIX viec 2 (commit ad02f906, 19/11): error_generic, Khanh duyet giu nguyen 05/12, five languages.
    ('renter/renter_text.py', ('vi', 'error_generic')): 'Có lỗi xảy ra. Bạn vui lòng thử lại.',
    ('renter/renter_text.py', ('en', 'error_generic')): 'Something went wrong. Please try again.',
    ('renter/renter_text.py', ('ru', 'error_generic')): 'Произошла ошибка. Попробуйте снова.',
    ('renter/renter_text.py', ('zh', 'error_generic')): '发生错误，请重试。',
    ('renter/renter_text.py', ('ko', 'error_generic')): '오류가 발생했습니다. 다시 시도해 주세요.',
    # VICOPY cau 84 (Khanh 05/12, PHONEGATE): the vi greeting only, same old value as tx4_guard.RENTERINTAKEA_CHANGED.
    ("renter/renter_text.py", ("vi", "greeting")):
        "Xin chào! Dịch vụ tìm nhà thuê của TrueNest miễn phí. Thông tin liên hệ chỉ gửi cho môi giới bạn chọn.",
}


def _approved_change(rel, ident, old):
    if _APPROVED_OLD.get((rel, ident)) == old:
        return True
    # RENTERINTAKE A (Khanh 03/12): the exact (key, old value) pairs tx4_guard already carries
    return rel == "renter/renter_text.py" and (ident[1], old) in RENTERINTAKEA_CHANGED

@pytest.mark.parametrize("rel", list(CURRENT))
def test_no_other_key_or_language_changed(rel):
    allowed = {("en", key) for key in TABLE.get(rel, {})}
    if rel == "renter/renter_text.py":
        # LANGMIX2 (Khanh 16/11): the three Vietnamese words changed on purpose (Luu / Da luu / So dien thoai).
        allowed |= {("vi", "offer_shortlist"), ("vi", "offer_shortlisted"), ("vi", "channel_phone")}
    allowed |= _LATER_ROUNDS.get(rel, set())
    if rel == "renter/renter_text.py":      # KHOINVITE (Khanh duyệt 09/12): tên màn kho «Căn hợp yêu cầu của bạn», bản vi
        allowed |= {("vi", k) for k in ("kho_page_title", "kho_loading", "kho_empty_body", "kho_error_title", "btn_kho",
                                         "hub_row_kho", "hub_today_kho_sub", "edit_stock_title")}
    if rel == "renter/renter_text.py":      # RENTERCOPY 07/12 (Khanh duyệt cả bảng): vi + en only
        allowed |= {(lg, k) for lg in ("vi", "en") for k in renter_text.COPY0707_CHANGED_KEYS}
    changed, missing = [], []
    for ident, old in OLD[rel].items():
        if ident not in NOW[rel]:
            missing.append(ident)
        elif ident not in allowed and NOW[rel][ident] != old and not _approved_change(rel, ident, old):
            changed.append(ident)
    assert not missing, f"{rel}: keys removed vs {BASE}: {missing[:10]}"
    assert not changed, f"{rel}: changed outside the TEXTFIX4 table: {changed[:15]}"


def test_non_english_languages_untouched_for_table_keys():
    for rel, key in ROWS:
        for ident, old in OLD[rel].items():
            if ident[1] == key and ident[0] != "en" and ident not in _LATER_ROUNDS.get(rel, set()):
                assert NOW[rel][ident] == old or _approved_change(rel, ident, old), (rel, ident)


# ---------- (3) whole renter-side English: no broker / proposal / stock ----------

def _renter_side_en():
    yield from (("renter/renter_text.py", k, v) for k, v in renter_text._TEXT["en"].items())
    yield from (("webapp/share_text.py", k, v) for k, v in share_text.TEXT["en"].items())
    yield from (("moderation/offtopic_text.py", k, t["en"]) for k, t in offtopic_text._TEXTS.items() if "en" in t)
    yield ("ai/ai_budget_text.py", "renter_cap", ai_budget_text._TEXTS["renter_cap"]["en"])


def test_renter_side_english_has_no_broker_proposal_stock():
    # KHOINVITE (Khanh duyệt nguyên văn 09/12): hai tin gợi ý kho có chữ «TrueNest stock»; không đổi chữ đã duyệt.
    keep = {"notice_kho_invite_1", "notice_kho_invite_2"}
    hits = [(rel, key, value) for rel, key, value in _renter_side_en()
            if key not in keep and FORBIDDEN.search(SLOT.sub("", value))]
    assert not hits, f"{len(hits)} renter-side English strings still use broker/proposal/stock: {hits[:10]}"


def test_scan_tool_is_live():
    """The scan must see words outside slots and ignore slot names like {broker}."""
    assert FORBIDDEN.search(SLOT.sub("", "Your broker will call"))
    assert FORBIDDEN.search(SLOT.sub("", "Compare proposals"))
    assert FORBIDDEN.search(SLOT.sub("", "TrueNest stock"))
    assert not FORBIDDEN.search(SLOT.sub("", "Viewed {at} · {broker}"))
    assert not FORBIDDEN.search(SLOT.sub("", "{homes} from {brokers}"))
    assert COUNT_PLURAL.search("Skipped 1 homes") and not COUNT_PLURAL.search("Homes: 1")
    assert not COUNT_PLURAL.search("your contact 1 is shared")
    assert sum(1 for _ in _renter_side_en()) > 700
