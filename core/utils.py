"""Shared helpers, constants, and state for TrueNest bot modules."""
import asyncio
import logging
import random
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update
from telegram import WebAppInfo
from telegram.ext import ContextTypes

from geo import cities
from core import config
import db
import db.money as money
import db.listing_rules as listing_rules
from intake import parser as listing_parser
from intake.normalize import normalize_phone

log = logging.getLogger("linh")

log = logging.getLogger("linh")

# ---------------------------------------------------------------- helpers

def webapp_url(path="/", ui=None, **params):
    """Build a broker Mini App URL (prefix /v2 or /v3 per config.WEBAPP_UI; ui="v2"/"v3" forces one, e.g. renter bot)."""
    base = (config.WEBAPP_URL or "").rstrip("/") + "/" + (ui if ui in ("v2", "v3") else config.WEBAPP_UI)
    path = "/" + path.lstrip("/")
    url = base + ("/" if path == "/" else path)
    if not params:
        return url
    from urllib.parse import urlencode
    return f"{url}?{urlencode(params)}"


def viewing_detail_url(viewing_id):
    """APPLINK2 (Khanh 29/11): the Mini App screen of this one viewing, or None.

    /viewings/:id exists only in v3 (webapp/static/v3/pages-viewings.js); v2 has
    no such route, so a v2 bot keeps its old buttons."""
    if not viewing_id or config.WEBAPP_UI != "v3":
        return None
    return webapp_url("/viewings/" + str(viewing_id))


def client_app_url(client_id):
    """FLOWFIX-B F4: the Mini App screen of one of the broker's clients (/clients/:id, v2 and v3), or None."""
    if not client_id:
        return None
    return webapp_url("/clients/" + str(client_id))


def viewing_outcome_url(viewing_id):
    """OUTCOMEUI (Khanh 29/11): the Mini App screen where the broker records the result of one TrueNest viewing, or None.

    /viewings/:id/outcome exists only in v3 (webapp/static/v3/pages-viewing-outcome.js); v2 keeps the bot-only buttons."""
    if not viewing_id or config.WEBAPP_UI != "v3":
        return None
    return webapp_url("/viewings/" + str(viewing_id) + "/outcome")


def menu_button_keyboard():
    """Return the one-button shortcut to the current main menu."""
    return InlineKeyboardMarkup([[
        InlineKeyboardButton("☰ Trang chính", callback_data="menu:home"),
    ]])


MENU_KB = InlineKeyboardMarkup([
    [InlineKeyboardButton("📝 Nhập căn cho thuê mới", callback_data="menu:new")],
    [InlineKeyboardButton("🏠 Quản lý căn",
                              web_app=WebAppInfo(url=webapp_url())),
     InlineKeyboardButton("👥 Khách hàng", callback_data="menu:clients")],
    [InlineKeyboardButton("✍️ Viết bài đăng từ căn đã có", callback_data="menu:write"),
     InlineKeyboardButton("📅 Lịch xem", callback_data="menu:viewings")],
    [InlineKeyboardButton("🤝 Liên môi giới", callback_data="menu:match"),
     InlineKeyboardButton("💰 Hoa hồng", callback_data="menu:deals")],
    [InlineKeyboardButton("💬 Mẫu tin nhắn", callback_data="menu:templates"),
     InlineKeyboardButton("💎 Premium", callback_data="menu:premium")],
    [InlineKeyboardButton("📊 Hồ sơ", callback_data="menu:profile"),
     InlineKeyboardButton("❓ Hướng dẫn", callback_data="menu:help")],
])

# client (khách hàng) statuses

CLIENT_STATUS_EMOJI = {
    "new": "🆕", "sent": "📤", "pending_viewing": "⏳",
    "scheduled": "📅", "viewed": "👀", "negotiating": "🤝",
    "deposited": "💰", "contracted": "📝", "rented": "✅",
    "cancelled": "❌",
    # legacy (kept for old rows)
    "viewing": "👀",
}

from db.client_rules import CLIENT_STATUS_LABEL
# Ordered pipeline for the visual progress bar in client detail; the order and
# its rank live in the domain module so db/ never imports this Telegram module.
from db.client_rules import CLIENT_PIPELINE, client_status_rank  # noqa: F401


def client_pipeline_bar(status, full=True):
    """Visual pipeline with current status highlighted.

    full=True (Pro): 10-step pipeline.
    full=False (Free): simplified Mới → Đang xem → Hoàn thành.
    Returns None when the status is Pro-only and full=False (caller then
    shows just the status label).
    """
    if status == "cancelled":
        return "❌ Đã hủy"
    if not full:
        basic = ["new", "viewing", "viewed", "rented"]
        if status not in basic:
            return None
        steps = ["new", "viewing", "rented"]
        labels = {"new": "Mới", "viewing": "Đang xem", "rented": "Hoàn thành"}
        disp = "viewing" if status == "viewed" else status
        cur_idx = steps.index(disp)
        bits = []
        for i, st in enumerate(steps):
            if i < cur_idx:
                bits.append(f"✅ {labels[st]}")
            elif i == cur_idx:
                bits.append(f"👉 <b>{labels[st]}</b>")
            else:
                bits.append(labels[st])
        return " → ".join(bits)
    # map legacy "viewing" to the new "viewed" step for display
    disp = "viewed" if status == "viewing" else status
    bits = []
    cur_idx = CLIENT_PIPELINE.index(disp) if disp in CLIENT_PIPELINE else 0
    for i, st in enumerate(CLIENT_PIPELINE):
        label = CLIENT_STATUS_LABEL[st]
        if i < cur_idx:
            bits.append(f"✅ {label}")
        elif i == cur_idx:
            bits.append(f"👉 <b>{label}</b>")
        else:
            bits.append(label)
    return " → ".join(bits)


