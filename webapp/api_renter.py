"""Thin HTTP adapters for renter request editing."""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))

from renter import renter_request_view
from renter import renter_text
from renter import renter_rules
from renter import renter_offers
from renter import renter_schedule
from renter import broker_review
from renter import renter_debrief
from renter import renter_deal_screen
from renter import renter_kept
from renter import renter_profile
from renter import renter_stock
from renter import renter_hub
from renter import renter_askq
from geo.market_cells import market_for_request
from db.core import _now


def sponsored_state(tg_id, lang):
    """SPONSOR2 H6: the tick box for the form and the privacy page: {show, on}, plus its words in the screen language."""
    from db import sponsor_offers
    return ({"show": sponsor_offers.enabled(), "on": sponsor_offers.opted_in(tg_id)},
            {kind: renter_text.get(kind, lang) for kind in
             ("sponsored_optin", "sponsored_note", "sponsored_privacy", "sponsored_what", "sponsored_what_link",
             "sponsored_label", "sponsored_title", "sponsored_privacy_group")})


def post_sponsored(tg_id, body, now=None):
    """SPONSOR2 H6: POST /api/renter/sponsored {on}; the same row the bot writes, channel renter_app."""
    from db import sponsor_offers
    on = body.get("on") if isinstance(body, dict) else None
    if not isinstance(on, bool):
        return {"error": "bad_field", "reason": "invalid"}, 400
    if not sponsor_offers.enabled():
        return {"error": "sponsor_closed"}, 403
    lang = renter_rules.known_language(tg_id) or "vi"
    sponsor_offers.set_opt_in(tg_id, on, "renter_app", lang, _now() if now is None else now)
    return {"ok": True, "on": sponsor_offers.opted_in(tg_id)}, 200


