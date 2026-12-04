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
Lượt 2 adds: the grouped C3 message (2+ questions -> one message, C5 "all later" -> C9), the 30-minute timer
(K1, `timer_tick`, reads the book so a restart loses nothing), typed "để sau", «↩ Chọn lại» (BTNLOCK type A),
the Cần xem marks (C13-C15, `canxem_marks`).
Not here yet (lượt 3-4): bridge numbering across card + reask (DUPQNUM), English copy beyond the language of
the question.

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
ANSWER_KEY = "pask_answer"     # the C1 of a missing-field question that the next typed text may answer
SKIPALL_PREFIX = "pask:skipall:"
OPEN_PREFIX = "pask:open:"
TIMER_SECONDS = 30 * 60        # K1 (Khanh 04/12, confirmed after lượt 1)
GROUP_LINES = 3                # C3: at most 3 lines
SKIP_WORDS = ("để sau", "de sau")   # spec 3.4: typed on Telegram like the button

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
    "C3": {"vi": "Còn {n} câu em hỏi trước đó chưa trả lời ạ:\n{lines}\n{You} bấm vào bài để trả lời, hoặc để sau,"
                 " em để ở Cần xem.",
           "en": "{n} earlier questions are still open:\n{lines}\nTap a post to answer, or leave them for later in"
                 " To review."},
    "C3_line": {"vi": "• «{post}»: {short_question}", "en": "• «{post}»: {short_question}"},
    "C3a": {"vi": "còn hỏi {fields}", "en": "still asking {fields}"},
    "C3b": {"vi": "có phải cùng căn không", "en": "same home or not"},
    "C3c": {"vi": "{n} ảnh chờ chọn bài", "en": "{n} photos waiting for a post"},
    "C3d": {"vi": "số căn / tầng", "en": "unit / floor number"},
    "C5": {"vi": "⏭ Để sau tất cả", "en": "⏭ All later"},
    "C6": {"vi": "{n}. Để sau (em để ở Cần xem)",
           "en": "{n}. Later (kept in To review)"},
    "C9": {"vi": "Dạ, em để {n} câu này ở Cần xem rồi ạ. Lúc nào rảnh {you} mở Cần xem trả lời sau nhé.",
           "en": "OK, these {n} questions are now in To review. Answer them there whenever you're free."},
    "C11": {"vi": "Em để câu này ở Cần xem ạ.", "en": "Moved to To review."},
    "C13": {"vi": "Để sau lúc {hhmm}", "en": "Later · {hhmm}"},
    "C14": {"vi": "còn hỏi: {fields}", "en": "still asking: {fields}"},
    "C15": {"vi": "còn hỏi số căn / tầng", "en": "still asking unit / floor"},
    # C12 = the existing onboarding "skip phone" answer (bot.onboard_skip_phone), reused as approved.
    "C12": {"vi": "Dạ ok {you}, để sau cũng được ạ 😊", "en": "OK, that can wait 😊"},
    # an old button of a question already answered; the English text approved by Khanh 04/12 (lượt 4)
    "ANSWERED": {"vi": "Câu hỏi này đã được trả lời rồi ạ ✓", "en": "This question has already been answered ✓"},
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
        # The flows do not timestamp these questions: the first sight is the start of the K1 clock; the 60 s rule
        # does not apply to them (Khanh 04/12 (3)), so GATEFIX still asks them after the very next card.
        return book.get(book.open_ask(uid, kind, question, channel=_cc.current(), detail=detail))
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


# ---------------------------------------------------------------- choosing what to ask again
def _due(ctx, uid, rows, *, now, exclude_listing=None, channel=None, auto_skip_lines=None):
    """(row, state) of the rows that may be asked again now, oldest first.  Rows answered meanwhile are closed;
    with `auto_skip_lines` (a new post's card) rows already asked again are left for later (K2) and their C10
    line is collected."""
    due = []
    for row in rows:
        if row["kind"] in LISTING_KINDS:
            if channel is not None and row["channel"] != channel:
                continue
            detail = row.get("detail") or {}
            if exclude_listing is not None and str(exclude_listing) in (row["ref_id"], str(detail.get("draft_id") or "")):
                continue        # the question belongs to this very post
        elif row["kind"] not in STATE_KINDS:
            continue
        state = _still_open(ctx, uid, row)
        if state is None:
            book.close(row["id"])
            continue
        if row.get("reasked_at"):
            if auto_skip_lines is not None and book.mark_skipped(row["id"], "auto_second_post"):
                if row["kind"] in LISTING_KINDS:   # Khanh 04/12 (2): a question not tied to a home goes silently
                    auto_skip_lines.append(text("C10", _lang(state["question"]), post=state.get("post") or ""))
            continue
        # spec 3.2-5: the broker may still be sending an album; only for questions tied to a home (Khanh 04/12 (3))
        if row["kind"] in LISTING_KINDS and now - (row.get("asked_at") or 0) < REASK_MIN_AGE:
            continue
        due.append((row, state))
    return due


