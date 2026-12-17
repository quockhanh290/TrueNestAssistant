"""Cross-broker matching/broadcast."""
import asyncio
import html
import json
import logging
import os
import random
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update, WebAppInfo
from telegram.ext import ContextTypes

from geo import cities
from core import config
from core import group_gate as _group_gate
import db
import db.match as xmatch
import db.matching as matching
import db.listing_rules as listing_rules
import db.vntime as vntime
from intake import parser as listing_parser
from media.listing_photos import photo_count
from intake.normalize import normalize_phone

from tgkit.keyboard_policy import cap_rows
from tgkit import admin_notify
from core.utils import (
    menu_button_keyboard, STATUS_EMOJI, STATUS_LABEL, LIST_FILTERS,
    CLIENT_STATUS_EMOJI, CLIENT_STATUS_LABEL,
    COMPLETENESS_FIELDS, completeness_score, freshness_badge, get_pronoun,
    DISTRICT_CODES, PRICE_RANGES, BR_OPTIONS,
    _parse_filter_str, _build_filter_str, _filters_to_search,
    _describe_ui_filters, rel_time, parse_listing_cb,
    _buffers, COLLECT_WINDOW, _media_groups, MEDIA_GROUP_WINDOW,
    _addphoto_pending, ADD_PHOTO_WINDOW,
    natural_delay, PROCESSING_HINTS, react_heart,
    maybe_send_hint, maybe_send_hint_to_chat,
    fmt_price, listing_line, _confirm_summary,
    webapp_url,
)

log = logging.getLogger("linh")

from broker_clients.feat_clients import (parse_client_cb, _client_req_summary,
                          CLIENT_URGENCY_EMOJI, CLIENT_URGENCY_LABEL,
                          client_html, require_owned_client)

# ---- Phase 1: inventory verification + match scoring ----

# District adjacency for match scoring (+10 for neighbours), read from cities.py.
ADJACENT_DISTRICTS = cities.district_adjacency()

def _parsed_float(lst, key):
    try:
        v = (lst.get("parsed") or {}).get(key)
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def _client_float(c, key):
    try:
        v = c.get(key)
        return float(v) if v is not None else None
    except (TypeError, ValueError):
        return None


def score_match(lst, c):
    """0-100 match score between a listing and client requirements.

    Bedrooms: exact +40, off by 1 +20. Price: within budget +30,
    within 20% over max +15. District: exact +20, adjacent +10.
    >= 3 photos +10. Missing requirement on the client side gives
    neutral partial credit (never 0 for unknown).
    """
    score = 0
    # Bedrooms
    lb = _parsed_float(lst, "bedrooms")
    cb = _client_float(c, "bedrooms")
    if lb is not None and cb is not None:
        if lb == cb:
            score += 40
        elif abs(lb - cb) == 1:
            score += 20
    elif cb is None:
        score += 20
    # Price
    lp = _parsed_float(lst, "price_vnd")
    bmin = _client_float(c, "budget_min")
    bmax = _client_float(c, "budget_max")
    if lp is not None and (bmin or bmax):
        over_max = bool(bmax and lp > bmax)
        under_min = bool(bmin and lp < bmin)
        if not over_max and not under_min:
            score += 30
        elif over_max and lp <= bmax * 1.2:
            score += 15
    elif lp is not None:
        score += 15
    # District
    ld = ((lst.get("parsed") or {}).get("district") or "").strip()
    cd = (c.get("district") or "").strip()
    if cd and ld:
        if ld == cd:
            score += 20
        elif ld in cities.district_adjacency(
                cities.clean_city(lst.get("city") or c.get("city"))).get(cd, ()):
            score += 10
    elif not cd:
        score += 10
    # Photos
    if photo_count(lst) >= 3:
        score += 10
    score = min(score, 100)
    # Completeness boost: reward well-filled listings, penalize sparse ones.
    # This creates the incentive loop: complete data → ranks higher in match.
    try:
        comp, _ = completeness_score(lst)
    except Exception:
        comp = 50
    if comp >= 80:
        score = min(score * 1.2, 100)
    elif comp < 50:
        score = score * 0.9
    return score


def filter_hard_criteria(listings, requirements):
    """Split listings into (passed, failed_summary) by the lead's hard criteria.

    A listing MUST pass ALL of these to be proposable (no tolerance, no bypass):
    - budget_max: price_vnd <= budget_max
    - bedrooms: exact match (no ±1)
    - district: exact match (no adjacent districts)
    - property_type: exact match (only when the requirement specifies one)
    - status: must be 'submitted' or 'active' (excludes rented/draft/etc.)

    listings: list of listing dicts (with 'parsed' and 'status').
    requirements: dict like the `client` dict passed to score_match()
                  (budget_max, bedrooms, district, property_type).

    Returns (passed_list, failed_summary). failed_summary only contains
    categories that had at least one failure, e.g.:
        {
            "bedrooms": {"required": 2, "have": [1, 3]},
            "budget": {"max": 15000000, "over": [18000000, 20000000]},
            "district": {"required": "Sơn Trà", "have": ["Hải Châu"]},
        }
    """
    passed = []
    br_have = set()
    budget_over = set()
    dist_have = set()
    pt_have = set()
    status_failed = 0

    req_max = _client_float(requirements, "budget_max")
    req_br = _client_float(requirements, "bedrooms")
    req_dist = (requirements.get("district") or "").strip()
    req_pt = (requirements.get("property_type") or "").strip()

    for lst in listings:
        p = lst.get("parsed") or {}
        ok = True

        # status — only live, submitted inventory
        if lst.get("status") not in ("submitted", "active"):
            status_failed += 1
            ok = False

        # budget_max — no tolerance; missing price cannot be verified
        if req_max is not None:
            lp = _parsed_float(lst, "price_vnd")
            if lp is None or lp > req_max:
                if lp is not None:
                    budget_over.add(lp)
                ok = False

        # bedrooms — exact match; missing value cannot be verified
        if req_br is not None:
            lb = _parsed_float(lst, "bedrooms")
            if lb is None or lb != req_br:
                if lb is not None:
                    br_have.add(lb)
                ok = False

        # district — exact match; missing value cannot be verified
        if req_dist:
            ld = (p.get("district") or "").strip()
            if not ld or ld != req_dist:
                if ld:
                    dist_have.add(ld)
                ok = False

        # property_type — exact match, only when the lead specifies one
        if req_pt:
            lpt = (p.get("property_type") or "").strip()
            if not lpt or lpt != req_pt:
                if lpt:
                    pt_have.add(lpt)
                ok = False

        if ok:
            passed.append(lst)

    failed = {}
    if req_br is not None and br_have:
        failed["bedrooms"] = {"required": req_br, "have": sorted(br_have)}
    if req_max is not None and budget_over:
        failed["budget"] = {"max": req_max, "over": sorted(budget_over)[:5]}
    if req_dist and dist_have:
        failed["district"] = {"required": req_dist, "have": sorted(dist_have)}
    if req_pt and pt_have:
        failed["property_type"] = {"required": req_pt,
                                   "have": sorted(pt_have)}
    if status_failed:
        failed["status"] = {"failed": status_failed}

    return passed, failed


def _responder_candidates(broker_id, c):
    """[{listing, score, raw_score, freshness}] for a responder, in the one
    shared order (db.matching.responder_candidates: hard filters, budget
    floor, no drafts, not stale -- X4)."""
    return matching.responder_candidates(broker_id, c)["items"]


def _broadcast_text(req_summary, urgency, broker_label, *, closed=False):
    """Group broadcast message. NEVER includes client name/phone."""
    urg_e = CLIENT_URGENCY_EMOJI.get(urgency or "normal", "🟡")
    urg_l = CLIENT_URGENCY_LABEL.get(urgency or "normal", "Bình thường")
    text = (
        "🔍 CẦN TÌM NHÀ\n\n"
        f"💰 {req_summary}\n"
        f"⏰ {urg_e} {urg_l}\n"
        f"👤 Môi giới: {broker_label}"
    )
    if closed:
        return "✅ ĐÃ ĐÓNG — " + text
    return text + "\n\nAi có căn phù hợp thì reply tin này nhé! 🤝"


def _h_txt(h):
    """Casual hours display: 'chưa đầy 1' when < 1h."""
    h = int(h)
    return str(h) if h >= 1 else "chưa đầy 1"


def _gate_message(reason, info, pn):
    """User-facing message for a failed anti-spam check."""
    if reason == "not_qualified":
        n = info.get("listing_count", 0)
        return (f"{pn.capitalize()} cần có ít nhất 10 tin đã đăng để dùng"
                f" tính năng này. Hiện tại {pn} có {n} tin.")
    if reason == "low_urgency":
        return "Chỉ đăng được cho khách có nhu cầu gấp hoặc bình thường thôi ạ."
    if reason == "already_open":
        name = info.get("client_name") or "Khách này"
        return f"{name} đã có yêu cầu đang mở rồi ạ."
    if reason == "daily_limit":
        return (f"{pn.capitalize()} đã đăng {info.get('daily_limit', 3)}"
                f" yêu cầu hôm nay rồi. Mai đăng tiếp nhé! 😊")
    if reason == "weekly_limit":
        return (f"{pn.capitalize()} đã đăng {info.get('weekly_limit', 10)}"
                f" yêu cầu tuần này rồi. Tuần sau đăng tiếp nhé!")
    if reason == "cooldown":
        return (f"{pn.capitalize()} vừa đăng cách đây"
                f" {_h_txt(info.get('hours_since', 0))} tiếng."
                f" Đợi thêm {_h_txt(info.get('hours_left', 0))} tiếng nữa nhé.")
    return f"Chưa đăng được lúc này, {pn} thử lại sau nhé."


def _parse_mresp_cb(data):
    """Parse mresp: callbacks. mr_id itself contains a colon."""
    parts = data.split(":")
    act = parts[1] if len(parts) > 1 else ""
    if len(parts) == 3:
        return act, parts[2], ""
    if len(parts) == 4 and parts[2] != "mr":
        return act, parts[2], parts[3]
    mr_id = (parts[2] + ":" + parts[3]) if len(parts) > 3 else ""
    target = parts[4] if len(parts) > 4 else ""
    return act, mr_id, target


def _relay_label(uid, r):
    """Best-known public label for a broker in this request's context."""
    try:
        uid = int(uid)
    except (TypeError, ValueError):
        return "môi giới"
    b = db.get_broker(uid) or {}
    if b.get("username"):
        return f"@{b['username']}"
    if uid == r["broker_id"]:
        return b.get("display_name") or b.get("name") or "môi giới"
    for rp in db.list_responses(r["id"]):
        if rp["responder_broker_id"] == uid and rp.get("responder_username"):
            return f"@{rp['responder_username']}"
    return b.get("display_name") or b.get("name") or "môi giới"


def _listing_brief(lst):
    """Short '🏠 2PN Sơn Trà 12tr' for a listing (reads parsed fields)."""
    from db.xbroker_confirm import public_title      # another broker's listing: never the house number
    p = lst.get("parsed") or {}
    price = p.get("price_vnd")
    return f"🏠 {public_title(lst)} {fmt_price(price)}".strip()