def get_request(tg_id, request_id, now=None, photo_token=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    if not row:
        return {"error": "not_found"}, 404
    page = renter_rules.edit_page(row, now)
    lang = page["lang"]
    sponsored, sponsored_texts = sponsored_state(tg_id, lang)
    pin = (page["request"]["fields"] or {}).get("near")
    if pin:      # RENTMAP 08/12: where the saved pin sits in the fixed map frame
        from geo import near as near_geo
        x, y = near_geo.frame_from_point(pin["lat"], pin["lon"])
        page["near_frame"] = {"x": x, "y": y}
    return {**page, "sponsored": sponsored, "sponsored_texts": sponsored_texts,
            "summary": renter_request_view.summary(page["request"]["fields"], page["request"], lang),
            "stock": renter_request_view.stock_card(row, now, photo_token, lang),
            "market": market_for_request(row.get("parsed_fields"))}, 200


def put_request(tg_id, request_id, body, now=None):
    now = _now() if now is None else now
    changes = body.get("changes") if isinstance(body, dict) else None
    result = renter_rules.edit_request(tg_id, request_id, changes, now)
    if result.get("ok"):
        row = renter_rules.owned_request(tg_id, request_id)
        return {"ok": True, "changed": result["changed"],
                "free_text_notice": result.get("free_text_notice", ""),
                **renter_rules.edit_page(row, now)}, 200
    reason = result.get("reason")
    if reason == "not_found":
        return {"error": "not_found"}, 404
    if reason == "invalid":
        fields = [dict(item, reason=item["code"], error_vi=item["text"])
                  for item in result["errors"]]
        return {"error": "bad_field", "reason": "invalid", "errors": result["errors"],
                "fields": fields,
                "text": result["text"]}, 400
    if reason in ("not_editable", "limit_reached", "below_proposed"):
        data = {"error": reason, "text": result["text"], "why": result.get("why", reason)}
        for key in ("proposed", "min_allowed"):
            if key in result:
                data[key] = result[key]
        return data, 409
    return {"error": "bad_field", "text": result.get("text", "")}, 400


def post_close(tg_id, request_id, body, now=None):
    """RENTERCLOSE: the renter closes his own request. Closing twice answers 200 with already=true, never an error."""
    now = _now() if now is None else now
    reason = body.get("reason") if isinstance(body, dict) else None
    if reason not in (None, "") and reason not in renter_rules.CLOSE_REASONS:
        return {"error": "bad_reason", "text": "Lý do không hợp lệ."}, 400
    result = renter_rules.close_request_for(tg_id, request_id, now)
    if result in ("not_found", "not_yours"):
        return {"error": "not_found"}, 404
    if reason:
        renter_rules.record_close_reason(tg_id, request_id, reason, now)
    return {"ok": True, "status": "closed", "already": result == "already_closed"}, 200


def get_offers(tg_id, request_id, now=None, photo_token=None, area=None, price_max=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    if not row:
        return {"error": "not_found"}, 404
    try:
        if price_max not in (None, ""):
            if isinstance(price_max, bool) or not str(price_max).isdigit() or int(price_max) <= 0:
                raise ValueError("bad_price_max")
            price_max = int(price_max)
        else:
            price_max = None
        result = renter_offers.offers_page(row, now, photo_token, area=area or None, price_max=price_max)
    except (TypeError, ValueError) as exc:
        return {"error": "bad_filter", "reason": str(exc) or "bad_filter"}, 400
    renter_hub.mark_seen(request_id, "offers", now)
    return result, 200


def get_me(tg_id, now=None, request_id=None, first_name=None, photo_token=None):
    result = renter_hub.hub_state(tg_id, _now() if now is None else now,
                                  request_id=request_id, first_name=first_name,
                                  photo_token=photo_token)
    if result is None:
        return {"error": "not_found"}, 404
    sponsored, sponsored_texts = sponsored_state(tg_id, result.get("lang") or "vi")      # SPONSOR2: /me/privacy switch
    return dict(result, sponsored=sponsored, sponsored_texts=sponsored_texts), 200


def get_language(tg_id):
    """LANGFIX2: the language the bot talks to this renter in (latest request), or null when there is none.
    A tiny call the app makes before it draws any words, so the first open never shows the Telegram language first."""
    return {"lang": renter_rules.known_language(tg_id)}, 200


def post_language(tg_id, body):
    language = renter_rules.save_chosen_language(tg_id, (body or {}).get("language") if isinstance(body, dict) else None)
    if language is None:
        return {"error": "bad_field", "reason": "invalid"}, 400
    return {"ok": True, "language": language}, 200


def get_profile(tg_id, first_name=None, now=None):
    page = renter_profile.page(tg_id, first_name, _now() if now is None else now)
    sponsored, sponsored_texts = sponsored_state(tg_id, page.get("lang") or "vi")
    return dict(page, sponsored=sponsored, sponsored_texts=sponsored_texts), 200


def post_profile_delete(tg_id, now=None):
    return renter_profile.delete(tg_id, _now() if now is None else now)


def get_history(tg_id, request_id, now=None):
    result = renter_hub.history(tg_id, request_id, _now() if now is None else now)
    return (result, 200) if result is not None else ({"error": "not_found"}, 404)


def post_skip(tg_id, request_id, body, now=None):
    if not isinstance(body, dict) or not isinstance(body.get("key"), str) or not body["key"]:
        return {"error": "bad_field", "reason": "invalid"}, 400
    row = renter_rules.owned_request(tg_id, request_id)
    return renter_offers.skip_home(row, body["key"], _now() if now is None else now) if row else ({"error": "not_found"}, 404)


def post_unskip(tg_id, request_id, body, now=None):
    if not isinstance(body, dict) or not isinstance(body.get("key"), str) or not body["key"]:
        return {"error": "bad_field", "reason": "invalid"}, 400
    row = renter_rules.owned_request(tg_id, request_id)
    return renter_offers.unskip_home(row, body["key"], _now() if now is None else now) if row else ({"error": "not_found"}, 404)


def post_more(tg_id, request_id, now=None):
    result = renter_rules.request_more(
        tg_id, request_id, _now() if now is None else now)
    if result.get("ok"):
        return result, 200
    status = 404 if result.get("reason") == "not_found" else 409
    return {"error": result.get("reason", "not_allowed")}, status


def post_near(tg_id, request_id, now=None):
    result = renter_rules.invite_near(
        tg_id, request_id, _now() if now is None else now)
    if result.get("ok"):
        return result, 200
    status = 404 if result.get("reason") == "not_found" else 409
    return {"error": result.get("reason", "not_allowed")}, status


def get_offer_home(tg_id, request_id, offer, now=None, photo_token=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    result = renter_offers.home_page(row, offer, now, photo_token) if row else None
    return (result, 200) if result else ({"error": "not_found"}, 404)


def post_offer_ask(tg_id, request_id, offer, body, now=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    return renter_askq.ask(row, offer, body, now) if row else ({"error": "not_found"}, 404)


def get_offer_ask(tg_id, request_id, offer, now=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    if not row:
        return {"error": "not_found"}, 404
    result = renter_askq.list_items(row, offer, now)
    return (result, 200) if result is not None else ({"error": "not_found"}, 404)


def post_shortlist(tg_id, request_id, body, now=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    if not row:
        return {"error": "not_found"}, 404
    keys = body.get("keys") if isinstance(body, dict) else None
    return renter_offers.save_shortlist(row, keys, now)


def get_stock(tg_id, request_id, now=None, photo_token=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    return (renter_stock.stock_page(row, now, photo_token), 200) if row else ({"error": "not_found"}, 404)


def post_stock_ask(tg_id, request_id, body, now=None):
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    if not row:
        return {"error": "not_found"}, 404
    if not isinstance(body, dict):
        return {"error": "bad_field", "reason": "invalid"}, 400
    return renter_stock.ask(row, body.get("keys"), now, body.get("seen_prices"))


def post_stock_skip(tg_id, request_id, body, now=None):
    """RENTERFIX 12/12: «Bỏ căn này» on the price-changed question in the app; the bot stops asking it."""
    now = _now() if now is None else now
    row = renter_rules.owned_request(tg_id, request_id)
    if not row:
        return {"error": "not_found"}, 404
    if not isinstance(body, dict):
        return {"error": "bad_field", "reason": "invalid"}, 400
    return renter_stock.skip_changed(row, body.get("key"), body.get("price_vnd"), now)


def get_schedule(tg_id, request_id, now=None, username=None, photo_token=None, home=None):
    result = renter_schedule.schedule_page(
        tg_id, request_id, _now() if now is None else now, username=username,
        photo_token=photo_token, home=home)
    return (result, 200) if result is not None else ({"error": "not_found"}, 404)


def get_booked(tg_id, request_id, now=None, photo_token=None):
    result = renter_schedule.booked_page(
        tg_id, request_id, _now() if now is None else now, photo_token=photo_token)
    return (result, 200) if result is not None else ({"error": "not_found"}, 404)


def get_contacts(tg_id, request_id, now=None):
    result = renter_schedule.contacts_page(
        tg_id, request_id, _now() if now is None else now)
    return (result, 200) if result is not None else ({"error": "not_found"}, 404)


def get_kept(tg_id, request_id, now=None):
    result = renter_kept.page(tg_id, request_id, _now() if now is None else now)
    if result is None:
        return {"error": "not_found"}, 404
    from renter import renter_text
    return {**result, "texts": renter_text.public_schedule_texts(result["lang"])}, 200


def post_kept(tg_id, request_id, body, now=None):
    if not isinstance(body, dict):
        return {"error": "bad_field", "reason": "invalid"}, 400
    return renter_kept.answer(tg_id, request_id, body.get("choice"), _now() if now is None else now)


def get_debrief(tg_id, request_id, now=None):
    result = renter_debrief.page(tg_id, request_id, _now() if now is None else now)
    return (result, 200) if result is not None else ({"error": "not_found"}, 404)


def post_debrief(tg_id, request_id, body, now=None):
    if not isinstance(body, dict):
        return {"error": "bad_field", "reason": "bad_answers"}, 400
    finish = body.get("finish", False)
    if type(finish) is not bool:
        return {"error": "bad_field", "reason": "bad_done"}, 400
    return renter_debrief.record(
        tg_id, request_id, body.get("home"), body.get("verdict"),
        tags=body.get("tags", ()), reason=body.get("reason"), note=body.get("note"),
        now=_now() if now is None else now, finish=finish)


def post_debrief_clear_note(tg_id, request_id, body, now=None):
    """B3: POST /api/renter/debrief/{request}/clear-note {"home"}: delete the saved note of one home."""
    if not isinstance(body, dict):
        return {"error": "bad_field", "reason": "invalid"}, 400
    return renter_debrief.clear_note(tg_id, request_id, body.get("home"), now=_now() if now is None else now)


def post_review(tg_id, request_id, body, now=None):
    """B8: POST /api/renter/review/{request} {"viewing", "stars": 1..5 | null, "tags": [codes]}. Free text is ignored."""
    if not isinstance(body, dict):
        return {"error": "bad_field", "reason": "bad_review"}, 400
    return broker_review.record_stars(
        tg_id, request_id, body.get("viewing"), body.get("stars"), "web", _now() if now is None else now,
        tags=body.get("tags", ()))


def get_deal_check(tg_id, request_id, home_key, now=None):
    return renter_deal_screen.page(tg_id, request_id, home_key, _now() if now is None else now)


def post_deal_check(tg_id, request_id, home_key, body, now=None):
    return renter_deal_screen.answer(tg_id, request_id, home_key, body, _now() if now is None else now)


def post_followup(tg_id, request_id, body):
    """RENTERUI6: the web door of S9b T1/T2/T3; the rule is renter_followup.record (shared with the bot)."""
    try:
        from renter import renter_followup
    except ImportError:
        return {"error": "not_implemented"}, 501
    web_answer = getattr(renter_followup, "web_answer", None)
    if web_answer is None:
        return {"error": "not_implemented"}, 501
    return web_answer(tg_id, request_id, body)


def post_schedule(tg_id, request_id, body, now=None, username=None):
    return renter_schedule.save_schedule(
        tg_id, request_id, body, _now() if now is None else now, username=username)


def post_cancel_schedule(tg_id, request_id, body, now=None):
    key = body.get("key") if isinstance(body, dict) else None
    return renter_schedule.cancel_booking(tg_id, request_id, key, _now() if now is None else now)


def get_viewing(broker_id, request_id, now=None):
    result = renter_schedule.broker_page(broker_id, request_id, _now() if now is None else now)
    return (result, 200) if result is not None else ({"error": "not_found"}, 404)


def post_confirm(broker_id, request_id, body, now=None):
    body = body if isinstance(body, dict) else {}
    return renter_schedule.confirm(broker_id, request_id, body.get("slot_at"), _now() if now is None else now,
                                   agreed_prices=body.get("agreed_prices"), listing_ids=body.get("listing_ids"))


def post_decline(broker_id, request_id, now=None):
    return renter_schedule.decline(broker_id, request_id, _now() if now is None else now)


def get_near_map(tg_id, lang=None):
    """RENTMAP 08/12: the fixed signed map frame for pinning a point; map=None when the map keys are absent."""
    from geo import map_google, near
    lang = lang if lang in ("vi", "en", "ru", "zh", "ko") else (renter_rules.known_language(tg_id) or "vi")
    return {"map": map_google.fixed_map(lang=lang),
            "radius": {"min": near.RADIUS_MIN_KM, "max": near.RADIUS_MAX_KM, "step": near.RADIUS_STEP_KM,
                       "quick": list(near.QUICK_RADII_KM)}}, 200


def get_near_tap(x, y):
    """A tap at (x%, y%) of the fixed frame -> the rounded point."""
    from geo import near
    try:
        x, y = float(x), float(y)
    except (TypeError, ValueError):
        return {"error": "bad_field"}, 400
    if not (0 <= x <= 100 and 0 <= y <= 100):
        return {"error": "bad_field"}, 400
    lat, lon = near.point_from_frame(x, y)
    return {"lat": lat, "lon": lon}, 200


def get_near_search(q):
    from geo import near
    places = near.search_places(q or "")
    for place in places:
        place["x"], place["y"] = near.frame_from_point(place["lat"], place["lon"])
    return {"places": places}, 200


def post_near(tg_id, body, now=None):
    """RENTMAP 08/12: POST /api/renter/near {lat, lon, radius_km} -> {near, sentence, areas}. Reads, saves nothing;
    the page then sends the request edit with near (+ areas) like any other field."""
    now = _now() if now is None else now
    if not isinstance(body, dict):
        return {"error": "bad_field"}, 400
    lang = renter_rules.known_language(tg_id) or "vi"
    result = renter_rules.read_pin(tg_id, body.get("lat"), body.get("lon"), body.get("radius_km"), now, lang)
    if not result["ok"]:
        kind = "edit_err_out_of_range" if result["reason"] == "out_of_range" else "near_outside"
        text = (renter_text.get("edit_err_out_of_range", lang, field="near") if kind == "edit_err_out_of_range"
                else renter_text.get("near_outside", lang))
        return {"error": "bad_field", "reason": result["reason"], "text": text}, 400
    from geo import near as near_geo
    x, y = near_geo.frame_from_point(result["near"]["lat"], result["near"]["lon"])
    return {**{key: result[key] for key in ("near", "sentence", "areas")}, "frame": {"x": x, "y": y}}, 200


def get_near_mapmode(now=None):
    """RENTMAP 08/12: {"mode": "dynamic", "key"} (the draggable Google map) while this month's loads are under the
    limit, else {"mode": "static"}. Each call counts one load; the page calls it only when it wants the dynamic map."""
    from renter import near_quota
    now = _now() if now is None else now
    stamp = now.timestamp() if hasattr(now, "timestamp") else float(now)
    return near_quota.mode(stamp), 200


def get_draft(tg_id, now=None):
    """RCREATE: GET /api/renter/draft. The bot's draft prefills the "new request" screen; status says whether it can be sent."""
    from renter import renter_create
    return renter_create.draft_page(tg_id, _now() if now is None else now), 200


def post_create(tg_id, body, now=None):
    """RCREATE: POST /api/renter/request {fields}. Same road as the bot's confirm button (renter_create -> submit_draft)."""
    from renter import renter_create
    now = _now() if now is None else now
    changes = body.get("fields") if isinstance(body, dict) else None
    if not isinstance(changes, dict):
        return {"error": "bad_field", "reason": "invalid"}, 400
    result = renter_create.create_from_app(tg_id, changes, now)
    if result["ok"]:
        return result, 200
    reason = result["reason"]
    if reason in ("already_open", "limit_7d"):
        page = renter_create.draft_page(tg_id, now)
        return {"error": reason, "text": page.get("limit_text", ""), "open_request_id": page.get("open_request_id")}, 409
    if reason == "invalid":
        fields = [dict(item, reason=item["code"], error_vi=item["text"]) for item in result["errors"]]
        return {"error": "bad_field", "reason": "invalid", "errors": result["errors"], "fields": fields,
                "text": result["text"]}, 400
    return {"error": "stale", "reason": reason}, 409
