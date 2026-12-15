"""Telegram presentation layer for the renter sale bot."""
import re
import random
import asyncio
import datetime as dt
import html
import os
import secrets

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, WebAppInfo
from telegram.ext import (Application, ApplicationHandlerStop, CallbackQueryHandler,
                          CommandHandler, MessageHandler, TypeHandler, filters)

from db import get_listing, renter, vntime, softreq
from db import client_rules
from db import settings as db_settings
from listings import listing_codes
from renter import broker_review
from ai import demand_ai
from geo import market_cells
from geo import near as near_geo
from moderation import offtopic
from moderation import offtopic_text
from renter import renter_rules as rules
from renter import renter_text as text
from renter import renter_debrief
from renter import renter_followup
from renter import renter_kept
from renter import renter_offers
from renter import renter_prep
from renter import renter_hub
from renter import typing_keeper
from core.utils import webapp_url
from core import choice_lock
from tgkit import choice_lock_ui

_LANG_LABELS = {"vi": "Tiếng Việt", "en": "English", "ru": "Русский",
                "zh": "中文", "ko": "한국어"}


def _price_line_nl(parsed_fields, lang):
    """MKTLINE 13/12: the area price line plus its newline, or empty when no cell has enough data (like the 2-hour message)."""
    line = market_cells.area_price_line(parsed_fields, lang)
    return (line + "\n") if line else ""


def _token():
    return secrets.token_hex(4)


def _private(update):
    return getattr(getattr(update, "effective_chat", None), "type", None) == "private"


def _lang(update, draft=None, request=None):
    user = getattr(update, "effective_user", None)
    fallback = rules.language_from_code(getattr(user, "language_code", None)) or "en"
    return rules.preferred_language(
        getattr(user, "id", None), draft=draft, request=request, fallback=fallback)


def _button(kind, lang, data):
    return InlineKeyboardButton(text.get(kind, lang), callback_data=data)


def _callback_label(query, callback_data):
    """Return the exact public label carried by the button being handled."""
    markup = getattr(getattr(query, "message", None), "reply_markup", None)
    for row in getattr(markup, "inline_keyboard", None) or ():
        for button in row:
            if getattr(button, "callback_data", None) == callback_data:
                return str(getattr(button, "text", "") or "").removeprefix("✓ ")
    return ""


def _draft_selected_labels(action, parsed, lang):
    """Labels shown by the draft buttons for the choices persisted at this step."""
    if action == "bed":
        return [text.get("btn_studio", lang) if value in (0, "studio") else str(value)
                for value in parsed.get("accepted_bedrooms") or ()]
    picked = {item.get("district") for item in parsed.get("areas") or () if isinstance(item, dict)}
    return [label for label in rules.AREA_KEYS.values() if label in picked]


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
    # UXFIX 21/11: a district reads as the screen language writes it (marks-free outside Vietnamese), like the listing titles
    area = ", ".join(rules.place_label(name, lang) for name in names) or (
        rules.place_label(data.get("district"), lang) if data.get("district") else "—")
    if isinstance(data.get("near"), dict):     # RENTMAP 08/12: a pin + radius reads as an area on the draft card
        km = near_geo._km_label(float(data["near"].get("radius_m") or 0))
        pin = text.get("near_area_label", lang, km=km)
        area = pin if area == "—" else area + ", " + pin
    budget = data.get("max_price")
    budget = text.money(budget / 1_000_000, lang) if isinstance(budget, (int, float)) else text.money(None, lang)
    return {"budget": budget, "bedrooms": bedrooms, "area": area,
            "move_in": _short_date(data.get("move_in"))}


_BLANK = ""   # private-use mark for a field the renter has not given


def _summary_text(values, lang):
    """UXFIX 21/11: the confirm sentence drops a field the renter has not given ("move-in -") instead of printing a dash.
    Every language writes the fields as ';'-separated clauses; a clause holding a blank is cut with its separator.
    The first clause (budget) always stays, a blank there keeps its dash."""
    filled = {key: (_BLANK if value in (None, "", "—") else value) for key, value in values.items()}
    body = text.get("summary", lang, **filled)
    body = re.sub(r"[;；]\s*[^;；.。]*[^;；.。]*", "", body)
    return body.replace(_BLANK, "—")


def _extras_line(parsed, lang):
    """CARD2 (20/11): the soft wishes the reader saved (lease length, amenities, pets) show on the confirm card too."""
    parts = _extras_parts(parsed, lang)
    return text.get("summary_extra", lang, extras=", ".join(parts)) if parts else ""


def _extras_parts(parsed, lang):
    data = parsed or {}
    parts = []
    months = data.get("lease_months")
    if isinstance(months, (int, float)) and not isinstance(months, bool) and months > 0:
        parts.append(text.get("summary_lease", lang, n=int(months)))
    furnishing = data.get("furnishing")
    if furnishing in ("full", "basic", "empty"):
        parts.append(text.get("summary_furn_" + furnishing, lang))
    property_type = data.get("property_type")
    if property_type:
        parts.append(text.get("edit_property_" + property_type, lang))
    for kind in (data.get("property_types") or ()) if not property_type else ():    # EMBERSTEPS 15/12: several types
        if kind in rules.PTYPES:
            parts.append(text.get("edit_property_" + kind, lang))
    minimum = data.get("min_price")
    if isinstance(minimum, (int, float)) and not isinstance(minimum, bool):
        parts.append(text.get("summary_min_price", lang, X=text.money(minimum / 1_000_000, lang)))
    raw_amenities = list(data.get("want_amenities") or []) + list(data.get("amenities") or [])
    aliases = {"washing machine": "washing_machine"}
    wanted = []
    for value in raw_amenities:
        code = aliases.get(str(value).lower(), value)
        if code in listing_codes.codes("amenities") and code not in wanted and code != "furnished":
            wanted.append(code)
    labels = [text.amenity_label(c, lang) for c in wanted]
    parts += [label for label in labels if label]
    if data.get("pets") == "allowed":
        parts.append(text.get("edit_pets_yes", lang))
    elif data.get("pets") == "none":
        parts.append(text.get("edit_pets_no", lang))
    wish_labels = {"vi": softreq.LABEL_VI, "en": softreq.LABEL_EN,
                   "ru": softreq.LABEL_RU, "zh": softreq.LABEL_ZH, "ko": softreq.LABEL_KO}[lang]
    parts += [wish_labels[key] for key in softreq.renter_keys(data, "")]
    return parts


def _need_parts(parsed, lang):
    """RENTERCOPY 07/12 (A9): "2 phòng ngủ · Sơn Trà · tối đa 15 triệu/tháng · vào ở 13/11"; a field not given is left out."""
    data = parsed or {}
    choices = data.get("accepted_bedrooms") or ([] if data.get("bedrooms") is None else [data.get("bedrooms")])
    beds = [str(item) for item in choices if item not in (0, "studio")]
    parts = []
    if beds:
        parts.append(text.get("summary_beds", lang, beds=", ".join(beds)))
    if any(item in (0, "studio") for item in choices):
        parts.insert(0, text.get("btn_studio", lang))
    values = _fields(data, lang)
    if values["area"] not in ("", "—"):
        parts.append(values["area"])
    budget = data.get("max_price")
    if isinstance(budget, (int, float)) and not isinstance(budget, bool) and budget > 0:
        parts.append(text.get("summary_max_month", lang, price=text.money(budget / 1_000_000, lang)))
    if data.get("move_in"):
        parts.append(text.get("need_move_in", lang, date=_short_date(data.get("move_in"))))
    return parts


def _understood_line(parsed, lang):
    """RENTERCOPY 07/12 (A5): what the bot read from a typed request, said back before it asks for what is missing."""
    parts = _need_parts(parsed, lang) + _extras_parts(parsed, lang)
    return text.get("understood_prefix", lang, fields=" · ".join(parts)) if parts else ""


def _short_date(value):
    """RENTERFIX5 T2: an ISO move-in date reads dd/mm like every other message; anything else is kept as is."""
    match = re.fullmatch(r"\d{4}-(\d{2})-(\d{2})", str(value or ""))
    return f"{match.group(2)}/{match.group(1)}" if match else (value or "—")


def _next_draft_step(parsed, original_text="", uid=None):
    return rules.next_draft_step(parsed, original_text, tg_id=uid)


def _kho_pair_lines(parsed, lang):
    names = {"morning": "kho_a1_band_morning", "afternoon": "kho_a1_band_afternoon",
             "evening": "kho_a1_band_evening"}
    out = []
    for date_iso, band in parsed.get("kho_pairs") or ():
        try:
            day = dt.date.fromisoformat(date_iso)
        except (TypeError, ValueError):
            continue
        if band in names:
            out.append(f"{day:%d/%m} {text.get(names[band], lang)}")
    return ", ".join(out)


_CREATE_STEPS = ("mode", "budget", "ptype", "bedrooms", "area", "move_in", "free", "sponsored")


def _step_view(draft, notice=""):
    """RCREATE (Khanh 09/12): every question of the draft flow also carries a door to the mini app's create screen
    (not the language / stock / writing steps)."""
    body, markup = _step_view_base(draft, notice)
    if draft.get("step") in _CREATE_STEPS and isinstance(markup, InlineKeyboardMarkup):
        rows = [list(row) for row in markup.inline_keyboard]
        rows.append([InlineKeyboardButton(text.get("btn_create_in_app", draft["language"]),
                                          web_app=WebAppInfo(url=webapp_url("/request/new", ui="v3")))])
        markup = InlineKeyboardMarkup(rows)
    return body, markup


def _beds_more_selected(parsed):
    """The picked "N+" choice of a draft (None when there is none)."""
    return next((v for v in (parsed or {}).get("accepted_bedrooms") or ()
                 if client_rules.clients.bedroom_or_more(v) is not None), None)


