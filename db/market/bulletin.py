"""Khối Bản tin thị trường dùng chung cho bot và nhật ký thẻ đã hiện."""
from __future__ import annotations

import datetime as dt
from contextlib import closing

from db import vntime
from db.core import connect
from db.gate import effective_tier
from db.migrate import migrate_market_card_log

from .cards import cards
from .copy import MARKET_TEXT, fmt_m, fmt_n, fmt_pct1
from .listings import listing_inputs
from .store import load_market


_BED = {"studio": "studio", "1": "1PN", "2": "2PN", "3+": "3PN+"}


def _vn_now(now):
    if now is None:
        return vntime.now()
    if now.tzinfo is None:
        return now.replace(tzinfo=vntime.VN_TZ)
    return now.astimezone(vntime.VN_TZ)


def _text(key, **values):
    return MARKET_TEXT[key].format(**values)


def _week_label(meta):
    try:
        start = dt.date.fromisoformat(meta["week_start"])
        end = dt.date.fromisoformat(meta["week_end"])
    except (KeyError, TypeError, ValueError):
        return ""
    return f"{start.day:02d}/{start.month:02d}–{end.day:02d}/{end.month:02d}"


def log_cards(broker_id, shown_cards, data_day, channel, now=None, path=None):
    """Ghi đúng một dòng cho mỗi thẻ/ngày/kênh; DB cũ được nâng cấp an toàn."""
    if not data_day or channel not in ("app", "bot"):
        return
    shown_at = int(_vn_now(now).timestamp())
    with closing(connect(path)) as conn:
        migrate_market_card_log(conn)
        conn.executemany(
            "INSERT OR IGNORE INTO market_card_log "
            "(broker_id, data_day, kind, listing_id, channel, shown_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [(broker_id, data_day, card["kind"],
              str((card.get("listing_ids") or [""])[0]), channel, shown_at)
             for card in shown_cards],
        )
        conn.commit()


def _inputs(broker_id, market, listings):
    if market is None and listings is None:
        market, listings = load_market(), listing_inputs(broker_id)
    elif listings is None:
        listings = listing_inputs(broker_id)
    else:
        listings = list(listings)
    return market, listings


def morning_block(broker_id, now, market=None, listings=None):
    """Khối ngày D; dữ liệu tiêm trực tiếp giữ hàm kiểm thử độc lập với DB env."""
    injected = market is not None and listings is not None
    now = _vn_now(now)
    market, listings = _inputs(broker_id, market, listings)
    if not market:
        return None
    meta = market.get("meta") or {}
    yesterday = (now.date() - dt.timedelta(days=1)).isoformat()
    if meta.get("data_day") != yesterday or meta.get("status") == "thieu_cau":
        return None
    all_cards = cards(listings, market)
    if not all_cards:
        return None

    is_free = not injected and effective_tier(broker_id) == "free"
    computed_at = now.isoformat()
    stamp = _text("mk2.day.computed", time=now.strftime("%H:%M"))
    button = {"text": MARKET_TEXT["mk2.btn.todo"], "web_app": "/market"}
    if is_free:
        lines = [_text("mk2.day.title", n=fmt_n(len(all_cards)))]
        log_cards(broker_id, all_cards[:1], meta.get("data_day"), "bot", now)
        return {"lines": lines, "button": button, "computed_at": computed_at,
                "stamp": stamp, "n": len(all_cards), "title": None}

    price_by_listing = {
        str(card["listing_ids"][0]): card for card in all_cards
        if card.get("kind") == "price" and card.get("listing_ids")
    }
    lines = []
    for listing in listings:
        cell = (market.get("cells") or {}).get((listing.get("district"), listing.get("bed"))) or {}
        new_n = int(cell.get("demand_day_n") or 0)
        if new_n < 1:
            continue
        lid = str(listing.get("id"))
        bed_area = f"{_BED.get(listing.get('bed'), listing.get('bed'))} {listing.get('district')}"
        if lid in price_by_listing:
            share = float(price_by_listing[lid]["nums"]["share"])
            line = _text(
                "mk2.day.price", new_n=fmt_n(new_n), bed_area=bed_area,
                title=listing.get("title") or "", price=fmt_m(listing["price_m"]),
                over_pct=fmt_pct1(100.0 - share),
            )
        else:
            line = _text("mk2.day.repost", new_n=fmt_n(new_n), bed_area=bed_area,
                         title=listing.get("title") or "")
        lines.append(line)
        if len(lines) == 3:
            break
    if not lines:
        return None
    log_cards(broker_id, all_cards, meta.get("data_day"), "bot", now)
    return {"lines": lines, "button": button, "computed_at": computed_at,
            "stamp": stamp, "n": len(lines),
            "title": _text("mk2.day.title", n=fmt_n(len(lines)))}


def monday_block(broker_id, now, market=None, listings=None):
    """Khối tuần chỉ có vào Thứ Hai giờ Việt Nam và thay khối ngày."""
    injected = market is not None and listings is not None
    now = _vn_now(now)
    if now.weekday() != 0:
        return None
    market, listings = _inputs(broker_id, market, listings)
    if not market:
        return None
    shown = cards(listings, market)
    if not shown:
        return None
    meta = market.get("meta") or {}
    is_free = not injected and effective_tier(broker_id) == "free"
    title = _text("mk2.week.title", week=_week_label(meta), n=fmt_n(len(shown)))
    if is_free:
        lines = [title]
        logged = shown[:1]
    else:
        lines = [title] + [f"{card['n']}. {card['title']}" for card in shown]
        lease = next((item for item in market.get("insights") or [] if item.get("kind") == "lease"), None)
        if lease:
            params = lease.get("params") or {}
            lines.append(_text("mk2.week.market", ask_pct=fmt_pct1(params.get("ask_pct") or 0),
                               field_pct=fmt_pct1(params.get("field_pct") or 0)))
        logged = shown
    log_cards(broker_id, logged, meta.get("data_day"), "bot", now)
    return {
        "lines": lines,
        "button": {"text": MARKET_TEXT["mk2.btn.week"], "web_app": "/market/thitruong"},
        "computed_at": now.isoformat(), "n": len(shown),
        "stamp": _text("mk2.day.computed", time=now.strftime("%H:%M")),
    }
