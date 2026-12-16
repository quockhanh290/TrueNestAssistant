"""Shared listing-creation policy used by the bot and mini app."""
import collections
import datetime as _dt
import functools
import hashlib
import json
import re
import threading
from contextlib import closing
from core import config
import db
from db import vntime
from db.gate import feature_refusal, usable_listing
from listings.listing_codes import pet_friendly_from_policy, pet_policy
from db.post_build import build_post_for_listing
from db.brokers import broker_pronoun, with_pronoun as _address_text
import db.money as money


def status_group_counts(status_counts):
    """Roll raw listing statuses into the groups used by search_listings."""
    counts = status_counts or {}
    return {
        "active": sum(counts.get(status, 0) for status in AVAILABLE_LISTING_STATUSES),
        "waiting": sum(counts.get(status, 0) for status in WAITING_LISTING_STATUSES),
        "inactive": sum(counts.get(status, 0) for status in
                        ("rented", "negotiating", "deposited")),
        "rented": counts.get("rented", 0),
    }


def listing_summary_fields(row, *, photo_token=None, viewer_id=None):
    """Fields shared by API listing summaries and bot/web send inventory."""
    from listings.listing_labels import fields as listing_labels
    from media.listing_photos import list_entries, web_url
    from media import photo_store
    from media import photos

    parsed = row.get("parsed") or {}
    entries = []
    for entry in list_entries(row):
        url = web_url(entry)
        temporary = False
        if (not url and photo_token and viewer_id == row.get("broker_id")
                and entry.get("telegram_file_id")):
            url = photo_store.broker_photo_url(
                row["id"], entry["id"], viewer_id, photo_token)
            temporary = bool(url)
        entries.append({"id": entry["id"], "web_url": url,
                        "thumbnail": (url if temporary else
                                      photos.thumb_url(url) if url else None)})
    labels = listing_labels(parsed, row.get("status"))
    return {
        "bathrooms": parsed.get("bathrooms"),
        "area_m2": parsed.get("area_m2"),
        "status": row.get("status"),
        "availability": labels["availability"],
        "street": parsed.get("street"),
        # BWFIX3 (Khanh 28/11, phương án B): dòng đầu của căn ở mọi màn v3 = tên tòa nếu có, không thì đường.
        "building_name": parsed.get("building_name"),
        "ward": parsed.get("ward"),
        "photos": entries,
    }


def listing_matches_summary_filters(row, *, q=None, min_price=None,
                                    max_price=None, min_score=None,
                                    furnishing=None, pet_friendly=None,
                                    min_area=None):
    """Apply list filters that are not handled by search_listings SQL."""
    from core import schema as master_schema

    parsed = master_schema.normalize_parsed(row.get("parsed") or {})
    price = parsed.get("price_vnd")
    if min_price and (not price or price < min_price):
        return False
    if max_price and (not price or price > max_price):
        return False
    if min_score and listing_quality(row) < min_score:
        return False
    if furnishing and parsed.get("furnishing") != furnishing:
        return False
    if pet_friendly is not None:
        policy = listing_pet_policy(parsed)
        if pet_friendly != (policy in ("allowed", "small_only")):
            return False
        if policy not in ("allowed", "small_only", "not_allowed"):
            return False
    area = parsed.get("area_m2")
    if min_area and (not area or area < min_area):
        return False
    if q:
        searchable = " ".join(str(parsed.get(key) or "") for key in
                              ("building_name", "street", "district"))
        if q.lower() not in (listing_display_name(parsed) + " " + searchable).lower():
            return False
    return True


def listing_activity(broker_id, listing_id, path=None):
    """Count sends, page views and non-cancelled viewings for one owned listing."""
    empty = {"sent_count": 0, "page_views": 0, "viewing_count": 0}
    with closing(db.connect(path)) as conn:
        owned = conn.execute(
            "SELECT 1 FROM tg_listings WHERE id=? AND broker_id=?",
            (listing_id, broker_id)).fetchone()
        if not owned:
            return empty
        pages = conn.execute(
            "SELECT listing_ids, view_count FROM share_pages WHERE broker_id=?"
            " AND (prepared_at IS NULL OR sent_confirmed_at IS NOT NULL)",
            (broker_id,)).fetchall()
        viewings = conn.execute(
            "SELECT listing_id, listing_ids FROM viewings "
            "WHERE broker_id=? AND status != 'cancelled'", (broker_id,)).fetchall()

    sent_count = page_views = 0
    for page in pages:
        try:
            ids = json.loads(page["listing_ids"] or "[]")
        except (TypeError, ValueError):
            ids = []
        if str(listing_id) in {str(value) for value in ids}:
            sent_count += 1
            page_views += int(page["view_count"] or 0)
    viewing_count = 0
    for viewing in viewings:
        try:
            ids = json.loads(viewing["listing_ids"] or "[]")
        except (TypeError, ValueError):
            ids = []
        if (str(viewing["listing_id"]) == str(listing_id)
                or str(listing_id) in {str(value) for value in ids}):
            viewing_count += 1
    return {"sent_count": sent_count, "page_views": page_views,
            "viewing_count": viewing_count}


def listing_display_name(parsed):
    """Return the canonical broker-facing name for a listing."""
    parsed = parsed if isinstance(parsed, dict) else {}

    def clean(field):
        value = parsed.get(field)
        return str(value).strip() if value is not None else ""

    property_type = clean("property_type").lower()
    try:
        bedroom_number = float(parsed.get("bedrooms"))
    except (TypeError, ValueError):
        bedroom_number = None

    if property_type == "studio" or bedroom_number == 0:
        kind = "Studio"
    elif property_type == "room":
        kind = "Phòng"
    elif property_type == "commercial":
        kind = "Mặt bằng"
    else:
        room_count = None
        if bedroom_number is not None:
            room_count = (str(int(bedroom_number)) if bedroom_number.is_integer()
                          else f"{bedroom_number:g}")
        if property_type == "house":
            kind = "Nhà" + (f" {room_count}PN" if room_count else "")
        elif property_type == "villa":
            kind = "Villa" + (f" {room_count}PN" if room_count else "")
        elif property_type == "apartment":
            kind = f"{room_count}PN" if room_count else "Căn hộ"
        else:
            kind = f"{room_count}PN" if room_count else ""

    building = clean("building_name")
    street = re.sub(r"^đường\s+", "", clean("street"), flags=re.IGNORECASE)
    district = clean("district")
    ward = clean("ward")
    if building:
        place = building
    elif street:
        place = f"{street}, {district}" if district else street
    else:
        place = district or ward

    if kind and place:
        return f"{kind} · {place}"
    return kind or place or "Căn chưa đủ thông tin"


def picker_labels(listings):
    """Build minimally disambiguated labels for listing picker rows."""
    rows = list(listings or [])
    labels = {row["id"]: listing_display_name(row.get("parsed") or {})
              for row in rows}

    def duplicate_ids():
        groups = {}
        for row in rows:
            groups.setdefault(labels[row["id"]], []).append(row["id"])
        return {listing_id for ids in groups.values() if len(ids) > 1
                for listing_id in ids}

    duplicate = duplicate_ids()
    for row in rows:
        if row["id"] in duplicate:
            from core.utils import fmt_price
            price = (row.get("parsed") or {}).get("price_vnd")
            labels[row["id"]] += f" · {fmt_price(price)}"
    duplicate = duplicate_ids()
    for row in rows:
        if row["id"] in duplicate:
            area = (row.get("parsed") or {}).get("area_m2")
            try:
                area_text = f"{float(area):g}"
            except (TypeError, ValueError):
                area_text = "?"
            labels[row["id"]] += f" · {area_text} m²"
    duplicate = duplicate_ids()
    for row in rows:
        if row["id"] in duplicate:
            created_at = row.get("created_at") or 0
            labels[row["id"]] += f" · đăng {vntime.fmt(created_at, '%d/%m')}"
    return labels


def picker_card_titles(listings):
    """Return web-card titles without changing the established picker label.

    The posted date is useful only for rows that remain indistinguishable by
    display name, price and area.  Bot callers continue to use picker_labels.
    """
    rows = list(listings or [])
    groups = {}
    for row in rows:
        parsed = row.get("parsed") or {}
        key = (listing_display_name(parsed), parsed.get("price_vnd"),
               parsed.get("area_m2"))
        groups.setdefault(key, []).append(row)
    out = {}
    for key, same in groups.items():
        duplicate = len(same) > 1
        for row in same:
            out[row["id"]] = {
                "title_plain": key[0],
                "title_hint": (f"đăng {vntime.fmt(row.get('created_at') or 0, '%d/%m')}"
                               if duplicate else ""),
            }
    return out


def listing_area_notice(fields, broker_id):
    """Clean an outside listing area and return the shared broker notice."""
    clean = dict(fields or {})
    from . import client_rules
    place = client_rules.outside_area_place(clean)
    if not place:
        return clean, None
    clean.pop("ward", None)
    clean.pop("district", None)
    shared = client_rules.area_outside_text(place, broker_id=broker_id)
    head = shared.split(";", 1)[0]
    return clean, head + "; em lưu căn không lọc khu vực nhé."


def guessed_area_fields(confidence):
    """Return area fields filled with low-confidence evidence."""
    confidence = confidence or {}
    return [field for field in ("district", "ward")
            if confidence.get(field) == "low"]


# A post is useful while a listing is being prepared, offered, or needs a
# broker's confirmation.  Both the Telegram picker and web post endpoints
# deliberately use this one set.
POST_TARGET_STATUSES = ("draft", "pending_info", "submitted", "uncertain")
POST_LANGUAGES = ("vi", "en", "ko", "zh", "ru")


def price_answer_is_new_post(text):
    """Whether text is a pasted listing rather than an amount answer."""
    if money.looks_like_amount(text):
        return False
    from intake import parser as listing_parser
    fields = listing_parser.stated_fields(listing_parser.parse_listing(str(text)))
    post_fields = {"bedrooms", "area_m2", "primary_phone", "district",
                   "street", "building_name"}
    found = len(post_fields.intersection(fields))
    # "Nhà N tầng" used to count as a post field only through the junk building "Nhà N"
    # (FIXPACK c3 removed it); a house with a floor count is still a pasted listing.
    if listing_parser._FLOOR_COUNT_HOUSE.search(str(text)):
        found += 1
    return found >= 2


def post_is_full_post(text):
    """Whether text is a complete post rather than a short field correction."""
    clean = str(text or "").strip()
    return ((len(clean) >= 40 and price_answer_is_new_post(clean))
            or len(clean) >= 120)


_RENT_OPENING = re.compile(r"^\W*(?:can\s+|dang\s+)?cho\s+thue(?![a-z])|^\W*for\s+rent(?![a-z])")


def pending_card_new_post(text):
    """While a summary card waits for 'save', a text that is shaped like a rental post (opens with
    'cho thuê', has a price and at least one fact about the home) is a new post even when it is shorter
    than a full post (SEC-R20 after Telegram Web 20/11: 97 chars 'Cho thuê nhà nguyên căn kiệt ô tô Ngô Thì Sỹ,
    3PN 3WC / Giá 12tr/th' was merged into the card as a correction). Short corrections ('giá 8tr nha',
    '3PN 3WC', 'đường Ngô Thì Sỹ') do not open with 'cho thuê' and stay corrections."""
    from intake import parser as listing_parser
    from .post_lang import fold_place_name
    clean = str(text or "").strip()
    if len(clean) < 20 or not _RENT_OPENING.search(fold_place_name(clean).lower()):
        return False
    fields = listing_parser.stated_fields(listing_parser.parse_listing(clean))
    facts = {"bedrooms", "area_m2", "district", "ward", "street", "building_name"}
    return bool(fields.get("price_vnd")) and bool(facts.intersection(k for k, v in fields.items() if v))


def _place_key(value):
    from .post_lang import fold_place_name
    folded = fold_place_name(str(value or "")).lower()
    folded = re.sub(r"^\W*(?:duong|d\.|kiet|hem)\s+", "", folded)
    return " ".join(re.findall(r"[a-z0-9]+", folded))


