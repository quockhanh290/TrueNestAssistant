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
from core.utils import get_pronoun, webapp_url
from db import bridge as bridge_db
from db import listing_defaults as LD

log = logging.getLogger("linh")

PREFIX = "ldf:"
PER_LISTING_LABEL = {"vi": "Hỏi từng căn", "en": "Ask per listing"}
DECLINE_LABEL = {"vi": "Không dùng mặc định", "en": "Don't use defaults"}
OPEN_SETTINGS_LABEL = {"vi": "⚙️ Mở Cài đặt mặc định", "en": "⚙️ Open default settings"}

# Câu chữ do Khanh duyệt nguyên văn 29/11 (spec mục 4). Broker bot hiện chỉ có tiếng Việt;
# bản en để sẵn cho khi có cài đặt ngôn ngữ.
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


def _question_text(step: int, pn: str, lang: str = "vi") -> str:
    return C1_INTRO[lang].format(Pn=pn.capitalize()) + "\n" + C1_STEP[lang][step - 1]


def _data(step, picks, listing_id) -> str:
    return f"{PREFIX}{step}:{','.join(picks)}:{listing_id}"


def step_markup(step: int, picks: list[str], listing_id: str, lang: str = "vi") -> InlineKeyboardMarkup:
    """Buttons of step 1..4: the choices (2 per row when every label fits, else 1), then
    'Hỏi từng căn', and on step 1 also 'Không dùng mặc định'. At most 6 buttons."""
    field, choices = LD.onboarding_steps()[step - 1]
    buttons = [InlineKeyboardButton(label, callback_data=_data(step, picks + [value], listing_id))
               for value, label in choices]
    per_row = 2 if all(len(b.text) <= 18 for b in buttons) else 1
    rows = [buttons[i:i + per_row] for i in range(0, len(buttons), per_row)]
    rows.append([InlineKeyboardButton(PER_LISTING_LABEL[lang],
                                      callback_data=_data(step, picks + [LD.SKIP], listing_id))])
    if step == 1:
        rows.append([InlineKeyboardButton(DECLINE_LABEL[lang],
                                          callback_data=f"{PREFIX}n:-:{listing_id}")])
    return InlineKeyboardMarkup(rows)


async def maybe_ask(ctx, uid, listing, chat_id) -> bool:
    """L1: called by _finalize_after_confirm after the onboarding gate and before the missing-field
    questions. True = the question was sent and the caller must stop (the answer resumes the save)."""
    if bridge_db.active_channel(uid) is not None:   # L6: the bridge flow is round 2, do not ask, do not mark
        return False
    if not LD.should_ask_onboarding(uid, (listing or {}).get("parsed") or {}):
        return False
    LD.mark_onboarding(uid, "asked")
    pn = get_pronoun(uid)
    await ctx.bot.send_message(chat_id, _question_text(1, pn),
                               reply_markup=step_markup(1, [], listing["id"]))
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


async def ldf_cb(update, ctx):
    q = update.callback_query
    uid = q.from_user.id
    parts = (q.data or "").split(":", 3)
    if len(parts) != 4:
        await q.answer()
        return
    _, act, picks_text, listing_id = parts
    listing = db.get_listing(listing_id)
    if not listing or listing.get("broker_id") != uid:      # old message / another broker's button
        await q.answer(GONE["vi"], show_alert=True)
        return
    if LD.onboarding_outcome(uid) in ("set", "declined"):   # second tap, or an old message
        await q.answer(DONE_ALREADY["vi"])
        return
    chat_id = q.message.chat_id
    pn = get_pronoun(uid)
    if act == "n":
        LD.decline_onboarding(uid)
        await q.answer()
        markup = InlineKeyboardMarkup([[InlineKeyboardButton(
            OPEN_SETTINGS_LABEL["vi"],
            web_app=WebAppInfo(url=webapp_url("/settings/defaults", ui="v3")))]])
        await q.edit_message_text(C3["vi"].format(pn=pn), reply_markup=markup)
        await _resume(q, ctx, uid, listing_id, chat_id)
        return
    picks = LD.parse_picks(picks_text)
    if not act.isdigit() or picks is None or len(picks) != int(act):
        await q.answer(GONE["vi"], show_alert=True)
        return
    step = int(act)
    await q.answer()
    if step < len(LD.FIELDS):
        await q.edit_message_text(_question_text(step + 1, pn),
                                  reply_markup=step_markup(step + 1, picks, listing_id))
        return
    labels = LD.finish_onboarding(uid, picks)
    parsed = dict(listing.get("parsed") or {})
    if LD.apply_defaults(uid, parsed):                       # the post's own values win (apply_defaults)
        db.update_listing(listing_id, parsed=parsed)
    text = C2["vi"].format(list=", ".join(labels)) if labels else C2_NONE["vi"]
    await q.edit_message_text(text, reply_markup=None)
    await _resume(q, ctx, uid, listing_id, chat_id)