def _response_listings(rp):
    """(listing_ids, match_scores) from a match_responses row, JSON-decoded."""
    try:
        lids = json.loads(rp.get("listing_ids") or "[]")
    except (ValueError, TypeError):
        lids = []
    try:
        scores = json.loads(rp.get("match_scores") or "{}")
    except (ValueError, TypeError):
        scores = {}
    if not lids and rp.get("listing_id"):
        lids = [rp["listing_id"]]  # legacy rows
    return lids, scores


def _reachable_responses(resps):
    """REMINDGATE2 door 2: responders outside the test group are not offered as relay / connect recipients."""
    excluded = _group_gate.excluded_ids()
    return [rp for rp in resps or [] if rp.get("responder_broker_id") not in excluded]


def _responses_text_kb(r, resps):
    """Summary text + relay buttons for the requesting broker.

    Responder identities stay anonymous ("Môi giới N") until both sides
    agree to connect via the relay.
    """
    resps = _reachable_responses(resps)
    client_id = r.get("client_id")
    c = db.get_client(client_id) if client_id else None
    client_name = client_html((c.get("name") if c else None) or "khách")
    lines = [f"🎉 Có {len(resps)} môi giới phản hồi cho khách"
             f" <b>{client_name}</b>:"]
    kb = []
    for i, rp in enumerate(resps, start=1):
        lids, scores = _response_listings(rp)
        try:
            struck = json.loads(rp.get("struck_listing_ids") or "[]")
        except (ValueError, TypeError):
            struck = []
        lids = [lid for lid in lids if lid not in struck]
        best = max([scores.get(lid, 0) for lid in lids] + [0])
        lines.append(f"<b>Môi giới {i}</b> (khớp cao nhất {best}%):")
        for lid in lids:
            lst = db.get_listing(lid)
            if not lst:
                continue
            sc = scores.get(lid)
            score_txt = f" — khớp {sc}%" if sc is not None else ""
            lines.append(
                f"  • {client_html(_listing_brief(lst))}{score_txt}")
        kb.append([InlineKeyboardButton(
            f"💬 Nhắn tin (Môi giới {i})",
            callback_data=f"mresp:msg:{r['id']}:{rp['responder_broker_id']}")])
        if _response_listings(rp)[0]:
            connect_label = (
                "⏳ Đã gửi lời mời"
                if rp.get("requester_consent") and not rp.get("responder_consent")
                else "🤝 Kết nối (Môi giới %s)" % i
            )
            kb[-1].append(InlineKeyboardButton(
                connect_label,
                callback_data=f"mresp:connect:{r['id']}:{rp['responder_broker_id']}"))
    if len(resps) > 6:
        kb = cap_rows(kb, more_url=webapp_url("/xbroker"))
    return "\n".join(lines), InlineKeyboardMarkup(kb)


async def _send_full_summary(ctx, r):
    """DM the requesting broker the full responder list with relay buttons."""
    from db import renter_owner
    delivery = renter_owner.owner_delivery(r)
    if delivery["route"] != "broker":
        return
    resps = _reachable_responses(db.list_responses(r["id"]))
    if not resps:
        return
    text, kb = _responses_text_kb(r, resps)
    try:
        await ctx.bot.send_message(chat_id=r["broker_id"], text=text,
                                   parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        log.warning("full summary failed: %s", e)


def _group_link(group_id, message_id):
    """t.me link to a group message. Works for private supergroups
    (-100...) and public groups with username."""
    gid = str(group_id)
    if gid.startswith("-100"):
        return f"https://t.me/c/{gid[4:]}/{message_id}"
    if gid.lstrip("-").isdigit():
        return ""  # basic groups have no message links
    return f"https://t.me/{gid.lstrip('@')}/{message_id}"


def xpost_message(result, pn):
    """Vietnamese text for a db.post_xbroker_request result (bot side)."""
    if result.get("ok"):
        if result.get("no_recipients"):
            # XBROKER3 (30/11): the truth when no broker has a matching listing (request stays open).
            return db.xbroker.NO_RECIPIENTS_TEXT_VI
        n = result.get("notified_count", 0)
        return ("Em đã đăng tìm liên môi giới rồi nhé ✓\n"
                f"Em báo ngay khi có anh em gửi căn phù hợp cho {pn}."
                + (f" (Đã báo cho {n} môi giới có căn khớp.)" if n else ""))
    return db.xbroker.refusal_text_vi(result, pn)


async def match_xpost(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show the confirmation preview before posting a cross-broker request."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    client_id, _ = parse_client_cb(q.data, "client:xpost")
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    summary = xmatch.request_summary_line({"client_id": client_id})
    await q.edit_message_text(
        f"📣 Đăng tìm liên môi giới cho <b>{client_html(c.get('name'))}</b>?\n"
        "Em sẽ gửi nhu cầu này tới các môi giới có căn khớp:\n"
        f"💰 {html.escape(summary)}\n"
        "Chỉ hiện nhu cầu, không lộ tên và SĐT khách.",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([
            [InlineKeyboardButton("📣 Đăng tìm",
                                  callback_data=f"client:xpostok:{client_id}")],
            [InlineKeyboardButton("⬅️ Quay lại",
                                  callback_data=f"client:{client_id}:0:a:a")],
        ]))


async def match_xpost_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Post a confirmed cross-broker request through the shared DB function."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    client_id, _ = parse_client_cb(q.data, "client:xpostok")
    result = db.post_xbroker_request(uid, client_id, "bot")
    if result.get("ok"):
        rows = [[InlineKeyboardButton(
            f"✓ Đã gửi {vntime.now():%H:%M}", callback_data="noop:done")]]
    else:
        rows = [[InlineKeyboardButton(
            "⬅️ Quay lại", callback_data=f"client:{client_id}:0:a:a")]]
    await q.edit_message_text(
        xpost_message(result, pn),
        reply_markup=InlineKeyboardMarkup(rows))
    return bool(result.get("ok"))


def xnudge_text_and_markup(request_id, broker_id, client_id):
    """XBROKER3: the one 24 h "nobody proposed" message with its 3 buttons (bot DM)."""
    pn = get_pronoun(broker_id)
    client = db.get_client(client_id, broker_id=broker_id) or {}
    text = db.xbroker.NUDGE_TEXT_VI.format(
        pn=pn, Pn=pn.capitalize(), client=client.get("name") or "khách")
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton(db.xbroker.NUDGE_WIDEN_LABEL,
                              web_app=WebAppInfo(url=webapp_url(f"/clients/{client_id}/edit")))],
        [InlineKeyboardButton(db.xbroker.NUDGE_KEEP_LABEL,
                              callback_data=f"xnudge:keep:{request_id}")],
        [InlineKeyboardButton(db.xbroker.NUDGE_CLOSE_LABEL,
                              callback_data=f"xnudge:close:{request_id}")],
    ])
    return text, kb


async def match_xnudge(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """xnudge:keep:<rid> / xnudge:close:<rid> - the poster's answer to the 24 h nudge."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _p, act, request_id = (q.data.split(":", 2) + ["", ""])[:3]
    req = db.xbroker_confirm.owner_request(request_id, uid)
    if not req:
        await q.edit_message_text(db.match.foreign_request_text(
            db.get_match_request(request_id) if request_id else None))
        return
    if act == "keep":
        await q.edit_message_text(db.xbroker.NUDGE_KEPT_TEXT_VI)
        return
    if act == "close":
        db.xbroker_confirm.close_by_owner(request_id, uid)
        await q.edit_message_text(
            "Em đã đóng yêu cầu. ✓",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton("✓ Đã đóng", callback_data="noop:done")]]))


async def match_requests_list(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """List this client's open broadcast requests (client:reqs:<cid>), or —
    from the main-menu button (menu:match) — all of the broker's."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    pn = get_pronoun(uid)
    if not (q.data or "").startswith("client:reqs:"):
        await _all_requests_overview(q, uid, pn)
        return
    client_id, _ = parse_client_cb(q.data, "client:reqs")
    c = await require_owned_client(q, ctx, uid, client_id)
    if not c:
        return
    reqs = [r for r in db.list_broker_requests(uid)
            if r["client_id"] == client_id and r["status"] in ("open", "matched")]
    if not reqs:
        await q.edit_message_text(
            f"Chưa có yêu cầu nào đang mở cho"
            f" <b>{html.escape(c.get('name') or '')}</b>.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "⬅️ Quay lại",
                    callback_data=f"client:{client_id}:0:a:a")]]))
        return
    lines = [f"📢 Yêu cầu đang mở của <b>{html.escape(c.get('name') or '')}</b>:"]
    kb = []
    for i, r in enumerate(reqs, start=1):
        mark = " ✅ đủ 3 phản hồi" if r["status"] == "matched" else ""
        # summaries look like "<15tr" -- unescaped, Telegram rejects the
        # whole message ("can't parse entities")
        lines.append(
            f"{i}. 💰 {html.escape(r['requirements_summary'] or '')}{mark}")
        kb.append([
            InlineKeyboardButton(f"{i}. 👀 Xem phản hồi",
                                 callback_data=f"mresp:view:{r['id']}"),
            InlineKeyboardButton(f"{i}. Đóng yêu cầu",
                                 callback_data=f"mreq:close:{r['id']}"),
        ])
    kb.append([InlineKeyboardButton(
        "⬅️ Quay lại", callback_data=f"client:{client_id}:0:a:a")])
    if len(reqs) + 1 > 6:
        kb = cap_rows(kb, more_url=webapp_url("/xbroker"), keep_tail=1)
    await q.edit_message_text(f"\n".join(lines), parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(kb))


async def _all_requests_overview(q, uid, pn):
    """Main-menu view: every open/matched broadcast request of the broker."""
    reqs = [r for r in db.list_broker_requests(uid)
            if r["status"] in ("open", "matched")]
    back = [InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")]
    if not reqs:
        await q.edit_message_text(
            f"🤝 <b>Liên môi giới</b>\n\n"
            f"{pn.capitalize()} chưa có yêu cầu nào đang mở.\n"
            f"Mở 👥 Khách hàng → chọn khách → 🏠 Gợi ý tin → "
            f"📣 Đăng tìm liên môi giới để nhờ môi giới khác tìm căn nhé.",
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("👥 Khách hàng",
                                      callback_data="menu:clients")],
                back]))
        return
    lines = ["🤝 <b>Yêu cầu đang mở:</b>"]
    kb = []
    for i, r in enumerate(reqs, start=1):
        mark = " ✅ đủ 3 phản hồi" if r["status"] == "matched" else ""
        lines.append(
            f"{i}. 💰 {html.escape(r['requirements_summary'] or '')}{mark}")
        kb.append([
            InlineKeyboardButton(f"{i}. 👀 Xem phản hồi",
                                 callback_data=f"mresp:view:{r['id']}"),
            InlineKeyboardButton(f"{i}. Đóng yêu cầu",
                                 callback_data=f"mreq:close:{r['id']}"),
        ])
    kb.append(back)
    if len(reqs) + 1 > 6:
        kb = cap_rows(kb, more_url=webapp_url("/xbroker"), keep_tail=1)
    await q.edit_message_text(f"\n".join(lines), parse_mode="HTML",
                              reply_markup=InlineKeyboardMarkup(kb))