def photo_first_text_is_post(text, card=None):
    """FIX5b (TEST7 29/11, Khanh's FIX5 rule): the text a broker sends within 5 minutes AFTER a photo without text is
    the post of that photo when it is a listing text with a price and a street or building, and it does not name the
    same street/building as the summary card on screen (a different place = another home, never a price edit of the
    card).  A full post always is.  Text that names no place ('giá 8tr', '3PN 3WC'), or the card's own place, stays a
    correction of the card as before (SEC-R20 20/11).  ``card`` is the waiting listing row or None."""
    from intake import parser as listing_parser
    clean = str(text or "").strip()
    if not clean:
        return False
    kind, _ = listing_parser.intake_verdict(clean, photo_context=True)
    if kind != "listing":
        return False
    if post_is_full_post(clean):
        return True
    fields = listing_parser.stated_fields(listing_parser.parse_listing(clean))
    places = {k: _place_key(fields.get(k)) for k in ("street", "building_name") if fields.get(k)}
    places = {k: v for k, v in places.items() if v}
    if not (fields.get("price_vnd") and places):
        return False
    if not card:
        return True
    parsed = card.get("parsed") if isinstance(card.get("parsed"), dict) else {}
    card_fields = {k: parsed.get(k) for k in ("street", "building_name") if parsed.get(k)}
    if not card_fields:
        card_fields = {k: v for k, v in (listing_parser.parse_listing(card.get("raw_text") or "").get("fields")
                                         or {}).items() if k in ("street", "building_name") and v}
    card_places = {k: _place_key(v) for k, v in card_fields.items() if _place_key(v)}
    shared = set(places) & set(card_places)
    return bool(shared) and any(places[k] != card_places[k] for k in shared)


def price_step_new_post(text):
    """A text typed at a price question (intake or edit) is a new post only when it is a
    full post AND the intake verdict is not plain junk (sale posts and renter requests
    still go the new-post way and get their usual refusal); long junk keeps the
    re-ask path (BF2 Q5: not_rental from 120 chars while a listing waits is no strike)."""
    from intake import parser as listing_parser
    if not post_is_full_post(text):
        return False
    kind, reason = listing_parser.intake_verdict(text)
    return kind != "not_rental" or reason == listing_parser.SALE_REASON


def search_step_applies(text, kind):
    """Whether natural-language search owns this text before intake."""
    from intake import parser as listing_parser
    clean = str(text or "").strip()
    return (listing_parser.looks_like_query(clean)
            and not post_is_full_post(clean)
            and (kind != "listing" or len(clean) < 40))


_RENT_UNIT = r"(?:tr|trieu|mil{1,2}ions?|mil|mln)(?![a-z])"
_RENT_NUM = r"\d{1,3}(?:[.,]\d{1,3})?"
_RENT_FULL = r"\d{1,3}(?:[.,]\d{3}){2}"
_RENT_BADGE = re.compile(r"₫\s*[\d.,]+(?:\s*-\s*\d+)?")
_RENT_RANGES = (re.compile(rf"(?<![\d.,]){_RENT_NUM}\s*(?:{_RENT_UNIT})?\s*(?:-|–|—|~|den|to)\s*{_RENT_NUM}\s*{_RENT_UNIT}"),
                re.compile(rf"(?<![\d.,]){_RENT_FULL}\s*(?:vnd|d|dong)?\s*(?:-|–|—|~|den|to)\s*{_RENT_FULL}"))
_RENT_PAIR = re.compile(rf"(?<![\d.,])({_RENT_NUM})\s*(?:&|va|and|/)\s*({_RENT_NUM})\s*{_RENT_UNIT}")
_RENT_AMT = re.compile(
    rf"(?<![\d.,])({_RENT_NUM})\s*tr(\d{{1,3}})(?![\d])"
    rf"|(?<![\d.,])({_RENT_FULL})(?![\d.,])"
    rf"|(?<![\d.,])({_RENT_NUM})\s*{_RENT_UNIT}"
    rf"|(?<![\d.,])({_RENT_NUM})\s*m(?![a-z0-9²])(?=\s*(?:/\s*(?:month|mo|thang)|vnd))")
_RENT_SKIP_BEFORE = re.compile(
    r"(?:\b(?:coc|deposit)\b[^\n]{0,14}|\b(?:dien|nuoc(?!\s+ngoai)|electric|water|phi|fee|quan\s+ly|management|cu|old|giam|discount|sale|"
    r"internet|wifi|tiet\s+kiem|save|chi\s+phi|doanh\s+thu|dong\s+tien|hon|revenue|income)\b[^\n\d]{0,14})$")
_RENT_LIST_M = re.compile(r"(?:studio|\d\s*(?:br|pn)|phong|room|small|medium|large)\s*[:\-]?\s*(\d{1,3}(?:[.,]\d)?)\s*m(?![a-z0-9²])")
_RENT_SKIP_AFTER = re.compile(r"\s*(?:coc|deposit|dien|nuoc|phi|/\s*(?:nguoi|person|m2|m²|ngay|day|night|dem|kwh|so|khoi|m3))")


def _rent_to_millions(match):
    if match.group(1):
        return float(match.group(1).replace(",", ".")) + float("0." + match.group(2))
    if match.group(3):
        return float(re.sub(r"[.,]", "", match.group(3))) / 1e6
    return float((match.group(4) or match.group(5)).replace(",", "."))


def _rent_hits(text):
    """Every monthly rent read from the text as (millions, segment), in order.

    The segment is the text between two field breaks around the amount, used by
    several_prices_kind to see what each price is attached to."""
    from intake import parser as listing_parser
    folded = listing_parser._strip_accents(
        listing_parser._norm(listing_parser._ascii_digits(str(text or ""))))
    folded = _RENT_BADGE.sub(" ", re.sub(r"#\S+", " ", folded))
    hits = []
    for match in _RENT_PAIR.finditer(folded):
        seg = _price_segment(folded, match.start(), match.end())
        hits.append((float(match.group(1).replace(",", ".")), seg))
        hits.append((float(match.group(2).replace(",", ".")), seg))
    for match in _RENT_LIST_M.finditer(folded):
        hits.append((float(match.group(1).replace(",", ".")),
                     _price_segment(folded, match.start(), match.end())))
    folded = _RENT_PAIR.sub(" ", folded)
    for pattern in _RENT_RANGES:
        folded = pattern.sub(" ", folded)
    for match in _RENT_AMT.finditer(folded):
        if (not _RENT_SKIP_BEFORE.search(folded[max(0, match.start() - 26):match.start()])
                and not _RENT_SKIP_AFTER.match(folded[match.end():match.end() + 14])):
            hits.append((_rent_to_millions(match),
                         _price_segment(folded, match.start(), match.end())))
    return hits


_FIELD_BREAK = re.compile("[\n•▪‣◦|]|[\U00010000-\U0010ffff]|[☀-➿]")


def _price_segment(folded, start, end):
    low = max(0, start - 160)
    left = low
    for brk in _FIELD_BREAK.finditer(folded, low, start):
        left = brk.end()
    brk = _FIELD_BREAK.search(folded, end, end + 160)
    right = brk.start() if brk else min(len(folded), end + 160)
    return re.sub(r"[*_]", "", folded[left:right])


def rent_amounts(text):
    """Distinct monthly rents in millions, in order of first appearance."""
    out = []
    for value, _seg in _rent_hits(text):
        if 1.5 <= value <= 300 and value not in out:
            out.append(value)
    return out


def has_several_prices(text):
    return len(rent_amounts(text)) >= 2


_MONEY_U = r"(?:vnd|vnđ|d|dong|tr|trieu|million|mil|m|k)"
_KIND_NIGHT = re.compile(
    rf"\d\s*{_MONEY_U}?\s*(?:/\s*|per\s+|a\s+)(?:night|day)\b"
    rf"|\b(?:nightly|daily)\b[^\n\d]{{0,25}}\d[\d.,]*\s*(?:{_MONEY_U}|\$)"
    r"|theo\s+(?:ngay|dem)\b|/\s*dem\b|gia\s+(?:ngay|dem)\b")
_KIND_NATIONALITY = re.compile(
    r"nuoc\s*ngoai|\bkhach\s*nn\b|\bnguoi\s*nn\b|expat|foreign"
    r"|\b(?:chinese|korean|russian|japanese|western|vietnamese)\b"
    r"|\b(?:khach|nguoi)\s*viet\b|\blocals?\b|nguoi\s*dia\s*phuong")
_KIND_TERM = re.compile(
    r"ngan\s*han|dai\s*han|short[\s-]*term|long[\s-]*term|hop\s*dong|\bcontract\b|\blease\b|\bterms?\b"
    r"|\d\s*(?:thang|months?|nam|years?)\b|\b(?:over|longer|tren)\s*\d|(?:1|one)[\s-]*year")
_KIND_TERM_NOISE = re.compile(r"(?:coc|deposit|thanh\s*toan|payment|pay)\b[^.;\n|]{0,25}")
_KIND_UNIT = re.compile(
    r"\bp\s?\d{3}\b|\bunit\s*\w{1,3}\b|\broom\s*\d+\b|\bphong\s*\d+\b"
    r"|\btang\s*\d|\btang\s+(?:tret|lung|tum|mai)\b|\d(?:st|nd|rd|th)\s*floor|\bfloor\s*\d"
    r"|gac\s*lung|mezzanine"
    r"|\bcan\s+(?:mat\s*tien|phia\s*sau|phia\s*truoc|sau|truoc|goc|p?\d+\w*)|\b(?:rear|front|back)\b"
    r"|\b(?:studio|[1-9]\s*(?:br|pn|bed(?:room)?s?|phong\s*ngu))\b")


def several_prices_kind(text):
    """Why a post carries several rents: gia_dem, quoc_tich, ky_han, nhieu_can or khong_ro.

    "" when the post has no several-price warning.  Signals must sit in the same
    field/line as one of the prices, so words elsewhere in the post do not count."""
    if not has_several_prices(text):
        return ""
    from intake import parser as listing_parser
    folded = listing_parser._strip_accents(listing_parser._norm(
        listing_parser._ascii_digits(str(text or "")))).replace("*", "")
    if _KIND_NIGHT.search(folded):
        return "gia_dem"
    segments = [seg for value, seg in _rent_hits(text) if 1.5 <= value <= 300]
    if any(_KIND_NATIONALITY.search(seg) for seg in segments):
        return "quoc_tich"
    if any(_KIND_TERM.search(_KIND_TERM_NOISE.sub(" ", seg)) for seg in segments):
        return "ky_han"
    signals = [m.group(0).strip() for seg in segments if (m := _KIND_UNIT.search(seg))]
    if len(signals) >= 2 and len(set(signals)) >= 2:
        return "nhieu_can"
    return "khong_ro"


SEVERAL_PRICES_NOTICE = {
    "nhieu_can": ("Em đọc bài này có nhiều giá vì có vẻ gồm nhiều căn. Em lưu thành MỘT tin; "
                  "kiểm tra giúp em giá đã lưu là của căn này nhé, căn khác nên đăng riêng từng căn."),
    "ky_han": ("Em đọc bài này là một tin nhưng có nhiều giá, giá khác nhau theo kỳ hạn thuê; "
               "kiểm tra giúp em giá đã lưu là của kỳ hạn nào nhé."),
    "quoc_tich": ("Em đọc bài này là một tin nhưng có nhiều giá, giá khác nhau giữa khách Việt "
                  "và khách nước ngoài (quốc tịch); kiểm tra lại giá đã lưu giúp em nhé."),
    "gia_dem": ("Em đọc bài này là một tin nhưng có nhiều giá, trong đó có giá theo đêm/theo ngày; "
                "giá lưu phải là giá thuê theo tháng, kiểm tra lại giúp em nhé."),
    "khong_ro": ("Em đọc bài này là một tin nhưng có nhiều giá. Các giá này khác nhau theo kỳ hạn, "
                 "theo loại căn hay theo quốc tịch khách ạ? Kiểm tra lại giá giúp em nhé."),
}


def several_prices_notice(text):
    """Return the shared warning for a post with several advertised rents."""
    return SEVERAL_PRICES_NOTICE.get(several_prices_kind(text), "")


