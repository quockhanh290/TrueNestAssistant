"""PENDSKIP (Khanh 04/12): ask an open question again ONCE after the next new post's card.

Spec: docs/spec/pending-question-skip-2026-12-04.md section 3 (rules), 0.1 (K1-K4); copy approved word for
word 04/12: docs/spec/pending-question-skip-copy-2026-12-04.md.

Lượt 1 covers:
  - the book (db.pending_asks) for: missing required fields (`field`), the unit/floor question after
    "other unit, same building" (`sibling`), and the onboarding / contact-edit questions (`onboarding`,
    `contact`, derived from the in-memory flags so every place that clears a flag also closes the row);
  - after the card of a NEW post: the oldest open question of the channel, asked >= 60 s ago and never asked
    again, is asked again (C1 / GATEFIX C2) replying to its own card, with a "⏭ Để sau" button;
  - a question already asked again when another new post arrives is left for later (K2, auto_second_post) and
    the new card ends with the C10 line;
  - "⏭ Để sau" closes the question for good (K3).
Not here yet (lượt 2-4): the grouped C3 message, the 30-minute timer (K1), typed "để sau", the Cần xem label,
bridge numbering across card + reask (DUPQNUM), English copy beyond the language of the question.

A photo that joins the newest post (01/12) and a card redrawn for the same post are NOT new posts: only the
callers that show the card of a new post pass `new_post` to feat_intake._send_summary_card.
"""
from __future__ import annotations

import logging
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from core import confirm_channel as _cc
import db
import db.listing_rules as listing_rules
from db import pending_asks as book

log = logging.getLogger("linh")

REASK_MIN_AGE = 60            # spec 3.2-5: the broker may still be sending an album / several posts
LISTING_KINDS = ("field", "sibling")
STATE_KINDS = ("onboarding", "contact")
SKIP_PREFIX = "pask:skip:"

# Approved word for word 04/12 (copy file). {you} = the broker's pronoun.
COPY = {
    "C1": {"vi": "Còn câu em hỏi về bài «{post}» lúc nãy, {you} trả lời giúp em nhé:\n{question}",
           "en": "One earlier question about «{post}» is still open:\n{question}"},
    "C4": {"vi": "⏭ Để sau", "en": "⏭ Later"},
    "C7": {"vi": "📋 Mở Cần xem", "en": "📋 Open To review"},
    "C8": {"vi": "Dạ, em để câu này ở Cần xem rồi ạ. Lúc nào rảnh {you} mở Cần xem trả lời sau nhé.",
           "en": "OK, this question is now in To review. Answer it there whenever you're free."},
    "C10": {"vi": "📋 Câu em hỏi về bài «{post}» em để ở Cần xem rồi ạ.",
            "en": "📋 The question about «{post}» is now in To review."},
    # C12 = the existing onboarding "skip phone" answer (bot.onboard_skip_phone), reused as approved.
    "C12": {"vi": "Dạ ok {you}, để sau cũng được ạ 😊", "en": "OK, that can wait 😊"},
}


def _lang(question):
    from renter.renter_rules import detect_language
    return "en" if detect_language(question or "") == "en" else "vi"


def text(key, lang="vi", **kw):
    return COPY[key]["en" if lang == "en" else "vi"].format(**kw)


def post_label(listing):
    """{post}: home name + price like the duplicate question, cut at 40 chars; no name -> first 40 chars of the
    raw post + «…» (copy file, variables)."""
    from core.utils import fmt_price
    listing = listing or {}
    parsed = listing.get("parsed") or {}
    name = listing_rules.listing_display_name(parsed) or ""
    price = fmt_price(parsed.get("price_vnd")) if parsed.get("price_vnd") else ""
    label = " ".join(x for x in (str(name).strip(), price) if x)
    if not label:
        raw = " ".join(str(listing.get("raw_text") or "").split())
        return (raw[:40] + "…") if len(raw) > 40 else raw
    return label if len(label) <= 40 else label[:39] + "…"


# ---------------------------------------------------------------- recording
def record_field(uid, listing_id, fields, *, asked_msg_id=None):
    listing = db.get_listing(listing_id) or {}
    try:
        return book.open_ask(
            uid, "field", _field_question(uid, fields, listing), ref_id=listing_id, channel=_cc.current(),
            detail={"fields": list(fields), "post": post_label(listing)}, asked_msg_id=asked_msg_id)
    except Exception:
        log.warning("pending ask (field) not recorded", exc_info=True)
        return None


def record_sibling(uid, token, old_id, draft_id, question, *, asked_msg_id=None):
    listing = db.get_listing(draft_id) if draft_id else None
    try:
        return book.open_ask(
            uid, "sibling", question, ref_id=token, channel=_cc.current(),
            detail={"old_id": old_id, "draft_id": draft_id, "post": post_label(listing)},
            asked_msg_id=asked_msg_id, quote_msg_id=asked_msg_id)
    except Exception:
        log.warning("pending ask (sibling) not recorded", exc_info=True)
        return None