# statuses visible to Free tier (basic); the rest are Pro-only
FREE_CLIENT_STATUSES = ("new", "viewing", "rented", "cancelled")

STATUS_EMOJI = {
    "draft": "📝", "pending_info": "⏳", "submitted": "✅",
    "rented": "🔴", "negotiating": "🤝", "deposited": "💰",
    "expired": "📦", "uncertain": "❓",
}

# listing list filters for "📋 Tin của tôi"

LIST_FILTERS = {
    "all": {"label": "Tất cả", "statuses": None},          # None = all except deleted
    "active": {"label": "Còn trống", "statuses": ("draft", "pending_info", "submitted", "uncertain")},
    "draft": {"label": "Nháp", "statuses": ("draft",)},
    "inactive": {"label": "Không còn trống",
                 "statuses": ("rented", "negotiating", "deposited")},
}

# status labels for display

STATUS_LABEL = {
    "draft": "nháp", "pending_info": "thiếu info", "submitted": "đang trống",
    "rented": "đã cho thuê", "negotiating": "đang đàm phán", "deposited": "đã cọc",
    "expired": "hết hạn", "deleted": "đã xóa", "uncertain": "ko chắc",
}

# completeness scoring — weights sum to 100. Only uses the listing's own
# fields + timestamps (no market data needed).

COMPLETENESS_FIELDS = {
    'price_vnd': (20, "Giá thuê"),
    'primary_phone': (15, "SĐT liên hệ"),
    'bedrooms': (10, "Số phòng ngủ"),
    'district': (10, "Khu vực"),
    'area_m2': (10, "Diện tích"),
    'photos': (15, "Ảnh (nên có 3 ảnh)"),
    'furnishing': (5, "Nội thất"),
    'pet_friendly': (5, "Chính sách pet"),
    'description': (10, "Mô tả chi tiết"),
}


def completeness_score(listing):
    """0-100% based on filled fields. Returns (score, [missing labels])."""
    p = listing.get("parsed") or {}
    score = 0
    missing = []
    checks = {
        'price_vnd': bool(p.get('price_vnd')),
        'primary_phone': bool(p.get('primary_phone')),
        'bedrooms': p.get('bedrooms') is not None,
        'district': bool(p.get('district')),
        'area_m2': bool(p.get('area_m2')),
        'photos': listing_rules.listing_photo_count(listing) >= 3,
        'furnishing': bool(p.get('furnishing')),
        'pet_friendly': p.get('pet_friendly') is not None,
        'description': len(listing.get('raw_text') or '') > 50,
    }
    for key, (weight, label) in COMPLETENESS_FIELDS.items():
        if checks[key]:
            score += weight
        else:
            missing.append(label)
    return score, missing


def freshness_badge(created_at):
    """(emoji, label) for listing age. No market data needed."""
    age_d = (time.time() - created_at) / 86400
    if age_d < 3:
        label = "mới" if age_d < 1 else f"{int(age_d)} ngày"
        return "🟢", label
    if age_d <= 14:
        return "🟡", f"{int(age_d)} ngày"
    if age_d <= 30:
        return "🟠", f"{int(age_d)} ngày"
    return "🔴", f"{int(age_d)} ngày"


# One shared "listed / còn trống" set for profile counts and reputation.
PROFILE_ACTIVE_STATUSES = ("submitted", "uncertain", "active")

FRESHNESS_WINDOW_DAYS = 7


def broker_profile_score(broker_id):
    """Calculate broker profile score (0-100) from listing quality + freshness.

    Score = 60% × avg_completeness + 40% × freshness_pct
    Only listings in the shared listed set count. No listed listings → score
    is None ("—"); drafts and pending-info listings never affect the score.

    Returns dict: score, completeness, freshness, active_listings,
                  total_listings, complete_listings, fresh_listings.
    """
    counts = db.brokers.profile_listing_counts(broker_id)
    listings = db.list_broker_listings(
        broker_id, limit=10000, offset=0,
        statuses=PROFILE_ACTIVE_STATUSES)
    active_total = len(listings)
    if not active_total:
        return {
            "score": None,
            "completeness": None,
            "freshness": None,
            "active_listings": counts["active"],
            "total_listings": counts["total"],
            "complete_listings": 0,
            "fresh_listings": 0,
        }

    now = time.time()
    fresh_cutoff = now - FRESHNESS_WINDOW_DAYS * 86400
    comp_sum = 0
    complete_count = 0
    fresh_count = 0
    for l in listings:
        comp, _ = completeness_score(l)
        comp_sum += comp
        if comp >= 80:
            complete_count += 1
        # confirmed_at: a price/photo edit does not make a listing fresh
        if (db.confirmed_ts(l) or 0) >= fresh_cutoff:
            fresh_count += 1

    avg_comp = comp_sum / active_total
    fresh_pct = fresh_count / active_total * 100
    score = round(avg_comp * 0.6 + fresh_pct * 0.4)
    # Reputation penalty (Khanh 2026-10-16): -10 points per false refresh
    # claim (listing reported "available" but actually rented).
    false_reports = 0
    try:
        brow = db.get_broker(broker_id)
        false_reports = (brow.get("false_refresh_reports") or 0) if brow else 0
    except Exception:
        pass
    score = max(0, score - false_reports * 10)
    return {
        "score": score,
        "completeness": round(avg_comp),
        "freshness": round(fresh_pct),
        "active_listings": counts["active"],
        "total_listings": counts["total"],
        "complete_listings": complete_count,
        "fresh_listings": fresh_count,
        "false_refresh_reports": false_reports,
    }