_TABLE_ROW = re.compile(
    r"(studio|\b[1-9]\s*(?:br|pn|bed(?:room)?s?|phong\s*ngu))\s*[:\-–]?\s*[<>≤≥]?\s*"
    r"(?:(?:under|below|up\s*to|duoi|tren|from|over)\s*)?"
    r"\d{1,3}(?:[.,]\d)?\s*(?:[-–—~]\s*\d{1,3}(?:[.,]\d)?\s*)?(?:m|tr|trieu|million|mil)\b")


def price_table_question(text):
    """Question to ask when a per-type price table left the rent empty, else ""."""
    from intake import parser as listing_parser
    if listing_parser.parse_price(text)[0]:
        return ""
    folded = listing_parser._strip_accents(
        listing_parser._ascii_digits(str(text or "")).lower())
    types = []
    for match in _TABLE_ROW.finditer(folded):
        word = match.group(1)
        label = "Studio" if word == "studio" else re.sub(r"\D", "", word) + "PN"
        if label not in types:
            types.append(label)
    if len(types) < 2:
        return ""
    return (f"Bài có bảng giá theo loại căn ({', '.join(types)}), em không lấy bảng đó làm giá căn này. "
            "Giá thuê một tháng của căn này là bao nhiêu ạ?")


def price_read_warning(text):
    """Bot-side line(s) about a price the parser could not take at face value."""
    return "\n".join(x for x in (several_prices_notice(text), price_table_question(text)) if x)


POST_ERROR_TEXT = {
    "not_found": "Tin này không còn nữa.",
    "empty": "{pn} gửi nội dung bài đăng cho em nhé.",
    "bad_lang": "Ngôn ngữ bài đăng không hợp lệ.",
    "generation_failed": "Không sinh được bài đăng (thiếu thông tin).",
}
REFRESH_VELOCITY_WARNING = (
    "Cập nhật mà không kiểm tra thực tế, nếu bị phát hiện sẽ bị trừ điểm uy tín.")

STATUS_REFUSAL_TEXT = {
    "bad_transition": "Không thể chuyển tin sang trạng thái này.",
    "missing_info": "Tin còn thiếu thông tin bắt buộc, {pn} bổ sung giúp em nhé.",
    "debt_overdue": "Em chưa đăng lại tin này được: {pn} còn phí quá {n} ngày chưa thanh toán. Thanh toán xong, em đăng tiếp.",
}


def listing_status_refusal_text(kind, broker_id=None):
    """Vietnamese refusal text for a listing status change, if applicable."""
    text = STATUS_REFUSAL_TEXT.get(kind)
    pn = broker_pronoun(broker_id)
    if not text:
        return text
    from db.deals import debt_grace_days
    return text.format(pn=pn, n=debt_grace_days())


# These are publication requirements, not merely questions the Telegram
# intake happens to ask.  Both write paths consume this one definition.
REQUIRED_LISTING_FIELDS = (
    "price_vnd", "primary_phone", "district", "photos", "bedrooms",
    "bathrooms", "property_type", "furnishing", "available_from",
    "min_lease_months", "deposit_months", "pet_policy",
)

LISTING_FIELD_LABELS_VI = {
    "price_vnd": "Giá thuê", "primary_phone": "Số điện thoại",
    "district": "Quận/khu vực", "photos": "Ảnh",
    "bedrooms": "Số phòng ngủ", "bathrooms": "Số phòng tắm",
    "area_m2": "Diện tích", "floor_number": "Số tầng",
    "house_floors": "Số tầng của nhà",
    "min_lease_months": "Thời hạn thuê tối thiểu",
    "deposit_months": "Tiền cọc", "management_fee": "Phí quản lý",
    "property_type": "Loại hình", "furnishing": "Nội thất",
    "pet_policy": "Chính sách thú cưng",
    "balcony_direction": "Hướng ban công", "available_from": "Ngày trống",
    "electricity_price": "Giá điện", "water_price": "Giá nước",
    "ward": "Phường/xã", "street": "Đường", "building_name": "Tên tòa nhà",
    "location": "Địa chỉ", "amenities": "Tiện ích",
    "highlights": "Điểm nổi bật",
    # DUPUPDATE2 L4: the change list shows every field the update may fill, so these need a name too
    "electricity_unit": "Đơn vị giá điện", "water_unit": "Đơn vị giá nước",
    "lease_type": "Loại hợp đồng", "description": "Mô tả",
}


def listing_field_label(field):
    """Return the one broker-facing Vietnamese label for a listing field."""
    return LISTING_FIELD_LABELS_VI.get(field, str(field))


# DUPUPDATE2 L4b: the broker-facing words for coded values, the same as the mini app's VALUE table
# (webapp/static/v2/pages-canxem.js; tests/acceptance/dupupdate2_l4b/test_l4b_labels.py keeps them equal).
LISTING_VALUE_LABELS_VI = {
    "furnishing": {"full": "Đầy đủ", "basic": "Cơ bản", "partial": "Cơ bản", "none": "Không nội thất",
                   "empty": "Không nội thất"},
    "pet_policy": {"allowed": "Cho nuôi", "not_allowed": "Không nuôi", "negotiable": "Thương lượng",
                   "small_only": "Thú nhỏ", "ask": "Hỏi chủ"},
    "property_type": {"apartment": "Căn hộ", "house": "Nhà nguyên căn", "studio": "Studio",
                      "villa": "Villa", "room": "Phòng"},
    "electricity_unit": {"per_kwh": "Theo số điện", "state_price": "Giá nhà nước",
                         "per_person": "đ/người/tháng", "included": "Đã gồm"},
    "water_unit": {"per_m3": "Theo khối", "per_kwh": "Theo số nước", "state_price": "Giá nhà nước",
                   "per_person": "đ/người/tháng", "included": "Đã gồm"},
}


def listing_value_label(field, value):
    """The Vietnamese words for a coded value ("state_price" -> "Giá nhà nước"); other values as is."""
    return LISTING_VALUE_LABELS_VI.get(field, {}).get(value, value) if isinstance(value, str) else value


def has_exactly_one_required_missing(fields):
    """Whether the L2 single-question intake rule applies."""
    return len(list(fields or [])) == 1


def price_asked_first(fields):
    """Q-A2 (Khanh 11/11): when the price is missing together with other required
    fields, the price is asked alone first and the other fields follow afterwards.
    Returns the list of fields to ask now (just the price) or None when no split applies."""
    fields = list(fields or [])
    if "price_vnd" in fields and len(fields) > 1:
        return ["price_vnd"]
    return None


def draft_label(listing):
    """BWFIX3 (Khanh 28/11): one rule for the draft label in the app list and the bot list.

    None for a listing that is not waiting (draft / pending_info); "Bổ sung" while a required field is
    missing; "Chưa đăng" when every required field is there but the listing is not published yet."""
    if (listing or {}).get("status") not in WAITING_LISTING_STATUSES:
        return None
    return "Bổ sung" if critical_missing_fields(listing, allow_legacy_pet_friendly=True) else "Chưa đăng"


def missing_required_fields(listing, *, allow_legacy_pet_friendly=False):
    """Return required listing fields missing from a legacy row, in order."""
    return [{"field": field,
             "label": listing_error_text(field, "required").split(" là thông tin")[0]}
            for field in critical_missing_fields(
                listing, allow_legacy_pet_friendly=allow_legacy_pet_friendly)]


def listing_recommended(listing):
    """MISSFIX 08/11: "Nen them" - quality rows short of full score whose field is not a missing
    required field of this very listing.  Never counted in "Thieu N"."""
    from core import schema
    listing = listing or {}
    parsed = dict(schema.normalize_parsed(listing.get("parsed") or {}))
    parsed.setdefault("status", listing.get("status"))
    required = {it["field"] for it in missing_required_fields(
        listing, allow_legacy_pet_friendly=True)}
    return [{"field": row["field"], "label": row["label"]}
            for row in schema.quality_rows(parsed, listing_photo_count(listing))
            if row["earned"] < row["max"] and row["field"] not in required]


def _legacy_pet_policy_present(parsed):
    """Whether an old stored row has the boolean pet answer projection."""
    return ("pet_policy" not in parsed or parsed.get("pet_policy") in (None, "", [])) and \
        parsed.get("pet_friendly") in (True, False)


def critical_missing_fields(listing, *, allow_legacy_pet_friendly=False):
    """Return required fields missing under the publication/save rule."""
    parsed = (listing or {}).get("parsed") or {}
    values = dict(parsed)
    if allow_legacy_pet_friendly and _legacy_pet_policy_present(parsed):
        values["pet_policy"] = parsed["pet_friendly"]
    values["photos"] = listing_photo_count(listing)
    return [field for field in REQUIRED_LISTING_FIELDS
            if (values.get(field, 0) < 1 if field == "photos"
                else field not in values or values.get(field) in (None, "", []))]