def _step_view_base(draft, notice=""):
    lang, token, step = draft["language"], draft["token"], draft["step"]
    prefix = (notice + "\n\n") if notice else ""
    understood = ""
    if (step in ("budget", "ptype", "bedrooms", "area", "move_in", "free", "sponsored") and draft.get("original_text")
            and lang in text.COPY0707_LANGS):
        # RENTERCOPY 07/12 (A5): a typed request hears back what was read before the question about what is missing
        understood = _understood_line(draft.get("parsed_fields"), lang)
    if understood:
        prefix += understood + "\n"
    if step == "lang":
        return prefix + text.get("choose_lang", lang), InlineKeyboardMarkup(_language_rows(token))
    if step == "mode":
        return prefix + text.get("mode_prompt", lang), _mode_markup(token, lang)
    if step in ("text", "edit"):
        kind = "edit_prompt" if step == "edit" else "ask_text"
        # UX bot khach dot 1 (3.1): the writing step and the Rewrite screen end with [Back][Cancel]
        return prefix + text.get(kind, lang), InlineKeyboardMarkup([[
            _button("btn_back", lang, f"rb:back:{token}"), _button("btn_cancel", lang, f"rb:no:{token}")]])
    if step == "budget":
        rows = []
        options = list(rules.BUDGET_OPTIONS)
        for index in range(0, len(options), 3):
            rows.append([InlineKeyboardButton(text.money(n, lang, short=True), callback_data=f"rb:bud:{token}:{n}")
                         for n in options[index:index + 3]])
        ask = "ask_budget_missing" if understood else "ask_budget"
        return prefix + text.get(ask, lang), InlineKeyboardMarkup(rows)
    if step == "bedrooms" and (draft.get("parsed_fields") or {}).get("beds_more_open"):
        # BEDS4 (Khanh 09/12): "4+" opens "from how many bedrooms up"; one tap on 4+ / 5+ / 6+ / 7+ is the answer
        picked = _beds_more_selected(draft.get("parsed_fields"))
        n = picked[:-1] if picked else "4"
        rows = [[InlineKeyboardButton(("✓ " if picked == v else "") + v, callback_data=f"rb:bed:{token}:{v}")
                 for v in client_rules.BEDROOM_MORE_OPTIONS],
                [_button("btn_back_beds", lang, f"rb:bed:{token}:back"), _button("btn_done", lang, f"rb:bed:{token}:done")]]
        return prefix + text.get("ask_beds_more", lang, n=n), InlineKeyboardMarkup(rows)
    if step == "bedrooms":
        picked = _beds_more_selected(draft.get("parsed_fields"))
        rows = [[_button("btn_studio", lang, f"rb:bed:{token}:studio")]
                + [InlineKeyboardButton(str(n), callback_data=f"rb:bed:{token}:{n}") for n in (1, 2)],
                [InlineKeyboardButton("3", callback_data=f"rb:bed:{token}:3"),
                 InlineKeyboardButton(("✓ " + picked) if picked else "4+", callback_data=f"rb:bed:{token}:more"),
                 _button("btn_done", lang, f"rb:bed:{token}:done")]]
        return prefix + text.get("ask_bedrooms", lang), InlineKeyboardMarkup(rows)
    if step == "area":
        entries = list(rules.AREA_KEYS.items())
        picked = {item.get("district") for item in (draft.get("parsed_fields", {}).get("areas") or [])
                  if isinstance(item, dict)}
        rows = [[InlineKeyboardButton(("✓ " if label in picked else "") + label,
                                     callback_data=f"rb:area:{token}:{key}")]
                for key, label in entries]
        rows.append([_button("btn_done", lang, f"rb:area:{token}:done")])
        # RENTMAP 08/12: the question also tells the renter a location can be sent instead of picking a district
        return prefix + text.get("ask_area", lang) + "\n\n" + text.get("ask_area_loc_hint", lang), InlineKeyboardMarkup(rows)
    if step == "ptype":
        # EMBERSTEPS 15/12 (Khanh): several home types, "any type", then Done
        parsed_now = draft.get("parsed_fields") or {}
        picked = set(parsed_now.get("property_types") or ([parsed_now["property_type"]] if parsed_now.get("property_type") else []))
        rows = []
        pair = []
        for kind in rules.PTYPES:
            pair.append(InlineKeyboardButton(("✓ " if kind in picked else "") + text.get("edit_property_" + kind, lang),
                                             callback_data=f"rb:pt:{token}:{kind}"))
            if len(pair) == 2:
                rows.append(pair)
                pair = []
        if pair:
            rows.append(pair)
        rows.append([_button("btn_ptype_any", lang, f"rb:pt:{token}:any"), _button("btn_done", lang, f"rb:pt:{token}:done")])
        return prefix + text.get("ask_ptype", lang), InlineKeyboardMarkup(rows)
    if step == "sponsored":
        return prefix + text.get("ask_sponsored", lang), InlineKeyboardMarkup([[
            _button("btn_sponsored_yes", lang, f"rb:sq:{token}:yes"), _button("btn_sponsored_no", lang, f"rb:sq:{token}:no")]])
    if step == "move_in":
        choices = ("this", "next", "later", "unsure")
        rows = [[_button("btn_mi_" + choice, lang, f"rb:mi:{token}:{choice}") for choice in choices[:2]],
                [_button("btn_mi_" + choice, lang, f"rb:mi:{token}:{choice}") for choice in choices[2:]]]
        return prefix + text.get("ask_move_in", lang), InlineKeyboardMarkup(rows)
    if step == "free":
        # RBOTFREE 14/12 (Khanh): the last question; the approved RFREE hint and note under it, one tap to skip
        ask = "\n".join((text.get("ask_free", lang), text.get("edit_free_hint", lang))) + "\n\n" + text.get("edit_free_note", lang)
        return prefix + ask, InlineKeyboardMarkup([[_button("btn_free_skip", lang, f"rb:fr:{token}:skip")]])
    if step == "kho_when":
        from db import viewing_bands
        selected = {tuple(pair) for pair in (draft.get("parsed_fields", {}).get("kho_pairs") or ())}
        aliases = {
            "en": {"morning": "morn", "afternoon": "aft", "evening": "eve"},
            "vi": {"morning": "sáng", "afternoon": "chiều", "evening": "tối"},
            "ru": {"morning": "утро", "afternoon": "день", "evening": "веч"},
            "zh": {"morning": "上午", "afternoon": "下午", "evening": "晚上"},
            "ko": {"morning": "오전", "afternoon": "오후", "evening": "저녁"},
        }
        rows = []
        for choice in viewing_bands.band_choices(vntime.now()):
            day = dt.date.fromisoformat(choice["date"])
            row = []
            for item in choice["bands"]:
                if not item["ok"]:
                    continue
                band = item["band"]
                mark = "✓ " if (choice["date"], band) in selected else ""
                label = f"{mark}{day:%d/%m} {aliases.get(lang, aliases['en'])[band]}"
                letter = {"morning": "m", "afternoon": "a", "evening": "e"}[band]
                row.append(InlineKeyboardButton(label, callback_data=f"rb:kw:{token}:{day:%Y%m%d}:{letter}"))
            if row:
                rows.append(row)
        rows.append([_button("btn_done", lang, f"rb:kw:{token}:done")])
        return prefix + text.get("kho_a1_when_ask", lang), InlineKeyboardMarkup(rows)
    if step == "kho_contact":
        parsed = draft.get("parsed_fields") or {}
        rows = []
        handle = rules.clean_contact("telegram", "", parsed.get("kho_username"))
        if handle:
            rows.append([InlineKeyboardButton(text.get("kho_a1_btn_telegram", lang, handle=handle),
                                              callback_data=f"rb:kx:{token}:tg")])
        rows.append([_button("kho_a1_btn_phone", lang, f"rb:kx:{token}:phone"),
                     _button("kho_a1_btn_zalo", lang, f"rb:kx:{token}:zalo"),
                     _button("kho_a1_btn_whatsapp", lang, f"rb:kx:{token}:whatsapp")])
        return prefix + text.get("kho_a1_contact_ask", lang), InlineKeyboardMarkup(rows)
    if step == "kho_contact_text":
        channel = (draft.get("parsed_fields") or {}).get("kho_channel", "")
        return prefix + text.get("kho_a1_contact_type", lang, channel=channel.title()), None
    values = _fields(draft["parsed_fields"], lang)
    note = text.get(text.edit_note_kind(rules.MINIAPP_EDIT_READY), lang)
    extras = _extras_line(draft["parsed_fields"], lang)
    post_kind = "kho_a1_btn_send" if draft["parsed_fields"].get("kho_attach") else "btn_post"
    if lang in text.COPY0707_LANGS:      # RENTERCOPY 07/12 (A9): "Mình đã hiểu nhu cầu của bạn như sau: ..."
        head = text.get("summary_v2", lang, need=" · ".join(_need_parts(draft["parsed_fields"], lang)) or "—",
                        send=text.get(post_kind, lang))
    else:
        head = _summary_text(values, lang)
    free_line = ""
    if draft["parsed_fields"].get("free_text"):      # RBOTFREE 14/12: the renter's own note shows on the card (never to brokers)
        free_line = "\n📝 " + text.get("edit_free_label", lang) + ": " + html.escape(str(draft["parsed_fields"]["free_text"]))
    body = (head + (("\n" + extras) if extras else "") + free_line + "\n"
            + _price_line_nl(draft["parsed_fields"], lang) + "\n" + note)
    if draft["parsed_fields"].get(rules.KHO_HOME_KEY):
        body += "\n" + text.get("kho_a1_confirm_times", lang, times=_kho_pair_lines(draft["parsed_fields"], lang))
        body += "\n" + text.get("kho_a1_confirm_contact", lang,
                                  contact=draft["parsed_fields"].get("kho_contact", ""))
    rows = [[_button(post_kind, lang, f"rb:ok:{token}"),
             _button("btn_edit", lang, f"rb:edit:{token}"),
             _button("btn_cancel", lang, f"rb:no:{token}")]]
    tg_id = draft.get("renter_telegram_id")
    sponsored = rules.draft_sponsored_button(tg_id, lang, vntime.now()) if tg_id else None    # SPONSOR2 H5
    if sponsored:
        rows.insert(0, [InlineKeyboardButton(sponsored["text"], callback_data=sponsored["callback_data"])])
    return prefix + body, InlineKeyboardMarkup(rows)