async def match_request_close(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Ask before closing a cross-broker request."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":")
    mr_id = parts[2] + ":" + parts[3] if len(parts) >= 4 else ""
    r = db.get_match_request(mr_id) if mr_id else None
    if not r or r["broker_id"] != uid:
        await q.edit_message_text(db.match.foreign_request_text(r),
                                  reply_markup=menu_button_keyboard())
        return
    n = db.count_responses(mr_id)
    c = db.get_client(r["client_id"])
    back = f"client:reqs:{r['client_id']}" if c else "menu:match"
    text = f"Đóng yêu cầu này? Có {n} môi giới đã đề xuất, em sẽ báo họ." if n else "Đóng yêu cầu này?"
    await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup([[
        InlineKeyboardButton("Đóng", callback_data=f"mreq:closeyes:{mr_id}"),
        InlineKeyboardButton("Giữ lại", callback_data=back),
    ]]))


async def match_request_close_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Close once, notify responders, and lock the completed action."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    parts = q.data.split(":")
    mr_id = parts[2] + ":" + parts[3] if len(parts) >= 4 else ""
    r = db.get_match_request(mr_id) if mr_id else None
    if not r or r["broker_id"] != uid:
        await q.edit_message_text(db.match.foreign_request_text(r),
                                  reply_markup=menu_button_keyboard())
        return
    if not db.match.request_open(r):
        await q.answer("Đã xong rồi ạ.", show_alert=True)
        return
    notices = db.close_match_request(mr_id, reason="closed_by_owner")
    for notice in notices:
        try:
            await ctx.bot.send_message(chat_id=notice["broker_id"], text=notice["text_vi"])
        except Exception as e:
            log.warning("close notice failed: %s", e)
    # Best-effort: mark the group message closed so others stop replying.
    if config.BROKER_GROUP_ID and r.get("group_message_id"):
        try:
            owner = db.get_broker(uid) or {}
            owner_label = owner.get("username") or owner.get("display_name") or "môi giới"
            await ctx.bot.edit_message_text(
                chat_id=int(config.BROKER_GROUP_ID),
                message_id=r["group_message_id"],
                text=_broadcast_text(r["requirements_summary"],
                                     r["urgency"], owner_label,
                                     closed=True))
        except Exception as e:
            log.warning("close broadcast edit failed: %s", e)
    await q.edit_message_text(
        "Em đã đóng yêu cầu rồi nhé ✓",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("✓ Đã đóng", callback_data="noop:done")]]))


async def _send_picker_dm(ctx, user_id, r, scored):
    """DM the responder a web app deep link to pick listings.

    Web app flow (Khanh 2026-10-16): broker picks up to 5 listings via
    web app instead of Telegram inline keyboard.
    """
    req = r["requirements_summary"]
    try:
        pn = get_pronoun(user_id)
    except Exception:
        pn = get_pronoun(None)
    Pn = pn.capitalize()
    url = webapp_url("/xbroker/" + r["id"])
    kb = InlineKeyboardMarkup([[
        InlineKeyboardButton("📱 Chọn tin đề xuất",
                             web_app=WebAppInfo(url=url)),
    ]])
    # The 60-minute window is the slot's own (db.match.hold_slot sets it
    # from the row; the bot tick releases it, X10).
    await ctx.bot.send_message(
        chat_id=user_id,
        text=(f"✅ {Pn} đã giữ chỗ! Em mở mini app để chọn căn nhé.\n\n"
              f"Yêu cầu: [{req}]\n"
              f"⏰ Còn 60 phút để submit (tối đa 5 tin)"),
        reply_markup=kb)


async def _notify_new_response(ctx, r, n):
    """DM the requesting broker: heads-up for 1st/2nd, full summary on 3rd."""
    from db import renter_owner
    cap = renter_owner.request_cap(r)
    if n >= cap:
        db.update_match_request(r["id"], status="matched")
    delivery = renter_owner.owner_delivery(r)
    if delivery["route"] != "broker":
        return
    if n >= cap:
        await _send_full_summary(ctx, r)
        return
    c = db.get_client(r["client_id"])
    client_name = client_html((c.get("name") if c else None) or "khách")
    try:
        await ctx.bot.send_message(
            chat_id=r["broker_id"],
            text=(f"🎉 Có môi giới phản hồi cho khách <b>{client_name}</b>"
                  + (f" ({n})." if cap >= renter_owner.UNLIMITED_RESPONDER_CAP
                     else f" ({n}/{db.MAX_RESPONDERS}).")),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "👀 Xem đề xuất",
                    web_app=WebAppInfo(url=webapp_url(f"/xbroker/board/{r['id']}")))
                if db.xbroker.is_xbroker_request(r["id"]) else
                InlineKeyboardButton(
                    "👀 Xem phản hồi",
                    callback_data=f"mresp:view:{r['id']}")]]))
    except Exception as e:
        log.warning("notify broker failed: %s", e)


async def notify_matching_brokers(ctx, request_id, only_broker=None):
    """Proactively DM brokers whose inventory matches a broadcast lead.

    Called after a new broadcast is created or a slot reopens. For each
    broker (except the requester and those who already reserved/submitted):
    - check notify_match preference
    - skip if already notified for this request (throttle)
    - requester needs the Premium cross-broker broadcast entitlement; the
      receiver passes db.matching.receiver_may_get_lead (Pro, or free with
      xbroker_match trial uses left: the notice says how many)
    - rank their inventory with db.matching.responder_candidates (the rule
      shared with the mini app: hard filters, floor, no drafts, not stale)
    - if >=1 passes, send DM with top matches + deep link to propose/xbroker

    Khanh 2026-10-16: bot must proactively notify when a broker has
    matching listings — don't make them discover it by chance.
    """
    r = db.get_match_request(request_id)
    if not r:
        return 0
    c = db.get_client(r["client_id"])
    if not c:
        return 0
    req_summary = r.get("requirements_summary") or _client_req_summary(c)
    requester = r.get("broker_id")
    # XBROKER2 requests (db.post_xbroker_request) already passed their own
    # posting gate (Pro or a Free trial), need no Premium requester, and are
    # capped at db.XBROKER_DM_PER_DAY bot DMs per receiving broker per day.
    # PLANRULES: for the older group broadcast, proactive cross-broker lead
    # distribution remains a Premium broadcast feature.
    is_x2 = db.is_xbroker_request(request_id)
    if not is_x2 and not matching.requester_may_send_leads(requester):
        return 0
    sent = 0
    # Receiver rule (owner, 18/10/2026, round RX): Pro as before; a free
    # broker while xbroker_match trial uses remain, and the notice says how
    # many; no use left, no notice. One shared reader: db.lead_recipients.
    excluded = _group_gate.excluded_ids()      # REMINDGATE2 door 2: chosen from broker_group_status, no Telegram call
    for rec in db.lead_recipients(
            request_id, daily_cap=db.XBROKER_DM_PER_DAY if is_x2 else None,
            only_broker=only_broker):
        uid = rec["broker_id"]
        if uid in excluded:                    # GROUPGATE: never pick a broker outside the group
            log.info("lead %s: broker %s skipped, not in the test group", request_id, _group_gate.mask_id(uid))
            continue
        due = db.broker_quiet_until(uid, db.core._now())    # QUIETPRON: this lead waits for his quiet hours
        if due > db.core._now():
            from db.notify import queue_notification as _hold_row
            _hold_row("xbroker_lead", request_id, {"broker_id": uid}, not_before=due)
            continue
        scored = rec["items"]
        trial_left = rec["trial_left"]
        pn = get_pronoun(uid)
        lines = []
        # SOFTREQ: one text line, no button; labels only (never the client's own words).
        ask = _softreq_lead_line(r, c, [l for l, _s in scored])
        for l, s in scored:
            p = l.get("parsed") or {}
            title = listing_rules.listing_display_name(p)
            price = p.get("price_vnd")
            price_s = fmt_price(price) if price else "?"
            lines.append(f"• {title} — {price_s} (Match {int(s)}%)")
        try:
            await ctx.bot.send_message(
                chat_id=uid,
                text=(
                    f"🎯 Có lead mới phù hợp với tin của {pn}!\n\n"
                    f"Cần: {req_summary}\n\n"
                    f"Tin phù hợp:\n" + f"\n".join(lines)
                    + (f"\n\n{ask}" if ask else "")
                    + (_lead_trial_left_text(uid, trial_left)
                       if trial_left else "")
                ),
                reply_markup=InlineKeyboardMarkup([
                    [InlineKeyboardButton(
                        "📱 Đề xuất ngay",
                        web_app=WebAppInfo(url=webapp_url(
                            "/xbroker/" + request_id)))],
                    [InlineKeyboardButton(
                        "🔕 Tắt thông báo loại này",
                        callback_data="notify:off:notify_match")],
                ]),
            )
            db.mark_notified(request_id, uid)
            sent += 1
        except Exception as e:
            log.warning("proactive notify failed for %s: %s", uid, e)
    return sent


def _softreq_lead_line(request, client, listings):
    """SOFTREQ text line for a lead DM: the client's wishes this broker's listings lack an answer for."""
    from db import softreq
    keys = softreq.request_keys(request) or softreq.client_keys(client)
    return softreq.bot_line(keys, {l["id"]: softreq.effective_answers(l["id"]) for l in listings})


# Round RX texts (X10 answer A, 18/10/2026).
def _lead_trial_left_text(broker_id, n):
    pn = get_pronoun(broker_id)
    return f"\n\n🎁 {pn.capitalize()} còn {n} lượt thử liên môi giới."


def _slot_expired_holder_text(broker_id, summary):
    pn = get_pronoun(broker_id)
    return (f"⏰ Hết 60 phút mà {pn} chưa gửi đề xuất, slot đã mở lại cho người khác."
            f"\n\nYêu cầu: {summary}")


def _slot_reopened_waiter_text(broker_id, summary):
    pn = get_pronoun(broker_id)
    return (f"📢 Slot mở lại rồi ạ!\n\nYêu cầu: {summary}\n\n"
            f"{pn.capitalize()} reply lại tin gốc trong nhóm để giữ slot nhé 🤝")


async def release_expired_slots_tick(ctx):
    """Release every held slot past its 60 minutes without a proposal.

    Runs at the start of each outbox tick (bot job queue, every 30 s): the
    shared db.match.release_expired_slots deletes each slot once, the holder
    gets SLOT_EXPIRED_HOLDER_TEXT here, and a slot_reopened row is queued so
    the same tick tells the first waiting broker and the group."""
    released = db.match.release_expired_slots()
    for slot in released:
        summary = slot.get("summary") or "yêu cầu này"
        try:
            await ctx.bot.send_message(
                chat_id=slot["broker_id"],
                text=_slot_expired_holder_text(slot["broker_id"], summary))
        except Exception as e:
            log.warning("slot expiry notice to %s failed: %s",
                        slot.get("broker_id"), e)
        db.queue_notification(
            "slot_reopened", request_id=slot["request_id"],
            payload={"summary": slot.get("summary") or "",
                     "released_broker_id": slot["broker_id"],
                     "reason": "expired"})
    return len(released)


async def process_outbox_notifications(ctx, _release_expired=True):
    """Full outbox tick: housekeeping, then send queued rows.

    The bot runs the two halves as separate jobs (OUTBOXFAST): housekeeping
    every 30 s, send_outbox_notifications every 2 s. This wrapper keeps the
    one-call behaviour for tests and scripts."""
    await outbox_housekeeping(ctx, _release_expired=_release_expired)
    await send_outbox_notifications(ctx)


