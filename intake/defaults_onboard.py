"""DEFAULTS1 (Khanh 29/11/2026): ask the four default terms once, at the broker's first save.

Spec: docs/specs/defaults1-2026-11-29.md. One message edited step by step (<= 6 buttons per step).
Two ways out only: set defaults (L4) or "Không dùng mặc định" (L3). The rules live in
db/listing_defaults.py (should_ask_onboarding, finish_onboarding, ...); this module is the
Telegram side: texts, keyboards and the `ldf:` callback.

Callback data (<= 64 bytes, nothing kept in user_data so a restart does not lose the thread):
  ldf:<k>:<picks>:<listing_id>   step k (1..4) answered; picks = comma list, SKIP "-" = ask per listing
  ldf:n:-:<listing_id>           "Không dùng mặc định"
"""
from __future__ import annotations

import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

import db
from db import listing_history
from core.utils import get_pronoun, webapp_url
from db import bridge as bridge_db
from db import listing_defaults as LD
from tgkit.keyboard_policy import ROW_LABEL_LIMIT

log = logging.getLogger("linh")

PREFIX = "ldf:"
PER_LISTING_LABEL = {"vi": "Hỏi từng căn", "en": "Ask per listing"}
DECLINE_LABEL = {"vi": "Không dùng mặc định", "en": "Don't use defaults"}
OPEN_SETTINGS_LABEL = {"vi": "⚙️ Mở Cài đặt mặc định", "en": "⚙️ Open default settings"}

# Câu chữ do Khanh duyệt nguyên văn 29/11 (spec mục 4). Bản en: DEFAULTSEN 12/12, môi giới chọn tiếng Anh
# (core.broker_lang, brokers.ui_lang) thấy bản en; chờ Khanh duyệt nguyên văn. Bản vi giữ nguyên từng chữ.
C1_INTRO = {
    "vi": ("{Pn} đặt sẵn 4 điều khoản hay dùng nhé, các căn sau em tự điền, khỏi hỏi lại. Khách hay hỏi "
           "những điều này trước khi đi xem, tin có đủ thì tốt hơn; thú cưng, ngày trống và thuê tối "
           "thiểu còn giúp em ghép đúng khách."),
    "en": ("Set your 4 usual terms once and I'll fill them in on every next listing, no more questions. "
           "Renters ask about these before viewing, so a listing that has them does better; pets, "
           "move-in date and minimum lease also help me match the right renters."),
}
C1_STEP = {
    "vi": ("Bước 1/4 · Cọc mấy tháng?", "Bước 2/4 · Thuê tối thiểu bao lâu?",
           "Bước 3/4 · Thú cưng?", "Bước 4/4 · Ngày trống?"),
    "en": ("Step 1/4 · Deposit?", "Step 2/4 · Minimum lease?", "Step 3/4 · Pets?",
           "Step 4/4 · Available from?"),
}
C2 = {
    "vi": ("Đã lưu mặc định: {list}. Em đã điền cho căn này; căn sau em tự điền và ghi «(mặc định)» "
           "trên thẻ. Sửa trong Cài đặt › Mặc định khi đăng căn."),
    "en": ("Defaults saved: {list}. I've filled them in for this listing; next time I'll fill them in "
           "and mark them \"(default)\" on the card. Change them in Settings › Listing defaults."),
}
# Không có trong bản Khanh duyệt: cả 4 bước đều «Hỏi từng căn» (chưa có câu duyệt riêng, báo điều phối).
C2_NONE = {
    "vi": ("Dạ, em không đặt mặc định nào, em vẫn hỏi từng căn như cũ. Muốn đặt lúc nào cũng được trong "
           "Cài đặt › Mặc định khi đăng căn."),
    "en": ("OK, no defaults set, I'll keep asking per listing. You can set them any time in "
           "Settings › Listing defaults."),
}
C3 = {
    "vi": ("Dạ, em không dùng mặc định. Từ giờ mỗi căn mới thiếu cọc, thuê tối thiểu, thú cưng hay ngày "
           "trống, em sẽ hỏi lại {pn} những thông tin đó. Có đủ thì tin tốt hơn vì khách hay hỏi; thú "
           "cưng, ngày trống và thuê tối thiểu còn giúp em ghép đúng khách. Muốn bật mặc định thì vào "
           "Cài đặt › Mặc định khi đăng căn."),
    "en": ("OK, no defaults. From now on, whenever a new listing is missing the deposit, minimum lease, "
           "pets or available date, I'll ask you for them. Having them makes a better listing because "
           "renters ask about them; pets, available date and minimum lease also help me match the right "
           "renters. To turn defaults on, go to Settings › Listing defaults."),
}
DONE_ALREADY = {"vi": "Em đã ghi nhận rồi ạ.", "en": "Already recorded."}
GONE = {"vi": "Tin này không còn nữa ạ.", "en": "This listing is gone."}

