"""Transport and final eligibility checks for renter notices."""
import logging
import datetime as dt
import html
import json
from zoneinfo import ZoneInfo

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo

from db import core as _core

from renter import renter_notify
from renter import renter_kept
from renter import renter_prep
from renter import renter_text
from core.utils import webapp_url


def _now():
    """The shared clock read at call time (OFFERBAL 07/12): a name bound at import kept the clock of whatever patched
    db.core._now first, so a later fake clock (tests) or a reload was not seen. Patching this name still works."""
    return _core._now()


VN = ZoneInfo("Asia/Ho_Chi_Minh")
# Notices sent as HTML: their copy carries <b>button names</b> (RENTERCOPY 07/12); every slot is escaped by renter_text.get.
HTML_KINDS = frozenset((renter_prep.EVENING_KIND, renter_prep.SOON_KIND, "notice:proposals", "notice:times_sent",
                        "notice:booked", "notice:viewing_changed", "notice:declined", "notice:broker_silent",
                        "notice:round_full", "notice:expired", "notice:request_created_web"))
def _at(value, lang="vi"):
    return renter_text.stamp_text(dt.datetime.fromtimestamp(float(value or 0), VN), lang)


def _button(label, path):
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, web_app=WebAppInfo(url=webapp_url(path, ui="v3")))]] )


def _new_request_markup(lang):
    """RENTERFIX4: an expired request always offers the way to start a new one (there is no extend)."""
    return InlineKeyboardMarkup([[InlineKeyboardButton(
        renter_text.get("btn_new_request", lang), callback_data="rb:new:go")]])


def _round_full_buttons(request_id, lang, more="—"):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton(renter_text.get("btn_request_more_n", lang, more=more),
                              callback_data="rb:more:" + request_id)],
        [InlineKeyboardButton(renter_text.get("btn_offers", lang),
                              web_app=WebAppInfo(url=webapp_url("/offers/" + request_id, ui="v3")))],
    ])


def _prep_buttons(request_id, lang, *, questions=False):
    rows = [[InlineKeyboardButton(
        renter_text.get("prep_view_schedule", lang),
        web_app=WebAppInfo(url=webapp_url("/booked/" + request_id, ui="v3")))]]
    if questions:
        tail = request_id[3:] if request_id.startswith("rr:") else request_id
        rows.append([InlineKeyboardButton(
            renter_text.get("prep_show_questions", lang), callback_data="rb:pq:" + tail)])
    return InlineKeyboardMarkup(rows)


def _cancelled_home_key(request_id, viewing_id):
    """Offer code of the first home of a viewing that this request shortlisted (None when unknown)."""
    if not viewing_id:
        return None
    from contextlib import closing
    from db.core import connect
    from db import renter
    with closing(connect()) as conn:
        row = conn.execute("SELECT listing_ids,listing_id FROM viewings WHERE id=?", (viewing_id,)).fetchone()
        if not row:
            return None
        try:
            ids = json.loads(row["listing_ids"] or "[]")
        except ValueError:
            ids = []
        ids = [str(i) for i in (ids or ([row["listing_id"]] if row["listing_id"] else []))]
        mine = {str(r[0]) for r in conn.execute("SELECT listing_id FROM renter_shortlist WHERE request_id=?", (request_id,))}
    for listing_id in ids:
        if listing_id in mine:
            return renter.offer_code(request_id, "home", listing_id)
    return None


def _price_tail(lang, broker, payload, request_id=None):
    name = ((broker or {}).get("display_name") or (broker or {}).get("name") or "") if broker else ""
    extra = renter_text.booked_price_lines(lang, name, dict(payload, request_id=request_id))
    return ("\n" + "\n".join(html.escape(line, quote=False) for line in extra)) if extra else ""


def _booked_body(lang, broker, titles, payload):
    """RENTERCOPY 07/12 (B3): who confirmed, then time / homes / phone on their own lines, then the reminders and where
    to say "can't make it". A line with nothing to show is left out."""
    name = ((broker or {}).get("display_name") or (broker or {}).get("name") or "") if broker else ""
    lines = [renter_text.get("notice_booked_head", lang, broker=name) if name
             else renter_text.get("notice_booked_head_noname", lang),
             "🕒 " + html.escape(_at(payload.get("slot_at"), lang), quote=False)]
    homes = ", ".join(x for x in titles if x)
    if homes:
        lines.append("🏠 " + html.escape(homes, quote=False))
    if broker and broker["phone"]:
        lines.append("📞 " + html.escape(str(broker["phone"]), quote=False))
    lines.append(renter_text.get("notice_booked_tail", lang, btn=renter_text.get("prep_view_schedule", lang)))
    return "\n".join(lines)