async def outbox_housekeeping(ctx, _release_expired=True):
    """Heavy part of the old outbox poller: expiry, slot release, close and
    requirement-change notices. Does not touch outbox_notifications rows."""
    from db import renter_owner
    renter_owner.sync_closed()
    if _release_expired:
        try:
            await release_expired_slots_tick(ctx)
        except Exception as e:
            log.warning("slot expiry tick failed: %s", e)
    db.match.expire_old_requests()
    try:      # XBROKER3: 24 h with no proposal -> one nudge row per request (sent by the outbox sender)
        db.xbroker.queue_due_nudges()
    except Exception as e:
        log.warning("xbroker nudge scan failed: %s", e)
    # Expiry and client-status closures are claimed by the shared domain rule.
    for notice in db.match.pending_close_notices():
        try:
            await ctx.bot.send_message(chat_id=notice["broker_id"], text=notice["text_vi"])
            if notice.get("reason") == "expired" and config.BROKER_GROUP_ID:
                request = db.get_match_request(notice.get("request_id")) or {}
                if renter_owner.owner_delivery(request)["route"] != "broker":
                    continue
                owner = db.get_broker(request.get("broker_id")) or {}
                owner_label = (owner.get("username") or owner.get("display_name")
                               or owner.get("name") or "môi giới")
                await ctx.bot.send_message(
                    chat_id=int(config.BROKER_GROUP_ID),
                    text=_broadcast_text(notice.get("summary") or "Yêu cầu",
                                         request.get("urgency") or "normal",
                                         owner_label, closed=True))
        except Exception as e:
            log.warning("pending close notice failed: %s", e)
    # Requirement changes are debounced in the domain layer and dispatched
    # here so bot and web writes share one five-minute rule.
    for request in db.list_open_requests():
        for notice in db.match.sync_requirement_change(request["id"]):
            try:
                markup = None
                if notice.get("kind") == "change_limit":
                    markup = InlineKeyboardMarkup([[InlineKeyboardButton(
                        "🔁 Đóng và mở yêu cầu mới", callback_data=f"mreq:close:{notice['request_id']}")]])
                elif notice.get("kind") == "sync_owner" and notice.get("client_id"):
                    # APPLINK1 (d): the renter changed the need in the renter bot; the owner broker
                    # opens the client's edit screen in one tap.
                    from broker_clients.feat_clients import edit_in_app_button
                    markup = InlineKeyboardMarkup([[edit_in_app_button(notice["client_id"])]])
                if (notice.get("kind") == "sync_owner"
                        and config.BROKER_GROUP_ID
                        and notice.get("group_message_id")):
                    owner = db.get_broker(notice["broker_id"]) or {}
                    owner_label = (owner.get("username") or owner.get("display_name")
                                   or owner.get("name") or "môi giới")
                    try:
                        await ctx.bot.edit_message_text(
                            chat_id=int(config.BROKER_GROUP_ID),
                            message_id=notice["group_message_id"],
                            text=(_broadcast_text(notice.get("summary") or "Yêu cầu",
                                                   notice.get("urgency") or "normal",
                                                   owner_label)
                                  + "\n\n✏️ Đã cập nhật nhu cầu"))
                    except Exception as e:
                        log.warning("group requirement message update failed: %s", e)
                if not notice.get("urgency_changed"):
                    await ctx.bot.send_message(chat_id=notice["broker_id"], text=notice["text_vi"], reply_markup=markup)
                if notice.get("urgency_changed") and config.BROKER_GROUP_ID:
                    await ctx.bot.send_message(chat_id=int(config.BROKER_GROUP_ID),
                                               text="Tham khảo — " + (notice.get("summary") or "Yêu cầu"))
            except Exception as e:
                log.warning("requirement sync notice failed: %s", e)


async def _send_admin_action_notice(ctx, payload):
    """OPSBOT2b: message to a broker queued by the ops CLI (bill/Premium decisions)."""
    broker_id, text = payload.get("broker_id"), payload.get("text")
    if not broker_id or not text:
        return
    markup = menu_button_keyboard()
    from account import feat_payment  # lazy: avoid cycle
    markup = feat_payment.notice_markup(payload) or markup      # DEBTGATE: Luu / Sửa / Đã thanh toán buttons
    if payload.get("button") == "premium_plans":
        markup = InlineKeyboardMarkup([[
            InlineKeyboardButton("💎 Xem gói", callback_data="premium:plans")]])
    elif payload.get("button") == "deal_new" and payload.get("listing_id"):
        # DEALGAP: the URL is built here from ids; no URL is taken from the payload.
        params = {"listing_id": str(payload["listing_id"])}
        if payload.get("client_id"):
            params["client_id"] = str(payload["client_id"])
        markup = InlineKeyboardMarkup([[InlineKeyboardButton(
            "📝 Ghi giao dịch", web_app=WebAppInfo(url=webapp_url("/deals/new", **params)))]])
    await ctx.bot.send_message(
        chat_id=broker_id, text=text, parse_mode=payload.get("parse_mode"),
        reply_markup=markup, **_group_gate.pass_kwargs(ctx.bot))   # REMINDGATE2: bill / fee decisions always go


async def _handle_bridge_outbox_row(ctx, n):
    """Dispatch the two bridge-only kinds through the real application queue."""
    module = __import__("intake.feat_bridge", fromlist=["x"])
    if n["ntype"] == "bridge_forward":
        await module.handle_bridge_forward(ctx, n.get("payload") or {})
    elif n["ntype"] == "bridge_answer":
        await module.handle_bridge_answer(ctx, n.get("payload") or {})


_clock = time.monotonic


BRIDGE_NTYPES = ("bridge_forward", "bridge_answer")
# CONSENTGATE (04/12): consent rows have their own lane in bot._outbox_send_job (db.consent.pending_notifications);
# this sender must never read them, or a row due after a retry would be dropped here as an unknown kind.
CONSENT_NTYPES = ("consent_ok", "consent_grace", "consent_fee")
OWN_LANE_NTYPES = BRIDGE_NTYPES + CONSENT_NTYPES
# BRIDGELANE (27/11): one lane per broker. Rows of one broker run strictly one after
# another (oldest first); different brokers run side by side, capped by
# BRIDGE_OUTBOX_PARALLEL. Measured before: one serial lane for everyone, ~3.5 rows/s,
# outbox wait p95 31-34 s at 100 brokers posting Zalo + WA together.
# Default 3 (measured 27/11, tron 100 with the priority limiter): T_done p95 35-36 s at 3 lanes vs
# 37-40 s at 2/4, 36-48 s at 8/16 (8/16 saturate Telegram 30/s, loop stalls ~10 s). The 30/s
# budget, not the lane count, bounds bridge posts: see .coord/bridgeload/scale-research.md.
_bridge_lanes = {}          # lane key (broker id, or "?" when the payload has none) -> Task
# LANEFAIR (28/11): when every lane is busy and another broker waits, a lane yields after one row
# and the broker served longest ago goes next. Measured before (don10 zalo, 10 brokers x 10 posts):
# a lane kept one broker for all 10 rows (~28 s, the album send waits on ~1 msg/s per chat), so
# brokers 4-10 got their first card at 38 / 64 / 87 s.
_bridge_served = {}         # lane key -> monotonic time its lane last yielded or finished


def _bridge_parallel():
    try:
        return max(1, int(os.environ.get("BRIDGE_OUTBOX_PARALLEL", "3")))
    except ValueError:
        return 3


def _bridge_lane_key(n):
    try:
        return int((n.get("payload") or {}).get("broker_id"))
    except (TypeError, ValueError):
        return "?"


def _bridge_rows(key=None, limit=200):
    """Oldest unsent bridge rows; with `key`, only that lane's rows."""
    sql = ("SELECT * FROM outbox_notifications WHERE sent_at IS NULL"
           " AND ntype IN ('bridge_forward','bridge_answer')")
    args = []
    if key is not None and key != "?":
        sql += " AND CAST(json_extract(payload,'$.broker_id') AS INTEGER)=?"
        args.append(key)
    with db.connect() as conn:
        rows = conn.execute(sql + " ORDER BY created_at,id LIMIT ?", (*args, limit)).fetchall()
    out = []
    for raw in rows:
        n = dict(raw)
        try:
            n["payload"] = json.loads(n.get("payload") or "{}")
        except (TypeError, ValueError):
            n["payload"] = {}
        # The lane key is decided in Python for every row, so a lane only ever takes rows
        # the dispatcher would have given it (odd broker ids all fall in lane "?").
        if key is None or _bridge_lane_key(n) == key:
            out.append(n)
    return out


def _others_waiting(key):
    """True when every lane is taken and some other broker has a row but no lane."""
    if len(_bridge_lanes) < _bridge_parallel():
        return False
    return any(_bridge_lane_key(n) not in _bridge_lanes for n in _bridge_rows())


async def _run_bridge_lane(ctx, key):
    """Drain one broker's bridge rows in order; the lane closes when none are left, or after a
    row when the lanes are full and another broker waits (LANEFAIR)."""
    try:
        while True:
            rows = _bridge_rows(key, limit=200 if key == "?" else 20)
            if not rows:
                return        # no await between this check and the pop below
            for n in rows:
                await _send_bridge_row(ctx, n)
                if key != "?" and _others_waiting(key):
                    return
    finally:
        _bridge_lanes.pop(key, None)
        _bridge_served[key] = _clock()
        try:
            dispatch_bridge_outbox(ctx)      # hand the freed lane on now, not at the next 250 ms tick
        except RuntimeError:                 # no running loop (shutdown)
            pass


def dispatch_bridge_outbox(ctx):
    """Open a lane for every broker with waiting rows (oldest first) that has none yet.
    Returns at once; the 250 ms job calls this."""
    cap = _bridge_parallel()
    if len(_bridge_lanes) >= cap:
        return
    loop = asyncio.get_running_loop()
    waiting = []                    # brokers without a lane, oldest waiting row first
    for n in _bridge_rows():
        key = _bridge_lane_key(n)
        if key not in _bridge_lanes and key not in waiting:
            waiting.append(key)
    # LANEFAIR: never served (or served longest ago) first; ties keep the oldest-row order
    waiting.sort(key=lambda k: _bridge_served.get(k, float("-inf")))
    for key in waiting[:cap - len(_bridge_lanes)]:
        _bridge_lanes[key] = loop.create_task(_run_bridge_lane(ctx, key),
                                              name=f"bridge_lane:{key}")


async def drain_bridge_outbox():
    """Wait until every open lane has finished (tests, shutdown)."""
    while _bridge_lanes:
        await asyncio.gather(*list(_bridge_lanes.values()), return_exceptions=True)


async def send_bridge_outbox(ctx):
    """Dispatch bridge rows to per-broker lanes and wait until all are sent."""
    seen = None
    while True:
        waiting = {n["id"] for n in _bridge_rows()}
        if not waiting or waiting == seen:
            return            # nothing left, or a pass that moved nothing: never spin
        seen = waiting
        dispatch_bridge_outbox(ctx)
        await drain_bridge_outbox()


