"""RENTEDMSG: read a broker's typed "my home is rented" notice and find his own homes it means.

Pure functions shared by the bot (and any later web door). No AI, no writes: the status change
itself goes through db.listing_rules.change_listing_status, which checks ownership at the server.
"""
import re

# BWFIX3 (28/11): căn nháp / chờ bổ sung cũng là căn của môi giới, đánh dấu đã thuê được (change_listing_status
# nhận mọi trạng thái trừ deleted). Trước đây chỉ căn đang đăng nên "căn 3PN Lê Duẩn 18tr cho thuê rồi" với căn
# nháp bị coi là bài mới, không giá thì "Em chưa thấy căn nào".
LIVE_STATUSES = ["submitted", "uncertain", "negotiating", "deposited", "expired", "draft", "pending_info"]
RENTED_STATUSES = ["rented"]
MAX_OFFERED = 5
MAX_LEN = 160

_DEPOSIT = re.compile(r"\b(?:da\s+coc|coc\s+roi|khach\s+coc|da\s+dat\s+coc)\b")
_RENTED = re.compile(
    r"\b(?:cho\s+thue\s+roi|da\s+cho\s+thue|da\s+thue|duoc\s+thue|thue\s+roi"
    r"|co\s+khach(?:\s+thue)?\s+roi|co\s+nguoi\s+thue|da\s+co\s+(?:khach|nguoi)\s+thue"
    r"|da\s+chot|chot(?:\s+khach)?\s+roi|khach\s+chot\s+roi|khach\s+lay\s+roi"
    r"|rented|leased|is\s+taken|no\s+longer\s+available)\b")
_QUERY_WORD = re.compile(r"\b(?:tin|xem|tim|loc|liet\s+ke|danh\s+sach|cac|nhung|bao\s+nhieu|show|list|find|search)\b")
_HOWTO = re.compile(
    r"\b(?:how|can\s+i|what|lam\s+sao|the\s+nao|nhu\s+nao|cach\s+(?:nao|de|gi|lam|danh\s+dau|bao)|lam\s+cach|chi\b[^.]{0,20}\bcach|sao\s+de|duoc\s+khong|o\s+dau)\b")
_NEGATION = re.compile(r"\b(?:chua|not|khong|con\s+trong|available\s+now)\b")
_PRICE = re.compile(
    r"\d\s*(?:tr|trieu|k|usd|vnd|d|dong|million|mil|m)(?![a-z0-9])|\$|/\s*(?:thang|month|mo)\b"
    r"|\b\d{1,3}(?:[.,]\d{3}){2,}\b|\b\d{7,}\b")
_AREA = re.compile(r"\d\s*(?:m2|sqm|m\^2)(?![a-z0-9])")
_ROOMS = re.compile(r"\d\s*(?:pn|phong\s*ngu|br|bed(?:room)?s?)(?![a-z])")
_PHONE = re.compile(r"(?<!\d)(?:\+?84|0)\d{8,10}(?!\d)")
_FLOOR = re.compile(r"(?:\b(?:tang|lau|floor|fl)\.?\s*(\d{1,2})(?![\d]))|(?:\b(\d{1,2})\s*(?:st|nd|rd|th)?\s*floor\b)")
_UNIT_CODE = re.compile(r"\b([a-z]{1,2}\s?-?\d{3,4})\b")
_UNIT_NUM = re.compile(r"\b(?:can|phong|room|unit|apt)\s*(?:so\s*)?(\d{3,4})\b")


def _fold(text):
    from intake import parser as listing_parser
    return listing_parser._strip_accents(listing_parser._norm(text or "")).lower()


def _compact(code):
    return re.sub(r"[\s\-]", "", code or "").lower()


def _priced_notice_matches(broker_id, raw, notice):
    """BWFIX B (kịch bản 22, 28/11): "căn 2PN Sơn Trà 16tr cho thuê rồi nhé" có giá nhưng đúng là báo
    đã thuê. Chỉ nhận khi giá trong câu bằng giá một căn của chính môi giới đó (đang đăng hoặc nháp, BWFIX3) (và cùng
    quận nếu câu ghi quận); không khớp căn nào thì vẫn coi là bài đăng như luật STAGEFIX."""
    from intake import parser as listing_parser
    fields = listing_parser.stated_fields(listing_parser.parse_listing(raw))
    price = _num(fields.get("price_vnd"))
    if not price:
        return None
    district = _fold(fields.get("district"))
    targets = find_targets(broker_id, notice)
    live = [r for r in targets["live"]
            if _num((r.get("parsed") or {}).get("price_vnd")) == price
            and (not district or _fold((r.get("parsed") or {}).get("district")) == district)]
    return live or None


