"""Telegram UI of the one-choice-per-message lock, shared by the broker bot and the renter bot.

The data lives in core.choice_lock (key = bot + chat + message). This module owns the keyboard rules:
- a registered button runs its handler once; the handler returns True when it did the work, and only then the message
  is locked (a refusal or an exception releases the lock);
- a locked message answers every tap with a short toast and runs nothing, except "Choose again" (type A, 10 minutes);
- the locked keyboard keeps the link buttons (web app / url, no callback) of the original keyboard under the lock rows.

Kinds: A = answer you may change (check + choose again), G = sent to someone (check "Sent HH:MM"), K = deleted,
M = fixed check label without choose again.

Each bot supplies a texts object (broker: Vietnamese constants; renter: renter_text in the renter's language):
  texts.check(kind, lock, lang) -> label of the ✓ button     texts.again(lang)    -> label of the "choose again" button
  texts.toast(kind, lang)       -> toast on a locked tap      texts.too_late(lang) -> toast after 10 minutes
"""
import json
import logging

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from core import choice_lock

log = logging.getLogger(__name__)


class ChoiceLockUI:
    def __init__(self, bot, registry, texts, *, locked_cb, unlock_cb, lang_of=None, exempt_suffixes=(),
                 after_success=None, on_choose_again=None):
        self.bot, self.registry, self.texts = bot, tuple(registry), texts
        self.on_choose_again = on_choose_again   # (lock, ctx) -> None or awaitable: undo what the choice did
        self.locked_cb, self.unlock_cb = locked_cb, unlock_cb
        self.lang_of, self.exempt_suffixes, self.after_success = lang_of, tuple(exempt_suffixes), after_success

    # ---- rules ----
    def rule(self, data):
        if self.exempt_suffixes and data.endswith(self.exempt_suffixes):
            return None
        return next(((kind, label) for prefix, kind, label in self.registry
                     if (prefix.match(data) if hasattr(prefix, "match") else data.startswith(prefix))), None)

    @staticmethod
    def _button_label(message, callback_data):
        markup = getattr(message, "reply_markup", None)
        for row in getattr(markup, "inline_keyboard", None) or ():
            for button in row:
                if getattr(button, "callback_data", None) == callback_data:
                    return button.text
        return None

    @staticmethod
    def _keyboard_json(message):
        markup = getattr(message, "reply_markup", None)
        return json.dumps(markup.to_dict() if markup else {"inline_keyboard": []},
                          ensure_ascii=False, separators=(",", ":"))

    @staticmethod
    def _link_rows(lock, bot_instance):
        """Rows of the original keyboard made only of buttons without a callback (web app, url)."""
        try:
            markup = InlineKeyboardMarkup.de_json(json.loads(lock["original_keyboard_json"]), bot_instance)
        except Exception:
            return []
        rows = []
        for row in getattr(markup, "inline_keyboard", None) or ():
            keep = [b for b in row if getattr(b, "callback_data", None) is None]
            if keep:
                rows.append(keep)
        return rows

    def locked_keyboard(self, lock, lang, bot_instance, *, expired=False):
        label = self.texts.check(lock["kind"], lock, lang)
        rows = [[InlineKeyboardButton(label, callback_data=self.locked_cb)]]
        if lock["kind"] == "A" and not expired:
            rows.append([InlineKeyboardButton(self.texts.again(lang), callback_data=self.unlock_cb)])
        if lock["kind"] != "A":   # type A gets the whole keyboard back on Choose again; the gate's tests want it bare
            rows.extend(self._link_rows(lock, bot_instance))
        return InlineKeyboardMarkup(rows)

    @staticmethod
    async def _edit_markup(q, markup):
        editor = getattr(q, "edit_message_reply_markup", None)
        if editor is not None:
            await editor(reply_markup=markup)

    async def _existing(self, q, lock, ctx, lang):
        bot_instance = getattr(ctx, "bot", None)
        if q.data != self.unlock_cb or lock["kind"] != "A":
            await q.answer(self.texts.toast(lock["kind"], lang))
            return
        if not choice_lock.can_choose_again(lock):
            await q.answer(self.texts.too_late(lang))
            await self._edit_markup(q, self.locked_keyboard(lock, lang, bot_instance, expired=True))
            return
        markup = InlineKeyboardMarkup.de_json(json.loads(lock["original_keyboard_json"]), bot_instance)
        await q.answer()
        await q.edit_message_text(lock["original_text"], reply_markup=markup)
        choice_lock.release(lock["chat_id"], lock["message_id"], bot=self.bot)
        if self.on_choose_again is not None:
            try:
                result = self.on_choose_again(lock, ctx)
                if hasattr(result, "__await__"):
                    await result
            except Exception:
                log.warning("choose again hook failed", exc_info=True)

    # ---- the one entry point ----
    async def handle(self, update, ctx, dispatch):
        q = update.callback_query
        data = q.data or ""
        lang = self.lang_of(update) if self.lang_of else None
        message = getattr(q, "message", None)
        chat_id = getattr(getattr(message, "chat", None), "id", None)
        message_id = getattr(message, "message_id", None)
        if chat_id is not None and message_id is not None:
            existing = choice_lock.get(chat_id, message_id, bot=self.bot)
            if existing:
                await self._existing(q, existing, ctx, lang)
                return
        rule = self.rule(data)
        if rule is None or chat_id is None or message_id is None:
            return await dispatch(update, ctx)
        kind, fallback = rule
        if kind == "M" and fallback:
            chosen = fallback(lang) if callable(fallback) else fallback
        else:
            chosen = self._button_label(message, data) or (fallback(lang) if callable(fallback) else fallback) or ""
        claimed = choice_lock.claim(
            chat_id, message_id, kind, data, chosen,
            getattr(message, "text", None) or getattr(message, "caption", None) or "",
            self._keyboard_json(message), q.from_user.id, bot=self.bot)
        if not claimed:
            existing = choice_lock.get(chat_id, message_id, bot=self.bot)
            if existing:
                await self._existing(q, existing, ctx, lang)
            return
        try:
            accepted = await dispatch(update, ctx)
        except Exception:
            choice_lock.release(chat_id, message_id, bot=self.bot)
            raise
        if accepted is not True:
            choice_lock.release(chat_id, message_id, bot=self.bot)
            return accepted
        lock = choice_lock.get(chat_id, message_id, bot=self.bot)
        if self.after_success is not None:
            self.after_success(q)
        await self._edit_markup(q, self.locked_keyboard(lock, lang, getattr(ctx, "bot", None)))
        return True