def _choose(due):
    """Spec 3.2-4: two or more questions tied to homes -> one grouped message; else the oldest one."""
    listing_due = [d for d in due if d[0]["kind"] in LISTING_KINDS]
    if len(listing_due) >= 2:
        return {"reask": None, "group": listing_due}
    return {"reask": due[0] if due else None, "group": None}


def plan_after_card(ctx, uid, listing_id):
    """Decide, before the card of a new post is sent: the C10 lines to append to it, and what to ask again right
    after it (one row, or one grouped message).  Rows already asked again are left for later here (K2)."""
    plan = {"suffix": "", "reask": None, "group": None}
    try:
        sync_state(ctx, uid)
        lines = []
        due = _due(ctx, uid, book.open_asks(uid), now=time.time(), exclude_listing=listing_id,
                   channel=_cc.current(), auto_skip_lines=lines)
        plan.update(_choose(due))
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


def _short_question(row, state, lang):
    if row["kind"] == "field":
        return text("C3a", lang, fields=fields_text(state.get("fields") or [], lang))
    if row["kind"] == "sibling":
        return text("C3d", lang)
    return state["question"]


# Khanh 04/12 (popup lượt 3): short names for the C14 line «còn hỏi: …», approved word for word (vi + en).
# A field outside this table keeps its long label.
SHORT_FIELD_NAMES = {
    "price_vnd": ("giá", "price"), "primary_phone": ("SĐT", "phone"), "district": ("quận", "district"),
    "photos": ("ảnh", "photos"), "bedrooms": ("phòng ngủ", "bedrooms"), "bathrooms": ("phòng tắm", "bathrooms"),
    "property_type": ("loại nhà", "type"), "furnishing": ("nội thất", "furnishing"),
    "available_from": ("ngày trống", "move-in date"), "min_lease_months": ("thời hạn thuê", "lease term"),
    "deposit_months": ("tiền cọc", "deposit"), "pet_policy": ("thú cưng", "pets"),
}


def fields_text(fields, lang="vi", *, short=False):
    """{fields}: field names, at most 2 then «…» (copy file, variables).  short=True: the C14 short names."""
    names = []
    for f in fields:
        if short and f in SHORT_FIELD_NAMES:
            names.append(SHORT_FIELD_NAMES[f][1 if lang == "en" else 0])
            continue
        label = listing_rules.LISTING_FIELD_LABELS_VI.get(f, f)
        names.append(label[:1].lower() + label[1:])
    out = ", ".join(names[:2])
    return out + ("…" if len(names) > 2 else "")


async def _send(ctx, chat_id, body, rows, quote, relay_kind):
    from contextlib import nullcontext
    from intake.bridge_relay import relay_as
    from db import bridge as bridge_db
    # D2: every pending-question re-ask has one relay kind, independently of
    # the kind used by the card/field flow that caused it.
    with relay_as("reask") if bridge_db.active_channel(chat_id) else nullcontext():
        return await ctx.bot.send_message(chat_id, body, reply_markup=InlineKeyboardMarkup(rows), **quote)


async def _send_one(ctx, chat_id, uid, row, state, relay_kind):
    from intake import feat_intake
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
    sent = await _send(ctx, chat_id, body, rows, quote, kind_relay)
    return sent, body


async def send_reask(ctx, chat_id, uid, plan, *, relay_kind="card"):
    """Ask the planned row (or group) again, once.  Returns True when a message went out."""
    if not plan or not (plan.get("reask") or plan.get("group")):
        return False
    try:
        if plan.get("group"):
            await _send_group(ctx, chat_id, uid, plan["group"], relay_kind)
        else:
            row, state = plan["reask"]
            sent, body = await _send_one(ctx, chat_id, uid, row, state, relay_kind)
            book.mark_reasked(row["id"], asked_msg_id=getattr(sent, "message_id", None), reask_text=body)
            if row["kind"] == "field":
                ctx.user_data[ANSWER_KEY] = {"row": row["id"]}   # the next typed text may be its answer
    except Exception:
        log.warning("pending ask reask failed", exc_info=True)
        return False
    # the GATEFIX in-memory reask is the same question: never send it a second time
    ctx.user_data.pop("pending_reask", None)
    ctx.user_data.pop("pending_reask_uid", None)
    return True