def _open_view(request, lang, mine=False, debrief=False):
    values = _fields(request.get("parsed_fields"), lang)
    values["days"] = max(0, int((request["expires_at"] - vntime.now().timestamp() + 86399) // 86400))  # ui-timer
    kind = "my_request" if mine else "already_open"
    if mine and values["days"] == 0:
        kind = "my_request_today"      # RENTERFIX1 K6: past its end date but still open (a confirmed viewing keeps it)
    body = text.get(kind, lang, **values) + "\n\n" + text.get(
        "request_code", lang, code=request["id"].split(":", 1)[-1])
    gate = renter_hub.doors(request)
    rows = [[_button("btn_close", lang, "rb:close:" + request["id"])]]
    if gate["edit"]:
        rows[0].append(InlineKeyboardButton(
            text.get("btn_edit_request", lang),
            web_app=WebAppInfo(url=webapp_url("/request/" + request["id"], ui="v3"))))
    if gate["offers"]:
        rows.append([InlineKeyboardButton(
            text.get("btn_offers", lang),
            web_app=WebAppInfo(url=webapp_url("/offers/" + request["id"], ui="v3")))])
    if gate["contacts"]:
        rows.append([InlineKeyboardButton(
            text.get("btn_contacts", lang),
            web_app=WebAppInfo(url=webapp_url("/contacts/" + request["id"], ui="v3")))])
    if gate["debrief"]:
        rows.append([InlineKeyboardButton(
            text.get("debrief_door", lang),
            web_app=WebAppInfo(url=webapp_url("/debrief/" + request["id"], ui="v3")))])
    if gate["home"]:
        rows.append([InlineKeyboardButton(
            text.get("btn_hub", lang), web_app=WebAppInfo(url=webapp_url("/me", ui="v3")))])
    return body, InlineKeyboardMarkup(rows)


def _app_doors(request, lang):
    """Mini app doors under a typed reply (Q3): Open request always, Offers and Viewings by the shared door rule."""
    rows = [[InlineKeyboardButton(text.get("btn_open_request", lang),
                                  web_app=WebAppInfo(url=webapp_url("/me", ui="v3")))]]
    if renter_hub.doors(request)["offers"]:
        rid = request["id"]
        rows.append([InlineKeyboardButton(text.get("btn_offers", lang),
                                          web_app=WebAppInfo(url=webapp_url("/offers/" + rid, ui="v3")))])
        rows.append([InlineKeyboardButton(text.get("btn_schedule", lang),
                                          web_app=WebAppInfo(url=webapp_url("/schedule/" + rid, ui="v3")))])
    return rows


def _limit_slots(kind, uid, now):
    return {"date": rules.limit_7d_until(uid, now)} if kind == "limit_7d" else {}


def _until(request):
    """The request's last day, dd/mm in Vietnam time (RENTERCOPY 07/12, A12)."""
    stamp = (request or {}).get("expires_at")
    if not stamp:
        return "—"
    from zoneinfo import ZoneInfo
    return dt.datetime.fromtimestamp(float(stamp), ZoneInfo("Asia/Ho_Chi_Minh")).strftime("%d/%m")


def _saved_view(request_id, lang):
    """RENTERMSG2 (Khanh 02/12): saved + the request in one line + area price + what happens next + Edit is the mini app."""
    from db.core import _now
    from renter import renter_stock
    request = renter.get_request(request_id) or {}
    need = renter_stock.need_line(request, lang) if request else ""
    body = (text.get("saved", lang) + ("\n🏠 " + html.escape(need, quote=False) if need else "")
            + "\n" + _price_line_nl(request.get("parsed_fields"), lang)
            + "\n" + text.get("saved_next", lang, until=_until(request)) + "\n" + text.get("saved_edit_hint", lang)
            + "\n\n" + text.get("request_code", lang, code=request_id.split(":", 1)[-1]))
    rows = [[InlineKeyboardButton(text.get("btn_view_edit_request", lang),
                                  web_app=WebAppInfo(url=webapp_url("/request/" + request_id, ui="v3")))]]
    # Compare offers only once the request has an offer: the mini app hub's rule (renter_hub: doors offers + count).
    if request and renter_hub.doors(request)["offers"] and renter_offers.offer_stats(request, _now())["count"]:
        rows.append([InlineKeyboardButton(text.get("btn_offers", lang),
                                          web_app=WebAppInfo(url=webapp_url("/offers/" + request_id, ui="v3")))])
    rows.append([_button("btn_close", lang, "rb:close:" + request_id)])   # RENTERCLOSE: the same close road as /me
    return body, InlineKeyboardMarkup(rows)


_KEEP = {"k": "keep", "d": "drop"}


def keep_ask_content(request_id, lang):
    """S12 question after a request ended: exactly two callback buttons, keep first, drop second."""
    tail = _rid_tail(request_id)
    return text.get("keep_ask", lang), InlineKeyboardMarkup([[
        InlineKeyboardButton(text.get("keep_yes", lang), callback_data=f"rb:kp:{tail}:k"),
        InlineKeyboardButton(text.get("keep_no", lang), callback_data=f"rb:kp:{tail}:d")]])


def keep_answered_content(choice, lang):
    """The question once answered: same words, the chosen answer, no buttons."""
    return text.get("keep_ask", lang) + "\n✓ " + text.get("keep_yes" if choice == "keep" else "keep_no", lang), None


def kept_block(block):
    """Read-only /my block of one ended request: title, then one line per home (rented homes say so)."""
    lang = block["lang"]
    lines = [html.escape(home["title"]) + ((" · " + text.get("keep_gone", lang)) if home["gone"] else "")
             for home in block["homes"]]
    return "<b>" + text.get("keep_title", lang) + "</b>\n" + "\n".join("• " + line for line in lines)


_DV = {"l": "liked", "d": "disliked", "m": "may_close", "n": "not_viewed"}
_DT = {"a": "as_photos", "b": "bright", "q": "quiet", "h": "broker_helpful",
       "n": "noisy", "d": "damp", "o": "overpriced"}
_DR = {"m": "broker_moved", "a": "already_rented", "b": "renter_busy", "o": "other"}


def _rid_tail(request_id):
    return request_id[3:] if request_id.startswith("rr:") else request_id


def _debrief_page(uid, request_id, now):
    return renter_debrief.page(uid, request_id, now.timestamp() if hasattr(now, "timestamp") else now)


def _debrief_home_title(uid, request_id, home_key, now):
    state = _debrief_page(uid, request_id, now) or {}
    return next((home["title"] for view in state.get("viewings", ()) for home in view["homes"]
                 if home["key"] == home_key), "")


def debrief_ask_content(uid, request_id, viewing_id, lang, now, *, prefix="", details_home=None):
    """Render the first unanswered home of one viewing for Telegram."""
    state = _debrief_page(uid, request_id, now)
    if not state:
        return None
    preferred = next((item for item in state["viewings"] if item["key"] == viewing_id), None)
    ordered = ([preferred] if preferred else []) + [item for item in state["viewings"] if item is not preferred]
    view = next((item for item in ordered if any(not home.get("verdict") for home in item["homes"])), None)
    if not view:
        view = preferred
    if not view:
        return None
    home = next((item for item in view["homes"] if not item.get("verdict")), None)
    if not home:
        if details_home:
            return None
        if view.get("closed"):
            return text.get("debrief_thanks", lang), None
        answered = next((item for item in reversed(view["homes"]) if item.get("verdict")), None)
        if not answered:
            return text.get("debrief_thanks", lang), None
        tail = _rid_tail(request_id)
        return text.get("debrief_thanks", lang), InlineKeyboardMarkup([[
            InlineKeyboardButton(text.get("debrief_finish", lang),
                                 callback_data=f"rb:dx:{tail}:{answered['key']}")]])
    at = text.stamp_text(dt.datetime.fromtimestamp(float(view["slot_at"]), dt.timezone(dt.timedelta(hours=7))), lang)
    body = text.get("debrief_ask", lang, at=at, broker=view["broker_name"])
    body += "\n\n🏠 " + html.escape(home["title"]) + " · " + html.escape(home["price_text"])
    if home.get("status") in ("available", "rented"):  # same label as the web (renter_debrief.home_status)
        body += " · " + text.get("debrief_status_" + home["status"], lang)
    tail = _rid_tail(request_id)
    rows = [[InlineKeyboardButton(text.get("debrief_verdict_liked", lang), callback_data=f"rb:dv:{tail}:{home['key']}:l"),
             InlineKeyboardButton(text.get("debrief_verdict_disliked", lang), callback_data=f"rb:dv:{tail}:{home['key']}:d")],
            [InlineKeyboardButton(text.get("debrief_verdict_may_close", lang), callback_data=f"rb:dv:{tail}:{home['key']}:m"),
             InlineKeyboardButton(text.get("debrief_verdict_not_viewed", lang), callback_data=f"rb:dv:{tail}:{home['key']}:n")]]
    if details_home:
        rows.append([InlineKeyboardButton(text.get("debrief_add_details", lang),
                                          callback_data=f"rb:do:{tail}:{details_home}")])
    return ((prefix + "\n\n") if prefix else "") + body, InlineKeyboardMarkup(rows)


def debrief_done_content(uid, request, lang, now, *, thanks=False, allow_stop=True):
    """Render the shared completion card for a tapped Done or an automatic outbox notice."""
    result = renter_debrief.completion(uid, request["id"], now.timestamp() if hasattr(now, "timestamp") else now)
    if not result:
        return None
    tail = _rid_tail(request["id"])
    kind, state = result["kind"], result["state"]
    if kind == "summary":
        lines = [item["text"] for item in state.get("summary") or []]
        body = text.get("debrief_done", lang) + (("\n" + "\n".join(lines)) if lines else "")
        rows = [[InlineKeyboardButton(text.get("debrief_more", lang),
                                      web_app=WebAppInfo(url=webapp_url("/offers/" + request["id"], ui="v3")))]]
    else:
        body = (text.get("near_invite_prompt", lang, n=state.get("near_count", 0), pct=20)
                if kind == "none_liked_near" else text.get("debrief_" + kind, lang))
        rows = []
        if kind == "none_liked_more":
            rows.append([InlineKeyboardButton(text.get("debrief_find_more", lang), callback_data=f"rb:mo:{tail}")])
        elif kind == "none_liked_near":
            rows.append([InlineKeyboardButton(text.get("btn_near_invite", lang), callback_data=f"rb:nm:{tail}")])
        rows.append([InlineKeyboardButton(text.get("debrief_edit_request", lang),
                                          web_app=WebAppInfo(url=webapp_url("/request/" + request["id"], ui="v3")))])
    if allow_stop or kind != "summary":
        rows.append([InlineKeyboardButton(text.get("debrief_stop", lang), callback_data=f"rb:ds:{tail}")])
    if thanks:
        body = text.get("debrief_thanks", lang) + "\n" + body
    return body, InlineKeyboardMarkup(rows)


def review_ask_content(uid, request_id, viewing_id, lang, now):
    """B8: the 1-5 star question for the broker of one viewing, or None when it is not due (broker_review.due)."""
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    if not viewing_id or not broker_review.is_due(viewing_id, stamp):
        return None
    info = broker_review.info(viewing_id)
    if not info or info["request_id"] != request_id:
        return None
    at = text.stamp_text(dt.datetime.fromtimestamp(float(info["slot_at"]), dt.timezone(dt.timedelta(hours=7))), lang)
    tail = _rid_tail(request_id)
    base = f"rb:rv:{tail}:{viewing_id}:"
    rows = [[InlineKeyboardButton(f"{n}★", callback_data=base + str(n)) for n in range(1, 6)],
            [InlineKeyboardButton(text.get("review_skip", lang), callback_data=base + "s")]]
    return text.get("review_ask", lang, broker=info["broker_name"], at=at), InlineKeyboardMarkup(rows)


def review_chip_content(uid, request_id, viewing_id, lang):
    """B8 step 2: the eight optional chips (a tap switches one on or off) and [Send]."""
    saved = broker_review.get(uid, request_id, viewing_id)
    if not saved or saved["stars"] is None:
        return None
    tail = _rid_tail(request_id)
    labels = []
    for index, code in enumerate(broker_review.REVIEW_TAGS):
        label = text.get("review_tag_" + code, lang)
        labels.append(InlineKeyboardButton(("✓ " if code in saved["tags"] else "") + label,
                                           callback_data=f"rb:rt:{tail}:{viewing_id}:{index}"))
    rows = [labels[index:index + 2] for index in range(0, len(labels), 2)]
    rows.append([InlineKeyboardButton(text.get("review_send", lang), callback_data=f"rb:rx:{tail}:{viewing_id}")])
    return text.get("review_optional", lang), InlineKeyboardMarkup(rows)


def _debrief_optional(uid, request_id, home_key, lang):
    saved = renter_debrief.answer(uid, request_id, home_key)
    if not saved:
        return None
    verdict = saved["verdict"]
    body = text.get("debrief_optional", lang, verdict=text.get("debrief_verdict_" + verdict, lang))
    tail = _rid_tail(request_id)
    rows = []
    items = list(_DT.items())
    for index in range(0, len(items), 2):
        row = []
        for code, tag in items[index:index + 2]:
            label = text.get("debrief_tag_" + tag, lang)
            if tag in saved["tags"]:
                label = "✓ " + label
            row.append(InlineKeyboardButton(label, callback_data=f"rb:dt:{tail}:{home_key}:{code}"))
        rows.append(row)
    action = (InlineKeyboardButton(text.get("debrief_finish", lang),
                                   callback_data=f"rb:dx:{tail}:{home_key}")
              if saved["last"] else
              InlineKeyboardButton(text.get("debrief_next", lang),
                                   callback_data=f"rb:dn:{tail}:{saved['viewing_id']}"))
    rows.append([InlineKeyboardButton(text.get("debrief_note", lang),
                                      callback_data=f"rb:dm:{tail}:{home_key}"),
                 action])
    return body, InlineKeyboardMarkup(rows)


_FP = renter_followup.CODES["progress"]
_FM = renter_followup.CODES["move_in"]
_FC = renter_followup.CODES["close"]
_FV = renter_followup.CODES["moved"]


def _followup_action(uid, request_id, home_key, lang):
    saved = renter_debrief.answer(uid, request_id, home_key)
    if not saved:
        return []
    tail = _rid_tail(request_id)
    action = (InlineKeyboardButton(text.get("debrief_finish", lang),
                                   callback_data=f"rb:dx:{tail}:{home_key}")
              if saved["last"] else
              InlineKeyboardButton(text.get("debrief_next", lang),
                                   callback_data=f"rb:dn:{tail}:{saved['viewing_id']}"))
    return [InlineKeyboardButton(text.get("debrief_note", lang),
                                 callback_data=f"rb:dm:{tail}:{home_key}"), action]


def _followup_title(listing_id, lang):
    listing = get_listing(listing_id) or {}
    return renter_offers.safe_title(listing.get("parsed") or {}, lang)


def followup_content(uid, request_id, home_key, lang, stage, *, source="t1", debrief=True):
    """Render one S9B step; all transition and persistence rules stay in renter_followup."""
    context = renter_followup.home_context(uid, request_id, home_key)
    if not context:
        return None
    title = _followup_title(context["listing_id"], lang)
    tail = _rid_tail(request_id)
    seen = renter_followup.seen_count(request_id, context["listing_id"])
    rows = []
    if stage == "progress":
        body = text.get("followup_progress_ask" if source == "t1" else "followup_remind_ask",
                        lang, home=html.escape(title))
        choices = (("d", "deposited"), ("n", "negotiating"),
                   (("t", "thinking") if source == "t1" else ("x", "dropped")))
        source_code = "1" if source == "t1" else "4"
        rows = [[InlineKeyboardButton(text.get("answer_deposited_signed" if value == "deposited" else "followup_" + value, lang),
                                      callback_data=f"rb:fp:{tail}:{home_key}:{code}:{seen}:{source_code}")]
                for code, value in choices]
    elif stage == "move_in":
        body = text.get("followup_movein_ask", lang)
        rows = [[InlineKeyboardButton(text.get("followup_movein_" + value, lang),
                                      callback_data=f"rb:fm:{tail}:{home_key}:{code}:{seen}")]
                for code, value in (("w", "this_week"), ("x", "next_week"),
                                    ("m", "this_month"), ("u", "unsure"))]
    elif stage == "close":
        body = text.get("followup_close_ask", lang, home=html.escape(title))
        rows = [[InlineKeyboardButton(text.get("followup_close_" + value, lang),
                                      callback_data=f"rb:fc:{tail}:{home_key}:{code}:{seen}")]
                for code, value in (("y", "yes"), ("n", "no"))]
    elif stage == "moved":
        body = text.get("followup_moved_ask", lang, home=html.escape(title))
        rows = [[InlineKeyboardButton(text.get("followup_moved_" + value, lang),
                                      callback_data=f"rb:fv:{tail}:{home_key}:{code}:{seen}")]
                for code, value in (("y", "yes"), ("n", "not_yet"), ("f", "fell_through"))]
    else:
        body = text.get("debrief_thanks" if debrief else "deal_check_thanks", lang)
    if debrief:
        action = _followup_action(uid, request_id, home_key, lang)
        if action:
            rows.append(action)
    return body, InlineKeyboardMarkup(rows) if rows else None


def _debrief_reasons(request_id, home_key, lang):
    tail = _rid_tail(request_id)
    rows = [[InlineKeyboardButton(text.get("debrief_reason_" + reason, lang),
                                  callback_data=f"rb:dr:{tail}:{home_key}:{code}")]
            for code, reason in _DR.items()]
    return text.get("debrief_why", lang), InlineKeyboardMarkup(rows)


_DRAFT_ACTIONS = ("rb:lang:", "rb:mode:", "rb:bud:", "rb:bed:", "rb:area:", "rb:nr:", "rb:mi:", "rb:fr:", "rb:ok:", "rb:edit:", "rb:no:", "rb:back:", "rb:sp:")
# PRODFIX 19/11 viec 6: renter id -> (chat id, message id) of the last bubble that carries the draft buttons, so a
# cancelled draft can drop them. In memory only: after a restart an old bubble keeps its buttons (they answer stale).
_DRAFT_BUBBLE = {}


def _is_draft_markup(markup):
    rows = getattr(markup, "inline_keyboard", None) or ()
    return any(str(getattr(button, "callback_data", "") or "").startswith(_DRAFT_ACTIONS)
               for row in rows for button in row)


async def _retire_older_bubble(bot, uid, chat_id, message_id):
    """UXFIX 21/11: a new draft card replaces the one before it; the old card loses its buttons (they would only answer stale)."""
    old = _DRAFT_BUBBLE.get(uid)
    if not old or old == (chat_id, message_id) or bot is None:
        return
    try:
        await bot.edit_message_reply_markup(chat_id=old[0], message_id=old[1], reply_markup=None)
    except Exception:
        pass


def _remember_bubble(uid, chat_id, message_id):
    if uid is None or chat_id is None or message_id is None:
        return
    _DRAFT_BUBBLE[uid] = (chat_id, message_id)
    if len(_DRAFT_BUBBLE) > 5000:
        _DRAFT_BUBBLE.pop(next(iter(_DRAFT_BUBBLE)), None)


async def _drop_draft_keyboard(context, uid):
    """Remove the buttons of the cancelled draft's bubble; any Telegram error (gone, too old, not modified) is ignored."""
    where = _DRAFT_BUBBLE.pop(uid, None)
    bot = getattr(context, "bot", None)
    if not where or bot is None:
        return
    try:
        await bot.edit_message_reply_markup(chat_id=where[0], message_id=where[1], reply_markup=None)
    except Exception:
        pass


async def _reply(update, body, markup=None):
    sent = await update.effective_message.reply_text(body, reply_markup=markup, parse_mode="HTML")
    if markup is not None and _is_draft_markup(markup):
        uid = getattr(getattr(update, "effective_user", None), "id", None)
        chat_id = getattr(getattr(update, "effective_chat", None), "id", None)
        message_id = getattr(sent, "message_id", None)
        get_bot = getattr(update.effective_message, "get_bot", None)
        await _retire_older_bubble(get_bot() if callable(get_bot) else None, uid, chat_id, message_id)
        _remember_bubble(uid, chat_id, message_id)
    return sent


async def _edit(query, body, markup=None):
    sent = await query.edit_message_text(body, reply_markup=markup, parse_mode="HTML")
    if markup is not None and _is_draft_markup(markup):
        message = getattr(query, "message", None)
        _remember_bubble(getattr(getattr(query, "from_user", None), "id", None),
                         getattr(getattr(message, "chat", None), "id", None), getattr(message, "message_id", None))
    return sent


_JUNK_SEEN = {}          # RENTERFIX1 K5: renter id -> times of unreadable texts that got the mode menu
JUNK_WINDOW_S = 6 * 3600


def _junk_count(uid, now_ts):
    """Record one unreadable text from this renter and return how many there were inside the window."""
    seen = [t for t in _JUNK_SEEN.get(uid, ()) if now_ts - t < JUNK_WINDOW_S] + [now_ts]
    _JUNK_SEEN[uid] = seen
    if len(_JUNK_SEEN) > 5000:
        for key in [k for k, v in _JUNK_SEEN.items() if not v or now_ts - v[-1] >= JUNK_WINDOW_S]:
            _JUNK_SEEN.pop(key, None)
    return len(seen)


def _request_like(raw):
    """RENTERFIX5 K3: the text names a home or carries a number, so it was meant as a rental request."""
    value = str(raw or "")
    return bool(demand_ai.has_home_word(value) or re.search(r"\d", value)) and len(value.strip()) >= 8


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
            if isinstance(item, int) and not isinstance(item, bool):
                item = client_rules.bedroom_choice_from_count(item)    # BEDS4: 6 bedrooms = "6+" (Khanh 09/12)
            if item not in normal:
                normal.append(item)
        result["accepted_bedrooms"] = client_rules.normalize_bedroom_choices(normal)
    return result


async def _read_demand_typing(update, raw, now):
    """The AI read of a renter text, with "typing" shown until it returns (no new text)."""
    async with typing_keeper.typing_while(getattr(update, "effective_chat", None)):
        return await asyncio.to_thread(demand_ai.read_demand_ex, raw, now)


async def _consume_free(update, raw, draft):
    """RBOTFREE 14/12: the text typed at the last question goes through the RFREE judge (rules, then the AI reading),
    exactly like the mini app's "Anything else?" box; a refusal asks again (the skip button stays)."""
    uid, now = update.effective_user.id, vntime.now()  # ui-timer
    lang = draft["language"]
    cleaned = rules.free_text.clean(raw)
    if not cleaned:
        return await _reply(update, *_step_view(draft))
    verdict = rules.free_text_verdict(cleaned, uid, lang)
    if verdict.get("error"):
        return await _reply(update, *_step_view(draft, verdict["error"]["text"]))
    parsed = rules.free_text.apply(dict(draft.get("parsed_fields") or {}), cleaned, verdict)
    parsed[rules.FREE_ASKED_KEY] = True
    current = _save(uid, draft["token"], _next_draft_step(parsed, draft["original_text"], uid), parsed,
                    draft["original_text"], lang, now)
    return await _reply(update, *_step_view(current, verdict.get("notice") or ""))


async def _consume_text(update, raw, draft, forced_lang=None):
    uid, now = update.effective_user.id, vntime.now()  # ui-timer
    if draft and draft.get("step") == "free":
        return await _consume_free(update, raw, draft)
    if draft and draft.get("step") == "kho_contact_text":
        lang = draft["language"]
        parsed = dict(draft.get("parsed_fields") or {})
        channel = parsed.get("kho_channel")
        cleaned = rules.clean_contact(channel, raw)
        if not cleaned:
            return await _reply(update, text.get("kho_a1_contact_bad", lang), InlineKeyboardMarkup([[
                _button("btn_change_channel", lang, f"rb:kx:{draft['token']}:ch")]]))
        parsed["kho_contact"] = cleaned
        current = _save(uid, draft["token"], "confirm", parsed, draft["original_text"], lang, now)
        return await _reply(update, *_step_view(current))
    if draft and draft.get("step") == "area" and (draft.get("parsed_fields") or {}).get("near_pending"):
        lang = draft["language"]        # RENTMAP 08/12: a number typed after a pin is its radius (0.5-10 km)
        try:
            km = near_geo.parse_radius_km(raw)
        except ValueError:
            return await _reply(update, text.get("near_radius_error", lang), _radius_markup(draft["token"], lang))
        if km is not None:
            return await _apply_near(update, draft, km)
    # SEC2 R3: typed phone numbers never reach the reader, the AI or storage; one notice a day.
    typed_raw = raw
    raw, phone_removed, bare_run = offtopic.strip_phones(raw)
    if phone_removed and offtopic.phone_notice_due(renter.get_phone_notice(uid), now.timestamp()):
        renter.set_phone_notice(uid, now.timestamp())
        await _reply(update, offtopic_text.get("phone_typed", forced_lang or rules.detect_language(raw) or _lang(
            update, draft=draft, request=renter.get_active_request(uid))))
    # SEC2: off-topic / others'-data messages get one fixed sentence, before any AI call or state change.
    kind = offtopic.classify(raw)
    if kind is not None:
        lang = forced_lang or rules.detect_language(raw) or _lang(
            update, draft=draft, request=renter.get_active_request(uid))
        # SEC6 4.2: a data request next to a real demand gets the refusal, and the demand is read without it
        rest = offtopic.without_data_request(raw) if kind == "others_data" else ""
        if not (rest and rest != raw and offtopic.has_demand(rest)):
            return await _reply(update, offtopic_text.get(kind, lang))
        await _reply(update, offtopic_text.get(kind, lang))
        raw = typed_raw = rest
    gate = rules.start_gate(uid, now)
    if gate == "already_open":
        renter.delete_draft(uid)
        request = renter.get_active_request(uid)
        lang = _lang(update, request=request)
        if os.environ.get("ANTHROPIC_API_KEY", "").strip() and raw.strip():
            from ai import ai_budget
            with ai_budget.acting_as(uid, "renter", lang=lang):
                answer = await _read_demand_typing(update, raw, now)
            if answer["off_topic"] and not demand_ai.has_home_word(raw) and not rules.read_anything(_normalise_read(answer["parsed"])):
                return await _reply(update, offtopic_text.get("offtopic", lang))      # SEC4 2
        if not rules.read_anything(rules.read_request(raw, now)["parsed"]):
            return await _reply(update, text.get("cannot_answer", lang),
                                InlineKeyboardMarkup(_app_doors(request, lang)))
        from renter import renter_stock
        body = text.get("open_need_first", lang, summary=renter_stock.need_line(request, lang) or "—")
        markup = InlineKeyboardMarkup([[_button("btn_close", lang, "rb:close:" + request["id"])]]
                                      + _app_doors(request, lang))
        return await _reply(update, body, markup)
    if gate == "limit_7d":
        renter.delete_draft(uid)
        return await _reply(update, text.get("limit_7d", _lang(update, draft=draft),
                                             date=rules.limit_7d_until(uid, now)))
    lang = forced_lang or rules.detect_language(raw) or _lang(update, draft=draft)
    # PRODFIX 19/11 viec 3 (RB-05): a draft still on the "lang" step carries the placeholder "en" saved by /start,
    # not a language the renter chose; it never counts as known, so junk text asks the language like /start does.
    chosen = draft.get("language") if draft and draft.get("step") != "lang" else None
    known = forced_lang or rules.detect_language(raw) or chosen or rules.language_from_code(
        getattr(update.effective_user, "language_code", None))
    unsupported = rules.unsupported_language_notice(raw)  # LANGFIX: say it once per message, then English
    if unsupported:
        await _reply(update, unsupported)
    token = _token()
    clean = rules.redact_phones(raw)
    if not known:
        current = _save(uid, token, "lang", {}, clean, "en", now)
        body, markup = _step_view(current)
        return await _reply(update, body, markup)
    parsed = dict(draft["parsed_fields"]) if draft else {}
    pending = draft.get("step") if draft else None
    short = rules.answer_typed(parsed, pending, typed_raw) if pending else None
    notice = ""
    budget_check = False
    ruifix14_check = False
    ai_off_topic = False
    if short is not None:
        merged = short
        read_something = True
    else:
        if os.environ.get("ANTHROPIC_API_KEY", "").strip() and raw.strip():
            # SEC3a: the 10-a-day cap and its one-a-day notice live in ai_budget; a blocked call falls back inside
            from ai import ai_budget
            with ai_budget.acting_as(uid, "renter", lang=lang):
                answer = await _read_demand_typing(update, raw, now)
            incoming, ai_off_topic = answer["parsed"], answer["off_topic"]
            clean = rules.redact_phones(raw)
        else:
            incoming = rules.read_request(raw, now)["parsed"]
        incoming = _normalise_read(incoming)
        # RUIFIX14: a yuan budget, or a bare number typed at the budget step outside 1-200, is never saved;
        # outside the budget step a bare number (no money unit) is never a budget, even when the AI read one.
        stripped = typed_raw.strip()
        yuan_budget = offtopic.has_cny_money(raw)
        bare_budget_miss = pending == "budget" and bool(re.fullmatch(r"\d+(?:[.,]\d+)?", stripped))
        if yuan_budget or bare_budget_miss:
            incoming.pop("max_price", None)
            ruifix14_check = True
        elif (pending != "budget" and not offtopic.budget_amounts(raw)
              and not re.search(r"usd|\$|₫|vnd|đ|dollar", raw, re.I)
              and re.fullmatch(r"\d+(?:[.,]\d+)?(?:\s+[^\W\d_]+)?", stripped)):
            incoming.pop("max_price", None)
        read_something = rules.read_anything(incoming)
        if ai_off_topic and not read_something and not demand_ai.has_home_word(raw):
            # SEC4 2: the same AI call said it is not about renting: fixed sentence, nothing changes
            return await _reply(update, offtopic_text.get("offtopic", lang))
        merged = dict(parsed)
        if read_something:
            merged.update(incoming)
        # SEC2: a budget outside 1-200 million is never saved; ask again with the buttons.
        if bare_run and not any(1_000_000 <= n <= 200_000_000 for n in offtopic.budget_amounts(raw)):
            incoming.pop("max_price", None)     # a bare 9-digit run is never a budget, even if the AI read one
        price = incoming.get("max_price")
        valid_price = isinstance(price, (int, float)) and 1_000_000 <= price <= 200_000_000
        if not valid_price and (bare_run or any(not 1_000_000 <= n <= 200_000_000
                                                  for n in offtopic.budget_amounts(raw))):
            if parsed.get("max_price") is not None:
                merged["max_price"] = parsed["max_price"]
            else:
                merged.pop("max_price", None)
            budget_check = True
        if ruifix14_check:
            budget_check = True
    if budget_check:
        step = "budget"
        notice = offtopic_text.get("budget_check", lang) + (("\n\n" + notice) if notice else "")
    elif not read_something:
        step = pending if pending in rules.STEPS + ("move_in",) else "mode"
        if step == "mode":
            # RENTERFIX1 K5: junk text. First time: one line that says what this bot does, plus the menu.
            # Again: the fixed off-topic sentence (same rule as every other off-topic text), no menu.
            if _request_like(raw):
                # RENTERFIX5 K3: a real-looking request nothing could read (no AI, cap reached, language the
                # reader misses): say so every time and keep the menu; it never counts as junk.
                notice = text.get("unread_request", lang)
            elif _junk_count(uid, now.timestamp()) > 1:
                return await _reply(update, offtopic_text.get("offtopic", lang))
            else:
                notice = text.get("junk_redirect", lang)
    else:
        step = _next_draft_step(merged, clean, uid)
    current = _save(uid, token, step, merged, clean, lang, now)
    body, markup = _step_view(current, notice)
    return await _reply(update, body, markup)


KHO_START_RE = re.compile(r"^k_[0-9a-f]{12}$")
KHO_REQUEST_ID_RE = re.compile(r"^rr:[0-9a-f]{6,32}$")


def _home_line(entry, lang):
    """One home in a /start k_<code> reply: '2-bed · Sơn Trà · 25M ₫/month' (rent via the /s/ page's SLANG2 rules)."""
    from webapp import share_text
    beds = entry.get("bedrooms")
    try:
        if beds is not None and float(beds) == int(float(beds)):
            beds = int(float(beds))  # the stock row stores 2.0; the reader should see 2
    except (TypeError, ValueError):
        pass
    price = None
    number, unit = share_text.money(entry.get("price_vnd"), lang, "rent")
    if number:
        month = share_text.text(lang, "unit_month")
        month = month.replace(" ", "") if lang in share_text.GLUED_RENT else f" {month}"
        price = share_text.rent_cluster(number, unit, lang) + month
    parts = [text.get("market_studio", lang) if entry.get("property_type") == "studio" or beds == 0
             else (text.get("market_beds", lang, n=beds) if beds is not None else None),
             entry.get("district"), price]
    return " · ".join(str(item) for item in parts if item)


async def _start_from_home(update, context, code):
    """KHO K3b: /start k_<code> from the public /kho page. Returns False when the code does not name a live home."""
    from db import public_stock
    from renter import renter_stock
    uid, now = update.effective_user.id, vntime.now()  # ui-timer
    entry = public_stock.entry_from_start_code(code) if renter_stock.stock_enabled() else None   # KHOINVITE switch
    active = renter.get_active_request(uid)
    lang = _lang(update, request=active)
    if entry is None:
        await _reply(update, text.get("khostart_gone", lang))
        return False
    home = _home_line(entry, lang)
    if active:
        renter.delete_draft(uid)
        markup = InlineKeyboardMarkup([
            [_button("khostart_btn_attach", lang, f"rb:kp:{code}")],
            [_button("khostart_btn_new", lang, f"rb:kn:{code}")]])
        await _reply(update, text.get("khostart_has_request", lang, home=home), markup)
        return True
    await _kho_draft(update, uid, entry, lang, now, home)
    return True


async def _kho_draft(update, uid, entry, lang, now, home, close_old=None):
    parsed = rules.draft_fields_from_home(entry)
    if close_old:
        parsed["kho_close_old"] = close_old       # UX bot khach dot 1 (1.1): closed only when the draft is confirmed
    parsed["kho_username"] = getattr(update.effective_user, "username", None)
    same = renter.get_draft(uid, now.timestamp())
    # a second tap on the same button re-shows the same untouched draft: its Post button keeps working
    keep = same["token"] if same and same["parsed_fields"] == parsed and not same.get("original_text") else _token()
    current = _save(uid, keep, _next_draft_step(parsed, "", uid), parsed, "", lang, now)
    renter.set_draft_kho_entry(uid, str(entry["id"]))      # KHOREVIEW2 L3 (the request is linked when it is posted)
    send_kind = "kho_a1_btn_send" if parsed.get("kho_attach") else "btn_post"
    body, markup = _step_view(current, text.get("khostart_intro", lang, home=home, send=text.get(send_kind, lang)))
    await _reply(update, body, markup)


def _mhand_homes(handoff, lang):
    from renter import renter_mhand
    return "\n".join("• " + _home_line(renter_mhand.home_entry(lid), lang) for lid in handoff["listing_ids"])


async def _start_from_broker_page(update, code):
    """BROKERKHO-SHORTLIST (04/12): /start m_<code> = homes saved on a broker's page /m/<name>. An open request: ask before
    attaching (one open request per renter, nothing changes without a tap). None: a draft filled from the first home; the
    saved homes join the shortlist of the request it makes. Returns False when the code is bad or gone (reply sent)."""
    from renter import renter_mhand
    uid, now = update.effective_user.id, vntime.now()  # ui-timer
    match = renter_mhand.START_RE.match(code)
    handoff = renter_mhand.read(match.group(1), now.timestamp()) if match else None
    active = renter.get_active_request(uid)
    lang = _lang(update, request=active)
    if handoff is None:
        await _reply(update, text.get("mhand_gone", lang))
        return False
    slots = {"n": len(handoff["listing_ids"]), "broker": renter_mhand.broker_name(handoff["broker_id"]),
             "homes": _mhand_homes(handoff, lang)}
    if active:
        renter.delete_draft(uid)
        markup = InlineKeyboardMarkup([[_button("mhand_btn_attach", lang, f"rb:mp:{match.group(1)}")]])
        await _reply(update, text.get("mhand_has_request", lang, **slots), markup)
        return True
    parsed = rules.draft_fields_from_home(renter_mhand.home_entry(handoff["listing_ids"][0]))
    parsed.pop(rules.KHO_HOME_KEY, None)          # not a kho viewing ask: the normal post flow, then the shortlist
    parsed[renter_mhand.DRAFT_KEY] = match.group(1)
    current = _save(uid, _token(), _next_draft_step(parsed, "", uid), parsed, "", lang, now)
    body, markup = _step_view(current, text.get("mhand_intro", lang, send=text.get("btn_post", lang), **slots))
    await _reply(update, body, markup)
    return True


async def _mhand_attach_callback(query, code, uid, now, lang):
    from renter import renter_mhand
    handoff = renter_mhand.read(code, now.timestamp())
    active = renter.get_active_request(uid)
    if handoff is None or not active:
        return await _stale(query, lang)
    await query.answer()
    renter_mhand.attach(active["id"], handoff, now)
    return await _edit(query, text.get("mhand_attached", lang, n=len(handoff["listing_ids"])))


async def on_start(update, context):
    if not _private(update):
        return
    uid, now = update.effective_user.id, vntime.now()  # ui-timer
    _end_note_wait(context, uid=uid)  # RUIFIX9 + RUIFIX11
    try:      # WEBNOTIFY 12/12: a private /start = the bot may write to this user (db.share_guest.chat_started)
        from db import share_notify
        share_notify.record_start(uid)
    except Exception:  # noqa: BLE001 - the record is a courtesy; /start itself must answer
        __import__("logging").getLogger(__name__).warning("renter /start not recorded", exc_info=True)
    args = getattr(context, "args", None) or []
    if args and str(args[0]).startswith("b_"):
        from renter import feat_share_notify      # WEBNOTIFY 12/12: «Nhận báo qua Telegram» of a web booking
        if await feat_share_notify.start_from_booking(update, str(args[0]), _reply, _lang(update)):
            return
    if args and str(args[0]).startswith("m_"):
        if await _start_from_broker_page(update, str(args[0])):
            return
    if args and str(args[0]).startswith("k_"):
        code = str(args[0])
        if KHO_START_RE.match(code):
            if await _start_from_home(update, context, code):
                return
        else:
            await _reply(update, text.get("khostart_gone", _lang(update)))
    active = renter.get_active_request(uid)
    if active:
        dropped = _pending_draft(renter.get_draft(uid, now.timestamp()))
        renter.delete_draft(uid)
        alang = _lang(update, request=active)
        body, markup = _open_view(active, alang)
        if dropped:      # UX bot khach dot 1 (1.4): say the unfinished draft was dropped
            body = text.get("draft_dropped", alang) + "\n\n" + body
        return await _reply(update, body, markup)
    pending = _pending_draft(renter.get_draft(uid, now.timestamp()))
    if pending:
        return await _reply(update, *_draft_pending_view(update, pending))   # PRODFIX 19/11 viec 7 (K6)
    # TGFIX 07/12: a language the renter picked (button on the greeting -> empty draft; or a request) is kept across
    # /start; Telegram's language_code only decides for someone who never picked one.
    old = renter.get_draft(uid, now.timestamp())
    kept = old.get("language") if old and old.get("step") != "lang" else None
    lang = ((kept if kept in rules.LANGS else None) or rules.known_language(uid)
            or rules.language_from_code(getattr(update.effective_user, "language_code", None)))
    step = "mode" if lang else "lang"
    current = _save(uid, _token(), step, {}, "", lang or "en", now)
    if step == "mode":
        # RENTERFIX5 T1: nothing to finalise yet at /start; the note stays on the confirm step
        return await _reply(update, text.get("greeting", lang), _mode_markup(current["token"], lang))
    body, markup = _step_view(current)
    return await _reply(update, body, markup)


def _pending_draft(draft):
    """PRODFIX 19/11 viec 7: a draft the renter already put something into (text or answers); an empty draft left
    by /start is not worth a notice."""
    if draft and (draft.get("parsed_fields") or draft.get("original_text")):
        return draft
    return None


def _draft_pending_view(update, draft):
    lang = draft["language"] if draft.get("step") != "lang" else _lang(update)
    token = draft["token"]
    return text.get("draft_pending", lang), InlineKeyboardMarkup([[
        _button("btn_draft_continue", lang, f"rb:df:{token}:go"),
        _button("btn_draft_discard", lang, f"rb:df:{token}:x")]])


async def on_my(update, context):
    if not _private(update):
        return
    _end_note_wait(context, uid=update.effective_user.id)  # RUIFIX9 + RUIFIX11
    requests = renter.list_active_requests(update.effective_user.id)
    kept = renter_kept.my_blocks(update.effective_user.id, vntime.now().timestamp())  # ui-timer
    logs = renter_hub.contact_logs(update.effective_user.id, vntime.now().timestamp())  # ui-timer
    lang = _lang(update, request=requests[0] if requests else None)
    sent = None
    pending = _pending_draft(renter.get_draft(update.effective_user.id, vntime.now().timestamp()))  # ui-timer
    if not requests and pending:
        # PRODFIX 19/11 viec 7 (K6, RB-34): an unfinished request is not "no open request"
        sent = await _reply(update, *_draft_pending_view(update, pending))
    elif not requests:
        # RENTERFIX1 K6: an empty answer still offers the way forward
        sent = await _reply(update, text.get("none_open", lang), InlineKeyboardMarkup([[
            _button("btn_new_request", lang, "rb:new:go")]]))
    for request in requests:
        request_lang = _lang(update, request=request)
        body, markup = _open_view(
            request, request_lang, mine=True,
            debrief=renter_debrief.has_due(
                update.effective_user.id, request["id"], vntime.now().timestamp()))
        sent = await _reply(update, body, markup)
    for block in kept:
        sent = await _reply(update, kept_block(block))
    active_ids = {request["id"] for request in requests}
    for log in logs:
        if log["request_id"] in active_ids:
            continue
        log_lang = _lang(update)
        markup = InlineKeyboardMarkup([[InlineKeyboardButton(
            text.get("btn_contacts", log_lang),
            web_app=WebAppInfo(url=webapp_url(log["path"], ui="v3")))]] )
        sent = await _reply(update, text.get("my_ended_log", log_lang, summary=log["summary"]), markup)
    return sent


async def on_me(update, context):
    """RENTERMENU: /me opens the renter hub (also for a renter with no request yet)."""
    if not _private(update):
        return
    _end_note_wait(context, uid=update.effective_user.id)
    lang = _lang(update)
    markup = InlineKeyboardMarkup([[InlineKeyboardButton(
        text.get("btn_hub", lang), web_app=WebAppInfo(url=webapp_url("/me", ui="v3")))]])
    return await _reply(update, text.hub_texts(lang)["hub_title"], markup)


async def on_cancel(update, context):
    if not _private(update):
        return
    uid = update.effective_user.id
    draft = renter.get_draft(uid, vntime.now().timestamp())  # ui-timer
    lang = _lang(update, draft=draft)
    deleted = renter.delete_draft(uid)
    if deleted:
        await _drop_draft_keyboard(context, uid)  # PRODFIX 19/11 viec 6: the cancelled bubble keeps no buttons
    _end_note_wait(context, uid=uid)  # RUIFIX8 6 + RUIFIX11: /cancel ends the note wait
    return await _reply(update, text.get("cancelled_draft" if deleted else "nothing_to_cancel", lang))


async def _save_debrief_note(update, waiting, raw):
    """Save ``raw`` as the note of the home just answered (same function the web uses), 500 characters at most."""
    uid, lang = update.effective_user.id, _lang(update)
    if not offtopic.strip_phones(raw)[0].strip():
        return False  # RUIFIX9: a phone number alone is not a note
    saved = renter_debrief.answer(uid, waiting["rid"], waiting["home"])
    if not saved:
        return False
    _body, status = renter_debrief.record(
        uid, waiting["rid"], waiting["home"], saved["verdict"], tags=saved["tags"], reason=saved["reason"],
        note=raw.strip()[:500], now=vntime.now().timestamp())  # ui-timer
    if status != 200:
        return False
    await _reply(update, text.get("debrief_note_saved", lang))
    return True


async def on_text(update, context):
    if not _private(update):
        return
    raw = getattr(update.effective_message, "text", None)
    if not raw or not raw.strip():
        return await _reply(update, text.get("not_text", _lang(update)))
    (getattr(context, "user_data", None) or {}).pop("debrief_note_or_request", None)  # RUIFIX12 B2: any text drops the held question
    waiting = (getattr(context, "user_data", None) or {}).pop("debrief_note", None)
    stored = _stored_wait(update.effective_user.id)  # K22FIX: the wait survives a restart
    renter_debrief.clear_note_wait(update.effective_user.id)
    waiting = waiting or stored
    reply_to = getattr(update.effective_message, "reply_to_message", None)
    if renter_debrief.note_is_meant(waiting, getattr(reply_to, "message_id", None) if reply_to else None,
                                    vntime.now().timestamp()):  # ui-timer
        if renter_debrief.looks_like_new_request(raw, vntime.now()):  # ui-timer  RUIFIX10 4: ask, do not guess
            code = "".join(random.choices("abcdefghjkmnpqrstuvwxyz23456789", k=6))  # RUIFIX11
            context.user_data["debrief_note_or_request"] = {"text": raw, "waiting": waiting, "code": code,
                                                              "expires": vntime.now().timestamp() + 600}  # RUIFIX12 B1
            lang = _lang(update)
            return await _reply(update, text.get("debrief_note_or_request_ask", lang), InlineKeyboardMarkup([[
                _button("debrief_note_or_request_save", lang, "rb:nq:s:" + code),
                _button("debrief_note_or_request_new", lang, "rb:nq:n:" + code)]]))
        saved = await _save_debrief_note(update, waiting, raw)
        if saved:
            return
    draft = renter.get_draft(update.effective_user.id, vntime.now().timestamp())  # ui-timer
    return await _consume_text(update, raw, draft)


async def on_media(update, context):
    if not _private(update):
        return
    location = getattr(update.effective_message, "location", None)
    if location is not None:
        draft = renter.get_draft(update.effective_user.id, vntime.now().timestamp())  # ui-timer
        if draft and draft.get("step") == "area":
            return await _on_location(update, draft, location)
    return await _reply(update, text.get("not_text", _lang(update)))


def _radius_markup(token, lang):
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(text.get("near_btn_km", lang, km=str(km)), callback_data=f"rb:nr:{token}:{km}")
        for km in near_geo.QUICK_RADII_KM]])