_AVAIL_MONTH = (r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
                r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?")
_AVAIL_UNIT_TAIL = (r"(?!\s*(?:phòng|phong|tầng|tang|tháng|thang|khu|căn|can|nhà|nha|bedrooms?|br|beds?|rooms?|floors?|units?|"
                    r"apartments?|buildings?)\b)")


def _valid_day_month(day, month):
    return 1 <= int(day) <= 31 and 1 <= int(month) <= 12


def stated_available_date(value):
    """Return the concrete free-from date written after an availability anchor.

    One rule for the bot, the web form and the parser (AVAILDATE).  Anchors:
    ``trống [từ] [ngày]``, ``trong từ``, ``available/vacant/free [from|on]``,
    ``move-in date`` and ``ready to move in [from|on]``.  Dates: ``dd/mm``,
    ``dd-mm`` (optional year), ``dd tháng mm [năm yyyy]`` and English
    ``1 Dec`` / ``Dec 1`` / ``1st December`` (optional year).  A date with no
    anchor (a posting date, an opening day, a clock time) is never read.
    Numeric forms are returned as ``d/m[/yyyy]``; English forms as written,
    both accepted by ``normalize_available_from``.
    """
    if value is None:
        return None
    import unicodedata
    lowered = unicodedata.normalize("NFC", str(value)).lower().replace("*", "").replace("_", "")
    folded = "".join(c for c in unicodedata.normalize("NFD", lowered)
                     if unicodedata.category(c) != "Mn").replace("đ", "d")
    numeric = r"(\d{1,2})\s*[/-]\s*(\d{1,2})(?:\s*[/-]\s*(\d{4}|\d{2}))?(?![\d/-])"
    vi_words = r"(\d{1,2})\s+(?:tháng|thang)\s+(\d{1,2})(?:\s*,?\s*(?:(?:năm|nam)\s+)?(\d{4}))?(?!\d)"
    en_date = (rf"((?:{_AVAIL_MONTH})\s+\d{{1,2}}(?:st|nd|rd|th)?(?:\s*,\s*\d{{4}})?|"
               rf"\d{{1,2}}(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{_AVAIL_MONTH})(?:\s*,?\s*\d{{4}})?)(?![a-z])")
    sep = r"\s*[:\-]?\s*"
    # Vietnamese: the accented "trống" alone, or "trong" only together with "từ".
    vi_anchor = (r"(?:\btrống(?:\s+(?:từ|tu))?|\btrong\s+(?:từ|tu))(?:\s+(?:ngày|ngay))?" + sep)
    for date_re in (numeric, vi_words):
        m = re.search(vi_anchor + date_re + _AVAIL_UNIT_TAIL, lowered)
        if m and _valid_day_month(m.group(1), m.group(2)):
            year = m.group(3)
            return f"{int(m.group(1))}/{int(m.group(2))}" + (f"/{year}" if year else "")
    en_anchor = (r"(?:\b(?:available|vacant|free)(?:\s+(?:for\s+move[- ]?in\s+)?(?:from|on|since))?"
                 r"|\bready\s+to\s+move[- ]?in(?:\s+(?:from|on))?|\bmove[- ]?in\s+date)") + sep
    for m in re.finditer(en_anchor + r"(?:" + numeric + r"|" + en_date + r")" + _AVAIL_UNIT_TAIL, folded):
        if m.group(1):
            if _valid_day_month(m.group(1), m.group(2)):
                year = m.group(3)
                return f"{int(m.group(1))}/{int(m.group(2))}" + (f"/{year}" if year else "")
        elif m.group(4):
            return m.group(4)
    return None


def occupied_until_date(value):
    """Return the stated free-from day/month in an occupied-until phrase."""
    if value is None:
        return None
    stated = stated_available_date(value)
    if stated:
        return stated
    import unicodedata
    text = str(value).strip().lower()
    text = "".join(c for c in unicodedata.normalize("NFD", text)
                   if unicodedata.category(c) != "Mn")
    text = text.replace("đ", "d")
    date = r"(\d{1,2}[/-]\d{1,2}(?:[/-]\d{2,4})?)"
    match = re.search(
        r"(?:dang\s+thue\s+(?:toi|den)|het\s+hop\s+dong|trong\s+tu)"
        r"\s+thang\s+(\d{1,2})\b", text)
    if match:
        return f"1/{match.group(1)}"
    match = re.search(
        rf"(?:dang\s+thue\s+(?:toi|den)|het\s+hop\s+dong)\s+"
        rf"(?:ngay\s+)?{date}", text)
    if match:
        return match.group(1)
    match = re.search(rf"(?:\bngay\s+)?{date}\s+het\s+hop\s+dong\b", text)
    return match.group(1) if match else None


def normalize_available_from(value, *, today=None):
    """Normalize bot/web availability input to the database's ISO date."""
    if value is None:
        return None
    occupied_date = occupied_until_date(value)
    if occupied_date:
        return normalize_available_from(occupied_date, today=today)
    text = str(value).strip().lower()
    import unicodedata
    text = "".join(c for c in unicodedata.normalize("NFD", text)
                   if unicodedata.category(c) != "Mn")
    text = text.replace("đ", "d").replace("Đ", "D")
    reference = today or vntime.today()
    if text in {"now", "today", "available", "available now", "ngay", "trống ngay", "trong ngay", "dọn vào ngay", "don vao ngay", "dọn vao ngay"}:
        return reference.isoformat()
    def six_month_cutoff(day):
        month_index = day.year * 12 + day.month - 1 - 6
        year, month_zero = divmod(month_index, 12)
        month = month_zero + 1
        import calendar
        return _dt.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))

    cutoff = six_month_cutoff(reference)
    m = __import__("re").fullmatch(r"dau thang\s+(\d{1,2})(?:/(\d{4}))?", text)
    if m:
        month = int(m.group(1))
        year = int(m.group(2) or reference.year)
        try:
            parsed = _dt.date(year, month, 1)
        except ValueError:
            return value
        if parsed < reference:
            if m.group(2) or parsed >= cutoff:
                parsed = reference
            else:
                parsed = parsed.replace(year=year + 1)
        return parsed.isoformat()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%d-%m-%y", "%d/%m", "%d-%m"):
        try:
            parsed = _dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
        if fmt in ("%d/%m", "%d-%m"):
            parsed = parsed.replace(year=reference.year)
        if parsed < reference:
            if fmt in ("%d/%m", "%d-%m") and parsed < cutoff:
                parsed = parsed.replace(year=reference.year + 1)
            else:
                parsed = reference
        return parsed.isoformat()
    months = {"jan": 1, "january": 1, "feb": 2, "february": 2,
              "mar": 3, "march": 3, "apr": 4, "april": 4,
              "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
              "aug": 8, "august": 8, "sep": 9, "sept": 9,
              "september": 9, "oct": 10, "october": 10,
              "nov": 11, "november": 11, "dec": 12, "december": 12}
    month_word = (r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|"
                  r"jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
                  r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?")
    m = re.fullmatch(
        rf"(?:from\s+)?(?:"
        rf"({month_word})(?:\s+(\d{{1,2}})(?:st|nd|rd|th)?)?"
        rf"|"
        rf"(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({month_word})"
        rf")(?:\s*,?\s*(\d{{4}}))?", text)
    if m:
        month_name = m.group(1) or m.group(4)
        day = int(m.group(2) or m.group(3) or 1)
        explicit_year = m.group(5)
        year = int(explicit_year or reference.year)
        try:
            parsed = _dt.date(year, months[month_name], day)
        except ValueError:
            return value
        if parsed < reference:
            if explicit_year or parsed >= cutoff:
                parsed = reference
            else:
                parsed = parsed.replace(year=reference.year + 1)
        return parsed.isoformat()
    return value

# These are the fields exposed by the listing edit form.  The Telegram picker
# uses the same list (with ``location`` as its friendly district/street wrapper).
EDITABLE_LISTING_FIELDS = (
    "price_vnd", "primary_phone", "landlord_phone", "description", "bedrooms", "area_m2",
    "location", "furnishing", "pet_friendly", "property_type", "bathrooms",
    "deposit_months", "available_from", "district", "ward", "street",
    "building_name", "unit_number", "house_number", "floor_number", "management_fee",
    "balcony_direction", "view", "alley_info", "house_floors", "furnished",
    "deposit", "min_lease_months", "electricity_price", "water_price",
    "private_note", "amenities", "highlights", "pet_policy", "lease_type",
    "electricity_unit", "water_unit", "foreigner_ok", "ev_policy",
)

# One cap for the listing -> matching-clients screen on every surface.
LISTING_CLIENTS_LIMIT = 20

LIST_TEXT_FIELDS = frozenset({"amenities", "highlights"})
LIST_TEXT_MAX_ITEMS = 20
LIST_TEXT_MAX_LENGTH = 40


# A listing offered to renters.  Draft/pending rows belong in the separate
# waiting-for-information filter, not under “Còn trống”.
AVAILABLE_LISTING_STATUSES = ("submitted", "uncertain", "active")
WAITING_LISTING_STATUSES = ("draft", "pending_info")

# Kept here so every entry point can describe the same pending state.
WAITING_FOR_PHOTOS_TEXT = (
    "Tin đã được lưu ở trạng thái chờ bổ sung ảnh. "
    "{pn} có thể thêm ảnh sau bằng nút ➕ Thêm ảnh trong chi tiết tin."
)


def listing_create_gate(broker_id, *, source):
    """Return a refusal payload when a broker cannot start a listing."""
    blocked, text = db.is_muted_or_banned(broker_id)
    if blocked:
        return {"kind": "banned", "limit": 0, "text_vi": text}
    if db.gate.is_unlimited(broker_id):
        return None
    tier = db.gate.effective_tier(broker_id)
    limit = db.settings.get("LISTING_RATE_PREMIUM_PER_HOUR" if tier == "premium" else "LISTING_RATE_FREE_PER_HOUR")
    if db.count_recent_listings(broker_id, hours=1) >= limit:
        return {"kind": "rate_limited", "limit": limit,
                "text_vi": f"{broker_pronoun(broker_id).capitalize()} đã gửi đủ {limit} tin trong giờ này rồi, nghỉ một chút rồi gửi tiếp nhé."}
    return None


def listing_rate_limit_attempt(broker_id, *, source, album_key=None, subject=None):
    """Apply the hourly-listing rule once and return the shared refusal text."""
    refusal = listing_create_gate(broker_id, source=source)
    if not refusal or refusal.get("kind") != "rate_limited":
        return refusal
    from .core import _now
    with closing(db.connect()) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS rate_limit_operations ("
            "broker_id INTEGER PRIMARY KEY, created_at REAL NOT NULL, "
            "album_key TEXT)"
        )
        columns = {row["name"] for row in conn.execute(
            "PRAGMA table_info(rate_limit_operations)")}
        if "album_key" not in columns:
            conn.execute("ALTER TABLE rate_limit_operations ADD COLUMN album_key TEXT")
        previous = conn.execute(
            "SELECT created_at, album_key FROM rate_limit_operations WHERE broker_id=?",
            (broker_id,)).fetchone()
        stamp = _now()
        if (album_key is not None and previous
                and previous["album_key"] is None
                and stamp - previous["created_at"] <= 10):
            conn.execute(
                "UPDATE rate_limit_operations SET created_at=?, album_key=? "
                "WHERE broker_id=?", (stamp, str(album_key), broker_id))
            conn.commit()
            refusal = dict(refusal)
            refusal["already_recorded"] = True
            return refusal
        conn.execute(
            "INSERT INTO rate_limit_operations (broker_id, created_at, album_key) "
            "VALUES (?, ?, ?) ON CONFLICT(broker_id) DO UPDATE SET "
            "created_at=excluded.created_at, album_key=excluded.album_key",
            (broker_id, stamp, str(album_key) if album_key is not None else None))
        conn.commit()
    if album_key:
        with closing(db.connect()) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS rate_limit_albums (broker_id INTEGER, album_key TEXT, created_at REAL, PRIMARY KEY (broker_id, album_key))")
            seen = conn.execute("SELECT 1 FROM rate_limit_albums WHERE broker_id=? AND album_key=?", (broker_id, str(album_key))).fetchone()
            if seen:
                refusal = dict(refusal)
                refusal["already_recorded"] = True
                return refusal
            conn.execute("INSERT INTO rate_limit_albums VALUES (?, ?, ?)", (broker_id, str(album_key), _now()))
            conn.commit()
    action = db.record_spam_violation(broker_id, "rate_limit")
    level = db.get_spam_status(broker_id).get("strikes", 0)
    p = broker_pronoun(broker_id)
    addressed = _address_text(refusal["text_vi"], broker_id)
    refusal["text_vi"] = addressed if addressed != refusal["text_vi"] else f"{p} {addressed}"
    if subject:
        if level >= 4:
            line = f"Tài khoản đã bị khóa vĩnh viễn. {subject} chưa được lưu."
        else:
            line = f"Đây là cảnh báo {min(level, 3)}/3. {subject} chưa được lưu"
        if level >= 4:
            pass
        else:
            if level == 1:
                line += f", {p} gửi lại sau nhé"
            elif level >= 2:
                line += f", {p} gửi lại sau " + ("24 giờ" if level == 3 else "1 giờ")
            line += "."
    else:
        if level == 1: tail = "Đây là cảnh báo 1/3, lần sau em sẽ tạm khóa 1 giờ."
        elif level == 2: tail = "Đây là cảnh báo 2/3, hiện bị tạm khóa 1 giờ."
        elif level == 3: tail = "Đây là cảnh báo 3/3, hiện bị tạm khóa 24 giờ."
        else: tail = "Tài khoản đã bị khóa vĩnh viễn."
        line = f"Những gì {p} đã nhập vẫn còn. {tail}"
    refusal = dict(refusal)
    refusal.update(action=action, strikes=level, line_vi=line,
                   text_vi=refusal["text_vi"] + "\n" + line)
    return refusal


def _listing_error_text_base(field, reason, suggested=None, broker_id=None):
    """One Vietnamese validation message for both listing entry points."""
    label = listing_field_label(field)
    if reason == "required":
        return f"{label} là thông tin bắt buộc. {broker_pronoun(broker_id).capitalize()} bổ sung giúp em nhé."
    if reason == "price_maybe_millions":
        if isinstance(suggested, (int, float)):
            suggested = suggested / 1_000_000
            if suggested.is_integer():
                suggested = int(suggested)
        amount = suggested if suggested is not None else "số đó"
        pn = broker_pronoun(broker_id)
        return (f"{label} chưa rõ: ý {pn} là {amount} triệu/tháng phải không? "
                f"{pn.capitalize()} nhập lại giúp em, VD: 8tr nhé.")
    if reason == "price_maybe_thousands":
        if isinstance(suggested, (int, float)):
            suggested = suggested / 1_000
            if suggested.is_integer():
                suggested = int(suggested)
        amount = suggested if suggested is not None else "số đó"
        pn = broker_pronoun(broker_id)
        return (f"{label} chưa rõ: ý {pn} là {amount} nghìn/tháng phải không? "
                f"{pn.capitalize()} nhập lại giúp em, VD: 500k nhé.")
    if field == "ward" and reason == "ward_not_in_district":
        return (f"Phường/xã này không thuộc quận đã chọn, {broker_pronoun(broker_id)} "
                "chọn lại giúp em nhé.")
    if field in LIST_TEXT_FIELDS and reason == "bad_type":
        return f"{label} phải là danh sách các mục bằng chữ. {broker_pronoun(broker_id).capitalize()} nhập lại giúp em nhé."
    if field in LIST_TEXT_FIELDS and reason == "bad_text":
        return f"Mỗi {label.lower()} dài tối đa 40 ký tự. {broker_pronoun(broker_id).capitalize()} nhập lại giúp em nhé."
    if field in LIST_TEXT_FIELDS and reason == "out_of_range":
        return f"{label} có tối đa 20 mục. {broker_pronoun(broker_id).capitalize()} nhập lại giúp em nhé."
    return f"{label} chưa hợp lệ. {broker_pronoun(broker_id).capitalize()} kiểm tra và nhập lại giúp em nhé."


def listing_error_text(field, reason, suggested=None, broker_id=None, *, broker=None):
    return _listing_error_text_base(field, reason, suggested, broker_id)


# PERF5 13/12: the score is a pure function of (parsed, status, photo count, today in Vietnam). The list page
# recomputed it for every row on every open (0.85 s of 1.3 s cold, 302 homes). In-process only, no table; the key is
# the content itself, so any edit (or a new Vietnam day) is a new key. Size-bounded.
_QUALITY_CACHE = collections.OrderedDict()
_QUALITY_CACHE_MAX = 2048
_QUALITY_CACHE_LOCK = threading.Lock()


def _quality_pair(listing):
    from core import schema
    listing = listing or {}
    parsed = dict(listing.get("parsed") or {})
    # availability() is the single rule for this row too; status lives beside
    # parsed in persisted listings, so carry it into the schema input.
    parsed.setdefault("status", listing.get("status"))
    photos = listing_photo_count(listing)
    try:
        blob = json.dumps(parsed, sort_keys=True, default=str, ensure_ascii=False)
    except (TypeError, ValueError):
        return schema.quality_score(parsed, photos)
    key = hashlib.sha1(blob.encode("utf-8")).hexdigest() + "|%s|%s" % (photos, vntime.today())
    with _QUALITY_CACHE_LOCK:
        hit = _QUALITY_CACHE.get(key)
        if hit is not None:
            _QUALITY_CACHE.move_to_end(key)
    if hit is None:
        score, missing = schema.quality_score(parsed, photos)
        hit = (score, tuple(missing))
        with _QUALITY_CACHE_LOCK:
            _QUALITY_CACHE[key] = hit
            while len(_QUALITY_CACHE) > _QUALITY_CACHE_MAX:
                _QUALITY_CACHE.popitem(last=False)
    return hit[0], list(hit[1])


def listing_quality(listing):
    """Return the one quality score shown by bot and web."""
    return _quality_pair(listing)[0]


def listing_quality_missing(listing):
    """Return the schema-ordered labels missing from the shared quality score."""
    return _quality_pair(listing)[1]


def phone_is_own(broker_id, parsed):
    """Whether the listing's post number is the broker's saved number."""
    from intake.normalize import normalize_phone
    from db.brokers import get_broker_phone
    parsed = parsed if isinstance(parsed, dict) else {}
    listing_numbers = normalize_phone(str(parsed.get("primary_phone") or ""))
    broker_numbers = normalize_phone(str(get_broker_phone(broker_id) or ""))
    return bool(listing_numbers and broker_numbers and
                listing_numbers[0] == broker_numbers[0])


def listing_pet_policy(parsed):
    """Read the canonical policy, falling back to the legacy boolean flag."""
    parsed = parsed if isinstance(parsed, dict) else {}
    policy = pet_policy(parsed.get("pet_policy"))
    if policy is not None:
        return policy
    return pet_policy(parsed.get("pet_friendly"))


def is_studio(parsed):
    """Studio means an explicit studio type or a zero-bedroom listing."""
    parsed = parsed if isinstance(parsed, dict) else {}
    if parsed.get("property_type") == "studio":
        return True
    try:
        return float(parsed.get("bedrooms")) == 0
    except (TypeError, ValueError):
        return False


def listing_photo_count(listing):
    """Count canonical photo entries through the shared photo boundary."""
    from media.listing_photos import photo_count
    return photo_count(listing or {})


# DEBTGATE: statuses from which "submitted" means the home goes back on the market (a re-publication).
RELIST_STATUSES = ("rented", "expired")


def _paid_premium(broker_id, path=None):
    """Paid, unexpired Premium only: not pilot mode, not a trial (Khanh 01/12; effective_tier would free everyone)."""
    from db import gate
    return gate.TIER_ORDER.get(gate.real_tier(broker_id, path=path), 0) >= gate.TIER_ORDER["premium"]


def pilot_exempts_debt(path=None):
    """Khanh 07/12/2026: while the trial (PILOT_MODE) is on, a broker owing a fee may still publish. Only the publish
    gate reads this; the TrueNest-client pause (FEEPAUSE) does not."""
    from db import gate
    return bool(gate.pilot_mode_status(path)["enabled"])


def debt_refusal(broker_id, path=None):
    """The publish-gate refusal for a broker with an overdue fee, or None (same shape as submit_listing's)."""
    from db.deal_source import fee_enforced
    if not fee_enforced(path):
        return None
    if pilot_exempts_debt(path):
        return None
    if _paid_premium(broker_id, path=path):
        return None
    from .deals import debt_gate_enabled
    if not debt_gate_enabled(path):          # ADMINSETTINGS: DEBTGATE_ENABLED off = publish is never held for debt
        return None
    debt = db.overdue_fees(broker_id, path=path)
    if not debt["count"]:
        return None
    return {"ok": False, "kind": "debt_overdue", "debt": debt, "submitted": False}


def change_listing_status(broker_id, listing_id, new_status, *, source,
                          path=None):
    """Apply one of the broker-facing state changes to an owned live listing."""
    listing = (usable_listing(broker_id, listing_id, path=path)
               if path is not None else usable_listing(broker_id, listing_id))
    if not listing:
        return {"ok": False, "kind": "not_found"}
    if new_status not in ("submitted", "rented", "negotiating", "deposited",
                          "uncertain", "deleted"):
        return {"ok": False, "kind": "bad_transition"}
    if listing["status"] == new_status:
        return {"ok": True, "kind": "unchanged"}
    # DEBTGATE (Khanh 01/12/2026): putting a rented/expired home back on the market is a publication too, so it
    # passes the overdue-fee gate. Drafts reach the gate through submit_listing below; live homes are not touched.
    # Gate review 01/12: ANY non-draft status -> submitted (rented, expired and the halfway negotiating/deposited/
    # uncertain, so rented -> negotiating -> submitted is no way round). Leaving "submitted" is never gated.
    if new_status == "submitted" and listing["status"] not in ("submitted", "draft", "pending_info"):
        refusal = debt_refusal(broker_id, path=path)
        if refusal:
            return refusal
    # Pending/draft publication must take the same final submit path as create.
    if new_status == "submitted" and listing["status"] in ("draft", "pending_info"):
        from listings import write_core
        result = write_core.submit_listing(broker_id, listing_id, source=source,
                                           duplicate_action="new", check_missing=True)
        if result["kind"] == "pending_info":
            return {"ok": False, "kind": "missing_info",
                    "missing_fields": result.get("missing_fields", [])}
        return {"ok": bool(result.get("ok")), "kind": result["kind"], **({"debt": result["debt"]} if result.get("debt") else {})}
    # V6 (Khanh 17/11): a draft that was marked rented and is now "available" again must not become
    # "dang trong" while required information is still missing - it goes back to draft.
    # Only a listing that still carries missing fields qualifies: an already-complete submitted listing
    # is never pushed back by rules that arrived after it was published.
    if (new_status == "submitted" and listing["status"] not in ("draft", "pending_info")
            and listing.get("missing_fields")):
        from listings import write_core
        check = write_core.submit_listing(broker_id, listing_id, source=source, check_missing=True,
                                          check_missing_only=True)
        if check.get("kind") == "pending_info":
            db.set_listing_status(listing_id, "draft", changed_by=source, path=path)
            return {"ok": False, "kind": "missing_info", "missing_fields": check.get("missing_fields", [])}
    db.set_listing_status(listing_id, new_status, changed_by=source, path=path)
    if new_status == "deleted":
        from db import listing_dupupdate
        listing_dupupdate.close_holds_for_gone_listing(listing_id)   # PHOTOFIX2: no question about a gone listing
    updated = db.get_listing(listing_id, path=path)
    if not updated or updated.get("status") != new_status:
        return {"ok": False, "kind": "write_failed"}
    return {"ok": True, "kind": "changed"}


def refresh_listing(broker_id, listing_id, claimed_status=None, *, source,
                    check_velocity=True, log_source=None, batch=None, velocity=None):
    """Confirm availability (or rental) and audit it without moving created_at. batch: a db.listings.RefreshBatch for
    the plain «still available» write of a live listing (the caller flushes it)."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "velocity_warning": False}
    if claimed_status == "rented":
        result = change_listing_status(broker_id, listing_id, "rented", source=source)
        if result["ok"]:
            db.log_refresh_claim(listing_id, broker_id, "rented")
        return {**result, "velocity_warning": False}
    if claimed_status not in (None, "available"):
        return {"ok": False, "kind": "bad_transition", "velocity_warning": False}
    # DEBTGATE: "still available" on a draft publishes it, on a rented/expired home re-publishes it. A draft takes
    # the one publish door (debt gate + missing fields); a rented/expired home passes the debt gate first.
    if listing["status"] in ("draft", "pending_info"):
        result = change_listing_status(broker_id, listing_id, "submitted", source=source)
        if not result.get("ok"):
            return {**result, "velocity_warning": False}
        db.log_refresh_claim(listing_id, broker_id, "available")
        return {"ok": True, "kind": "refreshed", "velocity_warning": False, "warning_vi": None}
    if listing["status"] != "submitted":   # db.refresh_listing writes status=submitted unconditionally
        refusal = debt_refusal(broker_id)
        if refusal:
            return {**refusal, "velocity_warning": False}
    # check_velocity=False: the XBROKER2 "còn trống?" step before a proposal send
    # (Khanh 17/11) has no speed warning; the refresh is still logged.
    # BULKCONFIRM: velocity = verdict precomputed ONCE for a whole bulk batch (the batch is one counted claim).
    warning = velocity if velocity is not None else (db.check_refresh_velocity(broker_id) if check_velocity else False)
    recent = db.count_recent_refreshes(broker_id)
    # the send flow's claims stay in the log (false-claim penalty) but are tagged
    # 'send' so they never count into the speed window of the old refresh flow.
    db.refresh_listing(listing_id, broker_id=broker_id, claimed_status="available",
                       velocity_flag=warning,
                       source=log_source or (None if (check_velocity or velocity is not None) else "send"),
                       **({"batch": batch} if batch is not None else {}))
    if warning:
        db.queue_notification("velocity_warning", None, {
            "broker_id": broker_id, "count": recent + 1,
            "window_min": db.VELOCITY_WINDOW_MIN})
    return {"ok": True, "kind": "refreshed", "velocity_warning": warning,
            "warning_vi": REFRESH_VELOCITY_WARNING if warning else None}


def district_code(name):
    """Callback-safe code of an old district: "Ngũ Hành Sơn" -> "ngu_hanh_son"."""
    from geo import locations
    return locations._norm(name).strip().replace(" ", "_")


def district_from_code(value):
    """The old district a district_code (or a plain name) stands for, else None."""
    from geo import locations
    wanted = locations._norm(str(value or "")).strip().replace(" ", "_")
    return next((d for d in locations.OLD_DISTRICTS if district_code(d) == wanted), None)


# GEOLITE (Khanh 10/11): a street with fewer listings than this in the street table gets the 7 districts.
DISTRICT_OPTIONS_MIN_LISTINGS = 3


def district_options(fields):
    """Districts to offer as quick buttons when the district of a listing is empty.  One list for the bot
    and the mini app.  Street known by data/street_district_counts.json with >= 3 listings in total: its
    districts, most listings first (ties in OLD_DISTRICTS order); otherwise the 7 old districts."""
    from geo import locations
    fields = fields or {}
    district = fields.get("district")
    if isinstance(district, dict):
        district = district.get("value")
    if district:
        return []
    street = fields.get("street")
    if isinstance(street, dict):
        street = street.get("value")
    seven = list(locations.OLD_DISTRICTS)
    # GEOSEG: where the count tables give no answer, a street on several old districts offers those
    # districts instead of all seven; the count tables (GEOLITE) keep priority when they do answer.
    seven = locations.street_district_options(street) or seven if street else seven
    if not street:
        return seven
    key = locations._strip_road_prefix(locations._norm(street))
    keys = [key]
    stripped = re.sub(r"^\d+[a-z]?(?:/\d+[a-z]?)*\s+", "", key)
    if stripped and stripped != key:
        keys.append(stripped)
    counts = locations._street_evidence()[0]
    row = next((counts[k] for k in keys if isinstance(counts.get(k), dict)), None)
    if not row:
        return seven
    total = sum(v for v in row.values() if isinstance(v, int))
    if total < DISTRICT_OPTIONS_MIN_LISTINGS:
        return seven
    known = [(d, row[d]) for d in locations.OLD_DISTRICTS if isinstance(row.get(d), int) and row[d] >= 1]
    if not known:
        return seven
    known.sort(key=lambda item: -item[1])      # stable: ties keep OLD_DISTRICTS order
    return [d for d, _n in known]


def edit_listing_field(broker_id, listing_id, field, value, *, source, publish=True):
    """Edit a permitted field on an owned live listing through shared rules.

    ``publish=False`` (CXDRAFT: merging into an older draft) fills the value and
    refreshes ``missing_fields`` but never submits a ``pending_info`` listing.
    """
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "missing_fields": []}
    if field not in EDITABLE_LISTING_FIELDS:
        return {"ok": False, "kind": "bad_field", "missing_fields": []}
    if field == "available_from":
        value = normalize_available_from(value)
    if field in LIST_TEXT_FIELDS:
        try:
            value = clean_listing_text_list(field, value)
        except db.FieldError as exc:
            return {"ok": False, "kind": "bad_value", "missing_fields": [],
                    "field": field, "reason": exc.reason,
                    "error_vi": listing_error_text(field, exc.reason)}
    notice_vi = ""
    if field == "highlights":
        # PARSEB 4.6: a label for an amenity the listing already has is not stored; the broker is told why.
        kept = drop_amenity_highlights(value, (listing.get("parsed") or {}).get("amenities"))
        if kept != value:
            gone = [v for v in value if v not in kept]
            notice_vi = ("Mục " + ", ".join(f"'{v}'" for v in gone)
                         + " đã có ở Tiện ích nên không lưu lại ở Điểm nổi bật.")
            value = kept
    if field in REQUIRED_LISTING_FIELDS and field != "photos" and value in (None, "", []):
        return {"ok": False, "kind": "missing_info", "missing_fields": [field]}
    # LOCFORM: street/building/alley canonical forms and the ward-in-district rule (shared by bot + web).
    from geo import location_fields
    value = location_fields.normalize_edit(field, value)
    ward_value = (value.get("ward") if field == "location" and isinstance(value, dict)
                  else value if field == "ward" else None)
    if ward_value:
        stored = listing.get("parsed") or {}
        district = (value.get("district") if field == "location" and value.get("district")
                    else stored.get("district"))
        try:
            location_fields.check_area(district, ward_value)
        except db.FieldError as exc:
            return {"ok": False, "kind": "bad_value", "missing_fields": [],
                    "field": "ward", "reason": exc.reason,
                    "error_vi": listing_error_text("ward", exc.reason)}
    # Legacy posts acquire a baseline immediately before the first edit of a
    # field the template reads.  They are intentionally not treated as hand
    # edited until a later generated post has a template-text hash.
    template_fields = set(__import__("listings.post_template", fromlist=["x"]).TEMPLATE_FIELDS)
    if field == "location" or field in template_fields:
        current = db.get_listing(listing_id)
        if current:
            settings = db.get_post_settings(broker_id)
            metas = current.get("saved_post_meta") or {}
            for lang in db.get_saved_post_langs(listing_id):
                if lang not in metas:
                    db.save_post_meta(listing_id, lang,
                                      post_meta(current.get("parsed"), settings))
    db.update_listing_field(listing_id, field, value, changed_by=source)
    if field == "amenities":
        # PARSEB 4.6: an amenity added by hand prunes the highlight label that said the same thing.
        stored = (db.get_listing(listing_id) or {}).get("parsed") or {}
        old_hl = stored.get("highlights") or []
        pruned = drop_amenity_highlights(old_hl, stored.get("amenities"))
        if pruned != old_hl:
            db.update_listing_field(listing_id, "highlights", pruned, changed_by=source)
    if field == "description":
        # RAWDESC: a description the broker saved (even an empty one) is never written over by the AI.
        from . import rawdesc
        rawdesc.mark_broker(listing_id)
    # Keep the legacy filter field in the same state as a newly parsed listing.
    if field == "pet_policy":
        db.update_listing_field(listing_id, "pet_friendly",
                                pet_friendly_from_policy(value),
                                changed_by=source)
    fresh = db.get_listing(listing_id)
    # A summary-step edit must not promote a draft.  A pending-info listing,
    # however, is the normal bot/web completion path and publishes as soon as
    # the last required value is supplied.
    if fresh and fresh.get("status") == "pending_info":
        from listings import write_core
        missing = write_core._critical_missing(fresh)
        db.update_listing(listing_id, missing_fields=missing)
        fresh = db.get_listing(listing_id)
        if not missing and publish:
            write_core.submit_listing(broker_id, listing_id, source=source,
                                      duplicate_action="new", check_missing=True)
            fresh = db.get_listing(listing_id)
    result = {"ok": True, "kind": "changed",
              "missing_fields": (fresh or {}).get("missing_fields", [])}
    if notice_vi:
        result["notice_vi"] = notice_vi
    if field == "description":
        from ai import translate
        langs = [lang for lang in db.get_saved_post_langs(listing_id) if lang != "vi"]
        result["post_sync"] = translate.retranslate_posts(
            listing_id, langs, from_listing=True) if langs else {
                "translated": [], "kept": [], "failed": [], "notice_vi": ""}
    return result


def clean_listing_text_list(field, value):
    """Validate and normalize amenities/highlights before either writer stores them."""
    if not isinstance(value, list):
        raise db.FieldError(field, "bad_type")
    cleaned, seen = [], set()
    for item in value:
        if not isinstance(item, str):
            raise db.FieldError(field, "bad_type")
        text = item.strip()
        if not text:
            continue
        if len(text) > LIST_TEXT_MAX_LENGTH:
            raise db.FieldError(field, "bad_text")
        key = text.casefold()
        if key not in seen:
            seen.add(key)
            cleaned.append(text)
    if len(cleaned) > LIST_TEXT_MAX_ITEMS:
        raise db.FieldError(field, "out_of_range")
    return cleaned


# ----------------------------------------------------------------------------- PARSEA: amenities read from the post
# amenities_auto = codes in `amenities` that the machine read from the post and the broker has not touched;
# amenities_rejected = codes the machine read and the broker removed.  Both are internal (not editable, not sent
# to renters).  Bot and web both reach these through parse_listing / update_listing_field.

def auto_amenities(text):
    """Catalog amenity codes the post states, unique, in order of first appearance. Pure: no DB, clock or AI."""
    if not isinstance(text, str) or not text.strip():
        return []
    from db import rawdesc
    return rawdesc.machine_amenity_codes(text)


def _code_list(value):
    return [v for v in (value or []) if isinstance(v, str)]


def merge_auto_amenities(old_parsed, new_auto):
    """Fold a fresh machine read into a listing that may already carry broker choices.

    Keeps what the broker added, never re-adds what the broker removed, replaces the machine part.
    """
    old = old_parsed or {}
    old_auto = {c.casefold() for c in _code_list(old.get("amenities_auto"))}
    rejected = _code_list(old.get("amenities_rejected"))
    blocked = {c.casefold() for c in rejected}
    manual = [c for c in _code_list(old.get("amenities")) if c.casefold() not in old_auto]
    have = {c.casefold() for c in manual}
    auto = []
    for code in _code_list(new_auto):
        key = code.casefold()
        if key in blocked or key in have:
            continue
        have.add(key)
        auto.append(code)
    return {"amenities": manual + auto, "amenities_auto": auto, "amenities_rejected": rejected}


def apply_amenity_edit(parsed, new_amenities):
    """Update the internal marks when a broker sets the amenity list (single writer: update_listing_field).

    A removed machine-read item moves to amenities_rejected; items the broker adds carry no auto mark;
    re-adding a removed item clears its rejected mark. Mutates and returns ``parsed``.
    """
    new_keys = {c.casefold() for c in _code_list(new_amenities)}
    auto = _code_list(parsed.get("amenities_auto"))
    rejected = _code_list(parsed.get("amenities_rejected"))
    kept = [c for c in auto if c.casefold() in new_keys]
    rejected = [c for c in rejected if c.casefold() not in new_keys]
    for c in auto:
        if c.casefold() not in new_keys and c.casefold() not in {r.casefold() for r in rejected}:
            rejected.append(c)
    for key, items in (("amenities_auto", kept), ("amenities_rejected", rejected)):
        if items:
            parsed[key] = items
        else:
            parsed.pop(key, None)
    return parsed


def apply_reread_amenities(listing_id, new_auto):
    """Write a fresh machine read of more text (supplement reply, repost) into an existing listing.

    Adds the new machine-read items through merge_auto_amenities (broker choices and removals are kept)
    and never drops an earlier machine-read item, because the new text may be only part of the post.
    Returns True when the listing changed.
    """
    new_auto = _code_list(new_auto)
    if not new_auto:
        return False
    listing = db.get_listing(listing_id)
    if not listing:
        return False
    parsed = dict(listing.get("parsed") or {})
    old_auto = _code_list(parsed.get("amenities_auto"))
    merged = merge_auto_amenities(parsed, old_auto + [c for c in new_auto if c not in old_auto])
    changed = False
    for key, items in merged.items():
        if items != (parsed.get(key) or []):
            changed = True
        if items:
            parsed[key] = items
        else:
            parsed.pop(key, None)
    if changed:
        from db import listing_history
        with listing_history.change_source("ai_reparse"):     # LISTINGHIST: machine read of the text
            db.update_listing(listing_id, parsed=parsed)
    return changed


AMEN_NOTICE_TAIL = "Mục nào không đúng thì gỡ ở Sửa › Tiện ích."
# BRIDGETEXT B (Khanh 03/12): on Zalo / WhatsApp there is no Sửa menu; the card carries an edit link line instead.
# No "mini app" / "http" / "web app" here: the bridge filter drops a line that has one.
AMEN_NOTICE_TAIL_BRIDGE = "Mục nào không đúng thì {pn} gỡ ở link bên dưới nhé."


def auto_amenities_notice(fields, bridge=False, pn=""):
    """One Vietnamese sentence telling the broker which amenities were read from the post (empty if none).

    ``bridge=True`` (Zalo / WhatsApp, BRIDGETEXT B) ends with "gỡ ở link bên dưới" instead of the Sửa menu."""
    from listings import listing_codes
    codes = _code_list((fields or {}).get("amenities_auto"))
    if not codes:
        return ""
    names = ", ".join(str(listing_codes.label("amenities", c, "vi")).lower() for c in codes)
    tail = AMEN_NOTICE_TAIL_BRIDGE.format(pn=pn) if bridge else AMEN_NOTICE_TAIL
    return f"Em tự đọc từ bài và điền tiện ích: {names}. {tail}"


# ----------------------------------------------------------------------------- PARSEB: highlights are not amenities
MACHINE_HIGHLIGHT_CAP = 6          # full points (0.5 per item, 3 points)
HIGHLIGHT_MAX_LENGTH = 40
# label -> catalog amenity code (decided 15/11/2026). "Sân tennis" has no code and stays a highlight.
HIGHLIGHT_AMENITY_CODES = {
    "Hồ bơi vô cực": "pool", "Hồ bơi": "pool", "Phòng gym": "gym", "Spa": "spa_sauna", "Khu BBQ": "bbq",
    "Có thang máy": "elevator", "Chỗ đậu ô tô": "parking", "An ninh 24/7": "security",
    "Sân thượng": "rooftop_terrace", "Ban công rộng": "balcony",
}
_HL_FILLER = frozenset("trong toa nha cua tai chung cu rieng co the in building of at a an on site ngay "
                       "day 24 7 h".split())
_HL_KEY_CODES = None


def _hl_fold(text):
    import unicodedata
    from listings import listing_codes
    return listing_codes._fold(unicodedata.normalize("NFKC", str(text or "")))


def _hl_key(text):
    return " ".join(str(text or "").casefold().split())


def _hl_key_codes():
    global _HL_KEY_CODES
    if _HL_KEY_CODES is None:
        from listings import listing_codes
        table = {_hl_key(label): code for label, code in HIGHLIGHT_AMENITY_CODES.items()}
        for code, names in listing_codes.CODE_TABLE.get("amenities", {}).items():
            for name in (names or {}).values():
                if isinstance(name, str) and name.strip():
                    table.setdefault(_hl_key(name), code)
        _HL_KEY_CODES = table
    return _HL_KEY_CODES


def _pure_alias_code(label):
    """Catalog code when the label is only an amenity word plus filler ("Hồ bơi trong toà nhà")."""
    from db import rawdesc
    from listings import listing_codes
    folded = _hl_fold(label)
    for code in listing_codes.codes("amenities"):
        rest, hit = folded, False
        for rx in rawdesc._machine_regex(code):
            rest, n = rx.subn(" ", rest)
            hit = hit or n > 0
        if hit and all(tok in _HL_FILLER for tok in re.findall(r"[a-z0-9]+", rest)):
            return code
    return None


def highlight_amenity_code(item):
    """Catalog amenity code a highlight label only repeats (table, catalog labels, pure alias), else None."""
    if not isinstance(item, str) or not item.strip():
        return None
    code = _hl_key_codes().get(_hl_key(item))
    return code or _pure_alias_code(item)


def _amenity_code_set(amenities):
    from listings import listing_codes
    known = set(listing_codes.codes("amenities"))
    out = set()
    for value in amenities or []:
        if not isinstance(value, str):
            continue
        key = value.strip().casefold()
        if key in known:
            out.add(key)
        else:
            code = highlight_amenity_code(value)
            if code:
                out.add(code)
    return out


def drop_amenity_highlights(highlights, amenities):
    """Pure: highlights without the labels whose amenity code is already in ``amenities`` (order kept)."""
    items = list(highlights or [])
    have = _amenity_code_set(amenities)
    if not have:
        return items
    return [h for h in items if highlight_amenity_code(h) not in have]


def amenity_keyword_hit(keyword, amenities):
    """True when a folded client keyword ("ho boi", "phong gym") names an amenity code the listing has."""
    have = _amenity_code_set(amenities)
    key = _hl_key(_hl_fold(keyword))
    if not have or not key:
        return False
    from listings import listing_codes
    names = [label for label, code in HIGHLIGHT_AMENITY_CODES.items() if code in have]
    for code in have:
        names += [n for n in (listing_codes.CODE_TABLE.get("amenities", {}).get(code) or {}).values()
                  if isinstance(n, str)]
    for name in names:
        nk = _hl_key(_hl_fold(name))
        if nk and (key in nk or nk in key):
            return True
    return highlight_amenity_code(keyword) in have


_HL_NEG_AFTER = re.compile(r"^\s*(?:is |are |was |were )?(?:not|no|non|khong|chua|ko)(?![a-z0-9])")


# PARSEB R5 (Khanh 16/11): the cap of six was filled by generic rule labels and by the same idea written twice,
# so valid, specific AI items were cut (26 of 265 on the holdout) and 12.8% of items repeated an idea.
_HL_IDEA_STOP = frozenset("khu vuc vi tri nha toa can ho gan sat cach ngay ke ben rat chi di bo phut va voi co cua tai "
                          "o trong rat the very near close to of in at and with".split())
_HL_IDEA_GUARD = frozenset("view noi that ban cong phu hop khong ko no not".split())
# rule labels that say little; the first to give way when a specific AI item needs the room
_HL_GENERIC_RULE = frozenset(_hl_key(_hl_fold(x)) for x in (
    "Vị trí trung tâm", "Khu yên tĩnh", "Thoáng mát", "Thoáng đãng", "Gần biển", "Gần chợ", "Gần công viên",
    "Nhiều ánh sáng tự nhiên", "Giá tốt"))


def _hl_idea_tokens(label):
    return frozenset(t for t in re.findall(r"[a-z0-9]+", _hl_fold(label)) if t not in _HL_IDEA_STOP)


def highlight_same_idea(a, b):
    """True when two labels state one idea: same words, or the shorter is inside the longer ("Gần biển" / "Gần biển
    Mỹ Khê"). The longer one may not add a kind word (view, furniture, balcony, suitability, negation)."""
    ta, tb = _hl_idea_tokens(a), _hl_idea_tokens(b)
    if not ta or not tb:
        return False
    short, long_ = (ta, tb) if len(ta) <= len(tb) else (tb, ta)
    if not short <= long_:
        return False
    return not ((long_ - short) & _HL_IDEA_GUARD) and not (
        (short & _HL_IDEA_GUARD) != (long_ & _HL_IDEA_GUARD))


def _integrate_ai_highlight(merged, vi):
    """Add ``vi`` to ``merged`` (cap six): one idea once (the more informative wording stays), and a generic rule
    label gives its place to a specific item when the list is full."""
    for i, old in enumerate(merged):
        if highlight_same_idea(old, vi):
            if len(_hl_idea_tokens(vi)) > len(_hl_idea_tokens(old)):
                merged[i] = vi
            return
    if len(merged) >= MACHINE_HIGHLIGHT_CAP:
        for i in range(len(merged) - 1, -1, -1):
            if _hl_key(_hl_fold(merged[i])) in _HL_GENERIC_RULE:
                del merged[i]
                break
        else:
            return
    merged.append(vi)



# PARSEB R5 (Khanh 16/11): two measured wrong labels on holdout 6 (2 kinds, 6 items of 1.020).
# (1) "Vào ở ngay" written for "sắp trống" / "trống ko nội thất" / "available from <date>": the quote says the
#     place is NOT ready yet (or "trống" meaning no furniture), so the label contradicts it.
# (2) an alley word ("Hẻm") written for a quote that only says "đường": the street word was renamed.
_HL_READY_LABEL = re.compile(r"\bvao o ngay\b|\bsan sang (?:vao o|nhan|ban giao)\b|\bmove.?in ready\b|\bready to move\b")
# the QUOTE itself names a future date / "soon": not ready yet (a date elsewhere in the post may be another unit)
_HL_FUTURE_DATE = re.compile(
    r"sap (?:trong|het hop dong|het han)|trong tu|soon|coming up"
    r"|available (?:from|on|after|in)"+r"\W+(?:\d|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|next|late|early|mid|end|the \d)"
    r"|from (?:late|early|mid|end)\b|from \d{1,2}\s*[/.-]\s*\d{1,2}|from \d{1,2}(?:st|nd|rd|th)? (?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)")
# "nhà trống ko nội thất": "trống" there means no furniture, so quoting it proves nothing about move-in
_HL_NO_FURNITURE_QUOTE = re.compile(r"\b(?:ko|khong|chua|no|without)\s+(?:co\s+)?(?:noi that|furniture)\b|\bunfurnished\b")
_HL_ALLEY_LABEL = re.compile(r"\b(?:hem|ngo|kiet|alley|lane)\b")


def _hl_label_contradicts_quote(label_folded, quote_folded, text_folded=""):
    """True when a label states something its own evidence does not support (all inputs already folded)."""
    if _HL_READY_LABEL.search(label_folded) and (
            _HL_FUTURE_DATE.search(quote_folded)
            or _HL_NO_FURNITURE_QUOTE.search(quote_folded)):
        return True
    # an alley word is only a claim when the post uses one somewhere (the quote may just give the distance)
    if (_HL_ALLEY_LABEL.search(label_folded) and not _HL_ALLEY_LABEL.search(quote_folded)
            and not _HL_ALLEY_LABEL.search(text_folded)):
        return True
    return False


def merge_ai_highlights(rule_highlights, ai_items, text, amenities=None):
    """PARSEB 4: rule labels first, then the AI's free-text items that the post itself proves.

    ``ai_items`` is the model's list of {"vi", "quote"}; bad shapes are ignored item by item. ``text`` is the
    evidence text the answer was read from. Pure: no AI, DB or clock.
    """
    from db import rawdesc
    merged, seen = [], set()
    for label in rule_highlights or []:
        if isinstance(label, str) and label.strip() and _hl_key(_hl_fold(label)) not in seen:
            seen.add(_hl_key(_hl_fold(label)))
            merged.append(label)
    if not isinstance(ai_items, list):
        return merged
    folded = _hl_fold(text)
    have = _amenity_code_set(amenities)
    for item in ai_items:
        if not isinstance(item, dict):
            continue
        vi, quote = item.get("vi"), item.get("quote")
        if not isinstance(vi, str) or not isinstance(quote, str):
            continue
        vi, quote = vi.strip(), quote.strip()
        if not vi or len(vi) > HIGHLIGHT_MAX_LENGTH or not 3 <= len(quote) <= 200:
            continue
        key = _hl_key(_hl_fold(vi))
        # a place name that the district reader happens to know ("cầu Trần Thị Lý") is a selling point, not a repeat
        if key in seen or re.search(r"\d{6,}", vi):
            continue
        repeated = highlight_repeats_field(vi)
        # STAGEFIX (Khanh 16/11): a move-in DATE ("Trống từ 31/10") only repeats the date field and
        # goes stale once it passes; "Vào ở ngay" stays a selling point.
        if repeated == "available_from" and re.search(r"\d{1,2}\s*[/\-.]\s*\d{1,2}|\d{1,2}\s+thang\s+\d", _hl_fold(vi)):
            continue
        # move-in readiness, pets allowed and luxury furniture are selling points even though the listing has
        # fields for them (the label says more than the value); a plain "Nội thất đầy đủ" is still a repeat
        if repeated not in (None, "district", "available_from", "pet_policy") and not (
                repeated == "furnishing" and re.search(r"cao cap|luxury|sang trong|premium|high.?end", _hl_fold(vi))):
            continue
        tokens = _hl_fold(quote).split()
        m = re.search(r"\s+".join(re.escape(t) for t in tokens), folded) if tokens else None
        if not m:
            continue                                    # 4.1: no evidence in the post
        start, end = m.span()
        cs, ce = rawdesc._clause(folded, start, end)
        before, after = folded[cs:start].replace("khong gian", "kgian"), folded[end:ce]
        if (rawdesc._NEG_BEFORE.search(before[-40:]) or rawdesc._NEG_AFTER.match(after)
                or _HL_NEG_AFTER.match(after)):
            continue                                    # 4.2: negated
        if _hl_label_contradicts_quote(_hl_fold(vi), " ".join(tokens), folded):
            continue                                    # R5: the label claims more than the quote says
        code = highlight_amenity_code(vi)
        if code:                                        # 4.3: an amenity word must be a real claim, and new
            if code in have or not any(
                    rawdesc._machine_hit_ok(folded, h.start(), h.end(), code)
                    for rx in rawdesc._machine_regex(code) for h in rx.finditer(folded, start, end)):
                continue
        seen.add(key)
        _integrate_ai_highlight(merged, vi)
    return merged[:MACHINE_HIGHLIGHT_CAP]


def dedupe_stored_highlights(dry_run=False):
    """One-time migration: drop highlight labels whose amenity code the listing already has.

    Changes only parsed.highlights (status and every timestamp stay), keeps stored translations usable,
    skips hand-edited translation rows. Returns {"checked", "changed", "removed"}.
    """
    from db import translations
    from db.core import connect
    checked = changed = removed = 0
    with closing(connect()) as conn:
        rows = [(r["id"], r["parsed"]) for r in conn.execute("SELECT id, parsed FROM tg_listings")]
    for lid, raw in rows:
        try:
            parsed = json.loads(raw or "{}")
        except (TypeError, ValueError):
            continue
        if not isinstance(parsed, dict):
            continue
        checked += 1
        old = parsed.get("highlights")
        if not isinstance(old, list) or not old or not parsed.get("amenities"):
            continue
        new = drop_amenity_highlights(old, parsed.get("amenities"))
        if new == old:
            continue
        changed += 1
        removed += len(old) - len(new)
        if dry_run:
            continue
        before = translations.public_source_content(db.get_listing(lid))
        parsed["highlights"] = new
        with closing(connect()) as conn:
            from db import listing_history
            listing_history.stamp(conn, "system")     # LISTINGHIST: clean-up script
            conn.execute("UPDATE tg_listings SET parsed = ? WHERE id = ?",
                         (json.dumps(parsed, ensure_ascii=False), lid))
            listing_history.clear(conn)
            conn.commit()
        translations.rehash_after_highlight_drop(lid, before)
    return {"checked": checked, "changed": changed, "removed": removed}


def highlight_repeats_field(text):
    """Return the canonical field repeated by a typed highlight, if any."""
    return _highlight_repeats_field(str(text or ""))


@functools.lru_cache(maxsize=4096)
def _highlight_repeats_field(text):
    # Pure function of the text (no clock, no DB): safe to remember.
    from intake import parser as listing_parser
    readers = (
        ("bedrooms", listing_parser.parse_bedrooms),
        ("price_vnd", listing_parser.parse_price),
        ("district", listing_parser.parse_district),
        ("furnishing", listing_parser.parse_furnishing),
        ("available_from", listing_parser.parse_availability),
        ("pet_policy", listing_parser.parse_pet),
        ("area_m2", listing_parser.parse_area),
    )
    for field, reader in readers:
        value, _confidence = reader(text)
        if value is not None:
            return field
    deposit = listing_parser.parse_deposit_lease(text)
    if isinstance(deposit, dict) and deposit.get("deposit_months") is not None:
        return "deposit_months"
    return None


def highlight_repeat_notice(items):
    """Build the shared broker notice for highlights that repeat form fields."""
    repeated = [str(item).strip() for item in (items or [])
                if str(item).strip() and highlight_repeats_field(item)]
    repeated = list(dict.fromkeys(repeated))
    if not repeated:
        return ""
    quoted = ", ".join(f"'{item}'" for item in repeated)
    return f"Mục {quoted} là thông tin có ô riêng nên không cộng điểm nổi bật."


def phone_change_notice(old_phone, new_phone):
    """Build the highlights-stage notice for an actual phone replacement."""
    old_phone = str(old_phone or "").strip()
    new_phone = str(new_phone or "").strip()
    if not old_phone or not new_phone or old_phone == new_phone:
        return ""
    return f"Đã đổi số điện thoại từ {old_phone} sang {new_phone}."


def save_post_edit(broker_id, listing_id, lang, text):
    """Save one post edit after the shared ownership, language and tier gates."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": POST_ERROR_TEXT["not_found"],
                "retranslate": []}
    if lang not in POST_LANGUAGES:
        return {"ok": False, "kind": "bad_lang", "error_vi": POST_ERROR_TEXT["bad_lang"],
                "retranslate": []}
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "kind": "empty", "error_vi": POST_ERROR_TEXT["empty"].format(pn=broker_pronoun(broker_id).capitalize()),
                "retranslate": []}
    if lang in ("ko", "zh", "ru"):
        refusal = feature_refusal(broker_id, "fb_multilang")
        if refusal:
            return {"ok": False, **refusal, "error_vi": refusal["text_vi"],
                    "retranslate": []}
    db.save_post(listing_id, text.strip(), lang)
    retranslate = ([saved_lang for saved_lang in db.get_saved_post_langs(listing_id)
                    if saved_lang != "vi"] if lang == "vi" else [])
    return {"ok": True, "kind": "saved", "retranslate": retranslate}


def read_post(broker_id, listing_id, lang):
    """Read a post through exactly the same visibility and language policy."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": POST_ERROR_TEXT["not_found"]}
    if lang not in POST_LANGUAGES:
        return {"ok": False, "kind": "bad_lang", "error_vi": POST_ERROR_TEXT["bad_lang"]}
    from listings.post_template import template_fingerprint
    settings = db.get_post_settings(broker_id)
    meta = db.get_saved_post_meta(listing_id, lang)
    outdated = bool((lang != "vi" and not meta) or
                    (meta and meta.get("fp") != template_fingerprint(
                        listing.get("parsed"), settings)))
    return {"ok": True, "kind": "read", "text": db.get_saved_post(listing_id, lang),
            "langs": db.get_saved_post_langs(listing_id), "outdated": outdated,
            "vi_edit_pending": bool(meta and meta.get("vi_edit_pending")),
            # RAWDESC 08/11: the "use the post as description" button is gone.
            "can_use_as_description": False}


def posts_need_regeneration(broker_id, listing_id):
    """Return whether any saved language needs the shared regenerate action."""
    return any(read_post(broker_id, listing_id, lang).get("outdated")
               for lang in db.get_saved_post_langs(listing_id))


def can_use_post_as_description(broker_id, listing_id, lang):
    """Return whether the description control is valid for this saved post."""
    return bool(lang == "vi" and preview_post_description(
        broker_id, listing_id, lang).get("ok"))


def _description_builds(listing, broker_id, lang):
    """Build empty-description templates from saved provenance and current data."""
    from listings.post_template import build_post
    settings = db.get_post_settings(broker_id)
    meta = db.get_saved_post_meta(listing["id"], lang) or {}
    builds = []
    snapshot = meta.get("inputs") or {}
    if snapshot.get("parsed"):
        parsed = dict(snapshot["parsed"])
        parsed["description"] = ""
        builds.append(build_post(parsed, lang, snapshot.get("settings") or {}))
    current = dict(listing.get("parsed") or {})
    current["description"] = ""
    builds.append(build_post(current, lang, settings))
    return builds


def preview_post_description(broker_id, listing_id, lang="vi"):
    """Extract the replacement description without writing it."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": POST_ERROR_TEXT.get("not_found")}
    if lang != "vi":
        return {"ok": False, "kind": "bad_lang", "error_vi": POST_ERROR_TEXT.get("bad_lang")}
    post = db.get_saved_post(listing_id, lang)
    if not post:
        return {"ok": False, "kind": "no_post", "error_vi": "Căn này chưa có bài đăng."}
    from db.post_build import extract_free_text
    text = extract_free_text(post, _description_builds(listing, broker_id, lang))
    if not text:
        return {"ok": False, "kind": "no_free_text",
                "error_vi": "Bài đăng không có nội dung riêng để làm mô tả."}
    return {"ok": True, "description": text}


def use_post_as_description(broker_id, listing_id, lang="vi", *, source="webapp"):
    """Replace the owned listing description with free text from its VI post."""
    result = preview_post_description(broker_id, listing_id, lang)
    if not result["ok"]:
        return result
    edited = edit_listing_field(broker_id, listing_id, "description",
                                result["description"], source=source)
    if not edited.get("ok"):
        return {"ok": False, "kind": edited.get("kind", "write_failed"),
                "error_vi": edited.get("error_vi", "Không lưu được mô tả.")}
    return {"ok": True, "description": result["description"],
            "post_sync": edited.get("post_sync")}


def generate_post_for(broker_id, listing_id, lang):
    """Idempotently generate and persist a single language post for a listing."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": POST_ERROR_TEXT["not_found"]}
    if lang not in POST_LANGUAGES:
        return {"ok": False, "kind": "bad_lang", "error_vi": POST_ERROR_TEXT["bad_lang"]}
    if lang in ("ko", "zh", "ru"):
        refusal = feature_refusal(broker_id, "fb_multilang")
        if refusal:
            return {"ok": False, **refusal, "error_vi": refusal["text_vi"]}
    saved = db.get_saved_post(listing_id, lang)
    if saved:
        return {"ok": True, "kind": "existing", "text": saved,
                "langs": db.get_saved_post_langs(listing_id)}
    # The presentation formatter remains in feat_write; policy and storage do
    # not.  Lazy import avoids a db -> Telegram import cycle during startup.
    from listings.feat_write import generate_post
    try:
        text = generate_post(listing, lang)
    except __import__("db.post_lang", fromlist=["TranslationFailed"]).TranslationFailed:
        from db.post_lang import TRANSLATION_ERROR_VI
        return {"ok": False, "kind": "translation_failed",
                "error_vi": TRANSLATION_ERROR_VI}
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "kind": "generation_failed",
                "error_vi": POST_ERROR_TEXT["generation_failed"]}
    settings = db.get_post_settings(broker_id)
    db.save_post(listing_id, text.strip(), lang,
                 meta=post_meta(listing.get("parsed"), settings, text))
    return {"ok": True, "kind": "generated", "text": text.strip(),
            "langs": db.get_saved_post_langs(listing_id)}


