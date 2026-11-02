"""Telegram presentation layer for the renter sale bot."""
import asyncio
import os
import secrets

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          MessageHandler, filters)

from db import renter, vntime
import demand_ai
import renter_rules as rules
import renter_text as text
from utils import webapp_url

_LANG_LABELS = {"vi": "Tiếng Việt", "en": "English", "ru": "Русский",
                "zh": "中文", "ko": "한국어"}


def _token():
    return secrets.token_hex(4)


def _private(update):
    return getattr(getattr(update, "effective_chat", None), "type", None) == "private"


def _lang(update, draft=None, request=None):
    if draft and draft.get("language") in rules.LANGS:
        return draft["language"]
    if request and request.get("language") in rules.LANGS:
        return request["language"]
    return rules.language_from_code(getattr(getattr(update, "effective_user", None),
                                            "language_code", None)) or "en"


def _button(kind, lang, data):
    return InlineKeyboardButton(text.get(kind, lang), callback_data=data)


def _language_rows(token):
    return [[InlineKeyboardButton(label, callback_data=f"rb:lang:{token}:{lang}")]
            for lang, label in _LANG_LABELS.items()]


def _mode_markup(token, lang, include_languages=True):
    rows = [[_button("btn_mode_text", lang, f"rb:mode:{token}:text"),
             _button("btn_mode_ask", lang, f"rb:mode:{token}:ask")]]
    if include_languages:
        rows.extend(_language_rows(token))
    return InlineKeyboardMarkup(rows)


def _fields(parsed, lang):
    data = parsed or {}
    choices = data.get("accepted_bedrooms") or ([] if data.get("bedrooms") is None
                                                  else [data.get("bedrooms")])
    bedrooms = ", ".join("Studio" if item in (0, "studio") else str(item)
                         for item in choices) or "—"
    areas = data.get("areas") or []
    names = [item.get("district") for item in areas if isinstance(item, dict) and item.get("district")]
    area = ", ".join(names) or data.get("district") or "—"
    budget = data.get("max_price")
    budget = text.money(budget / 1_000_000, lang) if isinstance(budget, (int, float)) else text.money(None, lang)
    return {"budget": budget, "bedrooms": bedrooms, "area": area,
            "move_in": data.get("move_in") or "—"}


def _step_view(draft, notice=""):
    lang, token, step = draft["language"], draft["token"], draft["step"]
    prefix = (notice + "\n\n") if notice else ""
    if step == "lang":
        return prefix + text.get("choose_lang", lang), InlineKeyboardMarkup(_language_rows(token))
    if step == "mode":
        return prefix + text.get("mode_prompt", lang), _mode_markup(token, lang)
    if step in ("text", "edit"):
        note = text.get(text.edit_note_kind(rules.MINIAPP_EDIT_READY), lang)
        kind = "edit_prompt" if step == "edit" else "ask_text"
        return prefix + text.get(kind, lang) + "\n\n" + note, None
    if step == "budget":
        rows = []
        options = list(rules.BUDGET_OPTIONS)
        for index in range(0, len(options), 3):
            rows.append([InlineKeyboardButton(text.money(n, lang, short=True), callback_data=f"rb:bud:{token}:{n}")
                         for n in options[index:index + 3]])
        return prefix + text.get("ask_budget", lang), InlineKeyboardMarkup(rows)
    if step == "bedrooms":
        rows = [[_button("btn_studio", lang, f"rb:bed:{token}:studio")]
                + [InlineKeyboardButton(str(n), callback_data=f"rb:bed:{token}:{n}") for n in (1, 2)],
                [InlineKeyboardButton("3", callback_data=f"rb:bed:{token}:3"),
                 InlineKeyboardButton("4+", callback_data=f"rb:bed:{token}:4+"),
                 _button("btn_done", lang, f"rb:bed:{token}:done")]]
        return prefix + text.get("ask_bedrooms", lang), InlineKeyboardMarkup(rows)
    if step == "area":
        entries = list(rules.AREA_KEYS.items())
        rows = [[InlineKeyboardButton(label, callback_data=f"rb:area:{token}:{key}")]
                for key, label in entries]
        rows.append([_button("btn_done", lang, f"rb:area:{token}:done")])
        return prefix + text.get("ask_area", lang), InlineKeyboardMarkup(rows)
    values = _fields(draft["parsed_fields"], lang)
    note = text.get(text.edit_note_kind(rules.MINIAPP_EDIT_READY), lang)
    body = text.get("summary", lang, **values) + "\n\n" + note
    rows = [[_button("btn_post", lang, f"rb:ok:{token}"),
             _button("btn_edit", lang, f"rb:edit:{token}"),
             _button("btn_cancel", lang, f"rb:no:{token}")]]
    return prefix + body, InlineKeyboardMarkup(rows)


