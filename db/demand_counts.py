"""DEMANDHOOK: how many people are looking to rent, from a counts file written by an outside job.

Pure rules L1-L8 of .coord/demandhook-2026-11-29/spec.md.  Only counts come in (no names, phones,
links or post text).  TrueNest never writes the file.  Functions with no ``broker_id`` argument
touch no database.
"""
import datetime as dt
import json
import logging
import os
import time
from contextlib import closing

from . import vntime
from .core import connect

log = logging.getLogger(__name__)

DEFAULT_PATH = "/var/lib/radar-export/demand_counts.json"
MAX_AGE_SECONDS = 3 * 3600
PRICE_SLACK_NUM, PRICE_SLACK_DEN = 6, 5          # budget x 1.2 as an exact integer ratio
MIN_GAP_PEOPLE = 3
FUTURE_SLACK_SECONDS = 5 * 60                    # a file stamped further ahead than this is broken
EXTRA_DISTRICTS = ("Hội An",)                    # real search areas that are not one of OLD_DISTRICTS
_INFO_EVERY = 3600
_last_info = [0.0]


# ---------------------------------------------------------------- L1: reading the file
def _info_once_an_hour(message, *args):
    now = time.time()
    if now - _last_info[0] >= _INFO_EVERY:
        _last_info[0] = now
        log.info(message, *args)


def _epoch(now):
    if now is None:
        return time.time()
    if isinstance(now, (int, float)):
        return float(now)
    if now.tzinfo is None:
        now = now.replace(tzinfo=vntime.VN_TZ)
    return now.timestamp()


def _generated_ts(value):
    try:
        stamp = dt.datetime.fromisoformat(str(value))
    except (TypeError, ValueError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=vntime.VN_TZ)
    return stamp.timestamp()