def _content(row, request):
    lang = request["language"] if request["language"] in ("vi", "en", "ru", "zh", "ko") else "vi"
    payload = json.loads(row["payload"] or "{}")
    kind = row["kind"]
    if kind == "notice:request_created_web":      # RCREATE: the request made in the mini app, shown as the bot's saved card
        from renter.feat_renter import _saved_view
        return _saved_view(request["id"], lang)
    if kind == "notice:askq_answer":
        from renter import renter_askq
        content = renter_askq.notice_content(payload.get("qid"))
        if not content:
            return "", None
        body, label, path = content
        return body, _button(label, path)
    if kind in (renter_prep.EVENING_KIND, renter_prep.SOON_KIND):
        content = renter_notify.prep_content(
            request["id"], lang, kind, payload, now=_now())
        return content["body"], _prep_buttons(
            request["id"], lang, questions=kind == renter_prep.EVENING_KIND)
    if kind == renter_kept.KEEP_ASK_KIND:
        from renter.feat_renter import keep_ask_content
        body, markup = keep_ask_content(request["id"], lang)
        if payload.get("expired"):
            body = renter_text.get("notice_expired_short", lang) + "\n\n" + body
        return body, markup
    if kind == "notice:debrief_ask":
        from renter.feat_renter import debrief_ask_content
        return debrief_ask_content(
            request["renter_telegram_id"], request["id"], payload.get("viewing_id"), lang, _now())
    if kind == renter_notify.REVIEW_ASK_KIND:
        from renter.feat_renter import review_ask_content
        return review_ask_content(
            request["renter_telegram_id"], request["id"], payload.get("viewing_id"), lang, _now())
    if kind in ("notice:followup_remind", "notice:followup_movein"):
        from db import renter
        from renter.feat_renter import followup_content
        listing_id = str(payload.get("listing_id") or "")
        home_key = renter.offer_code(request["id"], "home", listing_id)
        stage = "progress" if kind == "notice:followup_remind" else "moved"
        return followup_content(
            request["renter_telegram_id"], request["id"], home_key, lang, stage,
            source="t4" if stage == "progress" else "t5", debrief=False)
    if kind == "notice:deal_check":
        # DEAL30 D8: one neutral question; the buttons carry only the home and the renter's own answer
        from renter import renter_deal_check
        from db import renter
        listing_id = payload.get("listing_id") or ""
        tail = request["id"][3:] if request["id"].startswith("rr:") else request["id"]
        rows = [[InlineKeyboardButton(renter_text.get("answer_deposited_signed" if name == "deposited" else "deal_check_" + name, lang),
                                      callback_data=f"rb:dc:{tail}:{code}:{listing_id}")]
                for code, name in (("d", "deposited"), ("n", "negotiating"), ("x", "not_renting"))]
        # RUIFIX8 1: one more button opens the web screen of this very home (the same one startapp dc_ opens).
        home_key = renter.offer_code(request["id"], "home", str(listing_id))
        rows.append([InlineKeyboardButton(
            renter_text.get("deal_check_open", lang),
            web_app=WebAppInfo(url=webapp_url("/deal/" + request["id"] + "/" + home_key, ui="v3")))])
        return (renter_text.get("deal_check_ask", lang, home=renter_deal_check.home_label(listing_id)),
                InlineKeyboardMarkup(rows))
    if kind == "notice:renew_ask":
        # FEERENEW 13/12: one question about 7 days before the lease of a TrueNest deal ends (db.deal_renewal)
        from db import deal_renewal
        hexid = str(payload.get("deal_id") or "").split(":", 1)[-1]
        try:
            ends = dt.date.fromisoformat(str(payload.get("ends") or ""))
        except ValueError:
            return "", None
        rows = [[InlineKeyboardButton(renter_text.get("renew_" + name, lang), callback_data=f"rb:rn:{hexid}:{code}")
                 for code, name in (("s", "stay"), ("l", "leave"))]]
        return (renter_text.get("renew_ask", lang, home=deal_renewal.home_label(payload.get("listing_id")),
                                date=renter_text.day_text(ends, lang)),
                InlineKeyboardMarkup(rows))
    if kind == "notice:debrief_remind":
        broker, _titles = renter_notify.booking_details(request["id"], payload.get("broker_id"))
        broker_name = ((broker or {}).get("display_name") or (broker or {}).get("name") or "")
        date = renter_text.day_text(dt.datetime.fromtimestamp(float(payload.get("slot_at") or 0), VN), lang)
        return renter_text.get("debrief_remind", lang, broker=broker_name, date=date), _button(
            renter_text.get("debrief_reply", lang), "/debrief/" + request["id"])
    if kind == "notice:debrief_done":
        from renter.feat_renter import debrief_done_content
        return debrief_done_content(request["renter_telegram_id"], request, lang, _now())
    if kind == "notice:price_changed":
        return payload.get("question") or "", price_changed_markup(payload.get("key"), payload.get("price_vnd"), lang)
    if kind == "notice:listing_changed":          # RENTNOTIFY: price / bedrooms / rented, one notice each
        import db
        from renter import renter_offers
        from renter import renter_listing_watch
        listing = db.get_listing(payload.get("listing_id")) or {}
        home = renter_offers.safe_title(renter_offers.schema.normalize_parsed(listing.get("parsed") or {}), lang)
        change, extra = payload.get("change"), {}
        full = None
        if change in ("price", "bedrooms"):      # RENTNOTIFY4 2: say so when the new value breaks a hard want
            from db import renter as renter_db
            full = renter_db.get_request(request["id"]) or request
            flags = renter_offers.mismatch_flags(listing, full, renter_offers._today(_now()))
            extra = {"budget": flags["budget_vnd"] if change == "price" else None,
                     "bedrooms_miss": change == "bedrooms" and flags["bedrooms_miss"]}
        elif change == "rented":                 # RENTNOTIFY4 3: a cancelled viewing and similar homes, in the one notice
            cancelled = payload.get("viewing_cancelled") or {}
            reopened = bool(payload.get("reopened"))
            extra = {"at": _at(cancelled["slot_at"], lang) if cancelled.get("slot_at") else None, "reopened": reopened,
                     "similar": () if reopened else renter_listing_watch.similar_homes(
                         request["id"], payload.get("listing_id"), _now())}
        body = renter_text.listing_changed_text(lang, change, home, payload.get("old"), payload.get("new"), **extra)
        rows = [[InlineKeyboardButton(renter_text.get("btn_offers", lang), web_app=WebAppInfo(
            url=webapp_url("/offers/" + request["id"], ui="v3")))]]
        if change in ("price", "bedrooms"):      # RENTNOTIFY4 1: two answers; the offers button above stays
            rows.append([InlineKeyboardButton(renter_text.listing_change_more(lang, "keep"),
                                              callback_data="rb:lc:k:%s" % row["id"]),
                         InlineKeyboardButton(renter_text.listing_change_more(lang, "skip"),
                                              callback_data="rb:lc:s:%s" % row["id"])])
        return body, InlineKeyboardMarkup(rows)
    if kind == "notice:proposals":
        if payload.get("brokers"):           # RENTERMSG2 (Khanh 02/12): greeting, homes + agents, the request, next step
            from db import renter as renter_db
            from renter import renter_stock
            need = renter_stock.need_line(renter_db.get_request(request["id"]) or request, lang, move_in=False)
            body = renter_text.notice_offers_text(payload.get("count", 0), payload["brokers"], need, lang)
        else:                                # a row queued before RENTERMSG2 that skipped the send-time recount
            body = renter_text.notice_proposals_text(payload.get("count", 0), lang)
        return body, _button(
            renter_text.get("btn_offers", lang), "/offers/" + request["id"])
    if kind in ("notice:auto_more", "notice:auto_none"):
        # OFFERBAL (Khanh 07/12): OB5 after TrueNest invited more agents by itself; or, nobody left, the truth (approved
        # 07/12). Same words as the box above the offers list (bot = mini app), the offers button of mock 08.
        return (renter_text.get("notice_auto_more" if kind == "notice:auto_more" else "notice_auto_none", lang),
                _button(renter_text.get("btn_offers", lang), "/offers/" + request["id"]))
    if kind == "notice:round_full":
        # RENTERCOPY 07/12 (B11): how many agents answered (this round's cap) and how many one more round opens
        from db import lead_priority
        ids = json.loads(request["match_request_ids"] or "[]") if "match_request_ids" in request.keys() else []
        cap = lead_priority.round_state(ids[0], _now())["cap"] if ids else "—"
        more = lead_priority.brokers_per_round()
        return (renter_text.get("notice_round_full", lang, n=cap, more=more),
                _round_full_buttons(request["id"], lang, more))
    if kind == "notice:no_offer":
        # KHO 05/11: one message; with matching homes in the stock it carries the area price line and the stock button.
        from renter import renter_stock
        from db import renter as renter_db
        body, label, path = renter_stock.no_offer_message(
            renter_db.get_request(request["id"]) or request, lang, int(payload.get("stage") or 1))
        from db import near_match
        # RENTERCLOSE: the same Close request road as /me (rb:close -> ask again -> rb:closeyes)
        close_button = InlineKeyboardButton(renter_text.get("btn_close", lang), callback_data="rb:close:" + request["id"])
        close = near_match.notice_invite(
            request["renter_telegram_id"], request["id"], _now())
        if close.get("ok"):
            tail = request["id"][3:] if request["id"].startswith("rr:") else request["id"]
            body += "\n\n" + renter_text.get(
                "near_invite_prompt", lang, n=close["count"], pct=20)
            return body, InlineKeyboardMarkup([
                [InlineKeyboardButton(renter_text.get("btn_near_invite", lang),
                                      callback_data="rb:nm:" + tail)],
                [InlineKeyboardButton(renter_text.get(label, lang),
                                      web_app=WebAppInfo(url=webapp_url(path, ui="v3")))],
                [close_button],
            ])
        return body, InlineKeyboardMarkup([
            [InlineKeyboardButton(renter_text.get(label, lang), web_app=WebAppInfo(url=webapp_url(path, ui="v3")))],
            [close_button]])
    if kind == "notice:nudge":
        return renter_text.get("notice_nudge", lang), _button(
            renter_text.get("btn_offers", lang), "/offers/" + request["id"])
    if kind == "notice:expired":
        return renter_text.get("notice_expired", lang), _new_request_markup(lang)
    if kind == "notice:broker_silent" and int(payload.get("count", 1)) > 1:
        return renter_text.get("notice_broker_silent_many", lang, n=payload["count"]), _button(
            renter_text.get("btn_offers", lang), "/offers/" + request["id"])
    if kind == "notice:declined":
        # RENTERFIX5 T4: say what to do next; the agent stays unnamed (privacy rule of the declined notice)
        gap = " " if lang in renter_text.COPY0707_LANGS else "\n\n"     # RENTERCOPY 07/12 (B6): one paragraph
        return (renter_text.get("notice_declined", lang) + gap + renter_text.get("notice_declined_next", lang),
                _button(renter_text.get("btn_offers", lang), "/offers/" + request["id"]))
    if kind == "notice:broker_silent":
        return renter_text.get(kind.replace(":", "_"), lang), _button(
            renter_text.get("btn_offers", lang), "/offers/" + request["id"])
    if kind == "notice:slots_gone":
        return renter_text.get("notice_slots_passed" if payload.get("passed") else "notice_slots_gone", lang), _button(
            renter_text.get("schedule_title", lang), "/schedule/" + request["id"])
    if kind == "notice:times_sent":               # RENTERTIMESACK (Khanh 02/12): times sent, next step, Edit opens the times
        body = renter_text.notice_times_sent_text(payload.get("slots", 0), payload.get("brokers", 0),
                                                  payload.get("homes", 0), payload.get("held", 0), lang)
        return body, _button(renter_text.get("btn_edit_times", lang), "/schedule/" + request["id"])
    if kind == "notice:booked":
        broker, titles = renter_notify.booking_details(
            request["id"], payload.get("broker_id"))
        details = [_at(payload.get("slot_at"), lang)]
        previous = renter_notify.previous_booked_slot(
            request["id"], payload.get("broker_id"), row["created_at"])
        if broker:
            details.append(broker["display_name"] or broker["name"] or "")
            if broker["phone"]:
                details.append(broker["phone"])
        details.extend(x for x in titles if x)
        if previous:     # RENTERFIX1 K4: a re-confirmed viewing says it replaces the old time
            return renter_text.get("notice_booked_changed", lang, details=" · ".join(details), at=details[0],
                                   old=_at(previous, lang)) + _price_tail(lang, broker, payload, request["id"]), _button(
                renter_text.get("prep_view_schedule", lang), "/booked/" + request["id"])
        if lang in renter_text.COPY0707_LANGS:
            body = _booked_body(lang, broker, titles, payload)
        else:
            body = renter_text.get("notice_booked", lang, details=" · ".join(details))
        return body + _price_tail(lang, broker, payload, request["id"]), _button(       # KHO-RULE 39, 57
            renter_text.get("prep_view_schedule", lang), "/booked/" + request["id"])
    if kind == "notice:viewing_changed":
        cancelled = bool(payload.get("cancelled"))
        key = "notice_viewing_cancelled" if cancelled else "notice_viewing_changed"
        # BR-06 (Khanh 19/11): a cancelled viewing offers "Book another time", which opens the schedule screen
        label = "schedule_book_other" if cancelled else "schedule_title"
        path = "/schedule/" + request["id"]
        if cancelled:
            home = _cancelled_home_key(request["id"], payload.get("viewing_id"))   # BR-06b: the exact home, when known
            path += "/" + home if home else ""
        return renter_text.get(key, lang, at=_at(payload.get("slot_at"), lang)), _button(
            renter_text.get(label, lang), path)
    if kind == "notice:invite_expired":           # FLOWFIX-A F3: nobody answered for 48 hours -> other agents / homes
        return renter_text.get("notice_invite_expired", lang), _button(
            renter_text.get("btn_offers", lang), "/offers/" + request["id"])
    return "", None