# DEFAULTSEN 12/12: nhãn nút chọn của 4 bước (db.listing_defaults.choices giữ bản vi). Thú cưng lấy bản en có sẵn
# của listings.listing_codes.
_CHOICE_EN = {
    ("deposit_months", "0"): "No deposit",
    ("deposit_months", "1"): "Deposit: 1 month", ("deposit_months", "2"): "Deposit: 2 months",
    ("deposit_months", "3"): "Deposit: 3 months",
    ("min_lease_months", "1"): "Minimum lease: 1 month", ("min_lease_months", "3"): "Minimum lease: 3 months",
    ("min_lease_months", "6"): "Minimum lease: 6 months", ("min_lease_months", "12"): "Minimum lease: 12 months",
    ("available_from", "now"): "Available now",
}


def _lang(uid) -> str:
    from core.broker_lang import broker_lang
    return broker_lang(uid)


def _choice_label(field: str, value: str, vi_label: str, lang: str) -> str:
    if lang != "en":
        return vi_label
    if field == "pet_policy":
        from listings.listing_codes import options
        for x in options("pet_policy", "en"):
            if x["code"] == value:
                return x["label"]
        return vi_label
    return _CHOICE_EN.get((field, value), vi_label)


def _question_text(step: int, pn: str, lang: str = "vi") -> str:
    return C1_INTRO[lang].format(Pn=pn.capitalize()) + "\n" + C1_STEP[lang][step - 1]


def _data(step, picks, listing_id) -> str:
    return f"{PREFIX}{step}:{','.join(picks)}:{listing_id}"


def step_markup(step: int, picks: list[str], listing_id: str, lang: str = "vi") -> InlineKeyboardMarkup:
    """Buttons of step 1..4: the choices (2 per row when every label fits, else 1), then
    'Hỏi từng căn', and on step 1 also 'Không dùng mặc định'. At most 6 buttons."""
    field, choices = LD.onboarding_steps()[step - 1]
    buttons = [InlineKeyboardButton(_choice_label(field, value, label, lang),
                                    callback_data=_data(step, picks + [value], listing_id))
               for value, label in choices]
    per_row = 2 if all(len(b.text) <= ROW_LABEL_LIMIT[2] for b in buttons) else 1
    rows = [buttons[i:i + per_row] for i in range(0, len(buttons), per_row)]
    rows.append([InlineKeyboardButton(PER_LISTING_LABEL[lang],
                                      callback_data=_data(step, picks + [LD.SKIP], listing_id))])
    if step == 1:
        rows.append([InlineKeyboardButton(DECLINE_LABEL[lang],
                                          callback_data=f"{PREFIX}n:-:{listing_id}")])
    return InlineKeyboardMarkup(rows)


def due(uid, listing) -> bool:
    """True when maybe_ask would send the question for this listing now (same checks, no side effect).

    PRICEFIRST (Khanh popup 12/12 «Hỏi giá trước 4 điều khoản»): a listing that still lacks the price
    is not asked yet. The question holds no waiting state (spec 6.4), so a price typed under it fell
    into the help text and was lost; the price question goes first and _handle_answer asks this one
    once the price is stored. Re-showing an open question for this very listing is unchanged."""
    if bridge_db.active_channel(uid) is not None:   # L6: the bridge flow is round 2, do not ask, do not mark
        return False
    listing = listing or {}
    open_for = LD.open_question_listing(uid)
    if open_for and open_for == listing.get("id"):
        return True
    parsed = listing.get("parsed") or {}
    if not parsed.get("price_vnd"):
        return False
    return LD.should_ask_onboarding(uid, parsed)