async def _send_group(ctx, chat_id, uid, group, relay_kind):
    """C3: one message for every question tied to a home, at most 3 lines, a button per line (opens that question)
    and C5 for all of them."""
    from intake import feat_intake
    lang = _lang(group[0][1]["question"])
    pn = feat_intake.get_pronoun(uid)
    shown = group[:GROUP_LINES]
    lines = "\n".join(text("C3_line", lang, post=state.get("post") or "", short_question=_short_question(row, state, lang))
                      for row, state in shown)
    body = text("C3", lang, n=len(group), lines=lines, You=pn.capitalize())
    key = group[0][0]["id"]
    rows = [[InlineKeyboardButton(f"«{state.get('post') or ''}»", callback_data=f"{OPEN_PREFIX}{row['id']}")]
            for row, state in shown]
    rows.append([InlineKeyboardButton(text("C5", lang), callback_data=f"{SKIPALL_PREFIX}{key}")])
    sent = await _send(ctx, chat_id, body, rows, {}, relay_kind)
    for row, _state in group:
        book.mark_reasked(row["id"], asked_msg_id=getattr(sent, "message_id", None), reask_text=body, group=key)


# ---------------------------------------------------------------- K1: the 30-minute timer
def _ctx_for(context, uid):
    from types import SimpleNamespace
    user_data = None
    try:
        user_data = context.application.user_data.get(uid)
    except Exception:
        user_data = None
    return SimpleNamespace(bot=context.bot, user_data=user_data if user_data is not None else {})


async def timer_tick(context):
    """Every minute (bot.register_jobs): 30 min after the question -> asked again once; 30 min after that ->
    left for later (auto_timeout), the reask loses its buttons and gets the C11 line, no new message.  The book
    lives in the DB, so a restart only delays a tick."""
    now = time.time()
    try:
        app_ud = getattr(getattr(context, "application", None), "user_data", None) or {}
        for uid, ud in list(app_ud.items()):
            if ud and any(ud.get(k) for k in ("onboarding", "onboarding2", "editing_contact")):
                sync_state(_ctx_for(context, uid), uid)
        await _timeouts(context, now)
        await _timer_reasks(context, now)
    except Exception:
        log.warning("pending ask timer failed", exc_info=True)


async def _timeouts(context, now):
    edited = set()
    for row in book.due_timeout(now - TIMER_SECONDS):
        uid = row["broker_id"]
        ctx = _ctx_for(context, uid)
        if row["kind"] in STATE_KINDS:
            sync_state(ctx, uid)
            row = book.get(row["id"]) or row
            if row.get("closed_at"):
                continue
        if not book.mark_skipped(row["id"], "auto_timeout"):
            continue
        _forget_flag(ctx, row)
        msg_id = row.get("asked_msg_id")
        if not msg_id or (uid, msg_id) in edited:
            continue
        edited.add((uid, msg_id))
        detail = row.get("detail") or {}
        try:
            if row["kind"] in LISTING_KINDS and detail.get("reask_text"):
                lang = _lang(row["question_text"])
                await context.bot.edit_message_text(detail["reask_text"] + "\n\n" + text("C11", lang),
                                                    chat_id=uid, message_id=msg_id, reply_markup=None)
            else:      # Khanh 04/12 (2): not tied to a home -> buttons removed, nothing said
                await context.bot.edit_message_reply_markup(chat_id=uid, message_id=msg_id, reply_markup=None)
        except Exception:
            log.debug("pending ask timeout edit failed", exc_info=True)


async def _timer_reasks(context, now):
    from db import notify
    by_broker = {}
    for row in book.due_reask(now - TIMER_SECONDS):
        by_broker.setdefault(row["broker_id"], []).append(row)
    for uid, rows in by_broker.items():
        try:
            if notify.broker_quiet_until(uid, now) > now:
                continue           # the broker's quiet hours: asked after they end
        except Exception:
            pass
        ctx = _ctx_for(context, uid)
        if any(r["kind"] in STATE_KINDS for r in rows):
            sync_state(ctx, uid)      # a flag cleared without the book noticing closes its row here
            rows = [r for r in (book.get(r["id"]) for r in rows) if r and not r.get("closed_at")]
        due = _due(ctx, uid, rows, now=now)
        plan = _choose(due)
        await send_reask(ctx, uid, uid, plan, relay_kind="card")