async def _on_location(update, draft, location):
    """RENTMAP 08/12: a Telegram location at the area step is always a pin; ask the radius. Only the point rounded
    to ~110 m is kept (draft, then request); the exact coordinates are never stored."""
    uid, now, lang = update.effective_user.id, vntime.now(), draft["language"]  # ui-timer
    lat, lon = getattr(location, "latitude", None), getattr(location, "longitude", None)
    if not near_geo.valid_point(lat, lon) or not near_geo.in_service_area(lat, lon):
        return await _reply(update, *_step_view(draft))      # outside Da Nang: the area question again
    parsed = dict(draft["parsed_fields"])
    rlat, rlon = near_geo.round_point(lat, lon)
    parsed["near_pending"] = {"lat": rlat, "lon": rlon}
    current = _save(uid, draft["token"], "area", parsed, draft["original_text"], lang, now)
    return await _reply(update, text.get("near_ask_radius", lang), _radius_markup(current["token"], lang))


async def _apply_near(update, draft, km):
    """The radius is known: keep the rounded pin + radius for matching, and hand one sentence about it to the same
    reader that reads a typed need (it fills the districts as it always does)."""
    uid, now, lang = update.effective_user.id, vntime.now(), draft["language"]  # ui-timer
    parsed = dict(draft["parsed_fields"])
    pending = parsed.pop("near_pending")
    parsed["near"] = near_geo.make_near(pending["lat"], pending["lon"], km)
    current = _save(uid, draft["token"], "area", parsed, draft["original_text"], lang, now)
    sentence = near_geo.describe(parsed["near"], lang if lang in ("vi", "en") else "en")
    raw = ((draft.get("original_text") or "") + "\n" + sentence).strip()
    return await _consume_text(update, raw, current, forced_lang=lang)