def load_counts(path=None, now=None):
    """The counts dict, or None when the file is missing, malformed, schema != 1 or older than 3 h."""
    path = path or os.environ.get("DEMAND_COUNTS_PATH") or DEFAULT_PATH
    try:
        with open(path, "rb") as handle:
            data = json.loads(handle.read().decode("utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        _info_once_an_hour("demand counts file unreadable")
        return None
    windows = data.get("windows") if isinstance(data, dict) else None
    schema = data.get("schema") if isinstance(data, dict) else None
    if not isinstance(windows, dict) or type(schema) is not int or schema != 1:
        _info_once_an_hour("demand counts file has an unexpected shape")
        return None
    generated = _generated_ts(data.get("generated_at"))
    if generated is None or _epoch(now) - generated > MAX_AGE_SECONDS:
        _info_once_an_hour("demand counts file is older than 3 hours")
        return None
    if generated - _epoch(now) > FUTURE_SLACK_SECONDS:
        _info_once_an_hour("demand counts file is stamped in the future")
        return None
    return data


def window_of(counts, name):
    window = (counts or {}).get("windows", {}).get(name)
    return window if isinstance(window, dict) else None


# ---------------------------------------------------------------- districts
def district_from_code(value):
    """listing_rules.district_from_code plus the extra search areas (Hội An)."""
    from .listing_rules import district_code, district_from_code as old_district
    district = old_district(value)
    if district:
        return district
    wanted = district_code(str(value or ""))
    return next((d for d in EXTRA_DISTRICTS if district_code(d) == wanted), None)


def canon_district(name):
    """Old district name for any spelling geo.locations knows (via district_code), else None."""
    if isinstance(name, dict):
        name = name.get("value")
    if not name:
        return None
    return district_from_code(name)


def _cell_districts(cell):
    out = set()
    for name in cell.get("districts") or []:
        district = canon_district(name)
        if district:
            out.add(district)
    return out


def _cells(window):
    return [c for c in (window or {}).get("cells") or [] if isinstance(c, dict)]


def _people(cell):
    try:
        return max(0, int(cell.get("people") or 0))
    except (TypeError, ValueError):
        return 0


def _int(value):
    try:
        return None if value is None else int(value)
    except (TypeError, ValueError):
        return None


def count_people(window, districts):
    """L2: people who look at >= 1 district of the set; empty set = the city total. Never sums districts."""
    if not window:
        return 0
    wanted = {canon_district(d) for d in districts or []} - {None}
    if not districts:
        return max(0, _int(window.get("people_total")) or 0)
    return sum(_people(c) for c in _cells(window) if _cell_districts(c) & wanted)


# ---------------------------------------------------------------- listings vs cells
def _available(listings):
    from .listing_rules import AVAILABLE_LISTING_STATUSES
    return [l for l in listings or [] if l.get("status") in AVAILABLE_LISTING_STATUSES]


def _listing_facts(listing):
    """(district, bedrooms, price) of a listing, None where a value is missing."""
    parsed = listing.get("parsed") or {}
    try:
        beds = None if parsed.get("bedrooms") is None else float(parsed.get("bedrooms"))
    except (TypeError, ValueError):
        beds = None
    try:
        price = None if parsed.get("price_vnd") is None else float(parsed.get("price_vnd"))
    except (TypeError, ValueError):
        price = None
    return canon_district(parsed.get("district")), beds, price


def _complete_cell(cell):
    districts = _cell_districts(cell)
    bed_min, bed_max, budget = _int(cell.get("bed_min")), _int(cell.get("bed_max")), _int(cell.get("budget_bucket_m"))
    if not districts or bed_min is None or bed_max is None or budget is None:
        return None
    return districts, bed_min, bed_max, budget


def _fits(facts, cell_key):
    """L3: same district, bedrooms inside the range, price <= (bucket + 1 million) x 1.2."""
    district, beds, price = facts
    if cell_key is None or district is None or beds is None or price is None:
        return False
    districts, bed_min, bed_max, budget = cell_key
    if district not in districts or not bed_min <= beds <= bed_max:
        return False
    return price * PRICE_SLACK_DEN <= (budget + 1) * 1_000_000 * PRICE_SLACK_NUM


def match_stats(window, listings):
    """L3 + L4: people matched by at least one open listing (each cell once) and the best listing."""
    keyed = [(c, _complete_cell(c)) for c in _cells(window)]
    matched_cells, best = set(), None
    for listing in _available(listings):
        facts = _listing_facts(listing)
        hit = [i for i, (_c, key) in enumerate(keyed) if _fits(facts, key)]
        matched_cells.update(hit)
        people = sum(_people(keyed[i][0]) for i in hit)
        if people:
            rank = (people, listing.get("updated_at") or 0)
            if best is None or rank > best[0]:
                best = (rank, listing.get("id"))
    return {"matched": sum(_people(keyed[i][0]) for i in matched_cells),
            "top_listing_id": best[1] if best else None,
            "top_people": best[0][0] if best else 0}


# ---------------------------------------------------------------- L5: what people look for and the stock lacks
def price_band(budget_m):
    if budget_m < 7:
        return "dưới 7 triệu"
    if budget_m < 12:
        return "7–12 triệu"
    if budget_m < 20:
        return "12–20 triệu"
    return "từ 20 triệu"


def _bed_label(n):
    return "studio" if n == 0 else "%sPN" % n


def bed_phrase(bed_min, bed_max):
    if bed_min == bed_max:
        return _bed_label(bed_min)
    return "%s đến %s" % (_bed_label(bed_min), _bed_label(bed_max))


def _groups(window, districts, only_cells=None):
    """{(bed_min, bed_max, band): [people, matched?]} over complete cells in the districts."""
    wanted = {canon_district(d) for d in districts or []} - {None}
    out = {}
    for index, cell in enumerate(_cells(window)):
        key = _complete_cell(cell)
        if key is None or (wanted and not key[0] & wanted):
            continue
        group = (key[1], key[2], price_band(key[3]))
        entry = out.setdefault(group, [0, False])
        entry[0] += _people(cell)
        entry[1] = entry[1] or (only_cells is not None and index in only_cells)
    return out


def _group_dict(group, people):
    bed_min, bed_max, band = group
    return {"people": people, "bed_min": bed_min, "bed_max": bed_max, "band": band,
            "kind": bed_phrase(bed_min, bed_max)}


def missing_group(window, listings, districts):
    """L5: the biggest bed x price group in the districts that no open listing fits; None under 3 people."""
    keyed = [_complete_cell(c) for c in _cells(window)]
    matched = set()
    for listing in _available(listings):
        facts = _listing_facts(listing)
        matched.update(i for i, key in enumerate(keyed) if _fits(facts, key))
    groups = {g: v for g, v in _groups(window, districts, matched).items() if not v[1]}
    if not groups:
        return None
    group = max(groups, key=lambda g: (groups[g][0], g))
    return _group_dict(group, groups[group][0]) if groups[group][0] >= MIN_GAP_PEOPLE else None


def top_group(window, districts):
    """Biggest bed x price group in the districts (for the "most wanted" clause), else None."""
    groups = _groups(window, districts)
    if not groups:
        return None
    group = max(groups, key=lambda g: (groups[g][0], g))
    return _group_dict(group, groups[group][0])


# ---------------------------------------------------------------- L6: the broker's area
def set_area_code(broker_id, code, path=None):
    with closing(connect(path)) as conn:
        conn.execute("UPDATE brokers SET area_code = ? WHERE user_id = ?", (code, broker_id))
        conn.commit()


def get_area_code(broker_id, path=None):
    with closing(connect(path)) as conn:
        row = conn.execute("SELECT area_code FROM brokers WHERE user_id = ?", (broker_id,)).fetchone()
    return (row[0] if row else None) or None


def parse_area_code(start_arg):
    """The district code in a /start parameter ``k_<code>`` or ``ref_<id>__k_<code>``, else None."""
    from .listing_rules import district_code
    for part in str(start_arg or "")[:128].split("__"):
        if part.startswith("k_") and len(part) <= 64:
            district = district_from_code(part[2:])
            if district and district_code(district) == part[2:]:
                return part[2:]
    return None


def open_listings(broker_id):
    from .listings import list_broker_listings
    from .listing_rules import AVAILABLE_LISTING_STATUSES
    return list_broker_listings(broker_id, limit=100000, statuses=AVAILABLE_LISTING_STATUSES)


def broker_districts(broker_id, listings=None):
    """L6: up to 2 districts with most open listings; else the saved area code's district; else []."""
    counts = {}
    for listing in _available(open_listings(broker_id) if listings is None else listings):
        district = canon_district((listing.get("parsed") or {}).get("district"))
        if district:
            counts[district] = counts.get(district, 0) + 1
    if counts:
        return [d for d, _n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:2]]
    district = district_from_code(get_area_code(broker_id))
    return [district] if district else []


# ---------------------------------------------------------------- L8: wording
def area_phrase(districts):
    districts = list(districts or [])
    if len(districts) == 1:
        return "có tính " + districts[0]
    if len(districts) == 2:
        return "ở %s hoặc %s" % (districts[0], districts[1])
    return "ở Đà Nẵng"


def missing_field_of(listing):
    """First of district / bedrooms / price_vnd that an open listing lacks, else None."""
    parsed = listing.get("parsed") or {}
    for field in ("district", "bedrooms", "price_vnd"):
        if parsed.get(field) in (None, "", {}):
            return field
    return None


# ---------------------------------------------------------------- the two texts built from the numbers
def morning_block(counts, broker_id, pronoun):
    """A-3: {"lines": [...], "missing": (listing_id, field) | None} for the 24 h window, or None.

    All numbers are computed first, then joined.  No counts file -> None.  Zero numbers drop their line.
    """
    window = window_of(counts, "24h")
    if not window:
        return None
    from .listing_rules import listing_display_name
    listings = open_listings(broker_id)
    districts = broker_districts(broker_id, listings)
    people = count_people(window, districts)
    lines = []
    if listings:
        stats = match_stats(window, listings)
        if people:
            lines.append("Hôm qua %s người đang tìm thuê %s" % (people, area_phrase(districts)))
        if stats["matched"] and stats["top_people"]:
            top = next((l for l in listings if l.get("id") == stats["top_listing_id"]), None)
            name = listing_display_name((top or {}).get("parsed"))
            lines.append("%s người hợp ít nhất một căn của %s — căn hợp nhiều nhất: %s (%s người)"
                         % (stats["matched"], pronoun, name, stats["top_people"]))
        gap = missing_group(window, listings, districts)
        if gap:
            lines.append("%s người tìm %s %s mà danh mục %s chưa có"
                         % (gap["people"], gap["kind"], gap["band"], pronoun))
    elif people:
        lines.append("Hôm qua %s người đang tìm thuê %s — chuyển tiếp 1 bài là sáng mai có số người hợp căn"
                     % (people, area_phrase(districts)))
    if not lines:
        return None
    missing = None
    for listing in listings:
        field = missing_field_of(listing)
        if field:
            missing = (listing.get("id"), field)
            break
    return {"lines": lines, "missing": missing}


def onboarding_text(counts, broker_id, pronoun):
    """A-1: the sentence shown after sign-up (7-day window), or None when there is no number to show."""
    window = window_of(counts, "7d")
    if not window:
        return None
    districts = broker_districts(broker_id)
    people = count_people(window, districts)
    if not people:
        return None
    clause = ""
    top = top_group(window, districts)
    if top:
        clause = ", nhiều nhất là %s %s" % (top["kind"], top["band"])
    cap = pronoun.capitalize()
    return ("👀 7 ngày qua có %s người đang tìm thuê %s%s.\n"
            "%s đưa căn vào: có khách tìm căn hợp căn của %s, em báo ngay để %s gửi căn. "
            "Mỗi sáng em báo thêm bao nhiêu người đang tìm thuê hợp căn của %s.\n\n"
            "Cứ gửi text + ảnh như đăng group là được 📸"
            % (people, area_phrase(districts), clause, cap, pronoun, pronoun, pronoun))