# ---------------------------------------------------------------- "⏭ Để sau"
def _forget_flag(ctx, row):
    """The typed step of a question left for later is closed (K3: never asked again).  Returns what was removed,
    so «↩ Chọn lại» can put it back."""
    ud = ctx.user_data
    removed = {}
    if row["kind"] in STATE_KINDS:
        for key in ("onboarding", "onboarding2", "editing_contact", "pending_question",
                    "pending_reask", "pending_reask_uid"):
            if key in ud:
                removed[key] = ud.pop(key)
    elif row["kind"] == "sibling":
        state = ud.get("same_post_sibling") or {}
        if state.get("token") == row["ref_id"]:
            removed["same_post_sibling"] = ud.pop("same_post_sibling")
    elif row["kind"] == "field":
        if (ud.get("awaiting") or {}).get("listing_id") == row["ref_id"]:
            removed["awaiting"] = ud.pop("awaiting")
    return removed


async def _skip(ctx, chat_id, uid, rows):
    """K3: leave these rows for later for good and say so (C8 / C9 + C7, or C12 for a question not tied to a home).
    False when none of them was still open."""
    from intake import feat_intake
    done = []
    for row in rows:
        if book.mark_skipped(row["id"], "button"):
            removed = _forget_flag(ctx, row)
            if removed:
                try:
                    book.update_detail(row["id"], undo=removed)
                except (TypeError, ValueError):
                    log.debug("undo state not kept", exc_info=True)
            done.append(row)
    if not done:
        return False
    pn = feat_intake.get_pronoun(uid)
    lang = _lang(done[0]["question_text"])
    if all(r["kind"] in STATE_KINDS for r in done):
        await ctx.bot.send_message(chat_id, text("C12", lang, you=pn))
        return True
    from core.utils import webapp_url
    body = text("C8", lang, you=pn) if len(done) == 1 else text("C9", lang, n=len(done), you=pn)
    await ctx.bot.send_message(
        chat_id, body,
        reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton(
            text("C7", lang), web_app=WebAppInfo(url=webapp_url("/canxem")))]]))
    return True


def _ask_id(data, prefix):
    try:
        return int((data or "").split(prefix, 1)[1])
    except (IndexError, ValueError):
        return None


def _group_rows(uid, key):
    return [r for r in book.live_asks(uid, LISTING_KINDS + STATE_KINDS)
            if (r.get("detail") or {}).get("group") == key or r["id"] == key]


async def skip_cb(update, ctx):
    """«⏭ Để sau» (one question) and «⏭ Để sau tất cả» (C5, the grouped message).  Returns True so BTNLOCK draws
    «✓ Để sau» / «↩ Chọn lại»."""
    q = update.callback_query
    uid = q.from_user.id
    data = q.data or ""
    if data.startswith(SKIPALL_PREFIX):
        key = _ask_id(data, SKIPALL_PREFIX)
        rows = [r for r in _group_rows(uid, key) if not r.get("skipped_at")] if key else []
    else:
        row = book.get(_ask_id(data, SKIP_PREFIX) or 0)
        rows = [row] if row and row["broker_id"] == uid else []
        if row and row["broker_id"] != uid:
            await q.answer()
            return None
    if not rows:
        asked = book.get(_ask_id(data, SKIPALL_PREFIX if data.startswith(SKIPALL_PREFIX) else SKIP_PREFIX) or 0)
        await q.answer(text("ANSWERED", _lang((asked or {}).get("question_text"))), show_alert=True)
        return None
    await q.answer()
    if not await _skip(ctx, q.message.chat.id, uid, rows):
        return None
    return True


async def open_cb(update, ctx):
    """A post's button under C3: that question alone (C1 + its answer buttons + «⏭ Để sau»)."""
    q = update.callback_query
    uid = q.from_user.id
    row = book.get(_ask_id(q.data, OPEN_PREFIX) or 0)
    state = _still_open(ctx, uid, row) if row and row["broker_id"] == uid and not row.get("closed_at") else None
    if state is None:
        if row and row["broker_id"] == uid:
            book.close(row["id"])
        await q.answer(text("ANSWERED", _lang((row or {}).get("question_text"))), show_alert=True)
        return None
    await q.answer()
    await _send_one(ctx, q.message.chat.id, uid, row, state, "card")
    return None