def price_changed_markup(key, price_vnd, lang):
    """The two buttons of the price-changed question (decision 40); also used when the bot edits the question in place."""
    return InlineKeyboardMarkup([[
        InlineKeyboardButton(renter_text.price_changed_button("yes", lang), callback_data="rb:pc:y:%s:%s" % (key, price_vnd)),
        InlineKeyboardButton(renter_text.price_changed_button("no", lang), callback_data="rb:pc:n:%s:%s" % (key, price_vnd))]])


async def _renter_tick(ctx):
    now = _now()
    try:       # SPONSOR2: release the credit holds that are due (7 days, request closed, tick box off, home gone, switch off)
        from db import sponsor_offers
        sponsor_offers.release_due(now=now)
    except Exception as exc:       # a failed release is retried by the next tick and must not stop the renter outbox
        logging.getLogger(__name__).warning("sponsor release_due failed: %r", exc)
    from db import renter_consent
    if renter_consent.enabled():
        from core.renter_consent_gate import markup as consent_markup
        from renter import renter_consent_text
        for old in renter_consent.claim_rc8_candidates(now=now):
            if renter_notify.is_not_started(old["renter_telegram_id"]):
                continue
            lang = old["language"] if old["language"] in ("vi", "en", "ru", "zh", "ko") else "en"
            try:
                await ctx.bot.send_message(chat_id=old["renter_telegram_id"], text=renter_consent_text.get("RC8", lang),
                                           reply_markup=consent_markup(lang))
            except Exception as exc:
                from db import outbox_block
                if not outbox_block.is_not_started_error(exc):
                    raise
                renter_notify.mark_not_started(old["renter_telegram_id"], str(exc))
    for item in renter_notify.outbox_batch(now):
        row, request = item["row"], item["request"]
        if renter_consent.enabled() and not renter_consent.has_current(row["renter_telegram_id"]):
            continue
        try:
            text, markup = _content(row, request)
            kwargs = {"chat_id": row["renter_telegram_id"], "text": text, "reply_markup": markup}
            if row["kind"] in HTML_KINDS:
                kwargs["parse_mode"] = "HTML"
            await ctx.bot.send_message(**kwargs)
        except Exception as exc:
            name = type(exc).__name__
            retry = getattr(exc, "retry_after", 0)
            retry = retry.total_seconds() if hasattr(retry, "total_seconds") else float(retry or 0)
            renter_notify.mark_failed(row["id"], now, name, retry, error=exc)
            from db import outbox_block
            if (row["kind"] == "notice:askq_answer" and name == "Forbidden"
                    and not outbox_block.is_not_started_error(exc)):
                from renter import renter_askq
                renter_askq.mark_renter_delivery(json.loads(row["payload"] or "{}").get("qid"), "blocked")
        else:
            renter_notify.mark_sent(row["id"], now)
            if row["kind"] == "notice:askq_answer":
                from renter import renter_askq
                renter_askq.mark_renter_delivery(json.loads(row["payload"] or "{}").get("qid"), "sent")
    try:        # RENTWAIT 13/12: the one «TrueNest is open» message to renters turned away before (db/rentwait.py)
        from db import rentwait
        await rentwait.send_due(ctx.bot, now)
    except Exception as exc:  # noqa: BLE001 - retried by the next tick; must not stop the renter outbox
        logging.getLogger(__name__).warning("rentwait send_due failed: %r", exc)


def renter_tick(ctx):
    """Return the job coroutine, also tolerating sync greenlet event-loop bridges."""
    import asyncio
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop is not None and asyncio.current_task(loop=loop) is None:
        # A synchronous greenlet bridge may own this thread's loop marker even
        # though no task is executing. Run the job on an isolated loop without
        # disturbing the bridge's loop, which it still needs for later calls.
        import threading
        outcome = []
        def run_isolated():
            try:
                outcome.append((True, asyncio.run(_renter_tick(ctx))))
            except BaseException as exc:
                outcome.append((False, exc))
        worker = threading.Thread(target=run_isolated)
        worker.start()
        worker.join()
        if not outcome[0][0]:
            raise outcome[0][1]
        return outcome[0][1]
    return _renter_tick(ctx)