def _open_view(request, lang, mine=False):
    values = _fields(request.get("parsed_fields"), lang)
    values["days"] = max(0, int((request["expires_at"] - vntime.now().timestamp() + 86399) // 86400))  # ui-timer
    kind = "my_request" if mine else "already_open"
    body = text.get(kind, lang, **values)
    rows = [[_button("btn_close", lang, "rb:close:" + request["id"])]]
    if request.get("status") not in ("chosen", "closed", "expired"):
        rows[0].append(InlineKeyboardButton(
            text.get("btn_edit_request", lang),
            web_app=WebAppInfo(url=webapp_url("/request/" + request["id"]))))
    if request.get("status") not in ("closed", "expired"):
        rows.append([InlineKeyboardButton(
            text.get("btn_offers", lang),
            web_app=WebAppInfo(url=webapp_url("/offers/" + request["id"])))])
    return body, InlineKeyboardMarkup(rows)


def _saved_view(request_id, lang):
    body = text.get("saved", lang) + "\n\n" + text.get("ask_brokers", lang)
    rows = [[InlineKeyboardButton(str(n), callback_data=f"rb:nb:{request_id}:{n}")
             for n in (3, 5, 10)],
            [InlineKeyboardButton(text.get("btn_edit_request", lang),
                                  web_app=WebAppInfo(url=webapp_url("/request/" + request_id)))],
            [InlineKeyboardButton(text.get("btn_offers", lang),
                                  web_app=WebAppInfo(url=webapp_url("/offers/" + request_id)))]]
    return body, InlineKeyboardMarkup(rows)


async def _reply(update, body, markup=None):
    return await update.effective_message.reply_text(body, reply_markup=markup, parse_mode="HTML")


async def _edit(query, body, markup=None):
    return await query.edit_message_text(body, reply_markup=markup, parse_mode="HTML")


def _save(uid, token, step, parsed, original, lang, now):
    renter.save_draft(uid, token, step, parsed, original, lang, now.timestamp())
    return renter.get_draft(uid, now.timestamp())


def _normalise_read(parsed):
    result = dict(parsed or {})
    choices = result.get("bedroom_options")
    if choices is None and result.get("bedrooms") is not None:
        choices = [result["bedrooms"]]
    if choices:
        normal = []
        for item in choices:
            item = "studio" if item == 0 else "4+" if isinstance(item, int) and item >= 4 else item
            if item not in normal:
                normal.append(item)
        result["accepted_bedrooms"] = normal
    return result


async def _consume_text(update, raw, draft, forced_lang=None):
    uid, now = update.effective_user.id, vntime.now()  # ui-timer
    gate = rules.start_gate(uid, now)
    if gate == "already_open":
        renter.delete_draft(uid)
        request = renter.get_active_request(uid)
        body, markup = _open_view(request, _lang(update, request=request))
        return await _reply(update, body, markup)
    if gate == "limit_7d":
        renter.delete_draft(uid)
        return await _reply(update, text.get("limit_7d", _lang(update, draft=draft)))
    lang = forced_lang or rules.detect_language(raw) or _lang(update, draft=draft)
    known = forced_lang or rules.detect_language(raw) or (draft and draft.get("language")) or rules.language_from_code(
        getattr(update.effective_user, "language_code", None))
    token = _token()
    clean = rules.redact_phones(raw)
    if not known:
        current = _save(uid, token, "lang", {}, clean, "en", now)
        body, markup = _step_view(current)
        return await _reply(update, body, markup)
    parsed = dict(draft["parsed_fields"]) if draft else {}
    pending = draft.get("step") if draft else None
    short = rules.answer_typed(parsed, pending, raw) if pending else None
    notice = ""
    if short is not None:
        merged = short
        read_something = True
    else:
        can_ai = bool(os.environ.get("ANTHROPIC_API_KEY", "").strip()) and rules.ai_allowed(uid, now)
        if can_ai:
            renter.record_ai_call(uid, now.timestamp())
            incoming = await asyncio.to_thread(demand_ai.read_demand, raw, now)
            clean = rules.redact_phones(raw)
        else:
            incoming = rules.read_request(raw, now)["parsed"]
            if os.environ.get("ANTHROPIC_API_KEY", "").strip():
                notice = text.get("ai_limit", lang)
        incoming = _normalise_read(incoming)
        read_something = rules.read_anything(incoming)
        merged = dict(parsed)
        if read_something:
            merged.update(incoming)
    if not read_something:
        step = pending if pending in rules.STEPS else "mode"
    else:
        missing = rules.missing_steps(merged)
        step = missing[0] if missing else "confirm"
    current = _save(uid, token, step, merged, clean, lang, now)
    body, markup = _step_view(current, notice)
    return await _reply(update, body, markup)


async def on_start(update, context):
    if not _private(update):
        return
    uid, now = update.effective_user.id, vntime.now()  # ui-timer
    active = renter.get_active_request(uid)
    if active:
        renter.delete_draft(uid)
        body, markup = _open_view(active, _lang(update, request=active))
        return await _reply(update, body, markup)
    lang = rules.language_from_code(getattr(update.effective_user, "language_code", None))
    step = "mode" if lang else "lang"
    current = _save(uid, _token(), step, {}, "", lang or "en", now)
    if step == "mode":
        note = text.get(text.edit_note_kind(rules.MINIAPP_EDIT_READY), lang)
        body = text.get("greeting", lang) + "\n\n" + note
        return await _reply(update, body, _mode_markup(current["token"], lang))
    body, markup = _step_view(current)
    return await _reply(update, body, markup)


async def on_my(update, context):
    if not _private(update):
        return
    request = renter.get_active_request(update.effective_user.id)
    lang = _lang(update, request=request)
    if not request:
        return await _reply(update, text.get("none_open", lang))
    body, markup = _open_view(request, lang, mine=True)
    return await _reply(update, body, markup)


async def on_cancel(update, context):
    if not _private(update):
        return
    uid = update.effective_user.id
    draft = renter.get_draft(uid, vntime.now().timestamp())  # ui-timer
    lang = _lang(update, draft=draft)
    deleted = renter.delete_draft(uid)
    return await _reply(update, text.get("cancelled_draft" if deleted else "nothing_to_cancel", lang))


async def on_text(update, context):
    if not _private(update):
        return
    raw = getattr(update.effective_message, "text", None)
    if not raw or not raw.strip():
        return await _reply(update, text.get("not_text", _lang(update)))
    draft = renter.get_draft(update.effective_user.id, vntime.now().timestamp())  # ui-timer
    return await _consume_text(update, raw, draft)


async def on_media(update, context):
    if not _private(update):
        return
    return await _reply(update, text.get("not_text", _lang(update)))


async def on_contact(update, context):
    """Store a renter's own Telegram-shared number without a chat reply."""
    message = update.effective_message
    contact = getattr(message, "contact", None)
    user = update.effective_user
    if not contact or not user or contact.user_id != user.id:
        return
    cleaned = rules.clean_contact("phone", contact.phone_number)
    if not cleaned:
        return
    renter.save_contact_share(user.id, cleaned)


async def _stale(query, lang):
    await query.answer(text.get("stale", lang))


async def on_callback(update, context):
    query = update.callback_query
    uid, now = update.effective_user.id, vntime.now()  # ui-timer
    data = str(getattr(query, "data", "") or "")
    lang = _lang(update)
    if not data.startswith("rb:"):
        return await _stale(query, lang)
    try:
        _prefix, action, rest = data.split(":", 2)
    except ValueError:
        return await _stale(query, lang)
    if action in ("nb", "close", "closeyes", "closeno"):
        if action == "nb":
            try:
                rid, raw_n = rest.rsplit(":", 1)
                result = rules.set_max_brokers(uid, rid, int(raw_n), now)
            except (ValueError, TypeError):
                result = "bad_value"
            if result == "below_proposed":
                row = renter.get_request(rid)
                minimum = rules.edit_status(row, now)["min_brokers"] if row else 3
                answer = text.get("edit_below_proposed", lang, n=minimum)
            else:
                answer = text.get("brokers_updated" if result == "ok" else "bad_value", lang,
                                  n=raw_n if 'raw_n' in locals() else "")
            await query.answer(answer)
            if result == "ok":
                return await _edit(query, text.get("brokers_updated", lang, n=raw_n))
            return
        rid = rest
        row = renter.get_request(rid)
        lang = _lang(update, request=row)
        if action == "close":
            if not row or row["renter_telegram_id"] != uid:
                return await _stale(query, lang)
            await query.answer()
            markup = InlineKeyboardMarkup([[_button("btn_close_yes", lang, "rb:closeyes:" + rid),
                                            _button("btn_close_no", lang, "rb:closeno:" + rid)]])
            return await _edit(query, text.get("close_confirm", lang), markup)
        if action == "closeno":
            if not row or row["renter_telegram_id"] != uid:
                return await _stale(query, lang)
            await query.answer()
            body, markup = _open_view(row, lang, mine=True)
            return await _edit(query, body, markup)
        result = rules.close_request_for(uid, rid, now)
        kind = {"closed": "closed", "already_closed": "already_closed",
                "not_yours": "not_yours", "not_found": "not_yours"}[result]
        await query.answer(text.get(kind, lang))
        return await _edit(query, text.get(kind, lang))
    draft = renter.get_draft(uid, now.timestamp())
    if not draft:
        return await _stale(query, lang)
    lang = draft["language"]
    try:
        token, value = rest.split(":", 1) if ":" in rest else (rest, None)
    except ValueError:
        return await _stale(query, lang)
    expected = {"lang": ("lang", "mode"), "mode": ("mode",), "bud": ("budget",),
                "bed": ("bedrooms",), "area": ("area",), "ok": ("confirm",),
                "edit": ("confirm",), "no": ("confirm",)}
    if action not in expected or draft["step"] not in expected[action] or token != draft["token"]:
        return await _stale(query, lang)
    parsed = draft["parsed_fields"]
    if action == "lang":
        if value not in rules.LANGS:
            return await _stale(query, lang)
        await query.answer()
        if draft["step"] == "lang" and draft["original_text"]:
            renter.save_draft(uid, draft["token"], "text", {}, draft["original_text"], value, now.timestamp())
            update.effective_message.text = draft["original_text"]
            return await _consume_text(update, draft["original_text"], renter.get_draft(uid, now.timestamp()), forced_lang=value)
        current = _save(uid, token, "mode", parsed, draft["original_text"], value, now)
    elif action == "mode" and value in ("text", "ask"):
        await query.answer()
        current = _save(uid, token, "text" if value == "text" else "budget", parsed,
                        draft["original_text"], lang, now)
    elif action == "bud":
        try:
            number = float(value)
            changed = rules.apply_answer(parsed, "budget", number)
        except (ValueError, TypeError):
            return await _stale(query, lang)
        await query.answer()
        missing = rules.missing_steps(changed)
        current = _save(uid, token, missing[0] if missing else "confirm", changed,
                        draft["original_text"], lang, now)
    elif action in ("bed", "area"):
        step = "bedrooms" if action == "bed" else "area"
        if value == "done":
            selected = parsed.get("accepted_bedrooms") if action == "bed" else parsed.get("areas")
            if not selected:
                await query.answer(text.get("bad_value", lang))
                return
            await query.answer()
            missing = rules.missing_steps(parsed)
            current = _save(uid, token, missing[0] if missing else "confirm", parsed,
                            draft["original_text"], lang, now)
        else:
            cast = int(value) if action == "bed" and value in ("1", "2", "3") else value
            try:
                changed = rules.apply_answer(parsed, step, cast)
            except (ValueError, TypeError):
                return await _stale(query, lang)
            await query.answer()
            current = _save(uid, token, draft["step"], changed, draft["original_text"], lang, now)
    elif action == "edit":
        await query.answer()
        current = _save(uid, _token(), "text", {}, "", lang, now)
    elif action == "no":
        await query.answer()
        renter.delete_draft(uid)
        return await _edit(query, text.get("cancelled_draft", lang))
    elif action == "ok":
        await query.answer()
        result = rules.submit_draft(uid, token, "", now)
        if not result["ok"]:
            kind = {"already_open": "already_open", "limit_7d": "limit_7d"}.get(result["reason"], "stale")
            return await _edit(query, text.get(kind, lang, **_fields(parsed, lang)))
        rid = result["request_id"]
        body, markup = _saved_view(rid, lang)
        return await _edit(query, body, markup)
    else:
        return await _stale(query, lang)
    body, markup = _step_view(current)
    return await _edit(query, body, markup)


def build_application(token):
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", on_start))
    app.add_handler(CommandHandler("my", on_my))
    app.add_handler(CommandHandler("cancel", on_cancel))
    app.add_handler(CallbackQueryHandler(on_callback, pattern=r"^rb:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(MessageHandler(filters.CONTACT, on_contact))
    app.add_handler(MessageHandler(~filters.TEXT & ~filters.COMMAND, on_media))
    from feat_renter_outbox import renter_tick
    app.job_queue.run_repeating(renter_tick, interval=30, first=0)
    return app