async def maybe_ask(ctx, uid, listing, chat_id) -> bool:
    """L1: called by _finalize_after_confirm after the onboarding gate and before the missing-field
    questions. True = the question was sent and the caller must stop (the answer resumes the save).

    The question does not hold the "waiting for confirmation" state (spec 6.4: an abandoned question
    never blocks the next post), and the summary card loses its buttons. If the broker taps
    "Đúng rồi" again while the question for this very listing is open, the question is shown again
    instead of asking the missing fields and saving the draft a second time."""
    if not due(uid, listing):                        # L6 bridge, PRICEFIRST, L1.1-L1.3
        return False
    open_for = LD.open_question_listing(uid)
    again = bool(open_for) and open_for == listing.get("id")
    if not again:
        LD.mark_onboarding(uid, "asked", listing["id"])
    pn = get_pronoun(uid)
    lang = _lang(uid)
    await ctx.bot.send_message(chat_id, _question_text(1, pn, lang),
                               reply_markup=step_markup(1, [], listing["id"], lang))
    from intake import feat_intake
    cur = ctx.user_data.get(feat_intake._cc.CK())
    if cur is not None and cur.get("listing_id") == listing["id"]:
        ctx.user_data.pop(feat_intake._cc.CK(), None)    # release: the next post gets its own card
    await feat_intake.clear_summary_card_keyboards(ctx.bot, uid, listing["id"])
    await feat_intake._best_effort("defaults_next_card", feat_intake._promote_next_confirming,
                                   ctx, chat_id, uid)
    return True


class _FreshMessages:
    """Stand-in for the callback query when the save goes on after C2/C3: every answer is a NEW
    message (C2/C3 stay as they are), unlike `_say(via_callback=True)` which edits the tapped one."""

    def __init__(self, ctx, q, chat_id):
        self.from_user = q.from_user
        self.message = self
        self.callback_query = None
        self._ctx, self._chat_id = ctx, chat_id

    async def reply_text(self, text, reply_markup=None, **_kw):
        return await self._ctx.bot.send_message(self._chat_id, text, reply_markup=reply_markup)


async def _resume(q, ctx, uid, listing_id, chat_id):
    from intake import feat_intake
    listing = db.get_listing(listing_id)
    if not listing or listing.get("status") not in feat_intake.SAVEABLE_STATUSES:
        return
    await feat_intake._finalize_after_confirm(
        _FreshMessages(ctx, q, chat_id), ctx, uid, listing_id, chat_id, via_callback=False)


async def _edit(q, label, text, markup):
    """Edit the question message; a second tap that sends the same text ("message is not modified")
    or an old message Telegram no longer lets us edit must not crash the handler."""
    from intake import feat_intake
    return await feat_intake._best_effort(label, q.edit_message_text, text, reply_markup=markup)


async def ldf_cb(update, ctx):
    q = update.callback_query
    uid = q.from_user.id
    parts = (q.data or "").split(":", 3)
    if len(parts) != 4:
        await q.answer()
        return
    _, act, picks_text, listing_id = parts
    listing = db.get_listing(listing_id)
    lang = _lang(uid)
    if not listing or listing.get("broker_id") != uid:      # old message / another broker's button
        await q.answer(GONE[lang], show_alert=True)
        return
    if LD.onboarding_outcome(uid) in ("set", "declined"):   # second tap, or an old message
        await q.answer(DONE_ALREADY[lang])
        return
    chat_id = q.message.chat_id
    pn = get_pronoun(uid)
    if act == "n":
        LD.decline_onboarding(uid)
        await q.answer()
        markup = InlineKeyboardMarkup([[InlineKeyboardButton(
            OPEN_SETTINGS_LABEL[lang],
            web_app=WebAppInfo(url=webapp_url("/settings/defaults", ui="v3")))]])
        await _edit(q, "defaults_c3", C3[lang].format(pn=pn), markup)
        await _resume(q, ctx, uid, listing_id, chat_id)
        return
    picks = LD.parse_picks(picks_text)
    if not act.isdigit() or picks is None or len(picks) != int(act):
        await q.answer(GONE[lang], show_alert=True)
        return
    step = int(act)
    await q.answer()
    if step < len(LD.FIELDS):
        await _edit(q, f"defaults_step{step + 1}", _question_text(step + 1, pn, lang),
                    step_markup(step + 1, picks, listing_id, lang))
        return
    labels = LD.finish_onboarding(uid, picks)
    parsed = dict(listing.get("parsed") or {})
    if LD.apply_defaults(uid, parsed):                       # the post's own values win (apply_defaults)
        listing_history.update_as_broker(listing_id, parsed=parsed)
    if lang == "en":
        labels = [_choice_label(f, p, l, lang) for (f, p), l in
                  zip([(f, p) for f, p in zip(LD.FIELDS, picks) if p != LD.SKIP], labels)]
    text = C2[lang].format(list=", ".join(labels)) if labels else C2_NONE[lang]
    await _edit(q, "defaults_c2", text, None)
    await _resume(q, ctx, uid, listing_id, chat_id)