def read_notice(text, broker_id=None):
    """None when the text is not a typed rented notice, else {"status","building","floor","unit","street"}.

    broker_id (BWFIX B): lets a notice that names a price through when that price is one of the
    broker's own live homes; the notice then carries "price_match" (those homes)."""
    raw = str(text or "").strip()
    if not raw or len(raw) > MAX_LEN:
        return None
    t = _fold(raw)
    if "?" in raw or _HOWTO.search(t):
        return None  # a question about how to mark rented, not a notice
    if _NEGATION.search(t) or _QUERY_WORD.search(t):
        return None
    deposit = bool(_DEPOSIT.search(t))
    if not (deposit or _RENTED.search(t)):
        return None
    digits = re.sub(r"[\s.\-]", "", t)
    # STAGEFIX (Khanh 16/11): a room count alone ("Căn 2PN Tuy Lý Vương cho thuê rồi") is a
    # hint about which home, not a sign of a new post; price / area / phone still are.
    priced = bool(_PRICE.search(t))
    if _AREA.search(t) or _PHONE.search(digits) or (priced and broker_id is None):
        return None
    bedrooms = None
    m = _ROOMS.search(t)
    if m:
        bedrooms = int(re.match(r"\d", m.group(0)).group(0))
    from intake import parser as listing_parser
    from db import listing_rules
    if listing_parser._is_sale_post(raw) or listing_parser.looks_like_renter_request(raw):
        return None
    if listing_rules.search_step_applies(raw, ""):
        return None
    floor = None
    m = _FLOOR.search(t)
    if m:
        floor = int(m.group(1) or m.group(2))
    unit = None
    m = _UNIT_CODE.search(t)
    if m:
        unit = _compact(m.group(1))
    else:
        m = _UNIT_NUM.search(t)
        if m:
            unit = m.group(1)
    building = None
    try:
        from geo import buildings
        entry = buildings.find_home_building(raw)
        building = (entry or {}).get("name")
    except Exception:
        building = None
    notice = {"status": "deposited" if deposit else "rented", "building": building,
              "floor": floor, "unit": unit, "street": None, "bedrooms": bedrooms, "folded": t}
    if priced:
        match = _priced_notice_matches(broker_id, raw, notice)
        if not match:
            # FIX3 (28/11): "căn Võ Nguyên Giáp 8tr đã thuê" can mean a post still waiting for
            # its photos (paste_drafts), not a home yet. Matched there it is still a rented
            # notice (offer to drop that post), never a new post blocked by the 5-post cap.
            drafts = _priced_draft_matches(broker_id, raw, t)
            if not drafts:
                return None
            notice["draft_match"] = drafts
            return notice
        notice["price_match"] = match
    return notice


DRAFT_PRICE_TOLERANCE = 0.05  # ±5 %: "8tr" khớp bài 8tr, không khớp bài 9tr


def _priced_draft_matches(broker_id, raw, folded):
    """The broker's own posts waiting for photos whose price is the notice's price (±5 %) and whose
    street / building / ward / district the notice names; newest first. [] when none."""
    from intake import parser as listing_parser
    from db import paste_drafts
    price = _num((listing_parser.parse_listing(raw).get("fields") or {}).get("price_vnd"))
    if not (price and broker_id is not None):
        return []
    out = []
    for row in reversed(paste_drafts.list_paste_drafts(broker_id)):
        text = (row.get("raw_text") or "").strip()
        if not text:
            continue
        p = listing_parser.stated_fields(listing_parser.parse_listing(text))
        have = _num(p.get("price_vnd"))
        if not have or abs(have - price) > price * DRAFT_PRICE_TOLERANCE:
            continue
        if not (_text_names_street(p, folded) or _text_names_building(p, folded)
                or _text_names_area(p, folded)):
            continue
        out.append({**row, "parsed": p})
    return out[:MAX_OFFERED]