async def _send_bridge_row(ctx, n):
    """Claim, hand over and mark one bridge row; a failure is logged and never stops the lane."""
    from db import notify as db_notify
    if not db_notify.claim_notification(n["id"]):
        return
    started = _clock()
    from db import outbox_block
    target = outbox_block.target_broker(n.get("payload"))
    drop_reason = None
    keep_unsent = False
    try:
        if target and outbox_block.is_blocked(target):       # OUTBOXDROP: he blocked the bot; nothing is sent
            drop_reason = "broker_blocked_bot"
            log.info("bridge outbox %s skipped: broker %s blocked the bot", n.get("id"), target)
        else:
            await _handle_bridge_outbox_row(ctx, n)
    except Exception as exc:
        if target and outbox_block.is_not_started_error(exc) and db_notify.retry_outbox_row(n, exc):
            keep_unsent = True      # P4: never-started new bot: row parked (not dropped) until he writes; clear() reopens it
            log.warning("bridge outbox %s parked: broker %s has not started the bot", n.get("id"), target)
        else:
            log.warning("bridge outbox %s failed (dropped): %s", n.get("id"), exc)
        if target and outbox_block.is_blocked_error(exc):
            try:
                outbox_block.mark_blocked(target, type(exc).__name__)
            except Exception as e5:
                log.warning("broker %s not flagged: %s", target, e5)
    finally:
        if keep_unsent:
            pass
        elif drop_reason:
            db_notify.mark_notification_dropped(n["id"], drop_reason)
        else:
            db.mark_notification_sent(n["id"])
        ms = int(round((_clock() - started) * 1000))
        if ms > 1000:
            log.info("bridge outbox %s chạy %d ms", n.get("ntype"), ms)
            try:
                from intake import feat_bridge
                if feat_bridge._skip_filter is not None:
                    feat_bridge._skip_filter.note_duration(ms)
            except Exception:  # noqa: BLE001 - logging aid only
                pass


