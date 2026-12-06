"""PILOTBUG lượt D (T13): báo căn sẵn có khi môi giới nhập hoặc sửa khách (M1, cau-chu mục 8).

Cùng hàm xếp hạng với màn /clients/:id/matches (db.matching.client_matches). Cùng khoá reminder_log với tin «căn mới
phù hợp với khách» (kind 'listing_match', ref_id = listing_id, window_key = client_id) nên một cặp căn–khách chỉ báo
một lần dù đường nào tới trước.
"""

import html
import logging

from . import gate, matching, remindlog
from .brokers import broker_pronoun
from .listing_match_notice import _client_summary
from .listing_rules import listing_display_name
from .money import price_text
from .notify import get_notify_prefs

log = logging.getLogger(__name__)
NTYPE = "client_match"
MAX_LINES = 4


def client_ready(client):
    """Khách đủ khu vực + giá + số phòng ngủ."""
    client = client or {}
    area = client.get("district") or client.get("ward") or client.get("accepted_areas")
    price = client.get("budget_max") is not None
    beds = client.get("bedrooms") is not None or client.get("accepted_bedrooms")
    return bool(area and price and beds)


def queue_client_match_notice(broker_id, client_id):
    """Xếp một hàng outbox (web và bot dùng chung). Không bao giờ làm hỏng việc lưu khách."""
    try:
        from .clients import get_client
        client = get_client(client_id)
        if not client or client.get("broker_id") != broker_id or not client_ready(client):
            return None
        from .notify import queue_notification
        return queue_notification(NTYPE, payload={"broker_id": broker_id, "client_id": client_id})
    except Exception:
        log.warning("client match notice queue failed for %s", client_id, exc_info=True)
        return None


def client_match_notice(broker_id, client_id, now_ts):
    """Claim các cặp chưa báo và dựng tin M1; None nếu không có gì mới."""
    if gate.feature_refusal(broker_id, "match_notice"):
        return None
    if not get_notify_prefs(broker_id).get("notify_match", True):
        return None
    from .clients import get_client
    client = get_client(client_id)
    if not client or client.get("broker_id") != broker_id or not client_ready(client):
        return None
    result = matching.client_matches(broker_id, client, limit=None)
    items = []
    for item in result.get("items", []):
        listing = item.get("listing") or {}
        if listing.get("id") and remindlog.claim("listing_match", listing["id"], client_id, broker_id, now_ts):
            items.append(item)
    if not items:
        return None
    pn = broker_pronoun(broker_id)
    n = len(items)
    lines = [f"👥 Khách {html.escape(str(client.get('name') or 'Khách'))} — {html.escape(_client_summary(client))}. "
             f"Danh mục cho thuê của {pn} có {n} căn phù hợp:"]
    for index, item in enumerate(items[:MAX_LINES], 1):
        parsed = item["listing"].get("parsed") or {}
        lines.append(f"{index}. {html.escape(listing_display_name(parsed))} — {html.escape(price_text(parsed))}")
    if n > MAX_LINES:
        lines.append(f"và {n - MAX_LINES} căn nữa")
    claims = [(item["listing"]["id"], client_id) for item in items]
    return {"text": "\n".join(lines), "claims": claims, "count": n,
            "open_label": f"📱 Xem {n} căn phù hợp", "open_path": f"/clients/{client_id}/matches",
            "off_label": "Tắt thông báo này", "off_callback": "notify:off:notify_match"}
