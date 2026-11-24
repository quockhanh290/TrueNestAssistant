"""Shared /kho viewing ask orchestration used by the renter bot.

The writes remain in the same stock and schedule domain functions used by the web app.
"""
from db import renter, renter_scan
from db.viewing_bands import slots_for_bands
from renter import renter_rules, renter_schedule, renter_stock


def _result(ok, reason=None, sent_to=0, rebook_refused=0):
    return {"ok": ok, "reason": reason, "sent_to": sent_to,
            "rebook_refused": rebook_refused}


def send_from_kho(tg_id, request_id, listing_id, pairs, channel, contact, now,
                  username=None):
    """Ask every eligible broker of one stock card, then save viewing availability."""
    slots = slots_for_bands(pairs, now)
    if not slots:
        return _result(False, "bad_slots")
    cleaned = renter_rules.clean_contact(channel, contact, username=username)
    if not cleaned:
        return _result(False, "bad_contact")

    row = renter.get_request(request_id)
    if not row or row.get("renter_telegram_id") != tg_id:
        return _result(False, "not_found")
    if row.get("status") not in ("open", "proposed", "chosen"):
        return _result(False, "read_only")
    if not row.get("match_request_ids"):
        if not renter_scan.bridge_request(request_id, now=(now.timestamp() if hasattr(now, "timestamp") else now)):
            return _result(False, "not_found")
        row = renter.get_request(request_id)

    unit = next((item for item in renter_stock.stock_units(row)
                 if str(item["entry"]["id"]) == str(listing_id)
                 or any(str(listing["id"]) == str(listing_id) for _broker, listing in item["members"])), None)
    if unit is None:
        return _result(False, "no_broker")
    key = renter_stock._key(row, unit)
    ask_body, ask_status = renter_stock.ask(row, [key], now)
    if ask_status != 200:
        reason = "read_only" if ask_body.get("error") == "read_only" else (
            "no_broker" if ask_body.get("error") in ("not_found", "no_shortlist", "no_broker") else "not_found")
        return _result(False, reason)

    saved, status = renter_schedule.save_schedule(
        tg_id, request_id, {"slots": slots, "channel": channel, "contact": cleaned},
        now, username=username)
    if status != 200:
        error = saved.get("error")
        reason = {"no_shortlist": "no_broker", "no_broker": "no_broker",
                  "read_only": "read_only", "not_found": "not_found",
                  "bad_field": "bad_contact"}.get(error, "not_found")
        return _result(False, reason)
    sent_to = len(renter_schedule.share_brokers(request_id))
    return _result(True, sent_to=sent_to, rebook_refused=saved.get("rebook_refused", 0))