def is_skip_word(text_in):
    return " ".join(str(text_in or "").lower().split()) in SKIP_WORDS


def _typed_row(ctx, uid):
    """The question a typed «để sau» answers: the typed step that is open, else the question asked again last."""
    ud = ctx.user_data
    state = sync_state(ctx, uid)
    if state and not state.get("skipped_at"):
        return state
    sib = (ud.get("same_post_sibling") or {}).get("token")
    awaiting = (ud.get("awaiting") or {}).get("listing_id")
    rows = book.open_asks(uid, LISTING_KINDS)
    for row in rows:
        if (row["kind"] == "sibling" and sib and row["ref_id"] == sib) or \
                (row["kind"] == "field" and awaiting and row["ref_id"] == str(awaiting)):
            return row
    recent = [r for r in rows if r.get("reasked_at") and time.time() - r["reasked_at"] <= TIMER_SECONDS
              and r["channel"] == _cc.current()]
    if recent:
        last = max(recent, key=lambda r: r["reasked_at"])
        key = (last.get("detail") or {}).get("group")
        return {"_group": [r for r in recent if (r.get("detail") or {}).get("group") == key]} if key else last
    return None


async def skip_typed(update, ctx):
    """Spec 3.4: «để sau» typed while a question waits = the button.  False when no question waits."""
    uid = update.effective_user.id
    try:
        row = _typed_row(ctx, uid)
    except Exception:
        log.warning("pending ask typed skip failed", exc_info=True)
        return False
    if not row:
        return False
    rows = row["_group"] if "_group" in row else [row]
    return await _skip(ctx, update.effective_chat.id, uid, rows)


async def choose_again(lock, ctx):
    """«↩ Chọn lại» on a «✓ Để sau» lock (10 minutes): the questions are open again and their typed step is back."""
    data = lock.get("callback_data") or ""
    uid = lock.get("user_id")
    if data.startswith(SKIPALL_PREFIX):
        key = _ask_id(data, SKIPALL_PREFIX)
        first = book.get(key) if key else None
        rows = _group_rows(first["broker_id"], key) if first else []
    else:
        row = book.get(_ask_id(data, SKIP_PREFIX) or 0)
        rows = [row] if row else []
    for row in rows:
        if uid is not None and row["broker_id"] != uid:
            continue
        if book.unskip(row["id"]):
            for name, value in ((row.get("detail") or {}).get("undo") or {}).items():
                ctx.user_data.setdefault(name, value)


# ---------------------------------------------------------------- Cần xem marks (C13-C15)
def canxem_marks(broker_id):
    """{ref_id: {"skipped_at", "label" (C13), "sub" (C14 replaces the draft line) or "sub_add" (C15)}}."""
    from datetime import datetime
    from db import vntime
    marks = {}
    for row in book.skipped_rows(broker_id):
        lang = _lang(row["question_text"])
        mark = {"skipped_at": row["skipped_at"],
                "label": text("C13", lang, hhmm=datetime.fromtimestamp(row["skipped_at"], vntime.VN_TZ).strftime("%H:%M"))}
        if row["kind"] == "field":
            listing = db.get_listing(row["ref_id"]) or {}
            missing = set(listing_rules.critical_missing_fields(listing, allow_legacy_pet_friendly=True))
            fields = [f for f in (row.get("detail") or {}).get("fields") or [] if f in missing]
            if fields:
                mark["sub"] = text("C14", lang, fields=fields_text(fields, lang, short=True))
        elif row["kind"] == "sibling":
            mark["sub_add"] = text("C15", lang)
        marks[row["ref_id"]] = mark       # oldest first: the newest skip of a ref wins
    return marks


# ---------------------------------------------------------------- typed answer to C1 (Khanh 04/12, lượt 3)
_BUSY_FLOWS = ("editing_post", "editing", "adding_client", "adding_note", "editing_client", "editing_deal",
               "adding_deal", "refresh_discount", "adding_template", "relaying", "client_extra_req",
               "viewing_feedback", "send2client", "adding_photos", "photo_delete", "same_post_sibling",
               "guided", "web_photo_target")


