"""BROKER-KHO (03/12/2026): verify the broker's phone through Telegram's own share-contact button (spec 5.5).

The mini app row C15 calls POST /api/broker-page/verify-phone, which queues ntype broker_phone_invite; the outbox sends
the invite below (text P1 + one request_contact button P2). The broker taps it, Telegram sends a contact message, and
on_contact checks that the contact is the sender's own and equals the profile number (db.broker_page.verify_phone).
All sentences come from webapp/broker_page_copy.py (one table).
"""
from __future__ import annotations

from telegram import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import ContextTypes

import db
from db import broker_page as bp
from db.brokers import broker_pronoun
from webapp import broker_page_copy as copy


async def send_invite(ctx, payload):
    """Outbox broker_phone_invite -> the message with the share-number button."""
    broker_id = (payload or {}).get("broker_id")
    if not broker_id:
        return
    you = broker_pronoun(int(broker_id))
    markup = ReplyKeyboardMarkup([[KeyboardButton(copy.text("P2", "vi"), request_contact=True)]],
                                 resize_keyboard=True, one_time_keyboard=True)
    await ctx.bot.send_message(chat_id=int(broker_id), text=copy.text("P1", "vi", you=you), reply_markup=markup)


async def on_contact(update, ctx: ContextTypes.DEFAULT_TYPE):
    msg, user = update.effective_message, update.effective_user
    contact = getattr(msg, "contact", None)
    if not msg or not user or not contact or not db.get_broker(user.id):
        return
    verdict = bp.verify_phone(user.id, contact.user_id, contact.phone_number)
    if verdict == "ok":
        text = copy.text("P3", "vi", you=broker_pronoun(user.id))
    elif verdict == "mismatch":
        text = bp.phone_mismatch_text("vi")
    else:
        return                                    # someone else's contact: not ours to answer
    await msg.reply_text(text, reply_markup=ReplyKeyboardRemove())