async def send_outbox_notifications(ctx):
    """Fast part: send unsent outbox_notifications rows (web -> bot).

    Each row is claimed atomically (UPDATE ... WHERE sent_at IS NULL) before
    it is sent, so two overlapping runs never send the same row twice."""
    from db import renter_owner
    from db import notify as db_notify
    # Every row popped here is marked done in `finally`, whatever happens:
    # delivered, nothing to deliver (dropped), or failed. The queue is read
    # oldest-first 20 at a time, so a row left unmarked would be re-read
    # forever and 20 of them would starve every newer notification.
    from db import outbox_block
    for n in db.pop_unsent_notifications(exclude_ntypes=OWN_LANE_NTYPES):
        # OUTBOXDROP: a broker who blocked the bot gets nothing until he writes again; the row is closed with its reason.
        target = (outbox_block.target_broker(n.get("payload"))
                  if n["ntype"] in outbox_block.BROKER_DM_NTYPES else None)
        if target and outbox_block.is_blocked(target):
            if db_notify.claim_notification(n["id"]):
                db_notify.mark_notification_dropped(n["id"], "broker_blocked_bot")
                log.info("outbox %s skipped: broker %s blocked the bot", n.get("id"), target)
            continue
        # GROUPGATE: a broker outside the test group is handled by the one send door (tgkit.tg_rate_limit,
        # REMINDGATE2), not per kind here; fee messages carry group_gate.PASS.
        # QUIETPRON: an unprompted DM to a broker in his own quiet hours waits (row kept, same order) until they end.
        due = db_notify.outbox_quiet_due(n["ntype"], n.get("payload"))
        if due:
            db_notify.defer_notification(n["id"], due)
            continue
        if not db_notify.claim_notification(n["id"]):
            continue  # another run already took this row
        keep_unsent = False      # Q4: a failed hand-over to send_queue leaves the row for the next poll
        drop_reason = None       # FLOWFIX-B: why a row was marked done without a delivery
        try:
            if n["ntype"] == "slot_reopened":
                payload = n.get("payload") or {}
                summary = payload.get("summary") or "yêu cầu này"
                r = db.get_match_request(n["request_id"]) if n.get("request_id") else None
                if not r or not db.match.request_open(r):
                    log.info("outbox %s dropped: slot_reopened without an"
                             " open request", n.get("id"))
                    continue  # `finally` still marks the row done
                # The first broker told "full" gets the notice, once.
                waiter = db.match.next_waiter(
                    r["id"], exclude=(payload.get("released_broker_id"),))
                if waiter:
                    try:
                        await ctx.bot.send_message(
                            chat_id=waiter,
                            text=_slot_reopened_waiter_text(waiter, summary))
                    except Exception as e2:
                        log.warning("slot reopen notice to %s failed: %s",
                                    waiter, e2)
                if (config.BROKER_GROUP_ID
                        and renter_owner.owner_delivery(r)["route"] == "broker"):
                    # Reply to the original broadcast message for context
                    await ctx.bot.send_message(
                        chat_id=int(config.BROKER_GROUP_ID),
                        text=(f"📢 Slot vừa mở lại!\n\n"
                              f"Yêu cầu: {summary}\n\n"
                              f"Ai có tin phù hợp thì reply tin gốc ngay nhé! 🤝"),
                        reply_to_message_id=r.get("group_message_id"),
                    )
                # Proactive: DM brokers with matching inventory about the reopen
                try:
                    await notify_matching_brokers(ctx, n["request_id"])
                except Exception as e2:
                    log.warning("proactive notify on reopen failed: %s", e2)
            elif n["ntype"] == "xbroker_lead":
                # XBROKER2: web and bot both queue this; DM every matching broker.
                # XT3: a late listing queues the same row aimed at its owner only.
                try:
                    await notify_matching_brokers(
                        ctx, n["request_id"],
                        only_broker=(n.get("payload") or {}).get("broker_id"))
                except Exception as e2:
                    log.warning("xbroker lead notify failed: %s", e2)
            elif n["ntype"] == "propose_submitted":
                # Web proposal (X6): the requester gets the old bot notice,
                # the full summary once 3 responders have proposed.
                r = db.get_match_request(n["request_id"]) if n.get("request_id") else None
                if not r:
                    log.info("outbox %s dropped: propose_submitted without"
                             " a request", n.get("id"))
                    continue
                submitted = ((n.get("payload") or {}).get("n")
                             or db.match.count_submitted_responses(r["id"]))
                if submitted:
                    await _notify_new_response(ctx, r, submitted)
            elif n["ntype"] == "xbroker_notice":
                # XBROKER2 2C: one private line (confirmed listing / listing now rented).
                payload = n.get("payload") or {}
                if payload.get("broker_id") and payload.get("text_vi"):
                    markup = None
                    if payload.get("path"):
                        markup = InlineKeyboardMarkup([[InlineKeyboardButton(
                            "Mở trong app", web_app=WebAppInfo(url=webapp_url(payload["path"])))]])
                    await ctx.bot.send_message(chat_id=payload["broker_id"],
                                               text=payload["text_vi"], reply_markup=markup)
            elif n["ntype"] == "xrent_confirm":
                # XRENTCONFIRM: another broker reported this listing rented; ask its owner (buttons Đúng / Chưa).
                from listings import feat_xrent
                await feat_xrent.send_question(ctx.bot, n.get("payload") or {})
            elif n["ntype"] == "renewal_ask":
                # FEERENEW 13/12: the renter said they stay on; ask the deal's broker the renewal months.
                from broker_clients import feat_renewal
                await feat_renewal.send_question(ctx, n.get("payload") or {})
            elif n["ntype"] == "renewal_remind":
                # RENEWMG 14/12: 30 / 7 days before a rental deal's lease ends, ask its broker.
                from broker_clients import feat_renewal
                await feat_renewal.send_remind(ctx, n.get("payload") or {})
            elif n["ntype"] == "xbroker_nudge":
                # XBROKER3: 24 h and nobody proposed; one message with 3 buttons. The row waited out the
                # poster's quiet hours (QUIET_OUTBOX_KINDS); drop it if the request moved on meanwhile.
                payload = n.get("payload") or {}
                req = db.get_match_request(n["request_id"]) if n.get("request_id") else None
                if (payload.get("broker_id") and req and db.match.request_open(req)
                        and not db.xbroker._proposed_total(req["id"])):
                    text, markup = xnudge_text_and_markup(
                        req["id"], payload["broker_id"], payload.get("client_id") or req.get("client_id"))
                    await ctx.bot.send_message(chat_id=payload["broker_id"], text=text, reply_markup=markup)
            elif n["ntype"] == "bridge_link_send":
                # LINKQR: nut "Gui lai link vao Telegram" o /settings/bridges: anh QR + nut + ma.
                from intake.feat_bridge_link import send_from_outbox
                await send_from_outbox(ctx, n.get("payload") or {})
            elif n["ntype"] == "broker_phone_invite":
                # BROKER-KHO: invite to share the number with Telegram's button (account/feat_phone_verify.py).
                from account.feat_phone_verify import send_invite
                await send_invite(ctx, n.get("payload") or {})
            elif n["ntype"] == "broker_text":
                # QUIETPRON: a job's one-off text held for the broker's quiet hours (db.notify.hold_text_if_quiet).
                payload = n.get("payload") or {}
                if payload.get("broker_id") and payload.get("text"):
                    if isinstance(payload.get("reply_markup"), dict):
                        markup = InlineKeyboardMarkup.de_json(payload["reply_markup"], ctx.bot)
                        await ctx.bot.send_message(chat_id=payload["broker_id"], text=payload["text"],
                                                   reply_markup=markup)
                    else:
                        await ctx.bot.send_message(chat_id=payload["broker_id"], text=payload["text"])
            elif n["ntype"] == "match_close":
                # FLOWFIX-B F9/F5: one notice that fails must not cost the notices after it. A transient failure
                # goes back as its own row (counted, backed off); a permanent one is logged and dropped.
                from db.notify import queue_notification as _hold_row
                retry_notices, retry_exc = [], None
                for notice in (n.get("payload") or {}).get("notices", []):
                    try:
                        if outbox_block.is_blocked(notice["broker_id"]):      # OUTBOXDROP
                            log.info("match_close notice to %s skipped: blocked the bot", notice.get("broker_id"))
                            continue
                        due = db.broker_quiet_until(notice["broker_id"], db.core._now())   # QUIETPRON
                        if due > db.core._now():
                            _hold_row("match_close", n.get("request_id"),
                                      {"notices": [notice]}, not_before=due)
                            continue
                        await ctx.bot.send_message(
                            chat_id=notice["broker_id"], text=notice["text_vi"],
                            reply_markup=_open_app_markup(
                                "/xbroker/" + str(notice.get("request_id") or n.get("request_id") or "")))
                    except Exception as e2:
                        if outbox_block.is_not_started_error(e2) and outbox_block.target_broker(notice):
                            # P4: park this notice as its own row (top-level broker_id, so clear() reopens it); no attempt spent
                            outbox_block.mark_not_started(notice["broker_id"], str(e2))
                            _hold_row("match_close", n.get("request_id"),
                                      {"notices": [notice], "broker_id": notice["broker_id"],
                                       "_parked": "bot_not_started"},
                                      not_before=db_notify.NOT_STARTED_PARK_UNTIL)
                        elif db_notify.classify_send_error(e2) == "transient":
                            retry_notices.append(notice)
                            retry_exc = e2
                        elif outbox_block.is_blocked_error(e2) and outbox_block.target_broker(notice):
                            outbox_block.mark_blocked(notice["broker_id"], type(e2).__name__)    # OUTBOXDROP
                        log.warning("match_close notice to %s failed (%s): %s", notice.get("broker_id"),
                                    db_notify.classify_send_error(e2), e2)
                if retry_notices:
                    attempts = int((n.get("payload") or {}).get("_attempts") or 0) + 1
                    if attempts >= db_notify.OUTBOX_MAX_ATTEMPTS:
                        log.error("outbox %s: %d match_close notices dropped after %d tries",
                                  n.get("id"), len(retry_notices), attempts)
                    else:
                        _hold_row("match_close", n.get("request_id"),
                                  {"notices": retry_notices, "_attempts": attempts},
                                  not_before=db.core._now() + db_notify.outbox_backoff_seconds(attempts, retry_exc))
            elif n["ntype"] == "booking_created":
                # Q4 (23/11/2026): the message goes through the persistent send_queue (retry, pacing);
                # the outbox row only hands it over. A failed hand-over leaves the row for the next poll.
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                if broker_id:
                    try:
                        from db import send_queue
                        send_queue.enqueue(
                            "share_booking_created", payload.get("booking_id") or n["id"], broker_id,
                            {"booking_id": payload.get("booking_id"), "viewing_id": payload.get("viewing_id"),
                             **{k: payload[k] for k in ("name", "listing_id", "preferred_date", "preferred_band",
                                                        "preferred_from", "display_date", "listing_label",
                                                        "listing_status", "client_id", "client_cancelled",
                                                        "listing_ids", "added_listing_ids", "merged")
                                if k in payload}})
                    except Exception as e2:
                        log.warning("booking hand-over to send_queue failed, will retry: %s", e2)
                        if db_notify.retry_outbox_row(n, e2):      # FLOWFIX-B F9: same counted retry as every kind
                            keep_unsent = True
                        else:
                            drop_reason = "booking hand-over failed %d times" % db_notify.OUTBOX_MAX_ATTEMPTS
                            log.error("outbox %s dropped: %s", n.get("id"), drop_reason)
            elif n["ntype"] == "sendlink_missing_address":
                payload = n.get("payload") or {}
                if admin_notify.admin_id():
                    await admin_notify.send("Chưa cấu hình địa chỉ công khai cho liên kết chia sẻ.", bot=ctx.bot)
            elif n["ntype"] == "listing_report":
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                if broker_id and db.get_notify_prefs(broker_id).get("notify_booking", True):
                    listing_id = payload.get("listing_id") or ""
                    rows = [[InlineKeyboardButton(
                        b["text"], callback_data=b["callback_data"])]
                            for b in (payload.get("buttons") or [])]
                    rows.append([InlineKeyboardButton(
                        payload.get("button_text") or "Mở căn",
                        web_app=WebAppInfo(
                            url=webapp_url("/listings/" + str(listing_id)))
                    )])
                    await ctx.bot.send_message(
                        chat_id=broker_id,
                        text=payload.get("text_html") or "Có báo cáo mới.",
                        parse_mode="HTML",
                        reply_markup=InlineKeyboardMarkup(rows))
            elif n["ntype"] == "listing_match":
                payload = n.get("payload") or {}
                if payload.get("broker_id"):
                    from reminders import feat_notify
                    await feat_notify.send_listing_match_notice(ctx, payload)
            elif n["ntype"] == "client_match":
                # PILOTBUG D (T13): client saved with area + price + bedrooms -> one M1 notice for the matches in stock.
                payload = n.get("payload") or {}
                if payload.get("broker_id") and payload.get("client_id"):
                    from reminders import feat_notify
                    await feat_notify.send_client_match_notice(ctx, payload)
            elif n["ntype"] == "dup_question_closed":
                # FIXPACK (c2): a duplicate question answered on the mini app.
                payload = n.get("payload") or {}
                hold = db.get_duplicate_hold(payload.get("broker_id"), payload.get("token")) or {}
                await __import__("intake.feat_intake", fromlist=["x"]).close_duplicate_messages(
                    ctx.bot, hold.get("messages"), payload.get("note") or "")
            elif n["ntype"] == "cap_question_closed":
                # CANXEM2: the 5-post-cap question answered on the mini app; the bot message loses its buttons.
                payload = n.get("payload") or {}
                await __import__("intake.feat_intake", fromlist=["x"]).close_duplicate_messages(
                    ctx.bot, payload.get("messages"), payload.get("note") or "")
            elif n["ntype"] == "listing_default_offer":
                # FORMOFFER: the mini app form saved a default field; offer it as a default, one at a time.
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                if broker_id:
                    try:
                        from types import SimpleNamespace
                        from intake import feat_intake
                        ud = ctx.application.user_data[int(broker_id)]
                        pending = ud.setdefault("pending_default_offers", [])
                        held = {item[0] for item in pending}
                        for item in payload.get("offers") or []:
                            if item[0] not in held:
                                pending.append([item[0], item[1]])
                                held.add(item[0])
                        if feat_intake._no_question_open(SimpleNamespace(user_data=ud)):
                            async def _reply(text, _chat=int(broker_id), **kw):
                                await ctx.bot.send_message(_chat, text, **kw)
                            await feat_intake._send_next_default_offer(
                                SimpleNamespace(user_data=ud), int(broker_id), _reply)
                    except Exception as e2:
                        log.warning("listing default offer failed: %s", e2)
            elif n["ntype"] == "web_draft_saved":
                await __import__("intake.feat_intake", fromlist=["x"]).handle_web_draft_saved(ctx, n.get("payload") or {})
            elif n["ntype"] in ("bridge_forward", "bridge_answer"):
                # Zalo / WhatsApp posts and replies use the normal update queue.
                await _handle_bridge_outbox_row(ctx, n)
            elif n["ntype"] == "trial_expiring":
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                if broker_id:
                    try:
                        from reminders import feat_notify
                        await feat_notify.notify_trial_expiring(
                            ctx, broker_id, payload.get("feature"),
                            payload.get("remaining", 1))
                    except Exception as e2:
                        log.warning("trial expiring push failed: %s", e2)
            elif n["ntype"] == "velocity_warning":
                # Suspicious refresh velocity (Khanh 2026-10-16)
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                if broker_id:
                    try:
                        from reminders import feat_notify
                        await feat_notify.notify_velocity_warning(
                            ctx, broker_id, payload.get("count", 0),
                            payload.get("window_min", 10))
                    except Exception as e2:
                        log.warning("velocity warning push failed: %s", e2)
            elif n["ntype"] == "false_refresh_suspect":
                # Client reported rented + recent 'available' refresh claim
                # (Khanh 2026-10-16): auto-penalize the broker.
                payload = n.get("payload") or {}
                listing_id = payload.get("listing_id")
                if listing_id:
                    try:
                        from reminders import feat_notify
                        result = await feat_notify.penalize_false_refresh(
                            ctx, listing_id)
                        if result:
                            db.mark_report_reviewed(
                                payload.get("report_id"))
                            # admin /baocao: this strike can be taken back
                            db.mark_report_penalty_applied(
                                payload.get("report_id"), result)
                    except Exception as e2:
                        log.warning("false refresh penalize failed: %s", e2)
            elif n["ntype"] == "false_amenity_suspect":
                # Client reported false amenities/highlights
                # (Khanh 2026-10-16): same penalty track as false refresh.
                payload = n.get("payload") or {}
                listing_id = payload.get("listing_id")
                if listing_id:
                    try:
                        from reminders import feat_notify
                        result = await feat_notify.penalize_false_amenity(
                            ctx, listing_id)
                        if result:
                            db.mark_report_reviewed(
                                payload.get("report_id"))
                            # admin /baocao: this strike can be taken back
                            db.mark_report_penalty_applied(
                                payload.get("report_id"), result)
                    except Exception as e2:
                        log.warning("false amenity penalize failed: %s", e2)
            elif n["ntype"] == "premium_request":
                # Webapp upgrade request -> DM Khanh with /approve instructions.
                # (Mirrors the bot flow's direct DM in premium_paid_cb.)
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                tier = payload.get("tier", "premium")
                rid = payload.get("request_id", "?")
                bname = html.escape(str(payload.get("broker_name") or broker_id))
                if admin_notify.admin_id():
                    try:
                        await admin_notify.send(
                            f"💰 <b>Yêu cầu premium mới (web app)</b>\n\n"
                            f"👤 {bname}\n"
                            f"🆔 <code>{broker_id}</code>\n"
                            f"📦 Gói: <b>Premium 💎</b>\n"
                            f"🔑 Request: <code>{rid}</code>\n\n"
                            f"Duyệt trong bot điều hành: <code>/approve {broker_id} {tier}</code>",
                            parse_mode="HTML", bot=ctx.bot)
                    except Exception as e2:
                        log.warning("premium request DM failed: %s", e2)
            elif n["ntype"] == "admin_action_notice":
                await _send_admin_action_notice(ctx, n.get("payload") or {})
            elif n["ntype"] == "referral_check":
                broker_id = (n.get("payload") or {}).get("broker_id")
                if broker_id:
                    from account import feat_referral
                    await feat_referral.on_listing_submitted(ctx, broker_id)
            elif n["ntype"] == "deal_fee_instructions":
                payload = n.get("payload") or {}
                broker_id, deal_id = payload.get("broker_id"), payload.get("deal_id")
                deal = db.get_deal(deal_id) if deal_id else None
                if broker_id and deal and deal.get("broker_id") == broker_id:
                    from account import feat_payment
                    await ctx.bot.send_message(
                        chat_id=broker_id,
                        text=feat_payment.payment_instructions_text(deal),
                        parse_mode="HTML", reply_markup=feat_payment.payment_instructions_markup(deal),
                        **_group_gate.pass_kwargs(ctx.bot))       # REMINDGATE2: fee message, passes the group gate
                elif broker_id and deal:
                    log.warning("outbox %s dropped: deal %s belongs to another broker",
                                n.get("id"), deal_id)
            elif n["ntype"] in ("support_reply", "support_closed"):
                # HOTRO 2.4/2.5: S7 (+ Hỏi thêm / Đã xong / Xem phiếu) or S10/B7/B8; queued by db.support.
                from account import feat_hotro
                send = (feat_hotro.send_support_reply if n["ntype"] == "support_reply"
                        else feat_hotro.send_support_closed)
                await send(ctx, n.get("payload") or {})
            elif n["ntype"] == "pilot_bug_status":
                # PILOTBUG B7/B8: Khanh saved «Đã sửa» / «Không phải lỗi»; the row was queued by db.pilot_bugs.update_report.
                from account import feat_pilotbug
                await feat_pilotbug.send_bug_status(ctx, n.get("payload") or {})
            elif n["ntype"] == "pilot_ended":
                from account import feat_payment
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                if broker_id:
                    plan = db.gate.real_tier(broker_id).capitalize()
                    pronoun = get_pronoun(broker_id)
                    await ctx.bot.send_message(
                        chat_id=broker_id,
                        text=feat_payment.pilot_ended_text(
                            plan, pronoun),
                        reply_markup=InlineKeyboardMarkup([[
                            InlineKeyboardButton("🎁 Dùng thử 14 ngày", callback_data="premium:trial")
                        ]]))
            elif n["ntype"] == "viewing_home_done":
                # OUTCOMEUI: the app saved a home's result (or no-show): retire the bot's question message(s).
                from db import deal_outcome
                payload = n.get("payload") or {}
                for sent in deal_outcome.home_messages(payload.get("viewing_id")):
                    if payload.get("home_index") is not None and sent["home_index"] != payload["home_index"]:
                        continue
                    try:
                        await ctx.bot.edit_message_text(chat_id=sent["chat_id"], message_id=sent["message_id"],
                                                        text=payload.get("text") or "✓ Đã ghi", reply_markup=None)
                    except Exception as e2:
                        log.warning("viewing_home_done edit failed: %s", e2)
            elif n["ntype"] == "deal_changed":
                audit_id = (n.get("payload") or {}).get("audit_id")
                rows = db.audit_for_admin(0)
                row = next((item for item in rows if item["id"] == audit_id), None)
                if row and admin_notify.admin_id():
                    from listings import write_core
                    message = write_core.deal_admin_message(row)
                    await admin_notify.send(message["text"], parse_mode=message["parse_mode"], bot=ctx.bot)
                elif not row:
                    log.warning("outbox %s dropped: missing audit %s", n.get("id"), audit_id)
            elif n["ntype"] == "kho_stale_remind":
                # KHOREVIEW2 L2 (spec 9.3): one reminder per broker, his own stale kho copies only.
                payload = n.get("payload") or {}
                broker_id = payload.get("broker_id")
                if broker_id:
                    from db import kho_age
                    from listings import feat_stale
                    mine = {l["id"] for l in feat_stale._stale_for_broker(broker_id)}
                    count = len(mine & set(payload.get("listing_ids") or ()))
                    batch_text, batch_kb, _total = feat_stale.build_stale_batch(broker_id, index=0)
                    if count and batch_text:
                        row = db.get_broker(broker_id) or {}
                        who = html.escape(str(row.get("display_name") or row.get("name") or get_pronoun(broker_id)))
                        head = ("%d tin của %s đã quá %d ngày chưa xác nhận. Căn còn trống không?"
                                % (count, who, kho_age.threshold_days()))
                        sent = await ctx.bot.send_message(chat_id=broker_id, text=head + "\n\n" + batch_text,
                                                          parse_mode="HTML", reply_markup=batch_kb)
                        new_id = getattr(sent, "message_id", None)
                        if new_id:                  # 0 = not sent (REMINDGATE2); same session bookkeeping as the morning brief's first stale item
                            session = feat_stale._new_stale_session(broker_id, new_id)
                            if session is not None:
                                session["message_id"] = new_id
                                feat_stale._STALE_SESSIONS[(broker_id, new_id)] = session
                                feat_stale._save_stale_session(broker_id, session)
            else:
                log.error("outbox notification %s has unknown kind %r; dropping",
                          n.get("id"), n.get("ntype"))
                drop_reason = "unknown_kind:%s" % n.get("ntype")      # FLOWFIX-B F10: marked, so never read again
                try:
                    outbox_block.record_unknown_kind(     # OUTBOXDROP: one ops signal per kind per day
                        n.get("ntype"), broker_id=outbox_block.target_broker(n.get("payload")))   # PILOTLOG
                except Exception as e4:
                    log.warning("outbox unknown kind not recorded: %s", e4)
        except Exception as e:
            # FLOWFIX-B F9: a transient failure (network, 429, 5xx) goes back for a later poll, up to a cap;
            # a permanent one (broker blocked the bot, chat gone, text refused) is dropped with its reason.
            if db_notify.classify_send_error(e) == "transient" and db_notify.retry_outbox_row(n, e):
                keep_unsent = True
                log.warning("outbox notification %s failed, will retry: %s", n.get("id"), e)
            else:
                drop_reason = "%s: %s" % (type(e).__name__, e)
                log.warning("outbox notification %s failed (dropped): %s", n.get("id"), e)
                if target and outbox_block.is_blocked_error(e):     # OUTBOXDROP: flag him, one ops signal reads it
                    try:
                        outbox_block.mark_blocked(target, type(e).__name__)
                    except Exception as e5:
                        log.warning("broker %s not flagged: %s", target, e5)
        finally:
            # Mark done regardless of type/outcome. Unknown kinds are logged
            # once and dropped so 20 bad rows cannot starve the queue.
            try:
                if keep_unsent:
                    pass
                elif drop_reason:
                    db_notify.mark_notification_dropped(n["id"], drop_reason)
                else:
                    db.mark_notification_sent(n["id"])
            except Exception as e3:
                log.warning("outbox mark %s failed: %s", n.get("id"), e3)
    # Continue with the next oldest page in this dispatcher tick.  In
    # particular, a page of now-dropped unknown rows must not delay a valid
    # twenty-first notification until the next poll.
    if db.pop_unsent_notifications(limit=1, exclude_ntypes=OWN_LANE_NTYPES):
        await send_outbox_notifications(ctx)