async def on_contact(update, context):
    """Store a renter's own Telegram-shared number; PRODFIX 19/11 viec 4 (RB-09): one short confirmation."""
    message = update.effective_message
    contact = getattr(message, "contact", None)
    user = update.effective_user
    if not contact or not user or contact.user_id != user.id:
        return
    cleaned = rules.clean_contact("phone", contact.phone_number)
    if not cleaned:
        return
    renter.save_contact_share(user.id, cleaned)
    if _private(update):
        await _reply(update, text.get("contact_saved", _lang(update)))


def _end_note_wait(context, action=None, rest="", uid=None):
    """RUIFIX9 + RUIFIX11: one rule for both keys (the note wait and the held note-or-request text). A command
    (action None) ends both; a button keeps both only if it is the note button, a tag of the same home, or the
    note-or-request question itself."""
    ud = getattr(context, "user_data", None)
    if ud is None:
        return
    held = ud.get("debrief_note_or_request")
    # K22FIX: after a restart the wait lives only in the DB, so it is read from there when memory has none.
    wait = ud.get("debrief_note") or (held or {}).get("waiting") or _stored_wait(uid)
    if action == "nq" or (wait and (action == "dm" or (action == "dt" and rest.startswith(
            wait["rid"][3:] + ":" + wait["home"] + ":")))):
        return
    ud.pop("debrief_note", None)
    ud.pop("debrief_note_or_request", None)
    if uid is not None:
        renter_debrief.clear_note_wait(uid)


def _stored_wait(uid):
    return renter_debrief.get_note_wait(uid, vntime.now().timestamp()) if uid is not None else None  # ui-timer


async def _stale(query, lang):
    await query.answer(text.get("stale", lang))
    # UXFIX 21/11 + UX bot khach dot 1 (2.1): a card that answers stale stops offering buttons, whatever kind it is
    if getattr(getattr(query, "message", None), "reply_markup", None) is not None:
        try:
            await query.edit_message_reply_markup(reply_markup=None)
        except Exception:
            pass


async def _debrief_refused(query, lang, body, answered=False):
    """RB-32b: a debrief write was refused. A closed request says so (and drops the old buttons); anything else is stale."""
    if isinstance(body, dict) and body.get("error") == "closed":
        if not answered:
            await query.answer()     # NUTBOT 08/12: the closed branch only edited -> spinner until timeout
        return await _edit(query, text.get("already_closed", lang), None)
    return await _stale(query, lang)


def _owned(request, uid):
    """RUIFIX13: another renter's request is treated like a missing one (no owner language, no code)."""
    return request if request and request["renter_telegram_id"] == uid else None


async def _price_changed_callback(query, rest, uid, now, lang):
    """Decision 40: "Yes" is the same ask with the new price (one tap); "No" skips the home."""
    try:
        choice, key, price = rest.split(":")
        price = int(price)
    except ValueError:
        return await _stale(query, lang)
    row = renter.get_active_request(uid)
    if not row or choice not in ("y", "n"):
        return await _stale(query, lang)
    from renter import renter_stock
    if renter_stock.changed_answered(row["id"], key, price):     # RENTERFIX 12/12: answered in the app already
        return await _stale(query, lang)
    await query.answer()
    if choice == "n":
        renter_stock.skip_changed(row, key, price, now)
        await _edit(query, text.price_changed_ack("no", lang))
        return True
    body, status = renter_stock.ask(row, [key], now, {key: price}, from_bot=True)
    if status != 200:
        return await _stale(query, lang)
    if body.get("price_changed"):            # changed again (decision 41): RENTERFIX 12/12 asks it in THIS message with
        from renter.feat_renter_outbox import price_changed_markup        # its two buttons; nothing else is queued
        again = body["price_changed"][0]
        return await _edit(query, html.escape(again["question"], quote=False),
                           price_changed_markup(again["key"], again["price_vnd"], lang))   # not final: stays open
    await _edit(query, text.price_changed_ack("yes", lang))
    return True