def profile_score_text(broker_id, pronoun=None):
    if pronoun is None:
        pronoun = get_pronoun(broker_id)
    """Vietnamese profile card text for the broker's own score."""
    s = broker_profile_score(broker_id)
    pn = pronoun.capitalize()
    if s["active_listings"] == 0:
        counts = (f"\n\nTin đang hoạt động: {s['active_listings']}/"
                  f"{s['total_listings']} tin")
        return (
            f"📊 <b>Hồ sơ của {pn.lower()}:</b>\n\n"
            f"Điểm uy tín: — (chưa có tin đang hoạt động){counts}\n\n"
            f"{pn} gửi tin đầu tiên để bắt đầu tích điểm nhé! 📝"
        )
    warn = ""
    if s.get("false_refresh_reports"):
        warn = (
            f"\n⚠️ Báo sai trạng thái: {s['false_refresh_reports']} lần "
            f"(-{s['false_refresh_reports'] * 10}đ uy tín)"
        )
    return (
        f"📊 <b>Hồ sơ của {pn.lower()}:</b>\n"
        f"Điểm uy tín: <b>{s['score']}/100</b>\n\n"
        f"📝 Chất lượng tin: {s['completeness']}/100 "
        f"({s['complete_listings']}/{s['active_listings']} tin đầy đủ)\n"
        f"🔄 Độ tươi: {s['freshness']}/100 "
        f"({s['fresh_listings']}/{s['active_listings']} tin cập nhật trong 7 ngày)\n"
        f"📁 Tin đang hoạt động: {s['active_listings']}/{s['total_listings']} tin"
        f"{warn}\n\n"
        f"💡 Tin đầy đủ + cập nhật thường xuyên → điểm cao\n"
        f"   → được ưu tiên match với khách hàng thật"
    )


def get_pronoun(uid, broker=None):
    """Return the broker address from the single domain rule."""
    from db.brokers import broker_pronoun
    return broker_pronoun(uid, broker=broker)

# filter option codes (compact for callback_data)

DISTRICT_CODES = cities.district_abbrev()

PRICE_RANGES = {
    # code: (label, min_vnd, max_vnd)
    "u8": ("Dưới 8tr", None, 8_000_000),
    "812": ("8-12tr", 8_000_000, 12_000_000),
    "1220": ("12-20tr", 12_000_000, 20_000_000),
    "o20": ("Trên 20tr", 20_000_000, None),
}

BR_OPTIONS = [("0", "Studio"), ("1", "1PN"), ("2", "2PN"), ("3", "3PN"), ("4", "4PN+")]


def _parse_filter_str(fs):
    """'s:a,br:2,pr:812,di:st' -> {'s': 'a', 'br': '2', ...}"""
    d = {}
    for part in (fs or "").split(","):
        if ":" in part:
            k, v = part.split(":", 1)
            if v and v != "-":
                d[k] = v
    return d


def _build_filter_str(d):
    return ",".join(f"{k}:{v}" for k, v in sorted(d.items()) if v and v != "-")


def _filters_to_search(f):
    """Convert UI filter dict to db.search_listings() filters."""
    sf = {}
    s = f.get("s", "a")
    if s == "t":
        sf["status"] = "active"
    elif s == "r":
        sf["status"] = "inactive"   # rented + negotiating + deposited
    elif s == "d":
        sf["status"] = "draft"      # V3c (17/11): môi giới tìm được căn nháp của mình
    # s == "a" -> default (hide deleted)

    br = f.get("br")
    if br == "0":
        sf["studio"] = True
    elif br in ("1", "2", "3"):
        sf["bedrooms"] = float(br)
    elif br == "4":
        sf["min_bedrooms"] = 4.0

    pr = f.get("pr")
    if pr in PRICE_RANGES:
        _, mn, mx = PRICE_RANGES[pr]
        if mn:
            sf["min_price"] = float(mn)
        if mx:
            sf["max_price"] = float(mx)

    di = f.get("di")
    if di in DISTRICT_CODES:
        sf["district"] = DISTRICT_CODES[di]

    return sf


