"""Domain rules for one-time new-listing match notices."""

import html

from . import gate, matching, remindlog, softreq
from .brokers import broker_pronoun
from .listings import get_listing
from .notify import get_notify_prefs


def _client_summary(client):
    # get_client trả cột phẳng (district, bedrooms, budget_max); dict cũ có "requirements" lồng (max_price).
    req = client.get("requirements") or {}
    district = req.get("district") or client.get("district")
    beds = req.get("bedrooms") if req.get("bedrooms") is not None else client.get("bedrooms")
    top = req.get("max_price") or client.get("budget_max")
    parts = []
    if district:
        parts.append(str(district))
    if beds:
        parts.append(f"{int(beds) if float(beds).is_integer() else beds}PN")
    if top:
        parts.append(f"tối đa {int(top):,}đ".replace(",", "."))
    return ", ".join(parts) or "nhu cầu phù hợp"


def new_listing_match_notice(broker_id, listing_id, now_ts):
    """Claim and render the broker's new-listing matches, once per pair."""
    if gate.feature_refusal(broker_id, "match_notice"):
        return None
    if not get_notify_prefs(broker_id).get("notify_match", True):
        return None
    listing = get_listing(listing_id)
    if not listing or listing.get("broker_id") != broker_id:
        return None
    result = matching.listing_clients(broker_id, {"id": listing_id}, limit=None)
    items = []
    for item in result.get("items", []):
        client = item.get("client") or {}
        if remindlog.claim("listing_match", listing_id, client.get("id"),
                           broker_id, now_ts):
            items.append(item)
    if not items:
        return None
    parsed = listing.get("parsed") or {}
    from .listing_rules import listing_display_name
    name = html.escape(listing_display_name(parsed))
    pn = broker_pronoun(broker_id)
    lines = [f"🏠 Căn vừa đăng {name} phù hợp với {len(items)} khách của {pn}:"]
    for index, item in enumerate(items[:4], 1):
        client = item.get("client") or {}
        lines.append(f"{index}. {html.escape(str(client.get('name') or 'Khách'))} — "
                     f"{html.escape(_client_summary(client))}")
        if item.get("fit_note_text"):
            lines.append(f"   ✅ {html.escape(str(item['fit_note_text']))}")
        if item.get("pet_note_text"):
            lines.append(f"   ⚠️ {html.escape(str(item['pet_note_text']))}")
        if item.get("over_budget_note"):
            lines.append(f"   ⚠️ {html.escape(str(item['over_budget_note']))}")
        if item.get("floor_note_text"):
            lines.append(f"   ⚠️ {html.escape(str(item['floor_note_text']))}")
        # SOFTREQ: one text line, no button, only while a wish of this client has no answer for this listing.
        ask = softreq.bot_line(softreq.client_keys(client), {listing_id: softreq.effective_answers(listing_id)})
        if ask:
            lines.append(f"   {html.escape(ask)}")
    if len(items) > 4:
        lines.append(f"và {len(items) - 4} khách nữa")
    buttons = [{"text": f"{i}. Gửi cho {item['client'].get('name') or 'khách'}",
                "callback_data": f"client:send:{item['client']['id']}:{listing_id}"}
               for i, item in enumerate(items[:4], 1)]
    if len(items) > 4:
        buttons.append({"text": f"👥 Xem cả {len(items)} khách",
                        "callback_data": f"lclients:{listing_id}:0"})
    buttons.append({"text": "Tắt thông báo này", "callback_data": "notify:off:notify_match"})
    # T13FIX 06/12: the caller marks these reminder_log rows sent/failed after Telegram answers (pilot_progress T13
    # counts status='sent'); keys = (ref_id, window_key) exactly as claimed above.
    claims = [(listing_id, (item.get("client") or {}).get("id")) for item in items]
    return {"text": "\n".join(lines), "buttons": buttons, "claims": claims}