async def _listing_changed_callback(query, rest, uid, now, lang):
    """RENTNOTIFY4: "Still want to view" (k) / "Skip this home" (s) under a price or bedrooms change. Once per notice,
    only the renter of that request; the rules live in renter_listing_watch.answer."""
    from renter import renter_listing_watch
    choice, _sep, raw = rest.partition(":")
    if not re.fullmatch(r"[A-Za-z0-9:_-]{1,40}", raw or ""):
        return await _stale(query, lang)
    state, what = renter_listing_watch.answer(raw, uid, choice, now)
    if state == "closed":
        await query.answer()
        return await _edit(query, text.get("already_closed", lang), None)
    if state != "ok":
        return await _stale(query, lang)
    await query.answer()
    await _edit(query, text.listing_change_more(lang, "keep_ack" if what == "keep" else "skip_ack"), None)
    return True


async def _kho_callback(update, query, action, code, uid, now, lang):
    """KHO K3b: the two buttons after /start k_<code> when the renter already has an open request."""
    from db import public_stock
    from db.gate import is_unlimited
    from renter import renter_stock
    entry = public_stock.entry_from_start_code(code) if KHO_START_RE.match(code or "") else None
    active = renter.get_active_request(uid)
    lang = _lang(update, request=active)
    if entry is None:
        await query.answer()
        return await _edit(query, text.get("khostart_gone", lang))
    home = _home_line(entry, lang)
    await query.answer()
    if action == "kp":
        if not active or not _owned(active, uid):
            return await _stale(query, lang)
        # UX bot khach dot 1 (1.2): the pin and the kho link are written when the renter sends (rb:ok), not here
        parsed = dict(active.get("parsed_fields") or {})
        parsed.update({rules.KHO_HOME_KEY: str(entry["id"]), "kho_attach": active["id"],
                       "kho_username": getattr(update.effective_user, "username", None)})
        current = _save(uid, _token(), "kho_when", parsed, "", lang, now)
        renter.set_draft_kho_entry(uid, str(entry["id"]))
        return await _edit(query, *_step_view(current))
    if active and not is_unlimited(uid):
        # K4 (Khanh 19/11): one open request stays the rule; the renter chooses to close the old one or attach the home to it.
        markup = InlineKeyboardMarkup([
            [_button("khostart_btn_close_new", lang, f"rb:kc:{code}:{active['id']}")],
            [_button("khostart_btn_attach_old", lang, f"rb:kp:{code}")]])
        return await _edit(query, text.get("khostart_confirm_new", lang), markup)
    await _kho_draft(update, uid, entry, lang, now, home)


async def _kho_close_and_new(update, query, rest, uid, now, lang):
    """K4: "Close the old request and create a new one". The close (rb:ok) goes through close_request_for (it cancels
    booked visits and tells the brokers like a normal cancel). The button carries the old request id, so a late tap never
    closes the request that was created afterwards."""
    from db import public_stock
    code, _sep, rid_text = str(rest or "").partition(":")
    entry = public_stock.entry_from_start_code(code) if KHO_START_RE.match(code or "") else None
    await query.answer()
    if entry is None:
        return await _edit(query, text.get("khostart_gone", lang))
    if not KHO_REQUEST_ID_RE.match(rid_text):
        return await _stale(query, lang)
    active = renter.get_active_request(uid)
    if active:
        if active["id"] != rid_text:
            return await _edit(query, text.get("already_open", lang, **_fields(active["parsed_fields"], lang)))
    # UX bot khach dot 1 (1.1): nothing is closed here; the new draft remembers the old request, rb:ok closes it
    await _kho_draft(update, uid, entry, lang, now, _home_line(entry, lang), close_old=rid_text if active else None)


_CLOSE_ORIGIN = {}          # (chat id, message id) -> (html text, markup) of the message Close request was tapped on
_CLOSE_ORIGIN_MAX = 500


def _close_key(query):
    message = getattr(query, "message", None)
    return (getattr(getattr(message, "chat", None), "id", None), getattr(message, "message_id", None))


def _remember_close_origin(query):
    """Keep what the message showed before the "close?" question so "No, keep" can draw it back unchanged."""
    message = getattr(query, "message", None)
    key = _close_key(query)
    if message is None or key[0] is None or key[1] is None:
        return
    body = getattr(message, "text_html", None) or html.escape(str(getattr(message, "text", "") or ""))
    markup = getattr(message, "reply_markup", None)
    if not body:
        return
    if len(_CLOSE_ORIGIN) >= _CLOSE_ORIGIN_MAX:
        _CLOSE_ORIGIN.pop(next(iter(_CLOSE_ORIGIN)))
    _CLOSE_ORIGIN[key] = (body, markup)