def _state_question(ctx, uid):
    """(kind, question, detail) of the open onboarding / contact question held in ctx.user_data, or None."""
    from intake import feat_intake
    ud = ctx.user_data
    question = feat_intake._pending_question_from_state(ctx, uid)
    if not question:
        return None
    ob2 = ud.get("onboarding2")
    if isinstance(ob2, dict) and ob2.get("step") == "phone":
        return "onboarding", question, {"flag": "onboarding2", "value": ob2}
    if ud.get("onboarding"):
        return "onboarding", question, {"flag": "onboarding", "value": ud.get("onboarding"),
                                         "pending_question": ud.get("pending_question")}
    if ud.get("editing_contact"):
        return "contact", question, {"flag": "editing_contact", "value": ud.get("editing_contact"),
                                      "pending_question": ud.get("pending_question")}
    return None


def sync_state(ctx, uid):
    """Mirror the in-memory onboarding / contact question into the book.  Returns the row of the current
    question (open, or left for later - then it is never asked again, K3), or None when no question is open."""
    try:
        state = _state_question(ctx, uid)
        rows = book.live_asks(uid, STATE_KINDS)
        if state is None:
            for row in rows:
                book.close(row["id"])
            return None
        kind, question, detail = state
        keep = [r for r in rows if r["kind"] == kind and r["question_text"] == question]
        for row in rows:
            if row not in keep:
                book.close(row["id"])
        if keep:
            return keep[-1]
        # The flows do not timestamp these questions: unknown age counts as old (GATEFIX asked right away).
        return book.get(book.open_ask(uid, kind, question, channel=_cc.current(), detail=detail, asked_at=0))
    except Exception:
        log.warning("pending ask (state) sync failed", exc_info=True)
        return None


def state_row(ctx, uid):
    return sync_state(ctx, uid)


def skip_markup(row, question):
    """The "⏭ Để sau" button alone (GATEFIX reask of an onboarding / contact question)."""
    if not row or row.get("skipped_at"):
        return None
    return InlineKeyboardMarkup([_skip_row(row, _lang(question))])


# ---------------------------------------------------------------- still open?
def _field_question(uid, fields, listing):
    from intake import feat_intake
    pn = feat_intake.get_pronoun(uid)
    texts = feat_intake._question_text(pn)
    return "\n".join(texts[f] for f in fields if f in texts)


def _still_open(ctx, uid, row):
    """Refreshed view of an open row, or None when it was answered / no longer applies."""
    kind = row["kind"]
    detail = row.get("detail") or {}
    if kind == "field":
        listing = db.get_listing(row["ref_id"])
        if not listing or listing.get("broker_id") != uid or listing.get("status") not in review_queue_drafts():
            return None
        missing = set(listing_rules.critical_missing_fields(listing, allow_legacy_pet_friendly=True))
        fields = [f for f in detail.get("fields") or [] if f in missing]
        if not fields:
            return None
        return {"fields": fields, "listing": listing, "question": _field_question(uid, fields, listing),
                "post": post_label(listing)}
    if kind == "sibling":
        from db import listing_dupupdate
        tokens = {h.get("token") for h in listing_dupupdate.list_open_duplicate_holds(uid)}
        if row["ref_id"] not in tokens:
            return None
        return {"question": row["question_text"], "post": detail.get("post") or ""}
    if kind in STATE_KINDS:
        return {"question": row["question_text"]}
    return None


def review_queue_drafts():
    from intake.review_queue import DRAFT_STATUSES
    return DRAFT_STATUSES


# ---------------------------------------------------------------- after the card of a new post
def plan_after_card(ctx, uid, listing_id):
    """Decide, before the card of a new post is sent: the C10 lines to append to it, and the one row to ask
    again right after it.  Rows already asked again are left for later here (K2)."""
    plan = {"suffix": "", "reask": None}
    try:
        sync_state(ctx, uid)
        channel = _cc.current()
        now = time.time()
        lines = []
        for row in book.open_asks(uid):
            if row["kind"] in LISTING_KINDS:
                if row["channel"] != channel:
                    continue
                detail = row.get("detail") or {}
                if str(listing_id) in (row["ref_id"], str(detail.get("draft_id") or "")):
                    continue        # the question belongs to this very post
            elif row["kind"] not in STATE_KINDS:
                continue
            state = _still_open(ctx, uid, row)
            if state is None:
                book.close(row["id"])
                continue
            if row.get("reasked_at"):
                if book.mark_skipped(row["id"], "auto_second_post") and row["kind"] in LISTING_KINDS:
                    lines.append(text("C10", _lang(state["question"]), post=state.get("post") or ""))
                continue
            if plan["reask"] is None and now - (row.get("asked_at") or 0) >= REASK_MIN_AGE:
                plan["reask"] = (row, state)
        if lines:
            plan["suffix"] = "\n\n" + "\n".join(lines)
    except Exception:
        log.warning("pending ask plan failed", exc_info=True)
    return plan