def _text_names_area(parsed, folded):
    for key in ("ward", "district", "area"):
        have = _fold(parsed.get(key)).strip()
        if len(have) >= 4 and re.search(
                r"(?<![a-z0-9])" + re.escape(have) + r"(?![a-z0-9])", folded):
            return True
    return False


def _num(value):
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _building_ok(parsed, notice):
    wanted = notice.get("building")
    have = str(parsed.get("building_name") or "").strip()
    if wanted:
        if not have:
            return False
        try:
            from geo.location_fields import canonical_building
            if canonical_building(have) == wanted:
                return True
        except Exception:
            pass
        return _fold(have) == _fold(wanted)
    return True


def _text_names_building(parsed, folded):
    have = _fold(parsed.get("building_name"))
    return len(have) >= 4 and re.search(r"(?<![a-z0-9])" + re.escape(have) + r"(?![a-z0-9])", folded) is not None


_STREET_PREFIX = re.compile(r"^(?:duong|pho|street|st\.?)\s+")


def _text_names_street(parsed, folded):
    """The notice names this home's street ("... Tuy Lý Vương cho thuê rồi")."""
    have = _STREET_PREFIX.sub("", _fold(parsed.get("street")).strip())
    return len(have) >= 4 and re.search(r"(?<![a-z0-9])" + re.escape(have) + r"(?![a-z0-9])", folded) is not None


def _bedrooms_ok(parsed, notice):
    wanted = notice.get("bedrooms")
    have = _num(parsed.get("bedrooms"))
    return wanted is None or have is None or have == wanted


def _unit_ok(listing, notice):
    unit = _compact(notice.get("unit"))
    if not unit:
        return True
    p = listing.get("parsed") or {}
    have = _compact(str(p.get("unit_number") or ""))
    if have:
        return have == unit or have.endswith(unit) or unit.endswith(have)
    return unit in _compact(_fold(listing.get("raw_text") or ""))


def find_targets(broker_id, notice):
    """{"live": [...], "already": [...]} of this broker's own homes the notice can mean (newest first)."""
    import db
    folded = notice.get("folded") or ""
    rows = db.list_broker_listings(broker_id, limit=200,
                                   statuses=LIVE_STATUSES + RENTED_STATUSES)
    rows = [r for r in rows if r.get("broker_id", broker_id) == broker_id]
    all_rows = rows
    has_hint = bool(notice.get("building") or notice.get("floor") is not None or notice.get("unit"))
    if not has_hint:
        # a building the catalog does not know but the broker's own homes do
        named = [r for r in rows if _text_names_building(r.get("parsed") or {}, folded)]
        if not named:
            # STAGEFIX: or a street only some of his homes are on
            named = [r for r in rows if _text_names_street(r.get("parsed") or {}, folded)]
        if named:
            rows = named
            has_hint = True
    if notice.get("bedrooms") is not None:
        rows = [r for r in rows if _bedrooms_ok(r.get("parsed") or {}, notice)]
    if notice.get("price_match"):
        keep = {r["id"] for r in notice["price_match"]}
        rows = [r for r in rows if r["id"] in keep]
        has_hint = True
    live, already = [], []
    for r in rows:
        p = r.get("parsed") or {}
        if has_hint:
            if not _building_ok(p, notice):
                continue
            fl = p.get("floor_number")
            if notice.get("floor") is not None and fl not in (None, "") and _num(fl) != notice["floor"]:
                continue
            if not _unit_ok(r, notice):
                continue
        status = r.get("status")
        if status == "rented" or (status == "deposited" and notice.get("status") == "deposited"):
            already.append(r)
        else:
            live.append(r)
    if not has_hint:
        already = []
    # RENTDRAFT (29/11): tên/đường/toà trong tin không khớp căn nào mà môi giới vẫn còn căn chưa thuê (kể cả nháp)
    # -> đưa các căn mới nhất làm nút chọn, không bắt môi giới mở danh sách rồi tìm lại.
    others = []
    if not live and not already:
        others = [r for r in all_rows if r.get("status") not in RENTED_STATUSES][:MAX_OFFERED]
    return {"live": live[:MAX_OFFERED], "already": already[:MAX_OFFERED], "others": others}