def preview_post_for(broker_id):
    """Build a read-only preview from the broker's newest non-deleted listing."""
    settings = db.get_post_settings(broker_id)
    lang = settings.get("default_lang", "vi")
    listings = db.search_listings(broker_id, {}, limit=1, offset=0)
    if not listings:
        return {"ok": True, "listing": None, "lang": lang, "text": None}
    if lang in ("ko", "zh", "ru"):
        refusal = feature_refusal(broker_id, "fb_multilang")
        if refusal:
            return {"ok": False, **refusal, "error_vi": refusal["text_vi"]}
    listing = listings[0]
    text = build_post_for_listing(
        listing, lang, settings, use_translation=False)
    return {"ok": True,
            "listing": {"id": listing["id"],
                        "title": listing_display_name(listing.get("parsed") or {})},
            "lang": lang, "text": text}


def regenerate_posts(broker_id, listing_id, *, confirm=False):
    """Rebuild every saved language from the current listing and settings."""
    listing = usable_listing(broker_id, listing_id)
    if not listing:
        return {"ok": False, "kind": "not_found", "error_vi": POST_ERROR_TEXT["not_found"]}
    langs = db.get_saved_post_langs(listing_id)
    if not langs:
        return {"ok": False, "kind": "no_post", "error_vi": "Căn này chưa có bài đăng để tạo lại."}
    settings = db.get_post_settings(broker_id)
    metas = db.get_saved_post_meta(listing_id) or {}
    hand = []
    for lang in langs:
        meta = metas.get(lang) or {}
        built_hash = meta.get("built_text_hash")
        saved = db.get_saved_post(listing_id, lang) or ""
        if not built_hash or hashlib.sha256(saved.encode("utf-8")).hexdigest() != built_hash:
            hand.append(lang)
    if hand and not confirm:
        return {"ok": False, "kind": "hand_edited",
                "error_vi": "Bài đã được sửa tay. Vẫn tạo lại bài theo thông tin mới?",
                "langs": hand}
    regenerated, skipped, failed = [], [], []
    for lang in langs:
        if lang in ("ko", "zh", "ru"):
            refusal = feature_refusal(broker_id, "fb_multilang")
            if refusal:
                skipped.append({"lang": lang, "error_vi": refusal["text_vi"]})
                continue
        try:
            text = build_post_for_listing(listing, lang, settings)
        except __import__("db.post_lang", fromlist=["TranslationFailed"]).TranslationFailed:
            from db.post_lang import TRANSLATION_ERROR_VI
            failed.append({"lang": lang, "error_vi": TRANSLATION_ERROR_VI})
            continue
        db.save_post(listing_id, text.strip(), lang, meta={
            **post_meta(listing.get("parsed"), settings, text),
        })
        regenerated.append(lang)
    return {"ok": True, "regenerated": regenerated, "skipped": skipped,
            "failed": failed}


def post_meta(parsed, settings, built_text=None):
    """Return the canonical saved-post provenance record for every write path."""
    from listings.post_template import template_fingerprint, template_snapshot
    return {
        "fp": template_fingerprint(parsed, settings),
        "inputs": template_snapshot(parsed, settings),
        "settings": settings,
        "built_text_hash": (hashlib.sha256(built_text.strip().encode("utf-8")).hexdigest()
                             if built_text is not None else None),
    }