def _describe_ui_filters(f):
    """Short Vietnamese description of active UI filters."""
    bits = []
    s = f.get("s", "a")
    if s == "t":
        bits.append("đang trống")
    elif s == "r":
        bits.append("không còn trống")
    elif s == "d":
        bits.append("nháp")
    br = f.get("br")
    if br == "0":
        bits.append("Studio")
    elif br in ("1", "2", "3"):
        bits.append(f"{br}PN")
    elif br == "4":
        bits.append("4PN+")
    pr = f.get("pr")
    if pr in PRICE_RANGES:
        bits.append(PRICE_RANGES[pr][0])
    di = f.get("di")
    if di in DISTRICT_CODES:
        bits.append(DISTRICT_CODES[di])
    return ", ".join(bits)


def rel_time(ts):
    """'3 ngày trước', '2 giờ trước', 'vừa xong'."""
    import time as _t
    d = _t.time() - ts
    if d < 3600:
        m = int(d // 60)
        return "vừa xong" if m < 1 else f"{m} phút trước"
    if d < 86400:
        return f"{int(d // 3600)} giờ trước"
    return f"{int(d // 86400)} ngày trước"


def parse_listing_cb(data, action):
    """Parse 'action:tg:<hex>:page[:filter_str]' — listing ids contain a colon.
    Returns (listing_id, page, filter_str). filter_str like 's:a,br:2'."""
    rest = data[len(action) + 1:]          # strip "action:"
    # rest = "tg:<hex>:page[:filter_str]"
    m = __import__("re").match(r"^(tg:[0-9a-f]+):(\d+)(?::(.+))?$", rest)
    if not m:
        return None, "0", "s:a"
    return m.group(1), m.group(2), m.group(3) or "s:a"

# per-user collection buffer: {user_id: {"texts": [], "photos": [], "deadline": ts,
#   "forward_source": str|None}}
# "forward_source" records where the content was forwarded from (channel name,
# user name, etc.) so the confirmation can show "(forward từ ...)".
# Buffer dicts may also carry "guided": True and "chat_id".
# CHANNELQ phần 2: one basket per broker per channel the post came in on
# (telegram keeps the plain uid key; a bridge channel uses (uid, channel)).
from core.confirm_channel import ChannelBuffers as _ChannelBuffers

_buffers = _ChannelBuffers()

COLLECT_WINDOW = 5  # seconds of silence before asking "đủ chưa?"


import re as _re

_FORWARD_NOISE_PATTERNS = [
    # bare channel mention / t.me link lines (typical channel footers)
    _re.compile(r"^@[\w]{5,}$"),
    _re.compile(r"^(https?://)?t\.me/[\w/]+$"),
    _re.compile(r"^[👉📌➡️📢]\s*@?[\w]+$"),
    _re.compile(r"^[👉📌➡️📢]\s*(https?://)?t\.me/[\w/]+$"),
]


def strip_forward_noise(text):
    """Remove obvious channel-attribution footers from forwarded text.

    Only strips trailing lines (footers) matching channel-promo patterns:
    bare "@channel", "t.me/..." links, "👉 @channel". Never touches the
    body — the field-specific parser already ignores most noise, this just
    keeps raw_text clean.
    """
    if not text:
        return text
    lines = text.strip().split("\n")
    while lines:
        stripped = lines[-1].strip()
        if any(p.match(stripped) for p in _FORWARD_NOISE_PATTERNS):
            lines.pop()
        else:
            break
    return "\n".join(lines).strip()


def get_forward_source(msg):
    """Return a short human-readable label for a forwarded message's origin,
    or None if the message was not forwarded.

    Handles all Telegram forward mechanics (python-telegram-bot 21.x):
    - forward_from_chat: forwarded from a channel/supergroup -> channel title
    - forward_from: forwarded from a user (no privacy) -> name / @username
    - forward_sender_name: sender has forward-privacy enabled -> name string
    - forward_origin: Bot API 7+ MessageOrigin object (fallback)

    Albums that carry a media_group_id are reassembled by the intake layer.
    Forwarded photos without one are routed one at a time using the short
    forward-join hint; no claim is made about what Telegram always supplies.
    """
    if msg is None:
        return None
    # 1. forwarded from a channel / supergroup
    ffc = getattr(msg, "forward_from_chat", None)
    if ffc is not None:
        title = getattr(ffc, "title", None)
        username = getattr(ffc, "username", None)
        if title:
            return title
        if username:
            return "@" + username
        return "kênh/chat"
    # 2. forwarded from a user (no privacy restriction)
    ff = getattr(msg, "forward_from", None)
    if ff is not None:
        name = (getattr(ff, "full_name", "") or "").strip()
        username = getattr(ff, "username", None)
        if name:
            return name
        if username:
            return "@" + username
        return "người dùng"
    # 3. privacy-enabled sender: only a name string is available
    fsn = getattr(msg, "forward_sender_name", None)
    if fsn:
        return fsn
    # 4. Bot API 7+ forward_origin object
    fo = getattr(msg, "forward_origin", None)
    if fo is not None:
        try:
            ftype = getattr(fo, "type", "")
            if ftype == "channel":
                chat = getattr(fo, "chat", None)
                title = getattr(chat, "title", None) if chat else None
                return title or "kênh"
            if ftype == "user":
                user = getattr(fo, "sender_user", None)
                name = (getattr(user, "full_name", "") or "").strip() if user else ""
                return name or "người dùng"
            if ftype == "hidden_user":
                return getattr(fo, "sender_user_name", None) or "người dùng ẩn danh"
            if ftype == "chat":
                chat = getattr(fo, "sender_chat", None)
                title = getattr(chat, "title", None) if chat else None
                return title or "nhóm/chat"
        except Exception:
            pass
        return "tin chuyển tiếp"
    return None


def forward_origin_ts(msg):
    """Return a forwarded message's original timestamp, when Telegram has it."""
    origin = getattr(msg, "forward_origin", None) if msg is not None else None
    value = getattr(origin, "date", None) if origin is not None else None
    if value is None:
        value = getattr(msg, "forward_date", None) if msg is not None else None
    if value is None:
        return None
    try:
        return float(value.timestamp())
    except AttributeError:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None


def content_hash_for_listing(texts, photos):
    """sha256 of normalized text + sorted photo file_ids.

    Used for exact-duplicate suggestion (never auto-merge): if a broker
    forwards the same listing twice, the hashes match.
    """
    import hashlib
    norm_texts = sorted(
        t.strip().lower() for t in (texts or []) if t and t.strip())
    norm_photos = sorted(photos or [])
    blob = "\n".join(norm_texts) + "||" + ",".join(norm_photos)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


# album (media group) reassembly: {f"{uid}:{media_group_id}": {...}}
# Telegram splits an album into separate messages sharing one media_group_id;
# the caption lives only on the first message. We debounce per group, then
# merge photos + caption into the user's collection buffer as one listing.

_media_groups = {}

# Short-lived, per-broker memory of pasted text which intake refused.  This is
# intentionally RAM-only: a restart ends the association window.
_intake_refused_at = {}


def album_collecting(uid):
    """Return whether this broker has a live manual album being collected."""
    return any(
        entry.get("uid") == uid
        and bool(entry.get("photos"))
        and not entry.get("rejected")
        and not entry.get("is_forward")
        and not entry.get("web_target")
        and entry.get("processed_at") is None
        for entry in _media_groups.values()
    )

MEDIA_GROUP_WINDOW = 2  # seconds of quiet before flushing an album

# "add photos to existing listing" buffer:
# {user_id: {"listing_id": ..., "photos": [], "captions": [], "task": ...}}
# Photos are buffered in memory and committed to the DB once after a quiet
# window, so rapid multi-photo sends never race on read-modify-write.

_addphoto_pending = {}

ADD_PHOTO_WINDOW = 3  # seconds of quiet before committing added photos


# Every user_data key that makes the bot treat the user's NEXT message,
# photo or button as the answer to an unfinished step. Leaving one behind
# after the user walks away means a later, unrelated message is swallowed
# by the old step (a pasted listing saved as a client note, its price
# booked as a commission, ...). Not listed on purpose: preferences and
# caches that are not steps (wanted_tier, last_query), the hint flow's own
# pending_hint_key, batch_import (forward-batch summary; its listings are
# already saved one by one), and match_picking (the old inline picker's
# state: nothing writes it any more, and the reserved slot it points to
# lives in feat_match._pending_picks + a DB row, released by mpick:cancel).
PENDING_STEP_KEYS = (
    # typed-text steps, in bot.on_text routing order
    "onboarding", "onboarding2", "editing_contact", "editing_post",
    "confirming", "confirming_queue", "awaiting", "editing",
    "adding_client", "adding_note", "editing_client", "adding_deal", "editing_deal",
    "refresh_discount", "adding_template", "relaying", "client_extra_req",
    "viewing_feedback", "send2client", "guided", "adding_photos",
    "photo_delete",
    # button-driven steps whose leftovers change later behaviour
    "scheduling", "deal_new", "dup_check", "dup_confirmed", "imgdup_check",
    "stray_photo", "stray_photos", "forward_join", "receipt_pending", "bill_picks", "enrich", "enrich_ctx",
)

# Steps whose drafts live on in the DB (status draft / pending_info) after
# the step is cleared. Whoever clears them tells the broker and offers a way
# back (feat_intake.release_pending_steps -> drafts:resume).
DRAFT_STEP_KEYS = ("confirming", "confirming_queue", "awaiting", "dup_check")


def clear_pending_steps(ctx, uid=None, keep_guided=False):
    """Forget every unfinished step for this user (see PENDING_STEP_KEYS),
    plus the free-form collection buffer and a pending add-photos commit.
    The one place that /start, /menu, /huy, menu buttons and Cancel/Back
    buttons use. Returns the names of what was cleared.

    keep_guided=True (plain navigation: menu buttons, /menu, opening a
    client card) keeps a guided step-by-step listing intake and its photo
    buffer: its answers exist nowhere else, and it does not swallow other
    flows' input (every other step is routed before it in bot.on_text).
    Only /start, /huy and "new listing" drop it."""
    from core import confirm_channel
    cleared = []
    ud = ctx.user_data
    # CHANNELQ (Khanh 27/11): the summary card + queue are per channel; a step cleared
    # from one channel (/huy typed on Telegram) leaves the other channels' cards alone.
    # The names reported stay "confirming" / "confirming_queue".
    channel_keys = {"confirming": confirm_channel.card_key(),
                    "confirming_queue": confirm_channel.queue_key()}
    for key in PENDING_STEP_KEYS:
        if keep_guided and key == "guided":
            continue
        real = channel_keys.get(key, key)
        if real in ud:
            ud.pop(real, None)
            cleared.append(key)
    if uid is not None:
        buf = _buffers.get(uid)   # CHANNELQ: this channel's basket only (ChannelBuffers)
        if buf is not None and not (keep_guided and buf.get("guided")):
            if (not db.should_keep_buffer(
                    buf.get("texts"), buf.get("photos"),
                    guided=buf.get("guided", False))
                    and bool(buf.get("texts")) and bool(buf.get("photos"))
                    and not buf.get("paste_draft_id")):
                row, dropped = db.create_paste_draft(
                    uid, buf.get("chat_id") or uid,
                    "\n".join(buf.get("texts") or []),
                    buf.get("photos") or [], source="text")
                if row:
                    ctx.user_data["_paste_keep_notice"] = (row, dropped)
            elif (db.should_keep_buffer(
                    buf.get("texts"), buf.get("photos"),
                    guided=buf.get("guided", False))
                    and not buf.get("paste_draft_id")):
                row, dropped = db.keep_buffer(
                    uid, buf.get("chat_id") or uid,
                    buf.get("texts") or [], buf.get("photos") or [],
                    forward_source=buf.get("forward_source"),
                    guided=buf.get("guided", False))
                if row:
                    ctx.user_data["_paste_keep_notice"] = (row, dropped)
            _buffers.pop(uid, None)
            cleared.append("buffer")
        pend = _addphoto_pending.pop(uid, None)
        if pend:
            task = pend.get("task")
            if task:
                task.cancel()
            cleared.append("addphoto_pending")
    return cleared


class ChatRef:
    """Chat handle for send_soft_signal when only bot + chat_id are at hand."""
    def __init__(self, bot, chat_id):
        self._bot, self._chat_id = bot, chat_id

    async def send_action(self, action):
        await self._bot.send_chat_action(self._chat_id, action)


async def send_soft_signal(kind, target):
    """The ONLY way to send a heart or "typing" (CONCFIX e). target: a Message for
    "heart", a Chat/Bot-bound object for "typing".  The rate limiter (tg_rate_limit)
    drops it unless >= SOFT_MIN_FREE slots are free; never raises, never retried."""
    try:
        if kind == "heart":
            await target.set_reaction("❤️")
        elif kind == "typing":
            await target.send_action("typing")
        else:
            raise ValueError(kind)
    except ValueError:
        raise
    except Exception:
        pass


async def natural_delay(update: Update):
    """Typing indicator + human-like delay before replying."""
    await send_soft_signal("typing", getattr(update, "effective_chat", None))
    await asyncio.sleep(random.uniform(config.REPLY_DELAY_MIN,
                                       config.REPLY_DELAY_MAX))


PROCESSING_HINTS = [
    "{Pn} đợi em 1 xíu nhé, em đang xử lý... ⏳",
    "Để em xem nào... 🔍",
    "Sắp xong rồi ạ! ✨",
    "Em đang làm đây, {pn} đợi xíu nhé 💪",
]


async def react_heart(message):
    """React ❤️ to a user message. Never breaks the flow."""
    await send_soft_signal("heart", message)


async def maybe_send_hint(message, chance=0.3):
    """Occasionally send a processing hint to feel more human."""
    if random.random() < chance:
        try:
            pn = get_pronoun(message.chat.id)
            await message.reply_text(random.choice(PROCESSING_HINTS).format(
                pn=pn, Pn=pn.capitalize()))
        except Exception:
            pass


async def maybe_send_hint_to_chat(ctx, chat_id, chance=0.3):
    """Same as maybe_send_hint, when we only have chat_id (no message)."""
    if random.random() < chance:
        try:
            pn = get_pronoun(chat_id)
            await ctx.bot.send_message(
                chat_id, random.choice(PROCESSING_HINTS).format(
                    pn=pn, Pn=pn.capitalize()))
        except Exception:
            pass


def fmt_price(v):
    return money.format_vnd(v) or "?"


def _price_text(p):
    """'12tr', or the written range '10–12tr' (IN-21)."""
    return money.price_text(p) or fmt_price(p.get("price_vnd"))


def listing_line(l):
    """Two-line compact display with essential info + freshness:
    🏠 2PN An Thượng, 12tr/tháng 🟢 2 ngày
    📐 52m² | 🛋️ Full NT | 🐾 Pet OK | 👀 23 | ✅ đang trống
    """
    p = l["parsed"]
    label = listing_rules.listing_display_name(p)
    price = _price_text(p)
    fresh_emoji, fresh_label = freshness_badge(db.confirmed_ts(l))

    price_txt = f"{price}/tháng" if p.get("price_vnd") else "chưa có giá"
    line1 = f"🏠 {label}, {price_txt} {fresh_emoji} {fresh_label}"

    bits = []
    area = p.get("area_m2")
    if area:
        bits.append(f"📐 {area:g}m²")
    furn = p.get("furnishing")
    if furn:
        furn_s = {"full": "Full NT", "basic": "NT cơ bản",
                  "empty": "Trống"}.get(furn, furn)
        bits.append(f"🛋️ {furn_s}")
    pet = listing_rules.listing_pet_policy(p)
    if pet in ("allowed", "small_only"):
        bits.append("🐾 Pet OK")
    elif pet == "not_allowed":
        bits.append("🐾 No pet")
    bits.append(f"👀 {l['view_count']} xem")
    st_emoji = STATUS_EMOJI.get(l["status"], "•")
    st_label = STATUS_LABEL.get(l["status"], l["status"])
    if l["status"] == "draft":
        # BWFIX3 (10b, 28/11): đếm theo luật đăng tin (critical_missing_fields), cùng danh sách bot đọc ở
        # "Căn còn thiếu: ..."; trước đây đếm mục chấm điểm chất lượng nên ghi "thiếu 10 mục" khi bot nói đã đủ.
        missing_n = len(listing_rules.critical_missing_fields(l))
        if missing_n:
            st_label = f"nháp — thiếu {missing_n} mục"
        else:   # BWFIX3: cùng luật listing_rules.draft_label với mini app
            st_label = "nháp — " + listing_rules.draft_label(l).lower()
    bits.append(f"{st_emoji} {st_label}")
    if l.get("status") == "uncertain":
        bits.append("⚠️ cần xác nhận")

    return f"{line1}\n{' | '.join(bits)}"


# ---------------------------------------------------------------- /start

_PTYPE_SHORT = {"apartment": "Căn hộ", "house": "Nhà", "villa": "Villa",
                "room": "Phòng", "studio": "Studio",
                "commercial": "Mặt bằng"}

_FURN_SHORT = {"full": "Full", "basic": "Cơ bản", "empty": "Trống"}


def _confirm_summary(l, pn=None, phone_note="", forward_source="",
                   hl_stage=False):
    """Full pre-save summary of every parsed field.

    Returns (text, keyboard_or_None). Unknown/empty fields are skipped.
    keyboard is None when nothing was parsed (fallback prompt instead).
    forward_source: label from get_forward_source() — shown as
    "(forward từ ...)" so the broker knows the origin was detected.
    hl_stage: when True, show the selling-points prompt with a
    [Bỏ qua, tiếp tục] button instead of the [Đúng rồi]/[Sửa] buttons.
    """
    pn = pn or get_pronoun(l.get("broker_id"))
    p = l.get("parsed") or {}
    guessed = set(p.get("guessed_fields") or [])
    from media.listing_photos import photo_count
    photos = photo_count(l)
    lines = ["Em tóm tắt lại tin này nhé:", ""]
    if forward_source:
        lines.append(f"↗️ (chuyển tiếp từ {forward_source})")
        lines.append("")
    has = False

    br = p.get("bedrooms")
    ptype = p.get("property_type")
    if br == 0.0 or ptype == "studio":
        lines.append("🏠 Loại: Studio")
        has = True
    elif br:
        lines.append(f"🏠 Loại: {_PTYPE_SHORT.get(ptype, 'Căn')} {int(br)}PN")
        has = True
    elif ptype:
        lines.append(f"🏠 Loại: {_PTYPE_SHORT.get(ptype, ptype)}")
        has = True

    from geo.listing_address import format_listing_address
    # FIXEDIT 13/12 (D): thẻ này chỉ môi giới chủ căn thấy, nên hiện số nhà trước tên đường.
    from geo.location_fields import street_with_number
    shown_p = street_with_number(p)
    address = format_listing_address(
        shown_p, ("building_name", "street", "district", "ward"),
        guessed_fields=guessed)
    addr_bits = [address] if address else []
    try:
        if p.get("floor_number"):
            addr_bits.append(f"tầng {int(p['floor_number'])}")
    except (TypeError, ValueError):
        pass
    if p.get("unit_number"):
        addr_bits.append(f"căn {p['unit_number']}")
    if addr_bits:
        lines.append(f"📍 Địa chỉ: {', '.join(addr_bits)}")
        has = True
    # BWFIX F (28/11): thẻ nói rõ thiếu quận để môi giới gõ bổ sung, thay vì im lặng lưu căn không quận.
    no_district = has and not p.get("district")
    if no_district:
        lines.append("🗺️ Quận: còn thiếu")

    if p.get("price_vnd"):
        note = " (em đọc từ chữ)" if "price_vnd" in guessed else ""      # SEC-R20 Q6
        lines.append(f"💰 Giá: {_price_text(p)}/tháng{note}")
        has = True
    else:
        lines.append("💰 Giá: còn thiếu")
        has = True

    if p.get("deposit_months") is not None:
        value = p["deposit_months"]
        shown = int(value) if float(value).is_integer() else value
        lines.append(f"💵 Cọc: {shown} tháng")
        has = True

    if p.get("min_lease_months") is not None:
        value = p["min_lease_months"]
        shown = int(value) if float(value).is_integer() else value
        lines.append(f"📆 Thuê tối thiểu: {shown} tháng")
        has = True

    if p.get("area_m2"):
        lines.append(f"📐 Diện tích: {p['area_m2']:g}m²")
        has = True

    bb = []
    if br is not None and br != 0.0:
        bb.append(f"🛏️ Phòng ngủ: {int(br)}")
    if p.get("bathrooms"):
        bb.append(f"🛁 Phòng tắm: {int(p['bathrooms'])}")
    if bb:
        lines.append(" | ".join(bb))
        has = True

    if p.get("furnishing"):
        lines.append(f"🛋️ Nội thất: "
                     f"{_FURN_SHORT.get(p['furnishing'], p['furnishing'])}")
        has = True

    # tgweb 19/11: the label lives here (not in intake's wrapper) so the
    # card after a price edit (feat_listings) also says "Thú cưng".
    if p.get("pet_friendly") is True:
        lines.append("🐾 Thú cưng: Cho phép")
        has = True
    elif p.get("pet_friendly") is False:
        lines.append("🐾 Thú cưng: Không cho phép")
        has = True

    if p.get("primary_phone"):
        lines.append(f"📱 SĐT: {p['primary_phone']}{phone_note}")
        has = True

    if p.get("telegram_username"):
        lines.append(f"✈️ Telegram: @{p['telegram_username']}")
        has = True

    av = p.get("availability_note")
    if av:
        line = f"📅 Tình trạng: {'Còn trống' if av == 'available' else av}"
        lines.append(_re.sub(r"^📅 Tình trạng: from\s+", "📅 Trống từ ", line))
        has = True

    if photos:
        lines.append(f"📸 Ảnh: {photos} ảnh")
        has = True

    hl = p.get("highlights") or []
    if hl:
        lines.append("✨ Điểm nổi bật:")
        for h in hl:
            lines.append(f"• {h}")
        has = True

    from db.listing_rules import auto_amenities_notice   # PARSEA: same sentence on bot and web
    amen_note = auto_amenities_notice(p)
    if amen_note and has:
        lines += ["", amen_note]

    if not has:
        return ("Em chưa bóc được thông tin gì từ tin này 😅 "
                f"{pn} gửi thêm giúp em nhé? (giá, số phòng ngủ, địa chỉ...)",
                None)
    if hl_stage:
        lines += ["",
                  f"✨ {pn.capitalize()} có muốn thêm điểm nào để thu hút khách không?",
                  '(vd: "view siêu đẹp", "chủ dễ tính", "khu yên tĩnh")',
                  "Gõ thêm hoặc bấm nút bên dưới nhé 👇"]
        rows = [
            [InlineKeyboardButton("➡️ Bỏ qua, tiếp tục",
                                  callback_data=f"cfm:hl_done:{l['id']}")],
        ]
        if guessed & {"district", "ward"}:
            rows.insert(1, [InlineKeyboardButton("📍 Đổi khu vực",
                                                 callback_data=f"cfm:area:{l['id']}")])
        kb = InlineKeyboardMarkup(rows[:6])
    else:
        if p.get("price_vnd"):
            if no_district:
                lines += ["", f"Căn này ở quận nào ạ? {pn.capitalize()} gõ giúp em (VD: Sơn Trà), "
                              "hoặc bấm lưu rồi bổ sung sau."]
            else:
                lines += ["", f"Đúng hết chưa {pn}? Chỗ nào chưa đúng {pn} gõ lại luôn (vd: 2PN, giá 13tr)."]
        else:
            # Q-A2: the missing price is asked as its own question on the card.
            lines += ["", f"Giá thuê bao nhiêu một tháng ạ? {pn.capitalize()} gõ giá giúp em (VD: 13tr), "
                          "hoặc bấm lưu rồi bổ sung sau."]
        rows = [
            [InlineKeyboardButton("✅ Đúng rồi, lưu tin",
                                  callback_data=f"cfm:save:{l['id']}")],
            [InlineKeyboardButton("✨ Thêm điểm nổi bật",
                                  callback_data=f"cfm:add_hl:{l['id']}")],
            # APPLINK2 (Khanh 29/11): the form opens straight from the card (was Sửa > picker > app, 2 taps).
            [InlineKeyboardButton("✏️ Sửa",
                                  callback_data=f"cfm:edit:{l['id']}"),
             InlineKeyboardButton("📱 Sửa trong app",
                                  web_app=WebAppInfo(url=webapp_url(f"/listings/{l['id']}/edit")))],
        ]
        if guessed & {"district", "ward"}:
            rows.insert(1, [InlineKeyboardButton("📍 Đổi khu vực",
                                                 callback_data=f"cfm:area:{l['id']}")])
        kb = InlineKeyboardMarkup(rows[:6])
    return f"\n".join(lines), kb


# MENUGATE (Khanh 29/11): a menu/lookup command typed by someone who never did /start must not create an
# empty brokers row; it runs the /start newcomer path instead (row + greeting + Anh/Chi question).
# bot.py registers its cmd_start here (feature modules never import bot).
_new_user_start = None


def set_new_user_start(fn):
    global _new_user_start
    _new_user_start = fn


async def start_if_new(update, ctx) -> bool:
    """True when the sender has no broker row: /start was run for them and the caller must stop."""
    uid = update.effective_user.id
    if db.get_broker(uid) is not None:
        return False
    if _new_user_start is None:
        return False
    try:
        ctx.args = []  # "/menu x" must not be read as a /start parameter (photos_..., ref_...)
    except Exception:
        pass
    await _new_user_start(update, ctx)
    return True