def value_fits(field, text):
    """True when `text` reads as an answer to the missing field `field` (same readers as feat_intake._handle_answer)."""
    from intake import feat_intake
    from intake import parser as listing_parser
    import db.money as money
    raw = str(text or "").strip()
    if not raw:
        return False
    value = feat_intake._choice_code_for_label(field, raw)
    if field == "price_vnd":
        return (not listing_rules.price_step_new_post(value)) and bool(money.parse_price_answer(value))
    if field == "primary_phone":
        return bool(listing_parser.parse_phone(value)[0])
    if field == "district":
        return bool(listing_rules.district_from_code(value) or listing_parser.parse_district(value)[0])
    if field in ("bedrooms", "bathrooms"):
        try:
            number = float(str(value).strip().rstrip("+"))
        except ValueError:
            return False
        return 0 <= number <= (10 if field == "bedrooms" else 20)
    if field == "property_type":
        from listings.listing_codes import codes
        return str(value).strip().lower() in codes("property_type") or bool(listing_parser.parse_property_type(value)[0])
    if field == "furnishing":
        got = listing_parser.parse_furnishing(value)[0] or str(value).strip().lower()
        return got in ("full", "basic", "empty")
    if field == "pet_policy":
        return listing_parser.parse_pet_answer(value) is not None
    if field == "available_from":
        try:
            from db.listings import _check_parsed_value
            _check_parsed_value(field, listing_rules.normalize_available_from(value))
            return True
        except Exception:
            return False
    if field in ("min_lease_months", "deposit_months"):
        terms = listing_parser.parse_deposit_lease(value)
        if (terms.get(field) or (None,))[0] is not None:
            return True
        prefix = "thuê tối thiểu " if field == "min_lease_months" else "cọc "
        return (listing_parser.parse_deposit_lease(prefix + value).get(field) or (None,))[0] is not None
    return False


async def answer_typed(update, ctx, uid, text):
    """Khanh 04/12: text typed right after the C1 of a missing-field question, or a reply quoting that C1, answers
    the OLD home - not the new post's card nor the new post's next question.  Right after C1 the text must read
    as a value of the asked field (a whole post or a card correction like "2PN" goes the normal way); a reply
    quoting C1 always goes to the old home.  Returns True when handled."""
    note = ctx.user_data.get(ANSWER_KEY)
    message = getattr(update, "message", None)
    replied = getattr(message, "reply_to_message", None)
    replied_id = getattr(replied, "message_id", None)
    if not note and not replied_id:
        return False
    if any(ctx.user_data.get(k) for k in _BUSY_FLOWS):
        return False
    try:
        row = book.by_reask_msg(uid, replied_id) if replied_id else None
        quoted = row is not None and row["kind"] == "field"
        if not quoted:
            if not note:
                return False
            ctx.user_data.pop(ANSWER_KEY, None)        # only the very next typed text
            row = book.get(note.get("row"))
        else:
            ctx.user_data.pop(ANSWER_KEY, None)
        if not row or row["kind"] != "field" or row.get("closed_at") or row.get("skipped_at"):
            return False
        state = _still_open(ctx, uid, row)
        if state is None:
            book.close(row["id"])
            return False
        fields = state["fields"]
        if not quoted:
            import db.paste_drafts as paste_drafts
            if listing_rules.post_is_full_post(text) or paste_drafts.intake_route(text)[0] == "new_post":
                return False
            if not value_fits(fields[0], text):
                return False
    except Exception:
        log.warning("pending ask typed answer check failed", exc_info=True)
        return False
    from intake import feat_intake
    previous = ctx.user_data.get("awaiting")
    old_id = row["ref_id"]
    awaiting = {"listing_id": old_id, "field": fields[0], "remaining": list(fields[1:]),
                "prompt_fields": [fields[0]]}
    ctx.user_data["awaiting"] = awaiting
    await feat_intake._handle_answer(update, ctx, awaiting, text)
    now = ctx.user_data.get("awaiting")
    # a retry, or the old home's next REQUIRED question; its optional follow-up (điện nước...) does not take the
    # place of the new post's own question
    still_old = bool(now and now.get("listing_id") == old_id and not now.get("optional_followup"))
    if not still_old and previous and previous.get("listing_id") != old_id:
        ctx.user_data["awaiting"] = previous            # the new post's own question still waits
        if now and now.get("optional_followup"):
            ctx.user_data.pop("optional_followup", None)
    if not _still_open(ctx, uid, row):
        book.close(row["id"])
    return True