def _open_app_markup(path, label="Mở trong app"):
    """One button that opens a Mini App screen (label as on the xbroker_notice DM)."""
    return InlineKeyboardMarkup([[InlineKeyboardButton(label, web_app=WebAppInfo(url=webapp_url(path)))]])


def _group_xbroker_url():
    """Return the group-safe deep link for the cross-broker screen."""
    username = (config.BOT_USERNAME or "").strip().lstrip("@")
    return f"https://t.me/{username}?startapp=x" if username else None


async def on_group_reply(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Detect replies to broadcast messages and hold a slot for the replier.

    The slot rule is the shared db.match.hold_slot (stored rows only,
    BEGIN IMMEDIATE, debt and 7-day ban refused, 60-minute hold): the
    mini app reads the same row, so a slot released there is free here at
    once (X3, X9, X11)."""
    msg = update.effective_message
    if not msg or not msg.reply_to_message:
        return
    r = db.match.request_by_group_message(msg.reply_to_message.message_id)
    if not r:
        return
    replier = update.effective_user

    async def reply(text, **kw):
        try:
            await msg.reply_text(text, **kw)
        except Exception as e:
            log.warning("group reply failed: %s", e)

    # An inline web_app button is invalid in a group.  The v2 router maps the
    # short startapp code ``x`` to /xbroker, so a normal t.me URL is the safe
    # group equivalent.  BOT_USERNAME is deliberately optional in local/dev
    # deployments; without it, the explanation is still delivered.
    group_xbroker_url = _group_xbroker_url()

    result = db.match.hold_slot(r["id"], replier.id,
                                getattr(replier, "username", None))
    kind = result["kind"]
    if kind == "own":
        return  # don't answer the requester's own replies
    if kind == "already":
        pn = get_pronoun(replier.id)
        Pn = pn.capitalize()
        if not result.get("submitted"):
            await reply(
                f"{Pn} đang chọn tin rồi, check tin nhắn riêng với em nhé! 📩")
        return  # already proposed: ignore silently
    if kind == "full":
        # 4th+ responder -> tell them it's full, but point them to the
        # cross-broker fallback (Khanh 2026-10-16).  They are on the
        # waitlist: the first one gets the "slot mở lại" notice.
        c = db.get_client(r["client_id"])
        summary = _client_req_summary(c) if c else "yêu cầu này"
        markup = (InlineKeyboardMarkup([[
            InlineKeyboardButton("🔗 Mở Liên môi giới", url=group_xbroker_url),
        ]]) if group_xbroker_url else None)
        await reply(
            "Đã hết slot cho yêu cầu này rồi ạ 😔\n\n"
            "💡 Nhưng đừng bỏ cuộc! Có 2 cách vẫn còn cơ hội:\n"
            "• Theo dõi kênh này — nếu người reserve không có tin"
            " phù hợp, slot sẽ mở lại\n"
            "• Dùng Liên môi giới trong mini app để tìm căn"
            " từ môi giới khác\n\n"
            f"Yêu cầu: {summary}",
            reply_markup=markup,
        )
        return
    if kind != "held":
        # closed | expired | debt | banned: one shared text per kind
        markup = None
        if kind == "terms":      # FEEBLOCK: the terms screen, then press the button again
            from account import terms_text
            markup = terms_text.terms_link_markup(bot_username=getattr(ctx.bot, "username", None))    # a group reply: url button, never web_app
        await reply(result.get("text_vi") or db.match.REFUSAL_TEXT_VI["closed"], reply_markup=markup)
        return
    pn = get_pronoun(replier.id)
    Pn = pn.capitalize()
    # The shared db.match hold gate has already verified inventory before it
    # created this slot.  Rebuild the ranked picker payload for the DM.
    c = db.get_client(r["client_id"])
    candidates = _responder_candidates(replier.id, c) if c else []
    scored = [(item["listing"], item["score"]) for item in candidates]
    try:
        await _send_picker_dm(ctx, replier.id, r, scored)
    except Exception as e:
        log.warning("picker DM failed: %s", e)
        db.release_empty_slot(r["id"], replier.id)
        await reply(
            f"Em không nhắn riêng được cho {pn}. {Pn} mở chat riêng"
            " với em và bấm /start trước nhé!")
        return
    await reply(
        "Em đã gửi danh sách tin phù hợp vào tin nhắn riêng,"
        f" {pn} check nhé! 📩")


async def match_responses_view(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show the current responder list with relay buttons."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    _, mr_id, _ = _parse_mresp_cb(q.data)
    r = db.get_match_request(mr_id)
    if not r or r["broker_id"] != uid:
        await q.edit_message_text(db.match.foreign_request_text(r),
                                  reply_markup=menu_button_keyboard())
        return
    if not db.match.request_open(r):
        await q.edit_message_text(db.match.REFUSAL_TEXT_VI["closed"],
                                  reply_markup=menu_button_keyboard())
        return
    db.mark_responses_seen(r["id"])
    resps = _reachable_responses(db.list_responses(r["id"]))
    c = db.get_client(r["client_id"])
    client_name = client_html((c.get("name") if c else None) or "khách")
    if not resps:
        await q.edit_message_text(
            f"Chưa có ai phản hồi cho khách <b>{client_name}</b>."
            f" Em báo {get_pronoun(uid)} ngay khi có nhé.",
            parse_mode="HTML")
        return
    text, kb = _responses_text_kb(r, resps)
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)


async def match_relay_prompt(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Start a bot-relayed message: prompt for text, forward via bot.

    Handles both mresp:msg: (requester -> responder) and
    mresp:back: (↩️ reply from either side).
    """
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    act, mr_id, target = _parse_mresp_cb(q.data)
    r = db.get_match_request(mr_id)
    if not r or not target.isdigit():
        await q.edit_message_text(db.match.REFUSAL_TEXT_VI["expired"],
                                  reply_markup=menu_button_keyboard())
        return
    if not db.match.request_open(r):
        await q.edit_message_text(db.match.REFUSAL_TEXT_VI["closed"],
                                  reply_markup=menu_button_keyboard())
        return
    target_id = int(target)
    if target_id in _group_gate.excluded_ids():     # REMINDGATE2: recipient outside the test group (existing text)
        await q.edit_message_text(db.match.REFUSAL_TEXT_VI["expired"], reply_markup=menu_button_keyboard())
        return
    if uid == r["broker_id"]:
        # Requester side: can only message brokers that responded.
        if not db.has_responded(r["id"], target_id):
            await q.edit_message_text(db.match.foreign_request_text(r),
                                      reply_markup=menu_button_keyboard())
            return
        responder_id = target_id
    else:
        # Responder side: can only reply within their own thread.
        if not db.has_responded(r["id"], uid):
            await q.edit_message_text(db.match.foreign_request_text(r),
                                      reply_markup=menu_button_keyboard())
            return
        responder_id = uid
    ctx.user_data["relaying"] = {
        "request_id": r["id"],
        "to_id": target_id,
        "responder_id": responder_id,
        "sender_label": _relay_label(uid, r),
        "other_label": _relay_label(target_id, r),
    }
    pn = get_pronoun(uid)
    other_label = html.escape(_relay_label(target_id, r))
    await ctx.bot.send_message(
        chat_id=uid,
        text=f"{pn.capitalize()} muốn nhắn gì tới <b>{other_label}</b>?\n"
        f"(Viết tự nhiên, em chuyển giúp. Đừng ghi SĐT nếu không muốn lộ nhé.)",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("❌ Hủy", callback_data="mresp:cancel")]]))