def _skip_row(row, lang):
    return [InlineKeyboardButton(text("C4", lang), callback_data=f"{SKIP_PREFIX}{row['id']}")]


def _restore_flag(ctx, row):
    """The unit/floor flag may be gone (two unreadable answers, or a restart before PENDSKIP kept it): put it back
    with the question so the typed answer still lands.  Onboarding / contact rows are mirrored from the flags
    themselves (sync_state), so they never outlive them."""
    detail = row.get("detail") or {}
    if row["kind"] == "sibling" and not ctx.user_data.get("same_post_sibling"):
        ctx.user_data["same_post_sibling"] = {"token": row["ref_id"], "old_id": detail.get("old_id"), "attempts": 0}


async def send_reask(ctx, chat_id, uid, plan, *, relay_kind="card"):
    """Ask the planned row again (once).  Returns True when a message went out."""
    from contextlib import nullcontext
    from intake import feat_intake
    from intake.bridge_relay import relay_as
    from db import bridge as bridge_db
    if not plan or not plan.get("reask"):
        return False
    row, state = plan["reask"]
    question = state["question"]
    lang = _lang(question)
    quote = {}
    kind_relay = relay_kind
    if row["kind"] in LISTING_KINDS:
        body = text("C1", lang, post=state.get("post") or "", you=feat_intake.get_pronoun(uid), question=question)
        rows = []
        if row["kind"] == "field":
            markup = feat_intake._missing_keyboard_for_fields(row["ref_id"], state["fields"])
            rows = [list(r) for r in (markup.inline_keyboard if markup else [])]
            quote = feat_intake._summary_reply_kwargs(uid, chat_id, row["ref_id"], ctx.bot.send_message)
            kind_relay = "ask_field"
        else:
            quote = feat_intake._quote_kwargs(row.get("quote_msg_id"), ctx.bot.send_message)
        rows.append(_skip_row(row, lang))
    else:
        body = feat_intake._pending_reask_text(question, uid)      # GATEFIX lead (C2, reused)
        rows = [_skip_row(row, lang)]
    _restore_flag(ctx, row)
    try:
        with relay_as(kind_relay) if bridge_db.active_channel(chat_id) else nullcontext():
            sent = await ctx.bot.send_message(chat_id, body, reply_markup=InlineKeyboardMarkup(rows), **quote)
    except Exception:
        log.warning("pending ask reask failed", exc_info=True)
        return False
    book.mark_reasked(row["id"], asked_msg_id=getattr(sent, "message_id", None))
    # the GATEFIX in-memory reask is the same question: never send it a second time
    ctx.user_data.pop("pending_reask", None)
    ctx.user_data.pop("pending_reask_uid", None)
    return True


# ---------------------------------------------------------------- "⏭ Để sau"
async def skip_cb(update, ctx):
    """K3: the question is left for later for good.  Returns True so BTNLOCK draws «✓ Để sau» / «↩ Chọn lại»."""
    q = update.callback_query
    uid = q.from_user.id
    try:
        ask_id = int((q.data or "").split(SKIP_PREFIX, 1)[1])
    except (IndexError, ValueError):
        await q.answer()
        return None
    row = book.get(ask_id)
    if not row or row["broker_id"] != uid:
        await q.answer()
        return None
    if not book.mark_skipped(ask_id, "button"):
        await q.answer("Câu hỏi này đã được trả lời rồi ạ ✓", show_alert=True)
        return None
    await q.answer()
    from intake import feat_intake
    pn = feat_intake.get_pronoun(uid)
    lang = _lang(row["question_text"])
    ud = ctx.user_data
    if row["kind"] in STATE_KINDS:
        for key in ("onboarding", "onboarding2", "editing_contact", "pending_question",
                    "pending_reask", "pending_reask_uid"):
            ud.pop(key, None)
        await ctx.bot.send_message(q.message.chat.id, text("C12", lang, you=pn))
        return True
    if row["kind"] == "sibling":
        state = ud.get("same_post_sibling") or {}
        if state.get("token") == row["ref_id"]:
            ud.pop("same_post_sibling", None)
    elif row["kind"] == "field":
        if (ud.get("awaiting") or {}).get("listing_id") == row["ref_id"]:
            ud.pop("awaiting", None)
    from core.utils import webapp_url
    await ctx.bot.send_message(
        q.message.chat.id, text("C8", lang, you=pn),
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
            text("C7", lang), web_app=WebAppInfo(url=webapp_url("/canxem")))]]))
    return True
