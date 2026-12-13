"""FEERENEW 13/12 (bot side): «Khách báo sẽ ở tiếp, gia hạn bao nhiêu tháng?» to the deal's broker, and its answer.

The rule, the ownership check and the renewal deal live in db.deal_renewal; this module lays out the message and reads
the tap or the typed months. callback_data: rnw:<deal hex>:<months> / rnw:<deal hex>:x («Khách không gia hạn»).
Sentences C11 / C12 and the two «done» lines: Khanh duyệt nguyên văn 13/12. Refusals reuse the XRENTCONFIRM lines.
"""
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from broker_clients import deal_months_text as dm
from db import deal_renewal

log = logging.getLogger(__name__)

QUESTION_VI = "🔁 Khách {name} báo sẽ ở tiếp căn {home}. Gia hạn bao nhiêu tháng ạ? Chọn nhanh hoặc gõ số tháng."
QUESTION_EN = ("🔁 {name} says they will stay on at {home}. How many months is the renewal? "
               "Tap one or type the number of months.")
MONTHS_EN = "{n} months"
NOT_RENEWING_VI = "Khách không gia hạn"
NOT_RENEWING_EN = "Client is not renewing"
DONE_VI = "Đã ghi gia hạn {n} tháng cho khách {name}."
DONE_EN = "Renewal of {n} months recorded for {name}."
QUICK_MONTHS = dm.QUICK_MONTHS          # 3 / 6 / 12 / 24, same quick picks as the deal's months step


def _lang(broker_id):
    from core.broker_lang import broker_lang
    return "en" if broker_lang(broker_id) == "en" else "vi"


def _months_label(n, lang):
    return (MONTHS_EN if lang == "en" else dm.MONTHS_LABEL).replace("{n}", str(n))


def _not_label(lang):
    return NOT_RENEWING_EN if lang == "en" else NOT_RENEWING_VI


def question(view, lang):
    """(text, markup) of the broker question for deal_renewal.question_view(...)."""
    hexid = view["deal"]["id"].split(":", 1)[-1]
    text = (QUESTION_EN if lang == "en" else QUESTION_VI).format(name=view["client_name"], home=view["home"])
    markup = InlineKeyboardMarkup([
        [InlineKeyboardButton(_months_label(n, lang), callback_data=f"rnw:{hexid}:{n}") for n in QUICK_MONTHS],
        [InlineKeyboardButton(_not_label(lang), callback_data=f"rnw:{hexid}:x")]])
    return text, markup


def _user_data_of(ctx, uid):
    try:
        return ctx.application.user_data[int(uid)]
    except Exception:  # noqa: BLE001 - a job context without an application (test double)
        return None


async def send_question(ctx, payload):
    """Outbox row ``renewal_ask``: one private message to the deal's broker, if the question is still open."""
    broker, deal_id = payload.get("broker_id"), payload.get("deal_id")
    if not broker or not deal_id or not deal_renewal.question_due(deal_id):
        return False
    view = deal_renewal.question_view(deal_id)
    if not view or int(view["broker_id"]) != int(broker):
        return False
    lang = _lang(broker)
    text, markup = question(view, lang)
    await ctx.bot.send_message(chat_id=broker, text=text, reply_markup=markup)
    ud = _user_data_of(ctx, broker)
    if ud is not None and not ud.get("adding_deal"):
        ud["adding_deal"] = {"step": "renew", "deal_id": deal_id}      # a typed 1-60 answers it (feat_deals)
    return True


def _locked(label):
    """BTNLOCK form: one done-button, tapping it does nothing (bot.on_callback answers noop:done)."""
    return InlineKeyboardMarkup([[InlineKeyboardButton("✓ " + label, callback_data="noop:done")]])


def _release_typed(ctx, deal_id):
    ud = getattr(ctx, "user_data", None)
    ad = (ud or {}).get("adding_deal") if ud is not None else None
    if ad and ad.get("step") == "renew" and ad.get("deal_id") == deal_id:
        ud.pop("adding_deal", None)


async def _after_renewal(message, uid, result):
    """The «done» line, then the payment message of the renewal deal like any recorded deal."""
    import db
    from account import feat_payment
    lang = _lang(uid)
    deal = db.get_deal(result["deal_id"]) or {}
    view = deal_renewal.question_view(deal.get("renewal_of")) or {}
    await message.reply_text((DONE_EN if lang == "en" else DONE_VI).format(
        n=result["months"], name=view.get("client_name") or deal.get("client_name") or ""))
    if deal and feat_payment.fee_is_shown_for_deal(deal):
        await message.reply_text(feat_payment.payment_instructions_text(deal), parse_mode="HTML",
                                 reply_markup=feat_payment.payment_instructions_markup(deal))


def _record(uid, deal_id, choice):
    if choice == "x":
        return deal_renewal.record_not_renewing(uid, deal_id)
    months = int(choice) if isinstance(choice, str) and choice.isdigit() else choice
    return deal_renewal.record_renewal(uid, deal_id, months)


async def renewal_cb(update, ctx):
    from listings.feat_xrent import _ALERTS          # reused refusal lines (XRENTCONFIRM)
    q = update.callback_query
    parts = (q.data or "").split(":")
    uid = q.from_user.id
    if len(parts) != 3 or not parts[1]:
        await q.answer(_ALERTS["not_found"], show_alert=True)
        return
    deal_id, choice = deal_renewal.deal_id_of(parts[1]), parts[2]
    try:
        result = _record(uid, deal_id, choice)
    except PermissionError:
        await q.answer(_ALERTS["not_owner"], show_alert=True)
        return
    except (LookupError, ValueError):
        await q.answer(_ALERTS["not_found"], show_alert=True)
        return
    except Exception:  # noqa: BLE001
        log.exception("renewal answer failed for %s", deal_id)
        await q.answer(_ALERTS["write_failed"], show_alert=True)
        return
    await q.answer()
    _release_typed(ctx, deal_id)
    lang = _lang(uid)
    if result["kind"] == "already":
        label = (_months_label(result["months"], lang) if result.get("answer") == "renewed" else _not_label(lang))
    else:
        label = _not_label(lang) if choice == "x" else _months_label(result["months"], lang)
    try:
        await q.edit_message_reply_markup(reply_markup=_locked(label))
    except Exception:  # noqa: BLE001 - the answer is stored; the keyboard is cosmetic
        pass
    if result["kind"] == "created":
        await _after_renewal(q.message, uid, result)


async def handle_text(update, ctx, ad, text):
    """The renewal months typed (1-60). Anything else releases the step and the message routes as usual (False)."""
    from broker_clients.feat_deals import _lease_value
    value = _lease_value(text)
    deal_id = ad.get("deal_id")
    ctx.user_data.pop("adding_deal", None)
    if not isinstance(value, int) or not deal_id:
        return False
    uid = update.effective_user.id
    try:
        result = deal_renewal.record_renewal(uid, deal_id, value)
    except (LookupError, PermissionError, ValueError):
        return False
    if result["kind"] == "created":
        await _after_renewal(update.message, uid, result)
    return True