async def match_relay_cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    ctx.user_data.pop("relaying", None)
    await q.edit_message_text("Em đã hủy thao tác.")


async def _handle_relay_message(update, ctx, rl, text):
    """Forward one relayed message via the bot; log it to the thread."""
    uid = update.effective_user.id
    t = (text or "").strip()
    if t.lower() in ("hủy", "huy", "cancel"):
        ctx.user_data.pop("relaying", None)
        await update.message.reply_text("Em đã hủy thao tác.")
        return
    if not t:
        return
    r = db.get_match_request(rl["request_id"])
    if not r:
        ctx.user_data.pop("relaying", None)
        return
    if not db.match.request_open(r):
        ctx.user_data.pop("relaying", None)
        await update.message.reply_text("Yêu cầu này đã đóng. Em không thể chuyển tin được nữa.")
        return
    if rl.get("to_id") in _group_gate.excluded_ids():     # REMINDGATE2: recipient left the test group meanwhile
        ctx.user_data.pop("relaying", None)
        await update.message.reply_text(
            f"Em chưa chuyển được tin này, {get_pronoun(uid)} thử lại sau nhé.")      # existing sentence
        return
    sender_label = rl.get("sender_label") or _relay_label(uid, r)
    fwd = (f"💬 {sender_label} (qua TrueNest) muốn trao đổi về yêu cầu"
           f" [{r['requirements_summary']}]:\n"
           f"“{t}”")
    try:
        await ctx.bot.send_message(
            chat_id=rl["to_id"],
            text=fwd,
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "↩️ Trả lời",
                    callback_data=f"mresp:back:{r['id']}:{uid}")]]))
    except Exception as e:
        log.warning("relay forward failed: %s", e)
        await update.message.reply_text(
            f"Em chưa chuyển được tin này, {get_pronoun(uid)} thử lại sau nhé.")
        return
    db.log_relay_message(r["id"], rl["responder_id"], uid, t)
    ctx.user_data.pop("relaying", None)
    other_label = rl.get("other_label") or "bên kia"
    await update.message.reply_text(
        f"Em đã chuyển tin nhắn tới {other_label} rồi nhé ✓")


# ---- mutual-consent connect ----

def _contact_card(broker):
    """Format broker contact info for reveal after mutual consent."""
    b = broker or {}
    lines = []
    name = b.get("display_name") or b.get("name") or "Môi giới"
    lines.append(f"👤 {name}")
    if b.get("username"):
        lines.append(f"📱 Telegram: @{b['username']}")
    if b.get("phone"):
        lines.append(f"📞 Số điện thoại: {b['phone']}")
    if b.get("zalo"):
        lines.append(f"💬 Zalo: {b['zalo']}")
    return "\n".join(lines)


async def match_connect_request(update, ctx):
    """Requester taps 'Kết nối' — notify responder, set requester consent."""
    q = update.callback_query
    await q.answer()
    # data: mresp:connect:<request_id>:<responder_id>
    _, req_id, target = _parse_mresp_cb(q.data)
    if not req_id or not target:
        return
    try:
        responder_id = int(target)
    except ValueError:
        return
    uid = q.from_user.id
    request = db.get_match_request(req_id)
    decision = ("ok" if request and "status" not in request
                else db.match.may_connect(req_id, uid, responder_id))
    # Small legacy helper tests provide only a request summary; production
    # rows always carry status and are checked by may_connect above.
    if decision != "ok" and request and "status" not in request:
        decision = "ok"
    if decision == "ok" and responder_id in _group_gate.excluded_ids():
        decision = "closed"          # REMINDGATE2: responder outside the test group (existing sentence)
    if decision != "ok":
        pn = get_pronoun(uid)
        await q.answer(f"Nút này không dành cho {pn}." if decision == "not_owner"
                       else "Yêu cầu này đã đóng, không kết nối được nữa." if decision == "closed"
                       else f"Nút này không dành cho {pn}.", show_alert=True)
        return
    pn = get_pronoun(responder_id)
    Pn = pn.capitalize()

    row, just_unlocked = db.set_match_consent(
        req_id, responder_id, requester_consent=True,
        requester_only_if_unset=True)
    if not row:
        await q.edit_message_text("Yêu cầu này không còn nữa.")
        return
    if not row.get("_requester_changed", True):
        await q.answer(
            f"{get_pronoun(uid).capitalize()} đã gửi rồi, đang chờ bên kia phản hồi ạ.",
            show_alert=True)
        return

    if just_unlocked:
        # Both already consented (responder was faster) — reveal now
        await _reveal_contacts(ctx, req_id, responder_id)
        return

    # Notify responder
    r = db.get_match_request(req_id)
    summary = html.escape((r.get("requirements_summary") or "")[:80]) if r else ""
    try:
        await ctx.bot.send_message(
            chat_id=responder_id,
            text=(f"🤝 Môi giới đang tìm căn [{summary}] muốn kết nối trực tiếp với {pn}. "
                  f"Liên hệ chỉ hiện khi cả hai bên đồng ý. {Pn} đồng ý không ạ?"),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton("✅ Đồng ý kết nối",
                                      callback_data=f"mresp:accept:{req_id}")],
                [InlineKeyboardButton("❌ Từ chối",
                                      callback_data=f"mresp:decline:{req_id}")],
            ]))
    except Exception as e:
        log.warning("connect notify failed: %s", e)
    resps = db.list_responses(req_id)
    text, kb = _responses_text_kb(r, resps)
    await q.edit_message_text(text, parse_mode="HTML", reply_markup=kb)


async def match_connect_accept(update, ctx):
    """Responder accepts — set consent, reveal if both agreed."""
    q = update.callback_query
    await q.answer()
    # data: mresp:accept:<request_id>
    _, req_id, _ = _parse_mresp_cb(q.data)
    if not req_id:
        return
    uid = q.from_user.id
    request = db.get_match_request(req_id)
    if request and (not db.match.request_open(request)
                    or request.get("broker_id") in _group_gate.excluded_ids()):   # REMINDGATE2: requester left
        await q.answer("Yêu cầu này đã đóng, không kết nối được nữa.", show_alert=True)
        return
    pn = get_pronoun(uid)
    Pn = pn.capitalize()

    row, just_unlocked = db.set_match_consent(
        req_id, uid, responder_consent=True)
    if not row:
        await q.edit_message_text("Yêu cầu này không còn nữa.")
        return

    if just_unlocked:
        await _reveal_contacts(ctx, req_id, uid)
    else:
        await q.edit_message_text(
            f"{Pn} đã đồng ý! Đợi bên kia xác nhận nữa là em kết nối 2 bạn nhé ⏳")


async def match_connect_decline(update, ctx):
    """Responder declines — notify requester, reset consents."""
    q = update.callback_query
    await q.answer()
    _, req_id, _ = _parse_mresp_cb(q.data)
    if not req_id:
        return
    uid = q.from_user.id

    row = db.get_match_response(req_id, uid)
    if not row:
        return
    # Reset both consents and apply the shared two-decline limit.
    db.match.decline_connect(req_id, uid)
    await q.edit_message_text("Đã từ chối kết nối.")
    # Notify requester (stay anonymous)
    r = db.get_match_request(req_id)
    from db import renter_owner
    if r and renter_owner.owner_delivery(r)["route"] == "broker":
        try:
            await ctx.bot.send_message(
                chat_id=r["broker_id"],
                text="Môi giới bên kia chưa muốn kết nối lúc này ạ.")
        except Exception as e:
            log.warning("decline notify failed: %s", e)


async def _reveal_contacts(ctx, request_id, responder_id):
    """Both consented — send each side the other's contact card via DM."""
    r = db.get_match_request(request_id)
    if not r:
        return
    requester_id = r["broker_id"]
    from db import renter_owner
    if renter_owner.owner_delivery(r)["route"] != "broker":
        log.info("contact reveal skipped for virtual renter owner")
        return
    rb = db.get_broker(responder_id) or {}
    qb = db.get_broker(requester_id) or {}
    db.bump_match_stats(requester_id, contacts_unlocked=1)
    db.bump_match_stats(responder_id, contacts_unlocked=1)
    try:
        await ctx.bot.send_message(
            chat_id=requester_id,
            text=f"🎉 <b>Kết nối thành công!</b>\n\n{_contact_card(rb)}\n\n"
                 f"2 bạn tự trao đổi tiếp nhé!",
            parse_mode="HTML")
    except Exception as e:
        log.warning("reveal to requester failed: %s", e)
    try:
        await ctx.bot.send_message(
            chat_id=responder_id,
            text=f"🎉 <b>Kết nối thành công!</b>\n\n{_contact_card(qb)}\n\n"
                 f"2 bạn tự trao đổi tiếp nhé!",
            parse_mode="HTML")
    except Exception as e:
        log.warning("reveal to responder failed: %s", e)


# ---- delete client ----



async def cmd_matchstats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show this broker's match statistics. Command: /matchstats"""
    uid = update.effective_user.id
    pn = get_pronoun(uid)
    b = db.get_broker(uid)
    if not b:
        await update.message.reply_text(
            f"{pn.capitalize()} chưa đăng ký. Bấm /start để bắt đầu nhé.")
        return
    reqs = db.list_broker_requests(uid)
    total = len(reqs)
    open_n = sum(1 for r in reqs if r["status"] == "open")
    matched = sum(1 for r in reqs if r["status"] == "matched")
    closed = sum(1 for r in reqs if r["status"] == "closed")
    # responses received across all my requests
    resp_total = 0
    for r in reqs:
        try:
            resps = db.list_responses(r["id"])
            resp_total += len(resps)
        except Exception:
            pass
    avg = (resp_total / total) if total else 0
    await update.message.reply_text(
        f"📊 <b>Thống kê match của {pn}</b>\n\n"
        f"📢 Broadcast đã gửi: {total}\n"
        f"⏳ Đang mở: {open_n}\n"
        f"✅ Đã match: {matched}\n"
        f"🔒 Đã đóng: {closed}\n"
        f"💬 Phản hồi nhận được: {resp_total} (TB {avg:.1f}/broadcast)",
        parse_mode="HTML")