async def _dispatch_callback(update, context):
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
    if action == "nb":
        return await _stale(query, lang)
    _end_note_wait(context, action, rest, uid=uid)
    if action == "new":
        await query.answer()
        return await on_start(update, context)       # RENTERFIX1 K6: the same road as /start
    if action == "df":
        # PRODFIX 19/11 viec 7 (K6): "Continue" / "Discard draft" under the unfinished-request notice.
        token, _sep, choice = rest.partition(":")
        draft = renter.get_draft(uid, now.timestamp())
        if not draft or token != draft["token"] or choice not in ("go", "x"):
            return await _stale(query, lang)
        await query.answer()
        if choice == "go":
            return await _edit(query, *_step_view(draft))
        renter.delete_draft(uid)
        _DRAFT_BUBBLE.pop(uid, None)
        draft_lang = draft["language"]
        return await _edit(query, text.get("cancelled_draft", draft_lang), InlineKeyboardMarkup([[
            _button("btn_new_request", draft_lang, "rb:new:go")]]))
    if action == "pc":
        return await _price_changed_callback(query, rest, uid, now, lang)
    if action == "lc":
        return await _listing_changed_callback(query, rest, uid, now, lang)
    if action == "mp" and re.fullmatch(r"[0-9a-f]{12}", rest or ""):
        return await _mhand_attach_callback(query, rest, uid, now, lang)
    if action == "kn" or (action == "kp" and KHO_START_RE.match(rest or "")):
        return await _kho_callback(update, query, action, rest, uid, now, lang)
    if action == "kc":
        return await _kho_close_and_new(update, query, rest, uid, now, lang)
    if action == "nq":
        # RUIFIX10 4: the renter chose what a request-like message typed during the note wait should become.
        ud = getattr(context, "user_data", None) or {}
        choice, _sep, code = rest.partition(":")
        held = ud.get("debrief_note_or_request")
        if not held or choice not in ("s", "n") or not code or code != held.get("code"):
            return await _stale(query, lang)
        if now.timestamp() > held.get("expires", 0):  # RUIFIX12 B1: the question lives 10 minutes from asking
            ud.pop("debrief_note_or_request", None)
            return await _stale(query, lang)
        ud.pop("debrief_note_or_request", None)  # RUIFIX11: one tap only
        await query.answer()
        if choice == "s":
            if not await _save_debrief_note(update, held["waiting"], held["text"]):
                return await _stale(query, lang)
            return
        draft = renter.get_draft(uid, now.timestamp())
        return await _consume_text(update, held["text"], draft)
    if action == "kp":
        parts = rest.split(":")
        if len(parts) != 2 or parts[1] not in _KEEP:
            return await _stale(query, lang)
        rid = "rr:" + parts[0]
        request = renter.get_request(rid)
        request = _owned(request, uid)
        lang = _lang(update, request=request)
        if not request:
            return await _stale(query, lang)
        body, status = renter_kept.answer(uid, rid, _KEEP[parts[1]], first_only=True)
        if status != 200:
            return await _stale(query, lang)
        await query.answer()
        return await _edit(query, *keep_answered_content(body["choice"], lang))
    if action in ("fp", "fm", "fc", "fv"):
        parts = rest.split(":")
        expected = 5 if action == "fp" else 4
        if len(parts) != expected:
            return await _stale(query, lang)
        rid = "rr:" + parts[0]
        request = renter.get_request(rid)
        request = _owned(request, uid)
        lang = _lang(update, request=request)
        if not request:
            return await _stale(query, lang)
        home_key, code, seen = parts[1], parts[2], parts[3]
        if action == "fp":
            kind, value = "progress", _FP.get(code)
            source = {"1": "t1", "4": "t4"}.get(parts[4])
        elif action == "fm":
            kind, value, source = "move_in", _FM.get(code), "t2"
        elif action == "fc":
            kind, value, source = "close", _FC.get(code), "t3"
        else:
            kind, value, source = "moved", _FV.get(code), "t5"
        if not value or not source:
            return await _stale(query, lang)
        body, status = renter_followup.record(
            uid, rid, home_key, kind, value, seen, source, now=now.timestamp())
        if status != 200:
            return await _stale(query, lang)
        await query.answer()
        state = renter_followup.current(rid, body["listing_id"])
        progress = state.get("progress") or {}
        request = renter.get_request(rid) or request
        step = renter_followup.next_step(
            kind, value, progress.get("value"), request.get("status", "open"))
        debrief_flow = progress.get("source") != "t4" and kind != "moved"
        if step == "move_in":
            content = followup_content(uid, rid, home_key, lang, "move_in", debrief=debrief_flow)
        elif step == "close":
            content = followup_content(uid, rid, home_key, lang, "close", debrief=debrief_flow)
        else:
            content = followup_content(uid, rid, home_key, lang, "end", debrief=debrief_flow)
        return await _edit(query, *(content or (text.get("deal_check_thanks", lang), None)))
    if action == "dc":
        from renter import renter_deal_check
        parts = rest.split(":", 2)
        answer = renter_deal_check.CODES.get(parts[1]) if len(parts) == 3 else None
        request = renter.get_request("rr:" + parts[0])
        request = _owned(request, uid)
        lang = _lang(update, request=request)
        if not answer or not request:
            return await _stale(query, lang)
        try:
            result = renter_deal_check.record_answer(uid, request["id"], parts[2], answer)
        except (LookupError, PermissionError, ValueError):
            return await _stale(query, lang)
        chosen = _callback_label(query, data)
        await query.answer()
        # an unchanged repeat answer (after Choose again) is still an answer: it locks the message again
        await _edit(query, "✓ " + chosen + "\n\n" + text.get("deal_check_thanks", lang), None)
        return True
    if action == "rn":
        # FEERENEW 13/12: «sắp hết hạn, có ở tiếp không?»; only the deal's renter may answer (db.deal_renewal)
        from db import deal_renewal
        hexid, _sep, code = rest.partition(":")
        answer = deal_renewal.CODES.get(code)
        deal_id = deal_renewal.deal_id_of(hexid)
        request = _owned(deal_renewal.request_of(deal_id), uid)
        lang = _lang(update, request=request)
        if not answer or not request:
            return await _stale(query, lang)
        try:
            deal_renewal.record_renter_answer(uid, deal_id, answer)
        except (LookupError, PermissionError, ValueError):
            return await _stale(query, lang)
        chosen = _callback_label(query, data)
        await query.answer()
        await _edit(query, "✓ " + chosen + "\n\n" + text.get("deal_check_thanks", lang), None)
        return True
    if action == "pq":
        rid = "rr:" + rest
        request = renter.get_request(rid)
        request = _owned(request, uid)
        lang = _lang(update, request=request)
        if not request:
            return await _stale(query, lang)
        await query.answer()
        content = renter_prep.build_texts(lang, "callback:prep_questions")
        await _reply(update, content["body"])
        return True
    if action in ("rv", "rt", "rx"):
        # B8: rate the broker of a viewing. Every rule is in broker_review (bot = web); this only draws the buttons.
        tail, _sep, remainder = rest.partition(":")
        rid = "rr:" + tail
        request = renter.get_request(rid)
        lang = _lang(update, request=request)
        if not request or request["renter_telegram_id"] != uid or not remainder:
            return await _stale(query, lang)
        viewing_id, _sep, value = remainder.rpartition(":")
        if action == "rv":
            if value != "s" and value not in ("1", "2", "3", "4", "5"):
                return await _stale(query, lang)
            body, status = broker_review.record_stars(
                uid, rid, viewing_id, None if value == "s" else int(value), "bot", now.timestamp())
            if status == 409 and body.get("already"):
                await query.answer()
                return await _edit(query, text.get("review_thanks", lang), None)
            if status != 200:
                return await _stale(query, lang)
            await query.answer()
            content = None if value == "s" else review_chip_content(uid, rid, viewing_id, lang)
            return await _edit(query, *(content or (text.get("review_thanks", lang), None)))
        if action == "rt":
            codes = broker_review.REVIEW_TAGS
            if not value.isdigit() or int(value) >= len(codes):
                return await _stale(query, lang)
            _body, status = broker_review.toggle_tag(uid, rid, viewing_id, codes[int(value)], now.timestamp())
            content = review_chip_content(uid, rid, viewing_id, lang) if status == 200 else None
            if not content:
                return await _stale(query, lang)
            await query.answer()
            return await _edit(query, *content)
        if not broker_review.get(uid, rid, remainder):
            return await _stale(query, lang)
        await query.answer()
        return await _edit(query, text.get("review_thanks", lang), None)
    if action in ("dv", "dr", "dt", "dn", "do", "ds", "dx", "dm", "dd", "dy", "dk", "dz"):
        parts = rest.split(":")
        if not parts:
            return await _stale(query, lang)
        rid = "rr:" + parts[0]
        request = renter.get_request(rid)
        request = _owned(request, uid)
        lang = _lang(update, request=request)
        if not request:
            return await _stale(query, lang)
        if action == "dz":
            # UX bot khach dot 1 (3.4): Skip ends the note wait (done by _end_note_wait above) and drops the buttons
            await query.answer()
            try:
                await query.edit_message_reply_markup(reply_markup=None)
            except Exception:
                pass
            return
        if action == "ds":
            await query.answer()
            try:
                return await query.message.delete()
            except Exception:
                try:
                    return await query.edit_message_reply_markup(reply_markup=None)
                except Exception:
                    return None
        if action == "do":
            if len(parts) != 2:
                return await _stale(query, lang)
            content = _debrief_optional(uid, rid, parts[1], lang)
            if not content:
                return await _stale(query, lang)
            await query.answer()
            return await _edit(query, *content)
        if action == "dm":
            # RUIFIX8 6: ask for the note of this home; the next text message (10 minutes) is saved by renter_debrief.
            if len(parts) != 2 or not renter_debrief.answer(uid, rid, parts[1]):
                return await _stale(query, lang)
            context.user_data["debrief_note"] = {"rid": rid, "home": parts[1], "until": now.timestamp() + 600}
            await query.answer()
            body, markup = text.get("debrief_note_ask", lang), None
            saved = renter_debrief.answer(uid, rid, parts[1]) or {}
            current = renter_debrief._clean_note(saved["note"]) if saved.get("note") else None   # B3: phones never shown again
            skip_row = [_button("btn_skip", lang, f"rb:dz:{parts[0]}:{parts[1]}")]
            markup = InlineKeyboardMarkup([skip_row])
            if current:
                body += "\n\n" + text.get("debrief_note_current", lang, note=current)
                markup = InlineKeyboardMarkup([[InlineKeyboardButton(
                    text.get("debrief_note_clear", lang), callback_data=f"rb:dd:{parts[0]}:{parts[1]}")], skip_row])
            asked = await _reply(update, body, markup)
            context.user_data["debrief_note"]["ask_id"] = getattr(asked, "message_id", None)
            renter_debrief.set_note_wait(uid, context.user_data["debrief_note"])  # K22FIX
            return asked
        if action in ("dd", "dy", "dk"):
            # B3: delete the saved note. dd only asks (nothing is stored: the state lives in callback_data), dy deletes
            # through the shared renter_debrief.clear_note, dk keeps. _end_note_wait above already ended any note wait.
            if len(parts) != 2:
                return await _stale(query, lang)
            tail = parts[0]
            if action == "dd":
                await query.answer()
                return await _reply(update, text.get("debrief_note_clear_ask", lang), InlineKeyboardMarkup([[
                    InlineKeyboardButton(text.get("debrief_note_clear_yes", lang), callback_data=f"rb:dy:{tail}:{parts[1]}"),
                    InlineKeyboardButton(text.get("debrief_note_clear_no", lang), callback_data=f"rb:dk:{tail}:{parts[1]}")]]))
            if action == "dk":
                await query.answer()
                return await _edit(query, text.get("debrief_note_kept", lang), None)
            _body, status = renter_debrief.clear_note(uid, rid, parts[1], now=now.timestamp())
            if status != 200:
                return await _stale(query, lang)
            await query.answer()
            return await _edit(query, text.get("debrief_note_cleared", lang), None)
        if action == "dx":
            if len(parts) != 2:
                return await _stale(query, lang)
            result, status = renter_debrief.finish(uid, rid, parts[1], now=now.timestamp())
            if status != 200:
                return await _stale(query, lang)
            await query.answer()
            saved = renter_debrief.answer(uid, rid, parts[1])
            if saved:   # B8 Q6: the star question is ONE new message after the thanks + summary, queued here
                broker_review.queue_ask(uid, rid, saved["viewing_id"], now.timestamp())
            state = renter_debrief.page(uid, rid, now.timestamp())
            if result.get("closed") and state and state.get("finished"):
                content = debrief_done_content(uid, request, lang, now, thanks=True, allow_stop=False)
                if content:
                    return await _edit(query, *content)
            return await _edit(query, text.get("debrief_thanks", lang))
        if action == "dn":
            viewing_id = ":".join(parts[1:])
            content = debrief_ask_content(uid, rid, viewing_id, lang, now)
            if not content:
                return await _stale(query, lang)
            await query.answer()
            return await _edit(query, *content)
        if len(parts) != 3:
            return await _stale(query, lang)
        home_key, code = parts[1], parts[2]
        if action == "dv":
            verdict = _DV.get(code)
            if not verdict:
                return await _stale(query, lang)
            await query.answer()
            if verdict == "not_viewed":
                return await _edit(query, *_debrief_reasons(rid, home_key, lang))
            _body, status = renter_debrief.record(uid, rid, home_key, verdict, now=now.timestamp())
            if status != 200:
                return await _debrief_refused(query, lang, _body, answered=True)
            if verdict == "may_close":
                content = followup_content(uid, rid, home_key, lang, "progress", source=renter_followup.WEB_SOURCES["progress"], debrief=True)
                return await _edit(query, *(content or (text.get("debrief_thanks", lang), None)))
            saved = renter_debrief.answer(uid, rid, home_key)
            label = text.get("debrief_verdict_" + verdict, lang)
            title = _debrief_home_title(uid, rid, home_key, now) if saved else ""
            prefix = "✓ " + html.escape(title) + ": " + label
            content = debrief_ask_content(uid, rid, saved["viewing_id"], lang, now,
                                          prefix=prefix, details_home=home_key) if saved else None
            return await _edit(query, *(content or _debrief_optional(uid, rid, home_key, lang)))
        if action == "dr":
            reason = _DR.get(code)
            if not reason:
                return await _stale(query, lang)
            _body, status = renter_debrief.record(
                uid, rid, home_key, "not_viewed", reason=reason, now=now.timestamp())
            if status != 200:
                return await _debrief_refused(query, lang, _body)
            await query.answer()
            saved = renter_debrief.answer(uid, rid, home_key)
            if saved and saved.get("closed"):
                return await _edit(query, text.get("debrief_thanks", lang))
            return await _edit(query, *(debrief_ask_content(uid, rid, saved["viewing_id"], lang, now)
                                        if saved else (text.get("debrief_thanks", lang), None)))
        tag = _DT.get(code)
        saved = renter_debrief.answer(uid, rid, home_key)
        if not tag or not saved:
            return await _stale(query, lang)
        tags = list(saved["tags"])
        tags.remove(tag) if tag in tags else tags.append(tag)
        _body, status = renter_debrief.record(
            uid, rid, home_key, saved["verdict"], tags=tags, reason=saved["reason"],
            note=saved["note"], now=now.timestamp())
        if status != 200:
            return await _debrief_refused(query, lang, _body)
        await query.answer()
        return await _edit(query, *_debrief_optional(uid, rid, home_key, lang))
    if action == "more":
        row = _owned(renter.get_request(rest), uid)
        lang = _lang(update, request=row)
        result = rules.request_more(uid, rest, now)
        # OFFERBAL (Khanh 07/12): the tap invites more agents now; nobody left to invite is said as it is.
        await query.answer(text.get("request_more_invited" if result.get("ok")
                                    else "request_more_nobody" if result.get("reason") == "no_broker"
                                    else "request_more_unavailable", lang))
        return True if result.get("ok") else None      # UX bot khach dot 1 (2.2): one round per message
    if action == "mo":
        rid = "rr:" + rest
        row = _owned(renter.get_request(rid), uid)
        lang = _lang(update, request=row)
        if not row:
            return await _stale(query, lang)
        result = rules.request_more(uid, rid, now)
        await query.answer()
        if result.get("ok"):
            message = getattr(query, "message", None)
            choice_lock.discard_original_actions(
                getattr(getattr(message, "chat", None), "id", None), getattr(message, "message_id", None), bot="renter")
            return True
        content = debrief_done_content(uid, row, lang, now, allow_stop=True)
        if content:
            await _edit(query, *content)
        return None
    if action == "nm":
        rid = "rr:" + rest
        row = _owned(renter.get_request(rid), uid)
        lang = _lang(update, request=row)
        if not row:
            return await _stale(query, lang)
        result = rules.invite_near(uid, rid, now)
        await query.answer()
        if result.get("ok"):
            message = getattr(query, "message", None)
            rules.set_near_lock_label(
                getattr(getattr(message, "chat", None), "id", None),
                getattr(message, "message_id", None),
                text.get("near_invite_done", lang, n=result.get("invited", 0)))
            choice_lock.discard_original_actions(
                getattr(getattr(message, "chat", None), "id", None),
                getattr(message, "message_id", None), bot="renter")
            return True
        content = debrief_done_content(uid, row, lang, now, allow_stop=True)
        if content:
            await _edit(query, *content)
        return None
    if action in ("close", "closeyes", "closeno"):
        rid = rest
        row = _owned(renter.get_request(rid), uid)
        lang = _lang(update, request=row)
        if action == "close":
            if not row:
                return await _stale(query, lang)
            await query.answer()
            _remember_close_origin(query)
            markup = InlineKeyboardMarkup([[_button("btn_close_yes", lang, "rb:closeyes:" + rid),
                                            _button("btn_close_no", lang, "rb:closeno:" + rid)]])
            future = rules.future_booked_viewings(uid, rid, now)
            viewing_note = ""
            if future:
                details = "\n".join(
                    text.stamp_text(dt.datetime.fromtimestamp(item["slot_at"], vntime.VN_TZ), lang)
                    + " · " + item["broker_name"] for item in future)
                viewing_note = "\n\n" + text.get("close_confirm_viewing", lang, details=details)
            body = text.get("close_confirm", lang) + viewing_note + "\n\n" + text.get(
                "request_code", lang, code=rid.split(":", 1)[-1])
            return await _edit(query, body, markup)
        if action == "closeno":
            if not row:
                return await _stale(query, lang)
            await query.answer()
            origin = _CLOSE_ORIGIN.pop(_close_key(query), None)
            if origin:       # RENTERCLOSE: "No, keep" puts the very message back (text and buttons), whatever it was
                return await _edit(query, origin[0], origin[1])
            body, markup = _open_view(row, lang, mine=True)
            return await _edit(query, body, markup)
        result = rules.close_request_for(uid, rid, now)
        kind = {"closed": "closed", "already_closed": "already_closed",
                "not_yours": "not_yours", "not_found": "not_yours"}[result]
        await query.answer(text.get(kind, lang))
        body = text.get(kind, lang)
        if row:
            body += "\n\n" + text.get("request_code", lang, code=rid.split(":", 1)[-1])
        await _edit(query, body)
        if result == "closed":
            # RENTERCLOSE: ask why in a NEW message with one tap (the closeyes message is locked by RENTER_LOCK_REGISTRY, so
            # buttons on it would never answer); the close itself never waits for the answer.
            await context.bot.send_message(
                update.effective_chat.id, text.get("close_why_ask", lang), parse_mode="HTML",
                reply_markup=InlineKeyboardMarkup([[_button("btn_close_found", lang, "rb:cwf:" + rid),
                                                    _button("btn_close_gone", lang, "rb:cwg:" + rid)]]))
        return True if result == "closed" else None
    if action in ("cwf", "cwg"):
        rid = rest
        row = _owned(renter.get_request(rid), uid)
        lang = _lang(update, request=row)
        if not row:
            return await _stale(query, lang)
        outcome = rules.record_close_reason(uid, rid, "found" if action == "cwf" else "gone", now)
        if outcome not in ("recorded", "already"):
            return await _stale(query, lang)
        await query.answer(text.get("close_why_thanks", lang))
        await _edit(query, text.get("close_why_thanks", lang))
        return None
    draft = renter.get_draft(uid, now.timestamp())
    if not draft:
        return await _stale(query, lang)
    lang = draft["language"]
    try:
        token, value = rest.split(":", 1) if ":" in rest else (rest, None)
    except ValueError:
        return await _stale(query, lang)
    expected = {"lang": ("lang", "mode"), "mode": ("mode",), "bud": ("budget",),
                "bed": ("bedrooms",), "area": ("area",), "mi": ("move_in",), "fr": ("free",), "ok": ("confirm",), "pt": ("ptype",), "sq": ("sponsored",),
                "edit": ("confirm",), "nr": ("area",), "no": ("confirm", "text", "edit"), "back": ("text", "edit"), "sp": ("confirm",),
                "kw": ("kho_when",),
                "kx": ("kho_contact", "kho_contact_text")}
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
        # TGFIX 07/12: the language buttons sit under the greeting (A1, which ends with the mode question); picking a
        # language redraws that greeting in the new language instead of the bare mode_prompt, which dropped the intro.
        return await _edit(query, text.get("greeting", value), _mode_markup(current["token"], value))
    elif action == "mode" and value in ("text", "ask"):
        await query.answer()
        current = _save(uid, token, "text" if value == "text" else "budget", parsed,
                        draft["original_text"], lang, now)
    elif action == "bud":
        chosen_notice = "✓ " + _callback_label(query, data)
        try:
            number = float(value)
            changed = rules.apply_answer(parsed, "budget", number)
        except (ValueError, TypeError):
            return await _stale(query, lang)
        await query.answer()
        current = _save(uid, token, _next_draft_step(changed, draft["original_text"], uid), changed,
                        draft["original_text"], lang, now)
    elif action in ("bed", "area"):
        step = "bedrooms" if action == "bed" else "area"
        if value == "done":
            selected = parsed.get("accepted_bedrooms") if action == "bed" else parsed.get("areas")
            if not selected:
                await query.answer(text.get("bad_value", lang))
                return
            await query.answer()
            chosen_notice = "✓ " + ", ".join(_draft_selected_labels(action, parsed, lang))
            parsed = {k: v for k, v in parsed.items() if k != "beds_more_open"}
            current = _save(uid, token, _next_draft_step(parsed, draft["original_text"], uid), parsed,
                            draft["original_text"], lang, now)
        elif action == "bed" and value in ("more", "back"):
            await query.answer()
            changed = dict(parsed)
            if value == "more":
                changed["beds_more_open"] = True
            else:
                changed.pop("beds_more_open", None)
            current = _save(uid, token, draft["step"], changed, draft["original_text"], lang, now)
        else:
            cast = int(value) if action == "bed" and value in ("1", "2", "3") else value
            try:
                changed = rules.apply_answer(parsed, step, cast)
            except (ValueError, TypeError):
                return await _stale(query, lang)
            await query.answer()
            current = _save(uid, token, draft["step"], changed, draft["original_text"], lang, now)
    elif action == "nr":
        try:
            km = near_geo.parse_radius_km(value)
        except ValueError:
            km = None
        if km is None or not parsed.get("near_pending"):
            return await _stale(query, lang)
        await query.answer()
        return await _apply_near(update, draft, km)
    elif action == "mi":
        try:
            move_in = rules.move_in_choice(value, now)
        except (TypeError, ValueError):
            return await _stale(query, lang)
        changed = dict(parsed, move_in=move_in)
        await query.answer()
        current = _save(uid, token, _next_draft_step(changed, draft["original_text"], uid), changed,
                        draft["original_text"], lang, now)
    elif action == "fr":
        if value != "skip":
            return await _stale(query, lang)
        await query.answer()
        asked = dict(parsed, **{rules.FREE_ASKED_KEY: True})
        current = _save(uid, token, _next_draft_step(asked, draft["original_text"], uid), asked,
                        draft["original_text"], lang, now)
    elif action == "pt":
        # EMBERSTEPS 15/12: home types; a tap toggles, "any" and "Done" move on
        try:
            changed = rules.apply_answer(parsed, "ptype", value)
        except (ValueError, TypeError):
            if value == "done":
                await query.answer(text.get("bad_value", lang))
                return
            return await _stale(query, lang)
        await query.answer()
        if value in ("any", "done"):
            current = _save(uid, token, _next_draft_step(changed, draft["original_text"], uid), changed,
                            draft["original_text"], lang, now)
        else:
            current = _save(uid, token, draft["step"], changed, draft["original_text"], lang, now)
    elif action == "sq":
        # EMBERSTEPS 15/12: the sponsored question; the answer is written where the card's box writes
        if value not in ("yes", "no") or not rules.answer_sponsored(uid, token, value == "yes", now).get("ok"):
            return await _stale(query, lang)
        await query.answer()
        current = renter.get_draft(uid, now.timestamp())
        current = _save(uid, token, "confirm", current["parsed_fields"], draft["original_text"], lang, now)
    elif action == "edit":
        # UX bot khach dot 1 (1.3): the old fields stay until the renter sends new text (it is merged on top)
        await query.answer()
        current = _save(uid, token, "text", parsed, draft["original_text"], lang, now)
    elif action == "sp":
        # SPONSOR2 H5: the tick box on the draft card; only the draft changes, the choice is written when the request is sent
        if not rules.toggle_draft_sponsored(uid, token, now).get("ok"):
            return await _stale(query, lang)
        await query.answer()
        current = renter.get_draft(uid, now.timestamp())
    elif action == "back":
        await query.answer()
        missing = rules.missing_steps(parsed) if parsed else None
        target = (missing[0] if missing else "confirm") if parsed else "mode"
        current = _save(uid, token, target, parsed, draft["original_text"], lang, now)
    elif action == "no":
        await query.answer()
        renter.delete_draft(uid)
        _DRAFT_BUBBLE.pop(uid, None)
        return await _edit(query, text.get("cancelled_draft", lang), InlineKeyboardMarkup([[
            _button("btn_new_request", lang, "rb:new:go")]]))
    elif action == "kw":
        from db import viewing_bands
        pairs = [list(pair) for pair in (parsed.get("kho_pairs") or ())]
        if value == "done":
            if not pairs:
                await query.answer(text.get("kho_a1_when_none", lang))
                return await _edit(query, *_step_view(draft, text.get("kho_a1_when_none", lang)))
            await query.answer()
            current = _save(uid, token, "kho_contact", parsed, draft["original_text"], lang, now)
        else:
            match = re.fullmatch(r"(\d{8}):(m|a|e)", value or "")
            band = {"m": "morning", "a": "afternoon", "e": "evening"}.get(match.group(2) if match else "")
            date_iso = (f"{match.group(1)[:4]}-{match.group(1)[4:6]}-{match.group(1)[6:]}" if match else "")
            ok, _hour, _reason = viewing_bands.check_band(date_iso, band, now) if band else (False, None, None)
            if not ok:
                await query.answer(text.get("kho_a1_when_too_soon", lang))
                return await _edit(query, *_step_view(draft, text.get("kho_a1_when_too_soon", lang)))
            pair = [date_iso, band]
            pairs = [item for item in pairs if item != pair] if pair in pairs else pairs + [pair]
            changed = dict(parsed, kho_pairs=pairs)
            await query.answer()
            current = _save(uid, token, "kho_when", changed, draft["original_text"], lang, now)
    elif action == "kx":
        if value == "tg":
            cleaned = rules.clean_contact("telegram", "", parsed.get("kho_username"))
            if not cleaned:
                return await _stale(query, lang)
            changed = dict(parsed, kho_channel="telegram", kho_contact=cleaned)
            await query.answer()
            current = _save(uid, token, "confirm", changed, draft["original_text"], lang, now)
        elif value == "ch":
            await query.answer()
            current = _save(uid, token, "kho_contact", parsed, draft["original_text"], lang, now)
        elif value in ("phone", "zalo", "whatsapp"):
            changed = dict(parsed, kho_channel=value)
            changed.pop("kho_contact", None)
            await query.answer()
            current = _save(uid, token, "kho_contact_text", changed, draft["original_text"], lang, now)
        else:
            return await _stale(query, lang)
    elif action == "ok":
        await query.answer()
        if parsed.get(rules.KHO_HOME_KEY):
            from db.viewing_bands import slots_for_bands
            if not slots_for_bands(parsed.get("kho_pairs"), now):
                current = _save(uid, token, "kho_when", parsed, draft["original_text"], lang, now)
                return await _edit(query, *_step_view(current, text.get("kho_a1_when_expired", lang)))
            rid = parsed.get("kho_attach")
            if rid:
                # UX bot khach dot 1 (1.2): the pin and the kho link are written now that the renter sends
                from renter import renter_stock
                from db import kho_metrics
                renter_stock.pin_home(rid, parsed[rules.KHO_HOME_KEY])
                kho_metrics.link_request(rid, parsed[rules.KHO_HOME_KEY], "attach")
            if not rid:
                old = parsed.get("kho_close_old")
                if old:     # UX bot khach dot 1 (1.1): the old request closes only when the new draft is confirmed
                    if rules.weekly_limit_reached(uid, now):   # gate 24/11: never close the old one for nothing
                        return await _edit(query, text.get("limit_7d", lang, date=rules.limit_7d_until(uid, now), **_fields(parsed, lang)))
                    rules.close_request_for(uid, old, now=now)
                result = rules.submit_draft(uid, token, "", now)
                if not result["ok"]:
                    kind = {"already_open": "already_open", "limit_7d": "limit_7d"}.get(result["reason"], "stale")
                    return await _edit(query, text.get(kind, lang, **_fields(parsed, lang),
                                                   **_limit_slots(kind, uid, now)))
                rid = result["request_id"]
            from renter import renter_kho_ask
            sent = renter_kho_ask.send_from_kho(
                uid, rid, parsed[rules.KHO_HOME_KEY], parsed.get("kho_pairs"),
                parsed.get("kho_channel"), parsed.get("kho_contact"), now,
                username=parsed.get("kho_username"))
            renter.delete_draft(uid)
            kind = "kho_a1_sent" if sent["ok"] else "kho_a1_no_broker"
            return await _edit(query, text.get(kind, lang, n=sent.get("sent_to", 0)))
        result = rules.submit_draft(uid, token, "", now)
        if not result["ok"]:
            kind = {"already_open": "already_open", "limit_7d": "limit_7d"}.get(result["reason"], "stale")
            return await _edit(query, text.get(kind, lang, **_fields(parsed, lang),
                                                   **_limit_slots(kind, uid, now)))
        rid = result["request_id"]
        if parsed.get("kho_mhand"):       # BROKERKHO-SHORTLIST: homes saved on /m/<name> join the new request's list
            from renter import renter_mhand
            handoff = renter_mhand.read(parsed["kho_mhand"], now.timestamp())
            if handoff:
                try:
                    renter_mhand.attach(rid, handoff, now)
                except Exception:      # the request is made; a failed attach must not undo it
                    pass
        body, markup = _saved_view(rid, lang)
        return await _edit(query, body, markup)
    else:
        return await _stale(query, lang)
    body, markup = _step_view(current, locals().get("chosen_notice", ""))
    return await _edit(query, body, markup)


# UX bot khach dot 1 (muc 0): the renter bot locks its buttons like the broker bot (shared UI in tgkit.choice_lock_ui).
RENTER_LOCK_CALLBACK = "rb:lk:ok"
RENTER_UNLOCK_CALLBACK = "rb:lk:again"
RENTER_LOCK_REGISTRY = (
    ("rb:dc:", "A", None),
    ("rb:rn:", "A", None),        # FEERENEW 13/12
    ("rb:pc:n:", "A", None),
    ("rb:pc:y:", "G", None),
    ("rb:more:", "M", lambda lang: text.get("lock_more_opened", lang)),
    ("rb:mo:", "G", None),
    ("rb:nm:", "G", None),
    ("rb:closeyes:", "G", None),
    # rb:fc ... :y is NOT locked yet: its message turns into the end card that still carries the Done button (rb:dx);
    # the lock would replace that keyboard. Wait for section 5 of the next round (spec 0.3 row rb:fc deferred).
    ("rb:pq:", "M", None),
)


class _RenterLockTexts:
    @staticmethod
    def check(kind, lock, lang):
        if kind == "G":
            if lock.get("chosen_label") == text.get("debrief_find_more", lang):
                return text.get("lock_more_agents", lang)
            if lock.get("chosen_label") == text.get("btn_near_invite", lang):
                return text.get("near_invite_done", lang, n=0)
            if str(lock.get("callback_data") or "").startswith("rb:nm:"):
                return lock.get("chosen_label")
            return text.get("lock_sent", lang, time=vntime.now().strftime("%H:%M"))
        return f"✓ {lock['chosen_label']}"

    @staticmethod
    def again(lang):
        return text.get("lock_again", lang)

    @staticmethod
    def toast(kind, lang):
        return text.get("lock_toast_sent" if kind == "G" else "lock_toast_chosen", lang)

    @staticmethod
    def too_late(lang):
        return text.get("lock_too_late", lang)


_LOCK_UI = choice_lock_ui.ChoiceLockUI(
    "renter", RENTER_LOCK_REGISTRY, _RenterLockTexts, locked_cb=RENTER_LOCK_CALLBACK,
    unlock_cb=RENTER_UNLOCK_CALLBACK, lang_of=_lang)


async def on_callback(update, context):
    return await _LOCK_UI.handle(update, context, _dispatch_callback)


# SECFIX15b M11 (Khanh 15/11): more than FLOOD_LIMIT messages a minute from one person -> the extras are dropped
# before any handler runs, and the person is told once a minute, in their language.
FLOOD_LIMIT = 20
from core.flood_gate import FloodCounter, FloodGate  # noqa: E402
# Module-level so the count survives build_application being called again; every message counts (M11).
_flood = FloodCounter(FLOOD_LIMIT, lambda: vntime.now().timestamp(),  # ui-timer
                      limit_fn=lambda: db_settings.get("FLOOD_LIMIT"))


async def flood_guard(update, context):
    """Runs only for a message over the limit: tell the person once a minute, then stop every other handler."""
    if _flood.notice_due(update.effective_user.id):
        try:
            await update.message.reply_text(text.get("too_fast", _lang(update)))
        except Exception:
            pass
    raise ApplicationHandlerStop


async def apologize_for_late_update(update, context):
    """Tell one renter an update waited at Telegram; continue to the normal handler."""
    message = getattr(update, "message", None)  # a button tap carries the OLD message date, so only fresh-text updates count
    chat = getattr(update, "effective_chat", None)
    sent_at = getattr(message, "date", None)
    if message is None or chat is None or sent_at is None:
        return
    sent_ts = sent_at.timestamp() if hasattr(sent_at, "timestamp") else sent_at
    from db import late_reply
    if late_reply.claim_now("renter", chat.id, sent_ts):
        await context.bot.send_message(chat.id, text.get("late_reply_apology", _lang(update)))


async def release_not_started(update, context):
    """Any private renter interaction proves the new bot may initiate future sends."""
    user = getattr(update, "effective_user", None)
    if user is not None and not getattr(user, "is_bot", False) and _private(update):
        from renter import renter_notify
        renter_notify.release_not_started(user.id)


async def on_error(update, context):
    """PRODFIX 19/11 viec 2: application-wide error handler of the renter bot (same shape as bot.py on_error of
    the broker bot): full traceback to the log, one short apology in the renter's language, private chat only."""
    import logging
    from telegram.error import BadRequest
    log = logging.getLogger(__name__)
    err = getattr(context, "error", None)
    if isinstance(err, BadRequest) and "message is not modified" in str(err).lower():
        return
    log.error("renter bot: unhandled error while handling update %r: %r",
              getattr(update, "update_id", update), err,
              exc_info=(type(err), err, err.__traceback__) if err else None)
    if update is None or not hasattr(update, "effective_chat"):
        return
    try:
        query = getattr(update, "callback_query", None)
        if query is not None:
            try:
                await query.answer()
            except Exception:
                pass
        chat = getattr(update, "effective_chat", None)
        if chat is not None and getattr(chat, "type", None) == "private":
            try:
                lang = _lang(update)
            except Exception:
                lang = "en"
            await context.bot.send_message(chat.id, text.get("error_generic", lang))
    except Exception as exc:  # never let the error handler raise
        log.warning("renter bot: error reply failed: %r", exc)


def build_application(token):
    # FLOODFIX 2 (Khanh 16/11): different renters at once, each renter's updates in order (same processor as
    # the broker bot). Measured on staging 16/11: one renter's flood (AI ~2-3 s/message in to_thread) made
    # every other renter wait behind it.
    from core.concurrency import PerUserUpdateProcessor
    from renter import renter_menu
    from tgkit import tg_retry  # TGNETRETRY 20/11: retry short network trouble, same class as the broker bot
    tg_retry.set_bot_kind("renter")
    app = (Application.builder().token(token).request(tg_retry.make_request())
           .get_updates_request(tg_retry.make_get_updates_request())
           .concurrent_updates(PerUserUpdateProcessor())
           .post_init(renter_menu.post_init).build())
    # Group -1 gate matches ONLY a message over the limit, so a normal message still reaches the handler that
    # matches it first (CB3 contact order unchanged).
    from core import group_guard  # GROUPGUARD 29/11: the renter bot answers private chats only
    app.add_handler(TypeHandler(Update, release_not_started), group=-5)
    group_guard.register(app)
    from core import renter_gate  # RENTERGATE 05/12: renters outside the trial read «sắp mở» (group -4)
    renter_gate.install(app)
    from core import renter_consent_gate
    renter_consent_gate.install(app)
    app.add_handler(FloodGate(_flood, flood_guard), group=-2)
    app.add_handler(TypeHandler(Update, apologize_for_late_update), group=-1)
    app.add_handler(CommandHandler("start", on_start))
    app.add_handler(CommandHandler("my", on_my))
    app.add_handler(CommandHandler("me", on_me))
    app.add_handler(CommandHandler("cancel", on_cancel))
    app.add_handler(CallbackQueryHandler(on_callback, pattern=r"^rb:"))
    app.add_handler(CallbackQueryHandler(renter_consent_gate.on_callback, pattern=r"^rc:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(MessageHandler(filters.CONTACT, on_contact))
    app.add_handler(MessageHandler(~filters.TEXT & ~filters.COMMAND, on_media))
    app.add_error_handler(on_error)
    from renter.feat_renter_outbox import renter_tick
    app.job_queue.run_repeating(renter_tick, interval=30, first=0)
    from renter.feat_share_guest import share_guest_tick      # FLOWFIX-C 29/11: broker's answer to a /s/ renter
    app.job_queue.run_repeating(share_guest_tick, interval=30, first=5, name="share_guest_tick")
    from tgkit import bot_health_monitor
    app.job_queue.run_repeating(bot_health_monitor.monitor_job, interval=30, first=30,
                                name="telegram_bot_health", data={"bot_kind": "renter"})
    return app
