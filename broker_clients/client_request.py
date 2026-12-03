"""Read free-form renter requests without changing the broker query parser."""
import json
import logging
import re
import unicodedata
import calendar
import datetime as dt
from pathlib import Path

from geo import locations
from geo import cities
from core import config
from db import vntime

MIN_MONTHLY_BUDGET = 1_000_000
MAX_MONTHLY_BUDGET = 200_000_000


def __getattr__(name):
    if name == "USD_TO_VND":
        return config.USD_TO_VND
    raise AttributeError(name)
RANGE_SEP = r"(?:-|\u2013|\u2014|~|->|to|den|đến|tới|hoac|hoặc|or|,)"
RANGE_SEP = r"(?:-|–|—|~|to|den)"

def _load_landmark_areas():
    """Load only landmark-to-area claims that are sourced in ``data/``."""
    path = Path(cities.catalog_path("client_landmarks"))
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


LANDMARK_AREAS = _load_landmark_areas()
WORD_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
                "eleven": 11, "twelve": 12, "mot": 1, "hai": 2, "ba": 3,
                "bon": 4, "nam": 5}
NUMBER_WORD = r"\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|mot|hai|ba|bon|nam"
BED_UNIT = r"(?:bedrooms?|beds?|brs?|br|bdrs?|pn|phong ngu|ngu|bhk)"
DWELLING = r"(?:apartments?|apartment|flat|condo|studio|villa|house|home|place|somewhere|rental|room|boarding(?:\s+room)?|phong tro|can ho|chung cu|nha)"
AREA_NEGATION = r"(?:not(?:\s+(?:in|near))?|do(?:es)?\s+not\s+need\s+to\s+be\s+(?:in|near)|(?<!not )(?<!not too )far\s+from|(?<!khong )xa|except|avoid|no|khong(?:\s+can)?|tranh|tru)"
AREA_FILLER = r"(?:o|khu|khu vuc|o khu|in|the|area|near|really|around)"


def _norm(value):
    # Lower-case first: capital Đ becomes đ, then map it before decomposition.
    value = (value or "").lower().replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", value)
                   if not unicodedata.combining(c))


def _load_building_areas():
    """Index every catalogued building/project that has a location."""
    path = Path(cities.catalog_path("building_catalog"))
    with path.open(encoding="utf-8") as handle:
        catalog = json.load(handle)
    indexed = {}
    missing = []
    for building in catalog["buildings"]:
        if not building.get("district") or not building.get("ward"):
            missing.append(building.get("name", "(unnamed)"))
            continue
        for name in [building.get("name"), *building.get("aliases", [])]:
            phrase = _norm(name)
            if phrase:
                indexed.setdefault(phrase, []).append(building)
    logging.getLogger(__name__).info("client_request: %d building catalog entries lack ward or district", len(missing))
    return indexed


BUILDING_AREAS = _load_building_areas()


def _accented(value):
    """Lower-case without losing the chó/cho distinction."""
    return unicodedata.normalize("NFC", (value or "").lower())


def _vn_date(reference_time=None):
    """Return the Vietnam date for an optional message timestamp."""
    if reference_time is None:
        return vntime.today()
    if isinstance(reference_time, dt.datetime):
        if reference_time.tzinfo is not None:
            return reference_time.astimezone(vntime.VN_TZ).date()
        return reference_time.date()
    if isinstance(reference_time, (int, float)):
        return vntime.from_ts(reference_time).date()
    if isinstance(reference_time, dt.date):
        return reference_time
    raise TypeError("reference_time must be a date or datetime")


def _num(value):
    return int(value) if value.isdigit() else WORD_NUMBERS[value]


def _negated(t, start):
    return bool(re.search(r"(?:not|no|khong(?:\s+(?:can|phai|thue|lay|tim))?|dung\s+gui|tranh|tru)\s+(?:(?:a|an|the)\s+)?$",
                          t[max(0, start - 28):start]))


def _bedrooms(t):
    options = []
    combined_spans = []
    # N+1 denotes the two advertised choices, not a one-bedroom requirement.
    for m in re.finditer(r"\b(" + NUMBER_WORD + r")\s*\+\s*(" + NUMBER_WORD + r")\s*" + BED_UNIT + r"\b", t):
        if not _negated(t, m.start()):
            base = _num(m.group(1))
            options.extend((base, base + 1))
    for m in re.finditer(r"\b(" + NUMBER_WORD + r")\s*(?:" + RANGE_SEP + r"|/|or|hoac)\s*(" + NUMBER_WORD + r")\s*-?\s*" + BED_UNIT + r"\b", t):
        if not _negated(t, m.start()):
            lo, hi = _num(m.group(1)), _num(m.group(2))
            options.extend(range(min(lo, hi), max(lo, hi) + 1))
    for m in re.finditer(r"\b(" + NUMBER_WORD + r")\s+bedrooms?\s+(?:and|plus)\s+(" + NUMBER_WORD + r")\s+(?:study|office|rooms?)\b", t):
        if not _negated(t, m.start()):
            options.append(_num(m.group(1)) + _num(m.group(2)))
            combined_spans.append((m.start(), m.end()))
    for m in re.finditer(r"(?<![+\d])\b(?:at\s+least\s+)?(" + NUMBER_WORD + r")\s*(?:or\s+more)?\s*\+?\s*-?\s*" + BED_UNIT + r"\b", t):
        if any(a <= m.start() < b for a, b in combined_spans): continue
        if not _negated(t, m.start()):
            options.append(_num(m.group(1)))
    # Type words and the number can be glued in informal posts (e.g. can ho2).
    for m in re.finditer(r"(?:can ho|chung cu|apartment|flat|house|nha)\s*(" + NUMBER_WORD + r")\s*" + BED_UNIT + r"\b", t):
        if not _negated(t, m.start()): options.append(_num(m.group(1)))
    for m in re.finditer(r"\b(" + NUMBER_WORD + r")\s*-?\s*rooms?\b", t):
        if _negated(t, m.start()) or not re.search(r"\b(?:apartments?|flat|place|can ho|chung cu)\b", t):
            continue
        count = _num(m.group(1))
        if re.search(r"\bliving\s+room\b|phong\s+khach", t): count -= 1
        elif count == 1: count = 0
        options.append(max(0, count))
    # Studio is an option only when connected to a bedroom alternative.  This
    # avoids letting incidental "studio photos" lower an explicit requirement.
    studio_alt = re.search(r"\bstudio\b(?:\s*(?:or|hoac|hay|/|,|-|is also fine|cung duoc|deu duoc)\s*(?:a|an|one|can ho|apartment|the)?\s*){1,3}(" + NUMBER_WORD + r")\s*" + BED_UNIT +
                          r"|(" + NUMBER_WORD + r")\s*" + BED_UNIT + r"(?:\s*(?:or|hoac|hay|/|,|-|is also fine|cung duoc|deu duoc)\s*(?:a|an|one|can ho|apartment|the)?\s*){1,3}\bstudio\b", t)
    from intake.parser import studio_negated
    studio_is_negated = studio_negated(t)
    if studio_alt and not studio_is_negated:
        options.append(0)
    elif re.search(r"\bstudio\b", t) and not options and not studio_is_negated:
        options.append(0)
    options = sorted(set(options))
    return (options[0], options) if options else (None, [])


def _strip_phone_numbers(t):
    # Do not start a phone inside 4.500.000 or 4,500,000 monetary groups.
    return re.sub(r"(?<![\d.,])(?:\+?84|0)(?:[\s().-]*\d){8,10}(?!\d)", " [phone] ", t)


def _quantity(raw, million=False):
    if "\n" in raw or "\r" in raw:
        return None
    raw = re.sub(r"[ \t]", "", raw)
    if million and re.fullmatch(r"\d{1,2}(?:[.,]\d{3})", raw):
        return float(re.sub(r"[.,]", "", raw)) / 1000
    if re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", raw):
        return float(re.sub(r"[.,]", "", raw))
    return float(raw.replace(",", "."))


def _money_context(t, start, end):
    return bool(re.search(r"budget|max|up to|tops|toi da|khoang|around|gia|price|rent|vnd|thang|month|monthly|in total",
                          t[max(0, start - 35):min(len(t), end + 25)]))


def _code_before(t, start, accented=None):
    """RUIFIX15 3: True when the number at ``start`` follows a listing-code word (can so / code / id / mã căn)."""
    if re.search(r"(?:\bcan\s+so|\bcode|\bid)\s*:?\s*$", t[max(0, start - 20):start]):
        return True
    # "mã" is judged on the accented text: mà/má/mạ also fold to "ma" and are not a code word.
    return bool(accented is not None and len(accented) == len(t)
                and re.search(r"\bmã(?:\s+(?:căn|số))?\s*:?\s*$", accented[max(0, start - 20):start]))


def _full_digit_cue(t, start, end, accented=None):
    """RUIFIX12 B6: a full-digit amount is rent when a currency mark follows, a budget word precedes, or it is a bare x.xxx.xxx."""
    if re.match(r"\s*(?:d|dong|vnd|₫)(?![a-z0-9])", t[end:end + 8]):
        return True
    if _code_before(t, start, accented):
        return False  # RUIFIX15 3: a listing code written like a number is not money
    if re.search(r"(?:ngan\s*sach|duoi|tam|khong\s+qua)\s*:?\s*$", t[max(0, start - 20):start]):
        return True
    return bool(re.fullmatch(r"\d{1,3}(?:[.,]\d{3}){2,}", t[start:end]))


def _following_amount_label(t, start, end, pattern):
    """Find a nearby label only when this is its closest preceding amount."""
    after = t[end:min(len(t), end + 45)]
    boundary = re.search(r"[.!?\n\)\]]", after)
    if boundary:
        after = after[:boundary.start()]
    label = re.search(pattern, after)
    if not label:
        return None
    # A later amount in a list owns the label, not this one.  Only monetary
    # forms count here, so "for the 2 weeks" remains a label for this amount.
    between = after[:label.start()]
    another_amount = (r"(?:\$\s*)?\d+(?:[.,]\d+)*(?:\s\d{3})*\s*"
                      r"(?:trieu\b|tr\b|mil(?:lion)?s?\b|mln\b|m\b|cu\b|k\b|vnd\b|usd\b|dollars?\b)"
                      r"|\$\s*\d|\d{1,3}(?:[.,\s]\d{3})+")
    return None if re.search(another_amount, between) else label


def _per_person_label(t, accented, start, end):
    """A per-person label is local, and Vietnamese needs the circumflex."""
    after = t[end:min(len(t), end + 45)]
    original = accented[end:min(len(accented), end + 45)]
    boundary = re.search(r"[.!?\n\)\]]", after)
    if boundary:
        after, original = after[:boundary.start()], original[:boundary.start()]
    label = r"(?:per\s+person|per\s+head|a\s+person|mỗi\s+người)"
    # Keep FILTER7's short price phrasing, but do not scan arbitrary later text.
    return bool(re.match(r"\s+(?:(?:cho|for)\s+)?moi\s+nguoi\b", after) or
                re.match(r"\s*(?:(?:vnd|usd|dollars?)\s+)?(?:(?:for|per)\s+)?(?:per\s+|each\s+|a\s+)?person\b", after) or
                re.match(r"\s*(?:per\s+head|/\s*(?:per\s+)?person|/\s*nguoi)\b", after) or
                re.match(r"\s*(?:mỗi\s+người|a\s+person)\b", original) or
                re.match(r"\s+(?:(?:rate|price)\s+)?(?:is|was|are|costs?|charged|for)\s+(?:charged\s+)?" + label + r"\b", original) or
                re.match(r"\s+(?:rate|price)\s+" + label + r"\b", original))


def _price_basis(t, accented, start, end):
    before = t[max(0, start - 24):start]
    if _per_person_label(t, accented, start, end): return "per_person"
    if _following_amount_label(t, start, end, r"(?:\b(?:per|for|a|the|whole|moi|mot|cho)\s*|/\s*)(?:(?:a|the|whole)\s*)*(?:\d+\s*)?(?:nights?|days?|weeks?|dem|ngay|tuan)\b|\bweekly\b") or re.search(r"\bweekly\s+(?:rate|price)\s+(?:is|:)?\s*$", before):
        return "non_monthly"
    return None


# RUIFIX7 A1: a deposit or a service fee is not the rent.  "chi phi" (= rent) stays a budget.
_DEPOSIT_OR_FEE_BEFORE = re.compile(
    r"(?:\b(?:dat\s+)?(?:tien\s+)?(?:coc|giu\s+cho)|\bdeposit|(?<!chi\s)\bphi\b(?:\s+[a-z]+){0,2})[\s:=\-–(\[{【]*(?:la\s+|of\s+|is\s+)?$")


_DEPOSIT_NEGATED = re.compile(r"(?:\bkhong|\bko|\bmien|\bkhoi|\bno|\bwithout|\bdon'?t|\bdo\s+not|\bwith\s+no)(?:\s+(?:can|phai|yeu|cau|co|dat|tien|need|needed|required)){0,2}\s+$")


def _deposit_or_fee_before(t, start):
    """True when the amount at ``start`` directly follows a deposit / fee word (not a negated one)."""
    window = t[max(0, start - 40):start]
    found = _DEPOSIT_OR_FEE_BEFORE.search(window)
    return bool(found) and not _DEPOSIT_NEGATED.search(window[:found.start()])


# RUIFIX7 A2: "under 15m" / "below 9m" is a ceiling; "under 500m from the beach" is a distance.
_UNDER_CEILING = re.compile(r"\b(?:under|below|less than|up to|at most)\s+(\d+(?:[.,]\d+)?)\s*"
                            r"(?:tr|million|mil|m)\b(?!\s*(?:from|away|to\b|walk))")


def under_ceiling(t):
    """Ceiling in VND from the folded text ``t`` ("under 15m"), or None.  Shared with parser.parse_query."""
    m = _UNDER_CEILING.search(t)
    if not m: return None
    return float(m.group(1).replace(",", ".")) * 1_000_000


_SINGLE_CAP_BEFORE = re.compile(r"(?:\bduoi|\bden|\btu|\bhon|\btoi\s*da|\bmax(?:imum)?|\bkhong\s+(?:qua|vuot)|\bunder|\bbelow|\bup\s*to|\bat\s+most|\bless\s+than|\bno\s+more\s+than|\bwithin|\bcap|<=?)\s*(?:la\s+|khoang\s+)?$")
# MATCHFIX1: a unit word may sit between the amount and the cap word ("18 million VND or less", "18tr/month max").
_SINGLE_CAP_AFTER = re.compile(r"(?:\s*(?:/\s*(?:thang|month)|(?:a|per|mot|moi)\s+(?:thang|month)|vnd|dong|d\b|₫|đ))*\s*(?:tro\s+xuong|do\s+lai|tro\s+lai|max\b|toi\s*da|or\s+(?:less|under|below)|and\s+(?:under|below))")

# MATCHFIX1b: "15tr tro len" / "15 million or more" after the amount is a FLOOR (min), never a ceiling.
_FLOOR_AFTER = re.compile(r"(?:\s*(?:/\s*(?:thang|month)|(?:a|per|mot|moi)\s+(?:thang|month)|vnd|dong|d\b|₫|đ))*\s*(?:tro\s+len|\+|or\s+(?:more|above|over)|and\s+(?:more|above|over|up))(?![a-z0-9])")


def _budgets(t, accented=None, dropped=None):
    """``dropped`` (optional list): receives the VND amounts skipped as deposit / holding / fee or listing code (HOLDAI)."""
    t = _strip_phone_numbers(t); accented = _strip_phone_numbers(accented or t); entries = []
    unit = r"(?:trieu\b|tr\b|mil(?:lion)?s?\b|mln\b|m\b|cu\b)"
    amount = r"\d+(?:[.,]\d+)*(?:[ \t]\d{3})*"
    def period_at(start, end):
        m = _following_amount_label(t, start, end, r"(?:\b(?:per|for|a|the|whole|moi|mot|cho)\s*|/\s*)(?:(?:a|the|whole)\s*)*(?:(?P<n>\d+)\s*)?(?P<label>nights?|days?|weeks?|dem|ngay|tuan)\b|\bweekly\b")
        if not m: return None
        if m.group("label") is None: return "week"
        n, label = m.group("n"), m.group("label"); label = {"dem":"nights", "ngay":"days", "tuan":"weeks"}.get(label, label)
        return f"{n}_{label}" if n else label.rstrip("s")
    def record(lo, hi, currency, start, end, cap=False):
        if lo is None or hi is None: return
        if _deposit_or_fee_before(t, start):
            if dropped is not None: dropped.extend((lo, hi))
            return
        basis = _price_basis(t, accented, start, end)
        if not basis and not period_at(start, end):
            before = t[max(0, start - 24):start]
            if re.search(r"(?:\bfrom|\bat\s+least|\btren|\bover|(?<!no )(?<!not )\bmore\s+than|\bminimum|\bmin|\bstarting\s+at|\bstarting\s+from)\s*$", before):
                basis = "floor"
        if not basis and not period_at(start, end) and _FLOOR_AFTER.match(t[end:end + 40]): basis = "floor"
        approximate = bool(re.search(r"(?:\baround|\babout|\bapproximately|\bapprox(?:imately)?|\broughly|~)\s*$", t[max(0, start - 24):start]))
        # MATCHFIX1: a plain ceiling word after the amount ("or less", "tro xuong") beats around / about / khoang.
        if approximate and (_SINGLE_CAP_AFTER.match(t[end:end + 40]) or basis == "floor"): approximate = False
        # V6 (Khanh 17/11): one plain amount with no cap / floor cue ("ngan sach 15 trieu") means
        # "about 15tr", not "under 15tr".  Cap cues (duoi, den, toi da, max, under...) keep a hard max.
        if (not approximate and not cap and lo == hi and not basis and not period_at(start, end)
                and not _SINGLE_CAP_BEFORE.search(t[max(0, start - 24):start])
                and not _SINGLE_CAP_AFTER.match(t[end:end + 24])):
            approximate = True
        entries.append([lo, hi, currency, start, end, basis, period_at(start, end), approximate])
    def scaled(raw, currency):
        value = _quantity(raw, currency == "million")
        return None if value is None else value * ({"vnd":1, "usd":config.USD_TO_VND, "million":1_000_000}[currency])
    range_spans=[]
    for m in re.finditer(r"(?<![\d.,])\$\s*(\d+(?:[.,]\d+)*(?:[ \t]\d{3})*)\s*" + RANGE_SEP + r"\s*\$?\s*(\d+(?:[.,]\d+)*(?:[ \t]\d{3})*)", t):
        record(scaled(m.group(1), "usd"), scaled(m.group(2), "usd"), "usd", m.start(), m.end()); range_spans.append((m.start(), m.end()))
    for m in re.finditer(r"(?<![a-z0-9])(?:usd\b|dollars?\b)\s*(\d+(?:[.,]\d+)*(?:[ \t]\d{3})*)\s*" + RANGE_SEP + r"\s*(?:usd\b|dollars?\b)\s*(\d+(?:[.,]\d+)*(?:[ \t]\d{3})*)", t):
        record(scaled(m.group(1), "usd"), scaled(m.group(2), "usd"), "usd", m.start(), m.end()); range_spans.append((m.start(), m.end()))
    for m in re.finditer(r"(?<![\d.,])(\d+(?:[.,]\d+)*(?:[ \t]\d{3})*)\s*" + RANGE_SEP + r"\s*(\d+(?:[.,]\d+)*(?:[ \t]\d{3})*)\s*(vnd\b|d\b|usd\b|dollars?\b|\$)", t):
        if re.search(r"(?:trieu|tr|mil|mln|m)\s*[-~]\s*$", t[m.start(1):m.start(2)]):
            continue
        c = "vnd" if m.group(3) == "d" or m.group(3).startswith("vnd") else "usd"
        lo, hi = scaled(m.group(1), c), scaled(m.group(2), c)
        if lo is None or hi is None: continue
        shared_unit = c == "vnd" and re.fullmatch(r"\d{1,3}", m.group(1)) and re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", m.group(2))
        if shared_unit:
            lo *= 1_000_000
            # The abbreviated lower bound expresses the same total range, not
            # an independently requested floor; retain the upper cap only.
            lo = hi
        record(lo, hi, c, m.start(),m.end()); range_spans.append((m.start(),m.end()))
    for m in re.finditer(r"(?<![\d.,])(\d+(?:[.,]\d+)?)\s*" + unit + r"\s*[-~]\s*(\d+(?:[.,]\d+)?)\s*" + unit + r"(?:\s+vnd\b)?", t):
        record(scaled(m.group(1), "million"), scaled(m.group(2), "million"), "vnd", m.start(), m.end()); range_spans.append((m.start(), m.end()))
    for m in re.finditer(r"(?<![\d.,])(?:(?:between\s+)?(\d+(?:[.,]\d+)?)\s*" + RANGE_SEP + r"\s*(\d+(?:[.,]\d+)?)|between\s+(\d+(?:[.,]\d+)?)\s+and\s+(\d+(?:[.,]\d+)?))\s*" + unit, t):
        lo_raw, hi_raw = (m.group(1), m.group(2)) if m.group(1) is not None else (m.group(3), m.group(4))
        record(scaled(lo_raw,"million"),scaled(hi_raw,"million"),"vnd",m.start(),m.end()); range_spans.append((m.start(),m.end()))
    for m in _UNDER_CEILING.finditer(t):
        if any(start <= m.start(1) < end for start,end in range_spans): continue
        v = under_ceiling(m.group(0)); record(v, v, "vnd", m.start(), m.end(), cap=True)
    for m in re.finditer(r"(?<![\d.,])(" + amount + r")\s*(" + unit + r")(?![a-z0-9])", t):
        if any(start <= m.start() < end for start,end in range_spans): continue
        if m.group(2) == "m" and (not _money_context(t,m.start(),m.end()) or re.match(r"\s*(?:from|away|to\s+the\s+beach|sqm|m2|square)\b",t[m.end():])): continue
        record(scaled(m.group(1),"million"),scaled(m.group(1),"million"),"vnd",m.start(),m.end())
    # k is thousand VND only in a price/period context; its corpus count is 4.
    for m in re.finditer(r"(?<![\d.,])(\d+(?:[.,]\d+)?)\s*k\b", t):
        if _money_context(t, m.start(), m.end()) or _price_basis(t, accented, m.start(), m.end()) or period_at(m.start(), m.end()):
            value = _quantity(m.group(1))
            if value is not None:
                record(value * 1_000, value * 1_000, "vnd", m.start(), m.end())
    for m in re.finditer(r"(?<![\d.,])(\d{1,3}(?:[., \t]\d{3})+|\d{7,})(?!\d|[.,]\d)", t):
        if any(start <= m.start() < end for start,end in range_spans): continue
        value = _quantity(m.group(1))
        if value is not None and dropped is not None and _code_before(t, m.start(), accented): dropped.append(value)
        if value is not None and (_money_context(t,m.start(),m.end()) or _full_digit_cue(t,m.start(),m.end(),accented)): record(value,value,"vnd",m.start(),m.end())
    for m in re.finditer(r"\$\s*(\d[\d,]*(?:\.\d+)?)|(\d[\d,]*(?:\.\d+)?)\s*(?:\$|usd\b|dollars?\b)", t):
        if any(start <= m.start() < end for start,end in range_spans): continue
        value = _quantity(m.group(1) or m.group(2))
        if value is not None:
            v = value * config.USD_TO_VND; record(v,v,"usd",m.start(),m.end())
    # A repeated amount before its single local label is a restatement, not a
    # separate monthly budget.  Do not carry labels across sentence boundaries.
    for entry in entries:
        if entry[5] or entry[6]:
            continue
        for labelled in entries:
            if labelled[3] <= entry[3] or (labelled[0], labelled[1], labelled[2]) != tuple(entry[:3]):
                continue
            if re.search(r"[.!?\n\)\]]", t[entry[4]:labelled[4]]):
                continue
            entry[5], entry[6] = labelled[5], labelled[6]
            break
    monthly = []; people = []; periods = []
    for lo, hi, currency, _start, _end, basis, period, _approximate in entries:
        if basis == "per_person": people.append((lo, hi, currency))
        elif basis == "non_monthly" or period: periods.append((lo, hi, currency, period or "period"))
        elif MIN_MONTHLY_BUDGET <= lo <= MAX_MONTHLY_BUDGET and MIN_MONTHLY_BUDGET <= hi <= MAX_MONTHLY_BUDGET: monthly.append((lo, hi, currency, basis, _approximate))
    def choose(items): return [x for x in items if x[2] == "vnd"] or items
    monthly, people, periods = choose(monthly), choose(people), choose(periods)
    low = min((x[0] for x in monthly if x[0] != x[1]), default=None)
    high = max((x[1] for x in monthly), default=None)
    floors = [x[0] for x in monthly if x[3] == "floor"]
    if floors:
        floor_low = min(floors)
        non_floor_high = max((x[1] for x in monthly if x[3] != "floor"), default=None)
        if non_floor_high is None:
            low = floor_low
            high = None if all(x[0] == x[1] for x in monthly if x[3] == "floor") else high
        elif floor_low <= non_floor_high:
            low, high = floor_low, non_floor_high
        else:
            low, high = None, max(x[1] for x in monthly)
    budget_approx = len(monthly) == 1 and monthly[0][0] == monthly[0][1] and monthly[0][4]
    return (low, high,
            [min(x[0] for x in people),max(x[1] for x in people)] if people else None,
            max(periods,key=lambda x:x[1]) if periods else None,
            budget_approx)


def read_budget(text):
    """Read one free-text budget for both broker and renter client flows."""
    low, high, people, period, budget_approx = _budgets(_norm(text), _accented(text))
    return {"min_price": low, "max_price": high,
            "people": people, "period": period,
            "budget_approx": budget_approx}


def not_budget(amount, text):
    """HOLDAI: True when ``amount`` (VND) is a number the rule reader skips in ``text`` (deposit / holding / fee / listing
    code) and the rule reader does not also read it as the budget.  Shared by the AI demand reader."""
    if not isinstance(amount, (int, float)) or isinstance(amount, bool): return False
    skipped = []
    low, high, *_ = _budgets(_norm(text), _accented(text), skipped)
    same = lambda x: x is not None and abs(x - amount) < 1
    return any(same(x) for x in skipped) and not (same(low) or same(high))


VISIT_CUE = r"(?:\bvisited\b|\bwent\s+to\b|\bda\s+(?:di|tham)\b)"
# Words that end a past-visit clause: the renter turns to what is wanted now.
VISIT_END = r"(?:[.!?;\n]|\b(?:gio|bay\s+gio|hien\s+tai|hien\s+gio|now|but|nhung|however|muon|need|want\w*|looking|tim|prefer\w*|thich)\b|\bcan(?!\s+ho)\b)"
# Cues that start a new request: they close an exclusion list.
REQUEST_CUE = (r"(?:\bcan(?!\s+ho)\b|\bmuon\b|\bneed\b|\bwant\w*|\blooking\b|\bseeking\b|\btim\b|\bprefer\w*|\bthich\b|"
               r"\bbut\b|\bhowever\b|\bnhung\b|\bbudget\b|\bngan\s+sach\b|\bprice\b|\bgia\s+ca\b|\bhope\b|\bmong\b|"
               r"\bwould\s+like\b|\bi'?d\s+like\b|(?:(?<=[.!?])|(?<=[.!?]\s))(?:o|in|at|near|gan|tai|khu)\b)")
EXCLUSION_CUE = (r"(?:khong\s+muon|khong\s+lay|tranh|dung\s+gui|khong\s+gan|not\s+near|avoid|do\s+not\s+send|don'?t\s+send|"
                 r"please\s+do\s+not\s+offer|do\s+not\s+offer|don'?t\s+offer|does(?:n't|\s+not)\s+need\s+to\s+be\s+(?:in|near))\b")
# CLIENTREAD (Khanh 28/11): list-style exclusions ("Không quan tâm đến: Sam Towers, Hiyori",
# "Not interested in: ...", "trừ các tòa ..."). Unlike EXCLUSION_CUE these stop at the end of their own
# line or sentence, so a later wanted area is never swallowed.
LIST_EXCLUSION_CUE = (r"(?:khong\s+quan\s+tam(?:\s+(?:den|toi))?|not\s+interested\s+in|khong\s+gioi\s+thieu|"
                      r"tru(?:\s+cac)?\s+(?:toa\s+nha|toa|du\s+an|chung\s+cu)|loai\s+tru|excluding|exclude[ds]?|"
                      r"except(?:\s+for)?|no\s+(?:buildings?|projects?|towers?)(?:\s+(?:like|such\s+as))?|"
                      r"khong\s+(?:lay|nhan)\s+(?:cac\s+)?(?:toa|du\s+an|chung\s+cu))\b")
# CLIENTREAD: a named list of wanted buildings ("Các tòa nhà ưu tiên: ...", "Preferred buildings: ...").
PREFERRED_CUE = (r"(?:(?:cac\s+)?(?:toa(?:\s+nha)?|du\s+an|chung\s+cu)\s+uu\s+tien|"
                 r"uu\s+tien\s+(?:cac\s+)?(?:toa(?:\s+nha)?|du\s+an|chung\s+cu)|"
                 r"preferred\s+(?:buildings?|projects?|towers?|condos?|complex(?:es)?)|"
                 r"prefer(?:red)?\s+(?:these\s+)?(?:buildings?|projects?))\b")
_LIST_ITEM_SPLIT = re.compile(r"\s*(?:,|/|;|&|\+|\band\b|\bor\b|\bva\b|\bhoac\b|\bhay\b)\s*")
# Owner decision 20/10/2026: these two say nothing about the centre.
CENTRE_NO_INFO = (r"(?:khong\s+qua\s+xa|not\s+too\s+far\s+from|khong\s+can\s+(?:phai\s+)?o|"
                  r"(?:does(?:n't|\s+not)|do(?:n't|\s+not)|no)\s+need\s+(?:to\s+be\s+)?(?:in|near|at)|"
                  # RENTERINTAKEA 03/12: "outside / far from / away from / X minutes from" the centre is not a request for it.
                  r"(?:(?<![a-z])ngoai|(?<![a-z])xa|(?<![a-z])cach|outside(?:\s+of)?(?:\s+the)?|"
                  r"(?:away|far)\s+from(?:\s+the)?)(?=\s*$))")


def _span_after(t, cue_re, end_re):
    """(start, end) pairs: from each cue to the first end marker after it."""
    spans = []
    for cue in re.finditer(cue_re, t):
        end = re.search(end_re, t[cue.end():])
        spans.append((cue.end(), cue.end() + end.start() if end else len(t)))
    return spans


def _exclusion_spans(t):
    """A 'do not send ...' list runs across commas and line breaks until a
    sentence that asks for something."""
    spans = []
    for cue in re.finditer(EXCLUSION_CUE, t):
        pos = cue.end(); end = len(t)
        request = re.compile(REQUEST_CUE).search(t, pos)
        if request:
            between = t[pos:request.start()]
            stop = max(between.rfind(d) for d in ".!?")
            end = request.start() if stop < 0 else pos + stop + 1
        spans.append((pos, end))
    spans.extend(_list_spans(t, LIST_EXCLUSION_CUE))
    return spans


def _list_spans(t, cue_re):
    """CLIENTREAD: (start, end) of the list after each cue: to the end of the line or sentence; a cue
    followed only by ':' and a line break runs over the following bullet lines up to a blank line."""
    spans = []
    for cue in re.finditer(cue_re, t):
        pos = cue.end()
        head = re.match(r"[ \t]*:?[ \t]*\n", t[pos:])
        if head:
            block = re.search(r"\n[ \t]*\n", t[pos + head.end():])
            end = pos + head.end() + block.start() if block else len(t)
        else:
            stop = re.search(r"[.!?;\n]", t[pos:])
            end = pos + stop.start() if stop else len(t)
        spans.append((pos, end))
    return spans


def _known_area_matches(t):
    data=locations._load(); phrases=set(data["ward_by_norm"])|set(data["legacy_by_norm"])|set(data["old_unit_by_norm"])|set(data["alias_by_norm"]); found=[]
    visit_spans = _span_after(t, VISIT_CUE, VISIT_END)
    def past_visit(start):
        # Only the areas inside the visit clause are history; what follows
        # "now"/"giờ cần" stays wanted.
        return any(a <= start < b for a, b in visit_spans)
    for phrase in phrases:
        for m in re.finditer(r"(?<![a-z0-9])"+re.escape(phrase)+r"(?![a-z0-9])",t):
            if past_visit(m.start()):
                continue
            area=locations.guess_area(phrase)
            if phrase in data["alias_by_norm"]:
                alias=data["alias_by_norm"][phrase]
                area=locations.area_levels(district=alias.get("old_district"), ward=alias.get("new_unit"))
            elif phrase in data["old_unit_by_norm"]:
                choices=[x for x in data["old_unit_by_norm"][phrase] if x.get("origin") == "danang_old"]
                if len(choices) == 1:
                    area=locations.area_levels(ward=choices[0]["new_unit"])
            if area.get("ward") and not area.get("district"):
                area=locations.area_levels(ward=area["ward"])
                # The merger catalogue can map one new ward to several former
                # districts.  A former urban ward is the compatible district.
                entry=data["unit_map"].get(_norm(area.get("ward")), {})
                urban=[x.get("old_district") for x in entry.get("old_units", []) if x.get("kind") == "phường"]
                if urban: area["district"]=urban[0]
            if area.get("district") or area.get("ward"): found.append((m.start(),m.end(),dict(area),phrase,"area"))
    street_phrases=set(data.get("street_by_norm", {}))
    def catalog_area(building):
        """Apply the ward merge table to a catalogued building location."""
        choices=[x for x in data["old_unit_by_norm"].get(_norm(building["ward"]), [])
                 if x.get("origin") == "danang_old"]
        ward=choices[0]["new_unit"] if len(choices) == 1 else building["ward"]
        return locations.area_levels(building["district"], ward)
    # Chủ dự án quyết 19/10/2026: these are a request for central Hải Châu.
    for m in re.finditer(r"(?<![a-z0-9])(?:trung\s+tam|city\s+cent(?:er|re)|downtown)(?![a-z0-9])", t):
        # The hedge covers the whole list after it ("not too far from the beach or
        # the centre"), up to a new request.
        window = t[max(0, m.start()-90):m.start()]
        hedge = [h for h in re.finditer(CENTRE_NO_INFO, window)]
        if hedge:
            tail = window[hedge[-1].end():]
            if not re.search(r"[.;!?\n]", tail) and not re.compile(REQUEST_CUE).search(tail):
                continue
        found.append((m.start(), m.end(), locations.area_levels("hai chau", "hai chau"), "city_center", "area"))
    for phrase, landmark in LANDMARK_AREAS.items():
        for m in re.finditer(r"(?<![a-z0-9])"+re.escape(phrase)+r"(?![a-z0-9])",t):
            if past_visit(m.start()):
                continue
            local=t[max(0, m.start()-45):min(len(t), m.end()+45)]
            # FPT is often an internet provider, not a place request.
            if phrase == "fpt" and re.search(r"(?:mang|wifi|telecom|cap\s+quang)", local):
                continue
            # A past visit is history, not a location preference.
            if re.search(r"(?:da\s+(?:di|tham)|visited|went\s+to)\s*$", t[max(0, m.start()-35):m.start()]):
                continue
            # A landmark may be a complete name, but not the trailing words of
            # a longer catalogued street (for example Tran Bach Dang).
            if phrase == "bach dang" and any(street.endswith(" "+phrase) and re.search(
                    r"(?<![a-z0-9])"+re.escape(street)+r"(?![a-z0-9])", t)
                   for street in street_phrases):
                continue
            levels_list=landmark.get("areas", [landmark])
            if phrase in {"song han", "cau song han", "han river"} and re.search(r"phia\s+dong|bo\s+dong|east\s+(?:side|of)|ben\s+son\s+tra", local):
                # Do not infer a bank: retain only the east-bank area supplied
                # by the landmark source itself.
                levels_list=[x for x in levels_list if _norm(x["district"]) == "son tra"]
            for levels in levels_list:
                found.append((m.start(),m.end(),locations.area_levels(levels["district"], levels["ward"]),phrase,"landmark"))
    # Building/project locations come exclusively from the complete catalog.
    for phrase, buildings in BUILDING_AREAS.items():
        for m in re.finditer(r"(?<![a-z0-9])"+re.escape(phrase)+r"(?![a-z0-9])", t):
            # Do not let a short project alias consume the first word of a
            # neighbouring, more specific project name ("Wyndham Golden Bay").
            if any(other != phrase and re.match(r"\s+" + re.escape(other) + r"(?![a-z0-9])", t[m.end():])
                   for other in BUILDING_AREAS):
                continue
            if past_visit(m.start()):
                continue
            if any(street.endswith(" "+phrase) and re.search(r"(?<![a-z0-9])"+re.escape(street)+r"(?![a-z0-9])", t)
                   for street in street_phrases):
                continue
            for building in buildings:
                found.append((m.start(), m.end(), catalog_area(building), building["name"], "building"))
    # FPT is the sole intentionally fuzzy landmark; it is common as FTP.
    for m in re.finditer(r"(?<![a-z0-9])ftp(?![a-z0-9])",t):
        landmark=LANDMARK_AREAS["fpt"]
        found.append((m.start(),m.end(),locations.area_levels(landmark["district"], landmark["ward"]),"fpt","landmark"))
    # Prefer the longest geographical phrase at a shared span.  A short street
    # or place name inside it is not a second district.
    found.sort(key=lambda x: (-(x[1] - x[0]), x[0]))
    kept=[]
    for item in found:
        if not any(other[0] <= item[0] and item[1] <= other[1]
                   and (other[0], other[1]) != (item[0], item[1]) for other in kept):
            kept.append(item)
    return sorted(kept,key=lambda x:(x[0],-(x[1]-x[0])))


def _area(t, ranges=None):
    included=[]; excluded=[]
    matches=_known_area_matches(t); exclusion_spans=_exclusion_spans(t)
    kinds={}
    prev_end=None; prev_excluded=False
    for start,_end,area,name,kind in matches:
        display = name if kind == "building" else ((area.get("ward") or area.get("district")) if kind != "landmark" else (name.upper() if len(name) <= 4 else name.title()))
        level="building" if kind == "building" else ("landmark" if kind == "landmark" else ("ward" if area.get("ward") else "district"))
        entry={"name":display,"district":area.get("district"),"ward":area.get("ward")}
        before=t[max(0,start-45):start]
        exclusion = (re.search(AREA_NEGATION+r"(?:\s+"+AREA_FILLER+r"){0,4}\s*$", before) or
                     any(a <= start < b for a, b in exclusion_spans))
        # CLIENTREAD: "not Sam Towers, Hiyori" - a name joined to an excluded one only by a list
        # connector is excluded too.
        if (not exclusion and prev_excluded and prev_end is not None and prev_end <= start
                and re.fullmatch(r"\s*(?:,|/|&|\band\b|\bor\b|\bva\b|\bhoac\b)\s*", t[prev_end:start])):
            exclusion = True
        prev_end=_end; prev_excluded=bool(exclusion)
        target=excluded if exclusion else included
        if target is excluded:
            if ranges is not None:
                ranges.append((start, _end))
            entry={**entry,"level":level}
            if kind == "building":
                # CLIENTREAD: a building is excluded by its own name (the phrase as written), never by its ward.
                entry["alias"]=t[start:_end]
        if entry not in target:
            target.append(entry); kinds[id(entry)]=kind
    # Only the named level is excluded: excluding a ward/landmark preserves a
    # positive district request.
    excluded_levels=[(x["district"],x["ward"],x["level"]) for x in excluded]
    included=[x for x in included if not any(
        x["district"] == district and (level == "district" or (level == "ward" and x["ward"] == ward))
        for district, ward, level in excluded_levels)]
    # Explicit areas remain authoritative for the primary value, while a
    # sourced landmark contributes its additional area(s).  De-duplicate the
    # area value, preserving the first mention and never deleting an explicit
    # request just because a landmark was also named.
    deduped=[]; seen=set()
    for entry in included:
        # CLIENTREAD: two named buildings in one ward (Sun Ponte + The Monarchy) stay two choices.
        key=(entry["district"], entry["ward"], entry["name"] if kinds.get(id(entry)) == "building" else None)
        if key not in seen:
            deduped.append(entry); seen.add(key)
    return deduped,excluded


def _beach_requested(t):
    """Return whether an English beach clause is a required area filter."""
    optional = re.compile(
        r"\b(?:not\s+(?:so\s+|that\s+|very\s+)?important|"
        r"no\s+matter|does\s+not\s+matter|doesn['’]?t\s+matter|"
        r"not\s+(?:a\s+)?(?:top\s+)?(?:priority|requirement|must|"
        r"necessary|essential|required|mandatory)|would\s+be\s+"
        r"(?:nice|great|good)|nice\s+to\s+have|a\s+(?:plus|bonus)|"
        r"optional)\b")
    beach = re.compile(r"\b(?:beach(?:es)?|beachside|beachfront)\b")
    exclusions = _exclusion_spans(t)
    for match in beach.finditer(t):
        if re.search(r"\b(?:an\s+bang|cua\s+dai)\s+beach\b", t[max(0, match.start()-20):match.end()+5]):
            continue
        if any(a <= match.start() < b for a, b in exclusions):
            continue
        if re.search(r"\b(?:except|exclude|excluding)\b.{0,35}\bbeach\b",
                     t[max(0, match.start()-45):match.end()]):
            continue
        start = max([t.rfind(ch, 0, match.start()) for ch in ".,;!?\n()"] + [-1]) + 1
        end_points = [p for p in (t.find(ch, match.end()) for ch in ".,;!?\n()") if p >= 0]
        clause = t[start:min(end_points or [len(t)])]
        before = t[max(start, match.start()-55):match.start()]
        neutral_distance = re.search(r"\bnot\s+(?:too\s+)?far\s+from\b", before)
        generic_negation = re.search(
            r"\b(?:not|no|without|never|nor)\b(?:\s+\w+){0,6}\s+beach(?:es)?\b",
            before + match.group(0))
        negation_before = re.sub(r"\bnot\s+(?:too\s+)?far\s+from\b", "", before)
        if (re.search(r"\b(?:does\s+not|do\s+not|don't|doesn't|no\s+need|away\s+from|far\s+from|avoid)\b", negation_before)
                or (generic_negation and not neutral_distance)):
            continue
        if optional.search(clause):
            continue
        return True
    return False


_AREA_CHOICE_JOIN = re.compile(r"\s*(?:hoac|hay|or|and|va|/|,|&|\+)\s*$")


AREA_RADIUS_M = 5000
NEAR_AREA_RADIUS_M = 3000    # Khanh 17/11 (h): "gan / near / walking distance ..." a place -> 3 km instead of 5 km

# Words right before a place that mean "close to it" (text is already ASCII-folded and lower-cased).  The place must
# follow within two filler words, so "gan day" / "gan nhat" (no place after them) never switch the radius.
_NEAR_BEFORE = re.compile(
    r"(?<![a-z0-9])(?:gan|near(?:by)?|close\s+to|next\s+to|sat(?:\s+ben)?|canh|can\s+ke|"
    r"(?:within\s+)?walking\s+distance(?:\s+(?:to|from|of))?|"
    r"di\s+bo(?:\s+(?:toi|den|ra|ve))?(?:\s+\d+(?:\s*-\s*\d+)?\s*(?:phut|p|min(?:ute)?s?))?(?:\s+(?:toi|den|ra))?|"
    r"cach)"
    r"(?:\s+(?:khu(?:\s+vuc)?|bai|the|to|from|vai\s+buoc|\d+\s*(?:m|km|phut)))*\s*$")


STATED_DISTANCE_TOLERANCE = 0.2   # Khanh 17/11 (V6.7): a stated "10 km" is read as 10 km + 20 % (the +-10-20 % he accepted)
MAX_STATED_RADIUS_M = 15000       # upper cap so a mis-read number cannot cover the whole city

_DIST_VALUE = r"(\d+(?:[.,]\d+)?)\s*(km|m|met|ki\s*lo\s*met|cay\s*so)(?![a-z0-9])"
_DIST_BEFORE = re.compile(
    r"(?:(?:cach|within|trong\s+vong|ban\s+kinh|radius|around|khoang|about|approx(?:imately)?)\s*)*"
    + _DIST_VALUE + r"\s*(?:tu|of|from|quanh|around|toi|den|to|cach)?\s*(?:khu(?:\s+vuc)?\s*)?$")
_DIST_AFTER = re.compile(
    r"^\s*(?:(?:ban\s+kinh|radius|trong\s+vong|trong\s+ban\s+kinh|cach|khoang|about|approx(?:imately)?)\s*)*" + _DIST_VALUE)


def stated_distance_m(before, after):
    """Metres the client wrote around a place ("cach An Thuong 10km", "within 2 km of My Khe", "An Thuong ban kinh 4km"),
    or None.  Walking minutes are not distances (they keep the plain 'near' 3 km).  Text is ASCII-folded lower case."""
    found = _DIST_BEFORE.search((before or "")[-45:]) or _DIST_AFTER.match((after or "")[:40])
    if not found:
        return None
    value = float(found.group(1).replace(",", "."))
    unit = found.group(2)
    metres = value if unit in ("m", "met") else value * 1000
    return metres if metres > 0 else None


def stated_radius_m(metres):
    return min(metres * (1 + STATED_DISTANCE_TOLERANCE), MAX_STATED_RADIUS_M)


_NEAR_AFTER = re.compile(r"^\s*[,-]?\s*(?:di\s+bo|walking|walk(?:able)?|on\s+foot)(?![a-z])")


_WALK_GAP = re.compile(r"^\s*(?:di\s+bo|walking(?:\s+distance)?)\s*(?:\d+(?:\s*-\s*\d+)?\s*(?:phut|p|min(?:ute)?s?))?")


def near_after(after):
    """"An Thuong di bo 5 phut" / "My Khe walking distance": the close-by words come after the place."""
    return bool(_NEAR_AFTER.match(after or ""))


def near_context(before):
    """True when the text just before a place says it must be CLOSE to it (V6.5 h)."""
    return bool(_NEAR_BEFORE.search((before or "")[-45:]))


def _wards_within_radius(ward, radius_m=None):
    """Names of every ward whose centre is within ``radius_m`` of ``ward``'s centre (itself first)."""
    if not ward: return []
    radius_m = AREA_RADIUS_M if radius_m is None else radius_m
    from geo import map_geo
    units = [u for u in map_geo.load_catalog().get("admin_units", []) if u.get("type") == "ward" and map_geo._point(u)]
    centre = next((map_geo._point(u) for u in units if _norm(u.get("name")) == _norm(ward)), None)
    if centre is None: return []
    near = sorted((map_geo._distance(centre, map_geo._point(u)), u["name"]) for u in units)
    return [name for dist, name in near if dist <= radius_m]

_UNKNOWN_AREA_CONNECTOR = re.compile(r"(?<![a-z0-9])(?:hoac|hay|or)(?![a-z0-9])")
_UNKNOWN_AREA_STOP = {"zalo", "whatsapp", "viber", "telegram", "khach", "anh", "chi", "em", "gia", "thang", "sdt",
                      "lh", "ib", "inbox", "call", "studio", "pn", "wc", "vnd", "usd", "tet"}


def unknown_area_after_choice(text):
    """Khanh 17/11 (f): "Son Tra hoac Cho Han" - a capitalised place right after hoac/hay/or that follows a known
    area but is not in the area tables.  Returns the place as written ("Chợ Hàn") or None.  Lower-case words never
    count, and the left side must itself be a known area, so "gọi hoặc Zalo" or "hay không" stay quiet."""
    raw = text or ""
    t = _norm(raw)
    for m in _UNKNOWN_AREA_CONNECTOR.finditer(t):
        left = t[max(0, m.start() - 30):m.start()]
        if not any(e >= len(left.rstrip()) - 1 for _s, e, _a, _n, k in _known_area_matches(left) if k in ("area", "landmark")):
            continue
        words = []
        for w in re.findall(r"[^\W\d_][\w'’.-]*", raw[m.end():m.end() + 60]):
            if not w[0].isupper() or _norm(w) in _UNKNOWN_AREA_STOP or len(words) == 3:
                break
            words.append(w.strip(".-"))
        if not words:
            continue
        place = " ".join(words)
        if not _known_area_matches(_norm(place)):
            return place
    return None


# AREAFIX (Khanh 17/11).  A plain separator between two places: a comma, a dash, "thuoc", "quan" - never a choice word.
_PLAIN_AREA_GAP = re.compile(r"^\s*[,\-]?\s*(?:thuoc\s+)?(?:quan\s+|q\.?\s*|district\s+)?$")
_STREET_MARK = re.compile(r"(?<![a-z0-9])(?:duong|street|pho|kiet|hem|ngo)\s+$")  # PRICEVI2: kiet/hem/ngo mark a street too


def _is_district_span(area):
    return bool(area.get("district")) and (not area.get("ward") or area.get("ward") == area.get("district"))


def _ward_in_district(ward_area, district):
    """True when the ward named by ``ward_area`` really lies in ``district`` (the ward's own catalogue district;
    its former districts only when the catalogue gives it none)."""
    own = ward_area.get("district")
    if own:
        return own == district
    return district in locations.old_districts_for_ward(ward_area.get("ward"))


def _hierarchy_pair(t, left, right):
    """Khanh 17/11 (1): "Hoa Xuan, Cam Le" - a ward next to the district that contains it is ONE area (the ward in
    that district), not a list.  Either order ("Hoa Xuan, Cam Le" / "Cam Le, Hoa Xuan"); returns {"district",
    "ward"} or None.  A ward of another district ("Hoa Xuan, Son Tra"; "Son Tra, Khue My" - Khue My lies in Ngu Hanh
    Son) stays a list (V6.1).  A ward named like its own district (My An -> Ngu Hanh Son) is a clash name: the pair
    gives the district alone."""
    if not _PLAIN_AREA_GAP.match(t[left[1]:right[0]]):
        return None
    for ward_item, district_item in ((left, right), (right, left)):
        w, wkind = ward_item[2][0][0], ward_item[2][0][2]
        d, dkind = district_item[2][0][0], district_item[2][0][2]
        if (wkind == "area" and dkind == "area" and w.get("ward") and _is_district_span(d)
                and _ward_in_district(w, d["district"])):
            return {"district": d["district"], "ward": None if w["ward"] == d["district"] else w["ward"]}
    return None


def _street_marker_before(t, start):
    """"duong X" / "street X" / "pho X": the place that follows is a street name."""
    return bool(_STREET_MARK.search(t[max(0, start - 12):start]))


def _commune_named_like_street(area, kind, phrase):
    """A place with a ward but no urban district whose name is also a catalogue street (Nui Thanh, Hoang Sa, Dong Giang)."""
    return (kind == "area" and bool(area.get("ward")) and not area.get("district")
            and phrase in locations._load().get("street_by_norm", {}))


def _street_before_district(t, item, nxt):
    """Khanh 17/11 (2): a street name straight before a district ("Nui Thanh, Hai Chau") is a street in that district."""
    area, phrase, kind = item[2][0][0], item[2][0][3], item[2][0][2]
    if _STREET_MARK.search(t[max(0, item[0] - 12):item[0]]):
        return False                      # "duong X": the marker rule decides, not this one
    return bool(nxt and _commune_named_like_street(area, kind, phrase) and nxt[2][0][2] == "area"
                and _is_district_span(nxt[2][0][0]) and _PLAIN_AREA_GAP.match(t[item[1]:nxt[0]]))


def _street_after_landmark(t, item, prev):
    """"Son Tra, gan cau Rong, Dong Giang": a street-named commune right after a landmark is that landmark's street."""
    area, phrase, kind = item[2][0][0], item[2][0][3], item[2][0][2]
    return bool(prev and _commune_named_like_street(area, kind, phrase) and prev[2][0][2] == "landmark"
                and _PLAIN_AREA_GAP.match(t[prev[1]:item[0]]))


def _street_contributes(area, kind):
    """A street never counts as an area of its own (it would be refused as a commune outside the catalogue)."""
    return False


def _read_areas(text):
    """(choices, single): ``choices`` is the V6 list; ``single`` is {"district", "ward"} when a ward was written
    with the district that contains it, else None."""
    t = _norm(text or ""); exclusion_spans = _exclusion_spans(t)
    chain = []; last_end = None; best = []
    spans = {}
    for start, end, area, name, kind in _known_area_matches(t):      # one place can match several areas
        spans.setdefault((start, end), []).append((area, name, kind))
    # item = (start, end, [(area, label, kind, phrase), ...])
    raw = [(s, e, [(g[0], g[1], g[2], g[1]) for g in group]) for (s, e), group in sorted(spans.items())]
    items = []
    for i, item in enumerate(raw):
        area, _label, kind, _phrase = item[2][0]
        prev = items[-1] if items else None
        nxt = raw[i + 1] if i + 1 < len(raw) else None
        marked = _street_marker_before(t, item[0])
        if not _street_contributes(area, kind) and (
                marked or _street_before_district(t, item, nxt)
                or _street_after_landmark(t, item, prev)):
            continue                                                  # a street: not an area of the client
        items.append(item)
    merged = []; hierarchy = []; i = 0
    while i < len(items):
        pair = _hierarchy_pair(t, items[i], items[i + 1]) if i + 1 < len(items) else None
        if pair:
            hierarchy.append(pair)
            merged.append((items[i][0], items[i + 1][1], [(dict(pair), pair["ward"], "area", pair["ward"])]))
            i += 2
        else:
            merged.append(items[i]); i += 1
    for start, end, group in merged:
        area, name, kind, _phrase = group[0]
        before = t[max(0, start - 45):start]
        excluded = (re.search(AREA_NEGATION + r"(?:\s+" + AREA_FILLER + r"){0,4}\s*$", before)
                    or any(a <= start < b for a, b in exclusion_spans))
        if excluded or kind not in ("area", "landmark"):
            chain, last_end = [], None
            continue
        label = area.get("ward") or area.get("district")
        if not label: continue
        if kind == "landmark":
            # Khanh 17/11: a place that is not a district/ward in its own right (An Thuong...) means
            # "around there": its ward plus every ward whose centre is within AREA_RADIUS_M of it.
            stated = stated_distance_m(before, t[end:end + 40])
            radius = (stated_radius_m(stated) if stated
                      else NEAR_AREA_RADIUS_M if near_context(before) or near_after(t[end:end + 25]) else AREA_RADIUS_M)
            near = [w for _a, _n, k, _p in group if k == "landmark" for w in _wards_within_radius(_a.get("ward"), radius)]
            label = tuple(dict.fromkeys(near)) or label    # ambiguous place (My Khe): union of every reading
        gap = t[last_end:start] if last_end is not None else ""
        said = _DIST_AFTER.match(gap)            # "An Thuong 3km hoac Hai Chau": the distance is not a break
        if said: gap = gap[said.end():]
        walk = _WALK_GAP.match(gap)              # "An Thuong di bo 5 phut hoac Hai Chau"
        if walk: gap = gap[walk.end():]
        if chain and last_end is not None and _AREA_CHOICE_JOIN.match(gap) is None:
            chain = []
        chain.append(label); last_end = end
        if len(chain) >= 2 and len(chain) > len(best) and len(set(chain)) >= 2: best = list(chain)
    if not best and len(merged) == 1 and len(chain) == 1 and isinstance(chain[0], tuple):
        best = list(chain)    # Khanh 17/11 (e): one place on its own gets the same 5 km reading as inside "A hoac B"
    out = []
    for x in best:
        for y in (x if isinstance(x, tuple) else (x,)):
            if y not in out: out.append(y)
    choices = out if len(out) >= 2 else []
    return choices, (hierarchy[0] if hierarchy and not choices else None)


def read_area_choices(text):
    """V6 (Khanh 17/11): "Son Tra hoac Hai Chau" -> every named district/ward, in text order.

    Needs two or more district/ward mentions chained only by a connector (or / and / hoac / va / comma / slash);
    exclusions ("tru ...", "not ...") and buildings / landmarks never count.  Matching accepts any of them.
    AREAFIX (Khanh 17/11): a ward written with the district that contains it ("Hoa Xuan, Cam Le") is one area, and
    "duong X" / a street name right before a district is a street, not an area (no 5 km rule, never a list).
    Shared by the bot paste and the web parse (db.client_rules.client_area)."""
    return _read_areas(text)[0]


def read_area_hierarchy(text):
    """AREAFIX: {"district", "ward"} when the text names a ward together with the district that contains it."""
    return _read_areas(text)[1]


def read_client_area(text):
    """Read an English client place into catalog fields or accepted districts."""
    areas, _excluded = _area(_norm(text or ""))
    if not areas and _beach_requested(_norm(text or "")):
        return {"district": None, "ward": None,
                "accepted_areas": [x for x in locations.OLD_DISTRICTS
                                   if x in ("Sơn Trà", "Ngũ Hành Sơn")]}
    districts = []
    for item in areas:
        if item.get("district") and item["district"] not in districts:
            districts.append(item["district"])
    ordered = [x for x in locations.OLD_DISTRICTS if x in districts]
    if len(ordered) >= 2:
        return {"district": None, "ward": None, "accepted_areas": ordered}
    if ordered:
        item = next(x for x in areas if x.get("district") == ordered[0])
        return {"district": ordered[0], "ward": item.get("ward"), "accepted_areas": []}
    return {"district": None, "ward": None, "accepted_areas": []}


_MOVE_IN_ISO = re.compile(
    r"(?:\bdon\s+vao|\bvao\s+o|\bchuyen\s+vao|\bmove\s*-?\s*in|nhan\s+phong)\s*"
    r"(?:ngay\s+|date\s*[:=]?\s*|from\s+|on\s+)?(20\d{2})-(\d{2})-(\d{2})\b")


def read_iso_move_in(text):
    """"don vao 2026-12-01" is an explicit date; an impossible date is ignored.  One rule for broker and renter."""
    found = _MOVE_IN_ISO.search(_norm(text))
    if not found: return None
    try:
        return dt.date(int(found.group(1)), int(found.group(2)), int(found.group(3))).isoformat()
    except ValueError:
        return None


def read_move_in(text, reference_time=None):
    """Public move-in reader shared by bot and web client parsing."""
    return _move_in_iso(_norm(text or ""), reference_time=reference_time)


def read_move_in_answer(text, reference_time=None):
    """Read a broker's move-in answer as a move-in request."""
    if (text or "").strip().casefold() in {"xóa", "xoa", "delete", "clear"}:
        return "__clear__"
    if re.fullmatch(r"20\d{2}-\d{2}-\d{2}", (text or "").strip()):
        value = (text or "").strip()
        try:
            from datetime import date
            date.fromisoformat(value)
        except ValueError:
            return None
        return value
    return read_move_in("move in " + (text or ""), reference_time=reference_time)


def _stay_months(t):
    """Return the duration requested by the renter, never a price period."""
    unmasked = t
    # Mask day ranges before looking for month ranges.  The slash is decisive:
    # 20-22/11 is a calendar date, not a 20-to-22 month lease.
    t = re.sub(r"\b\d{1,2}\s*(?:-|\u2013|\u2014|to)\s*\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", lambda m: " " * len(m.group(0)), t)
    t = re.sub(r"\b\d{1,2}\s*(?:-|\u2013|\u2014|to)\s*\d{1,2}\s+(?:jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*)\b", lambda m: " " * len(m.group(0)), t)
    # Vietnamese and English day ranges: "ngay 21-22 thang 8", "21 den 22/8",
    # "13th to 27th", "from the 13th" are dates, never a month count.
    t = re.sub(r"\bngay\s+\d{1,2}(?:\s*(?:-|\u2013|\u2014|~|to|den|toi)\s*\d{1,2})?\s+thang\s+\d{1,2}\b", lambda m: " " * len(m.group(0)), t)
    t = re.sub(r"\b\d{1,2}\s*(?:-|\u2013|\u2014|~|to|den|toi)\s*\d{1,2}\s+thang\s+(?:[1-9]|1[0-2])\b(?!\s*(?:nguoi|phong|pn|ngu|khach|ban|nam|tuoi|bedroom|br|pax|\d))", lambda m: " " * len(m.group(0)), t)
    t = re.sub(r"\b\d{1,2}\s*(?:den|toi)\s*\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", lambda m: " " * len(m.group(0)), t)
    ordinal = r"\d{1,2}(?:st|nd|rd|th)"
    t = re.sub(r"\b(?:(?:from|until|till|by|on)\s+)?(?:the\s+)?(?:\d{1,2}\s*(?:-|\u2013|\u2014|~|to|until|till|through)\s*(?:the\s+)?" + ordinal + r"|" + ordinal + r"(?:\s*(?:-|\u2013|\u2014|~|to|until|till|through)\s*(?:the\s+)?" + ordinal + r")?)\b", lambda m: " " * len(m.group(0)), t)
    month_names={"january":1,"february":2,"march":3,"april":4,"may":5,"june":6,
                 "july":7,"august":8,"september":9,"october":10,"november":11,"december":12}
    # Read on the text before the day masks: "from November 1st to January 1st"
    # is a pair of dates, not the month range "from November to January".
    english_range=re.search(r"\bfrom\s+("+"|".join(month_names)+r")\s+to\s+("+"|".join(month_names)+r")\b", unmasked)
    if english_range:
        start, end=(month_names[x] for x in english_range.groups())
        return (end-start) % 12 + 1
    if re.search(r"\bnua\s+nam\b", t):
        return 6
    word_number=r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
    context_words=r"\b(?:o|thue|can\s+o|for|need|duration|rental|lease|contract|hop\s+dong|minimum|at\s+least|term|stay)\b"

    move_cue=r"(?:chuyen\s+vao|don\s+vao|vao\s+o|move[- ]?in|nhan\s+phong)"
    rent_verb=r"\b(?:thue|tim|o)\b"
    budget_cue=r"(?:ngan\s+sach|budget|price|\bgia\s*:?\s*(?=\d)|trieu|\d\s*tr\b|vnd|usd|\$)"

    def trong_blocked(before):
        """'trong N thang' that is a deadline or a price, not the lease."""
        within = re.search(r"\btrong\s+(?:vong\s+)?$", before)
        if not within:
            return False
        head = before[:within.start()]
        # A move-in verb is only decisive when it is the verb nearest to "trong".
        moves = list(re.finditer(move_cue, head))
        if moves:
            last = moves[-1]
            if not re.search(rent_verb, head[last.end():]):
                return True
        # A budget blocks it unless a comma or a renting verb comes in between.
        budgets = list(re.finditer(budget_cue, head[-40:]))
        if budgets:
            tail = head[-40:][budgets[-1].end():]
            if not re.search(r"[,.;!?\n]|" + rent_verb, tail):
                return True
        return False

    def duration_word(before, after):
        # "tim studio trong 3 thang", "thoi han 3 thang": "trong N thang" is the
        # duration by default; it is not when it means "within N months" of now.
        if re.search(r"\bthoi\s+han\s*:?\s*$", before):
            return True
        if not re.search(r"\btrong\s+(?:vong\s+)?$", before):
            return False
        return not re.match(r"\s*(?:nua|toi|sap\s+toi|ke\s+tiep)\b", after) and not trong_blocked(before)
    def not_a_lease(before, after, matched):
        # An extension comes after the initial term, which is what the renter asks for.
        if re.search(r"(?:\bextend\w*|\bextension|\brenew\w*|gia\s+han|keo\s+dai|\bthen|\broi|sau\s+do|after\s+that|afterwards?)\b[^.;\n]{0,30}$", before):
            return True
        # Experience, deposit and weeks-in-brackets are not the lease length.
        if re.match(r"\s*(?:of\s+)?(?:kinh\s+nghiem|experience|exp\b|working|lam\s+viec)", after):
            return True
        if re.search(r"(?:experience|kinh\s+nghiem)\D{0,12}$", before):
            return True
        if re.match(r"\s*(?:of\s+)?(?:deposit|coc|dat\s+coc|security)\b", after):
            return True
        if re.search(r"(?:\d+|"+word_number+r")\s*(?:weeks?|tuan)\s*\(\s*(?:about|khoang|around|~|=|or|hoac)?\s*$", before):
            return True
        # "the first N months" is a payment plan, not the lease.
        if re.match(r"\s*dau\b", after) or re.search(r"\bfirst\s+$", before):
            return True
        # A price for a period ("5 trieu cho 1 thang", "5 million per month").
        if re.search(r"(?:\d\s*(?:tr|k|m)|trieu|million|mil|mln|vnd|usd|dong|\$)\s*(?:vnd|usd|dong|d)?\s*(?:cho|/|per|moi|a)\s*(?:mot\s*)?$", before):
            return True
        if trong_blocked(before):
            return True
        return False

    money_unit = r"(?:vnd|usd|dong|trieu|million|mil|mln|tr|k|d)"
    price_period_before = re.compile(
        r"(?:\d[\d.,\-]*\s*" + money_unit + r"|\d{1,3}(?:[.,]\d{3}){2,}|\$\s*\d[\d.,]*)\s*" + money_unit + r"?\s*(?:\([^()]*\)\s*)*(?:for|cho)\s+$"
        r"|(?:budget|ngan\s+sach|price)\s*:?\s*\([^()]*\d[^()]*\)\s*(?:\([^()]*\)\s*)*(?:for|cho)\s+$")

    def price_period(before, matched, after):
        """'block' for 'Budget 15 million VND ($580) for one month' (a price period),
        'tentative' when the post goes on with an extension/stay (then the count is
        only a fallback), None when the count is not directly after an amount."""
        if not re.match(r"(?:1|one|mot)\s*(?:months?|thang)\b", matched):
            return None
        if not price_period_before.search(before):
            return None
        if re.search(r"\b(?:extension|extend\w*|gia\s+han|only|initially|then|stay\w*|starting|o)\b", after[:30]):
            return "tentative"
        return "block"

    def shorter_alternative(result, end):
        # Two options offered ("1 nam (hoac 6 thang)", "12 months or 6 months"):
        # owner decision 20/10/2026, take the shorter one.
        while True:
            alt = re.match(r"\s*[(,]*\s*(?:hoac|or)\s+(?:(?:it\s+nhat|toi\s+thieu|khoang|about|around|at\s+least)\s+)?(\d+(?:\s*(?:-|to|den)\s*\d+)?)\s*(months?|thang|years?|nam)\b", t[end:])
            if not alt:
                return result
            counts = [int(x) for x in re.findall(r"\d+", alt.group(1))]
            value = min(counts) * (12 if alt.group(2) in {"year", "years", "nam"} else 1)
            result = min(result, value); end += alt.end()

    candidates=[]
    explicit_range=None
    for er in re.finditer(r"(?<![a-z0-9/])((?:\d+(?:[.,]\d+)?)(?:\s*(?:-|\u2013|\u2014|~|->|to|den|toi|hoac|or)\s*\d+|,\s+\d+)+)\s*(months?|thang|years?|nam)\b", t):
        before=t[max(0, er.start()-90):er.start()]
        if (not re.search(r"(?:not|no|khong)\s+(?:nhan\s+)?(?:a\s+)?(?:\w+\s+){0,2}$", before) and
                not re.search(r"(?:coc|dat\s+coc|tra\s+truoc|deposit|upfront|in\s+advance)\D{0,18}$", before) and
                not not_a_lease(before, t[er.end():er.end()+25], er.group(0)) and
                (re.search(context_words, t) or duration_word(before, t[er.end():er.end()+20]))):
            counts=[int(float(x.replace(",", "."))) for x in re.findall(r"\d+(?:[.,]\d+)?", er.group(1))]
            alternative = bool(re.search(r"(?:hoac|or|\()\s*$", before))
            explicit_range = (er.start(), min(counts) * (12 if er.group(2) in {"year", "years", "nam"} else 1), alternative, er.end())
            break
    # A decimal point/comma followed by digits is not a range separator; the
    # client duration is rounded down. Fractions are deliberately ignored.
    numeric=r"(?:\d+(?:[.,]\d+)?|"+word_number+r")"
    separator=r"(?:-|\u2013|\u2014|~|->|to|den|toi|đến|tới|hoac|hoặc|or|,\s*(?:or\s*)?)"
    values=numeric+r"(?:\s*"+separator+r"\s*"+numeric+r")*"
    pattern=r"(?<![a-z0-9/])(?P<values>"+values+r")\s*\+?\s*-?\s*(?P<unit>months?|thang|years?|nam)\b"
    fallback=None
    for match in re.finditer(pattern, t):
        before=t[max(0,match.start()-90):match.start()]
        context=t[max(0,match.start()-55):min(len(t),match.end()+40)]
        # Date and age expressions describe neither a requested lease nor a
        # minimum stay.
        if re.search(r"(?:ngay\s+|tu\s+thang\s+|dau\s+thang\s+)$", before):
            continue
        if (re.match(r"\s*(?:tuoi|yo)\b", t[match.end():match.end()+16]) or
                re.match(r"\s*-?\s*old\b", t[match.end():match.end()+12])):
            continue
        if "/" in match.group("values"):
            continue
        # The negation has to govern this duration phrase, not an unrelated
        # earlier sentence such as a pet preference.
        if re.search(r"(?:not|no|khong)\s+(?:nhan\s+)?(?:a\s+)?(?:\w+\s+){0,2}$", before):
            continue
        if re.search(r"(?:coc|dat\s+coc|tra\s+truoc|deposit|upfront|in\s+advance)\D{0,18}$", before):
            continue
        if not_a_lease(before, t[match.end():match.end()+25], match.group(0)):
            continue
        period = price_period(before, match.group(0), t[match.end():match.end()+30])
        if period == "block":
            continue
        if re.search(r"(?:tra\s+tien|price|budget|per)\s+"+re.escape(match.group(0)), context):
            continue
        # A minimum in weeks wins over a later month alternative: it is not a
        # month-based minimum stay.
        if re.search(r"(?:\d+|"+word_number+r")\s*(?:weeks?|tuan)\s*"+separator+r"\s*$", before):
            continue
        if not (re.search(context_words, context) or duration_word(before, t[match.end():match.end()+20])):
            continue
        counts=[]
        for raw in re.findall(numeric, match.group("values")):
            if raw in WORD_NUMBERS:
                counts.append(WORD_NUMBERS[raw])
            else:
                counts.append(int(float(raw.replace(",", "."))))
        if not counts:
            continue
        result = min(counts) * (12 if match.group("unit") in {"year", "years", "nam"} else 1)
        if match.group("unit") in {"month", "months", "thang"} and result > 36:
            continue
        if period == "tentative":
            if fallback is None:
                fallback = (match.start(), result, match.end())
            continue
        candidates.append((match.start(), result, match.end()))
        break
    # An explicit range keeps its precedence, except a bracketed/"or"
    # alternative ("1 nam (hoac 3-6 thang)") which never beats an earlier main value.
    if explicit_range and not (explicit_range[2] and candidates and candidates[0][0] < explicit_range[0]):
        return shorter_alternative(explicit_range[1], explicit_range[3])
    if candidates:
        return shorter_alternative(candidates[0][1], candidates[0][2])
    if fallback:
        return shorter_alternative(fallback[1], fallback[2])
    return None


TYPE_PATTERNS=(("villa",r"\bvilla\b|\bbiet thu\b"),("apartment",r"\bcan ho(?=\b|\d)|\bchung cu(?=\b|\d)|\bapartments?\b|\bcondos?\b"),("house",r"\bnha nguyen can\b|\bwhole\s+house\b|\bentire\s+house\b|\bhouse\b|\bnha\b"),("room",r"\bphong tro\b|\brooms?\b|\bphong\b"),("studio",r"\bstudio\b"))
HOUSE_COMPOUNDS=r"\b(?:bathroom|toilet|kitchen|working?\s+from\s+home|building\s+(?:next|nearby)|home\s+for\s+(?:animals|pets)|house\s+cat|nha\s+(?:bep|ve\s+sinh)|toa\s+nha|ca\s+nha|chu\s+nha)\b"
ROOM_COMPOUNDS=r"\b(?:phong\s+(?:tam|khach|ve\s+sinh))\b"
def _property_types(t):
    allowed=[]; excluded=[]
    for name,pattern in TYPE_PATTERNS:
        for m in re.finditer(pattern,t):
            window=t[max(0,m.start()-14):m.end()+18]
            if name=="house" and re.search(HOUSE_COMPOUNDS,window): continue
            if name=="room" and (re.search(ROOM_COMPOUNDS,window) or re.search(r"(?:living|bath)\s+$|(?:\d+|one|two|three|four|five)\s*-?\s+$",t[max(0,m.start()-16):m.start()]) or re.match(r"\s*(?:apartment|flat|place|with|and)\b|\s+ngu\b",t[m.end():])): continue
            before=t[max(0,m.start()-32):m.start()]
            negated=_negated(t,m.start()) or bool(re.search(r"(?:do\s+not\s+(?:take|want)|not\s+looking\s+for|do\s+not\s+send)\s+(?:(?:a|an|the)\s+)?$",before))
            if name == "studio" and __import__("intake.parser", fromlist=["x"]).studio_negated(t):
                negated = True
            subkind = name == "apartment" and bool(re.search(r"\b(?:hotel|serviced)\s+apartments?\b|\bcan ho\s+khach san\b", t[max(0, m.start()-24):m.end()+24]))
            if negated and subkind: continue
            (excluded if negated else allowed).append((m.start(),name))
    allowed=[name for _,name in sorted(allowed) if name not in excluded and name not in [x for x in []]]
    excluded=[name for _,name in sorted(excluded)]
    allowed=list(dict.fromkeys(allowed)); excluded=list(dict.fromkeys(excluded))
    # A room inside a shared villa/house is an accommodation room, not the building type.
    shared_room=r"(?:room|phong)\s+(?:in|inside|of)\s+(?:a\s+)?shared\s+(?:villa|house)|shared\s+(?:villa|house)\s+(?:with\s+)?(?:a\s+)?(?:room|phong)"
    whole_house=r"\b(?:nha nguyen can|whole\s+house|entire\s+house)\b"
    if "room" in allowed and re.search(shared_room,t) and not re.search(whole_house,t): allowed=["room"]
    return allowed,excluded


def _requirements(t):
    return [label for label,pattern in (("furnished",r"full furnished|fully furnished|day du noi that|noi that"),("balcony",r"balcony|ban cong"),("pool",r"pool|ho boi"),("gym",r"\bgym\b|phong tap"),("parking",r"parking|dau xe|de xe"),("washing machine",r"washing machine|may giat"),("kitchen",r"\bkitchen\b|\bbep\b"),("wifi",r"\bwifi\b|internet"),("elevator",r"elevator|\blift\b|thang may"),("quiet",r"\bquiet\b|yen tinh"),("near beach",r"near beach|gan bien|my khe")) if re.search(pattern,t)]


def _commercial_premises(t):
    commercial = r"(?:mat\s+bang|shop\s*front|van\s+phong|office|kiot|kiosk|business\s+premises|shophouse)"
    if not re.search(r"\b" + commercial + r"\b", t):
        return False
    # A residential request may mention an office nearby or one commercial unit
    # among several apartments.  Only the requested commercial premises are out.
    # Read the kind of the thing the person wants to rent: the word "nha" in
    # "toa nha", "chu nha" or "nha ga" is not a house, and a room or flat named
    # only as a neighbour does not turn an office request into a home request.
    wanted = re.search(r"\b(?:can\s+thue|can\s+tim|dang\s+tim|tim|muon\s+thue|thue|looking\s+(?:for|to\s+rent)|need|want(?:\s+to\s+rent)?|rent)\s+(?:(?:\d+|a|an|the|one|mot)\s+)?(" + commercial + r"|apartments?|flats?|condos?|studio|villa|house|rooms?|can\s+ho|chung\s+cu|nha(?!\s+(?:ga|hang|bep|ve\s+sinh))|phong\s+tro)\b", t)
    if wanted:
        if not re.match(commercial + r"$", wanted.group(1)):
            return False
    else:
        masked = re.sub(HOUSE_COMPOUNDS + r"|\bnha\s+(?:ga|hang)\b", " ", t)
        if re.search(r"\b(?:apartments?|flats?|condos?|studio|villa|house|room|can ho|chung cu|nha)\b", masked):
            return False
    return not bool(re.search(r"\b(?:to\s+live|live\s+in|de\s+o)\b", t))


def next_occurrence(month, today):
    """PRODFIX 19/11: the year of a month written without a year: this year unless the month is already
    behind today's month (VN date), then next year.  Month level on purpose (SALEFIX B7, salefix-spec):
    "đầu tháng 11" said on 3/11 means this November, not next year's."""
    return dt.date(today.year + (1 if month < today.month else 0), month, 1)


def roll_past_move_in(value, text, reference_time=None):
    """PRODFIX 19/11: an ISO move-in in the past whose year the text never wrote is a guessed year (the AI
    does not know today); move it to the nearest occurrence of that day/month on or after today."""
    try:
        day = dt.date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return value
    today = _vn_date(reference_time)
    if (day.year, day.month) >= (today.year, today.month) or str(day.year) in str(text or "") \
            or f"/{day.year % 100:02d}" in str(text or ""):
        return value
    year = next_occurrence(day.month, today).year
    return dt.date(year, day.month, min(day.day, calendar.monthrange(year, day.month)[1])).isoformat()


def _move_in_iso(t, reference_time=None):
    """Read common Vietnamese/English move-in wording as an ISO date."""
    today = _vn_date(reference_time)
    # These are supply, travel or scheduling posts.  Their dates are not a
    # renter's requested move-in date, so false negatives are safer here.
    if (re.search(r"\b(?:renting\s+out|looking\s+for\s+a\s+tenant|take\s+over\s+my|available\s+for\s+rent)\b", t) or
            re.search(r"\b(?:foster|forever\s+homes?|adopt(?:ed|ion)?)\b", t) or
            (re.search(r"\b(?:can\s+)?thue\s+ngay\b", t) and not re.search(
                r"(?:move\s*-?\s*in|don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo)|ngay\s+vao\s+o|starting|start\s+from|tu\s+ngay|from)[^.;\n]{0,60}(?:\d{1,2}\s*[./-]\s*\d{1,2}|\b(?:january|february|march|april|may|june|july|august|september|october|november|december|thang)\b)", t)) or
            (re.search(r"\b(?:travel\s+companion|flying\s+to|airport|flight)\b", t) and
             not re.search(r"\b(?:apartment|house|home|room|studio|villa|can\s+ho|nha|phong)\b", t))):
        return None
    if (re.search(r"\b(?:viewing|viewings|view|tour|visit|stop\s+by|check\s+by\s+my\s+eyes|looking\s+at|xem|see)\b", t) and
            not re.search(r"\b(?:move\s*-?\s*in|don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo)|ngay\s+vao\s+o)\b", t)):
        return None
    if re.search(r"\bavailability\s+starting\b", t) and not re.search(r"\b(?:move\s*-?\s*in|don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo)|ngay\s+vao\s+o)\b", t):
        return None
    months = {"january": 1, "jan": 1, "february": 2, "feb": 2,
              "march": 3, "mar": 3, "april": 4, "apr": 4,
              "may": 5, "june": 6, "july": 7, "august": 8,
              "jun": 6, "jul": 7, "aug": 8, "september": 9, "sept": 9, "sep": 9,
              "october": 10, "oct": 10, "november": 11, "nov": 11,
              "december": 12, "dec": 12}

    def finish(month, day=1, year=None):
        if not 1 <= month <= 12 or day < 1:
            return None
        supplied_year = year is not None
        year = today.year if year is None else year
        if year < 100:
            year += 2000
        if not supplied_year:
            year = next_occurrence(month, today).year
        day = min(day, calendar.monthrange(year, month)[1])
        return dt.date(year, month, day).isoformat()

    def nearby_range_year(end, supplied):
        if supplied is not None:
            return int(supplied)
        tail = t[end:end + 45]
        found = re.search(r"(?:to|until|through|[-\u2013\u2014])\s*(?:\d{1,2}(?:st|nd|rd|th)?\s+)?(?:jan\w*|feb\w*|mar\w*|apr\w*|may|jun\w*|jul\w*|aug\w*|sep\w*|oct\w*|nov\w*|dec\w*)?\s*,?\s*(20\d{2})\b", tail)
        return int(found.group(1)) if found else None

    def is_non_date_number(end):
        tail = t[end:end + 42]
        return bool(re.match(
            r"\s*(?:(?:to|until|through|[-\u2013\u2014])\s*\d+(?:[.,]\d+)?\s*)?"
            r"(?:million|millions|trieu|tr|mil|mln|months?|thang|years?|nam|"
            r"bedrooms?|beds?|phong(?:\s+ngu)?|pn|m2|sqm)\b", tail))

    # The cue is deliberately required: a bare price/date elsewhere in a
    # request is not a move-in date.
    cue = r"(?:don\s+(?:vao|vo)|vao(?:\s+o)?|chuyen\s+(?:vao|vo)|ngay\s+vao\s+o|can\s+nha\s+tu|tu\s+ngay|mov(?:e|ing)\s*-?\s*in(?:\s+date)?|from|starting|start\s+from)"
    prefix = rf"(?:{cue})\s*(?:la\s*)?(?:(?:tu|from|on)\s*)?(?:ngay\s*)?(?:the\s*)?(?:date\s*[:=-]?\s*)?[\s*_:-]*"
    date_num = r"(?P<day>\d{1,2})\s*[./-]\s*(?P<month>\d{1,2})(?:\s*[./-]\s*(?P<year>\d{2,4}))?"
    for match in re.finditer(prefix + date_num, t):
        if is_non_date_number(match.end()):
            continue
        return finish(int(match.group("month")), int(match.group("day")),
                      nearby_range_year(match.end(), match.group("year")))

    vi_date_cue = r"(?:don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo)|ngay\s+vao\s+o|tu\s+ngay|move\s*-?\s*in(?:\s+date)?)"
    for match in re.finditer(vi_date_cue + r"\s*(?:tu\s+)?(?P<day>\d{1,2})\s*(?:-|den|toi|to)\s*\d{1,2}\s+thang\s+(?P<month>\d{1,2})(?:\s+nam\s+(?P<year>\d{4}))?", t):
        return finish(int(match.group("month")), int(match.group("day")),
                      int(match.group("year")) if match.group("year") else None)

    # Vietnamese written dates keep the explicit day: "từ ngày 10 tháng 8".
    # This must precede the broader month-only reader below.
    vi_day_cue = r"(?:don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo)|ngay\s+vao\s+o|can\s+nha\s+tu|tu\s+ngay|move\s*-?\s*in(?:\s+date)?)"
    for match in re.finditer(vi_day_cue + r"\s*(?:ngay\s+)?(?P<day>\d{1,2})(?!\d)\s+thang\s+(?P<month>\d{1,2})(?:\s+nam\s+(?P<year>\d{4}))?", t):
        return finish(int(match.group("month")), int(match.group("day")),
                      int(match.group("year")) if match.group("year") else None)

    word_month = r"(?:september|november|december|february|january|october|august|march|april|sept|june|july|jan|feb|mar|apr|jun|jul|aug|sep|oct|nov|dec|may)"
    for match in re.finditer(prefix + r"(?P<day>\d{1,2})(?!\d)(?:st|nd|rd|th)?\s+(?P<month>" + word_month + r")(?:\s+(?P<year>\d{4}))?", t):
        if is_non_date_number(match.end()):
            continue
        return finish(months[match.group("month")], int(match.group("day")),
                      nearby_range_year(match.end(), match.group("year")))
    weekday = r"(?:(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s*,?\s*)?"
    for match in re.finditer(prefix + weekday + r"(?P<month>" + word_month + r")\s+(?P<day>\d{1,2})(?!\d)(?:st|nd|rd|th)?(?:\s*,?\s*(?P<year>\d{4}))?", t):
        if is_non_date_number(match.end()):
            continue
        return finish(months[match.group("month")], int(match.group("day")),
                      nearby_range_year(match.end(), match.group("year")))

    for match in re.finditer(prefix + r"(?P<part>early|mid|middle|late)\s+(?P<month>" + word_month + r")(?:\s+(?P<year>\d{4}))?", t):
        day = {"early": 1, "mid": 15, "middle": 15, "late": 25}[match.group("part")]
        return finish(months[match.group("month")], day,
                      nearby_range_year(match.end(), match.group("year")))

    for match in re.finditer(prefix + r"(?P<month>" + word_month + r")\s+(?P<year>\d{4})", t):
        return finish(months[match.group("month")], 1, int(match.group("year")))

    # Relative and named month expressions can be the cue themselves.
    if re.search(r"\b(?:tuan\s+sau|next\s+week)\b", t):
        return (today + dt.timedelta(days=7)).isoformat()
    if re.search(r"\b(?:move\s*-?\s*in|don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo))\s+today\b", t):
        return today.isoformat()
    if re.search(r"\b(?:ngay\s+mai|tomorrow)\b", t):
        return (today + dt.timedelta(days=1)).isoformat()
    if re.search(r"\b(?:thang\s+sau|next\s+month)\b", t):
        month = today.month + 1
        year = today.year
        if month == 13:
            month, year = 1, year + 1
        return dt.date(year, month, 1).isoformat()
    if re.search(r"(?:move\s*-?\s*in|don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo)|thue|can\s+nha)\s*(?:la\s*)?(?:today|ngay|asap|immediately|right\s+away)\b|\basap\b", t):
        return today.isoformat()

    named = r"(?P<month>\d{1,2}|" + word_month + r")"
    for match in re.finditer(r"\bthang\s+(?P<month>\d{1,2})\s+nam\s+(?P<year>\d{4})", t):
        before = t[max(0, match.start() - 80):match.start()]
        if re.search(r"(?:don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo)|ngay\s+vao\s+o|can\s+nha\s+tu|tu\s+ngay|move\s*-?\s*in|starting|start\s+from)", before):
            return finish(int(match.group("month")), 1, int(match.group("year")))
    for match in re.finditer(r"\b(?P<part>dau|giua|cuoi)\s+thang\s+" + named + r"(?:\s+(?P<year>\d{4}))?", t):
        month = int(match.group("month")) if match.group("month").isdigit() else months[match.group("month")]
        part = {"dau": 1, "giua": 15, "cuoi": calendar.monthrange(today.year if not match.group("year") else int(match.group("year")), month)[1]}[match.group("part")]
        return finish(month, part, int(match.group("year")) if match.group("year") else None)
    for match in re.finditer(r"\bthang\s+" + named + r"(?:\s+(?P<year>\d{4}))?", t):
        before = t[max(0, match.start() - 80):match.start()]
        if not re.search(r"(?:don\s+(?:vao|vo)|vao\s+o|chuyen\s+(?:vao|vo)|ngay\s+vao\s+o|can\s+nha\s+tu|tu\s+ngay|move\s*-?\s*in|starting|start\s+from)\b", before):
            continue
        month = int(match.group("month")) if match.group("month").isdigit() else months[match.group("month")]
        return finish(month, 1, int(match.group("year")) if match.group("year") else None)
    return None


# ---- CLIENTREAD (Khanh 28/11): shared readers for buildings, budget target/cap, lease range, contacts, soft needs.

def _aligned(text):
    """(original NFC text, folded text) with equal length, so a folded span cuts the original as written."""
    original = unicodedata.normalize("NFC", str(text or ""))
    folded = _norm(original)
    return (original if len(original) == len(folded) else folded), folded


def _catalog_building_aliases():
    """Folded aliases of every known building: the located client catalog plus the listing master list."""
    out = {}
    for phrase, buildings in BUILDING_AREAS.items():
        out.setdefault(phrase, buildings[0]["name"])
    try:
        from intake import normalize as listing_normalize
        for canonical, aliases in listing_normalize.BUILDINGS:
            for alias in aliases:
                out.setdefault(_norm(alias), canonical)
    except Exception:  # pragma: no cover - the listing list is optional here
        pass
    return out


_BUILDING_ALIASES = None


def known_building(item):
    """Canonical name when a folded list item names a known building, else None."""
    global _BUILDING_ALIASES
    if _BUILDING_ALIASES is None:
        _BUILDING_ALIASES = _catalog_building_aliases()
    item = re.sub(r"\s+", " ", _norm(item)).strip(" :-.")
    if len(item) < 4:
        return None
    for alias, name in _BUILDING_ALIASES.items():
        if len(alias) >= 4 and re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", item):
            return name
    for alias, name in _BUILDING_ALIASES.items():
        if alias.startswith(item + " "):
            return name
    return None


_TRAILING_FILLERS = frozenset(("nhe", "nha", "a", "nhen", "luon", "nua", "thoi", "giup", "em", "minh", "please",
                               "pls", "thanks", "too", "either", "thi", "ok", "nhe."))


def _list_items(original, folded, spans):
    items = []
    for start, end in spans:
        piece_f = folded[start:end]
        pos = 0
        for part in _LIST_ITEM_SPLIT.split(piece_f) + [""]:
            if not part:
                continue
            at = piece_f.find(part, pos)
            if at < 0:
                continue
            pos = at + len(part)
            raw = original[start + at:start + at + len(part)]
            raw = re.sub(r"^[\s:\-–•▪️❌📍*·]+|[\s.!?:\-–*]+$", "", raw).strip()
            # trailing politeness words are not part of a name ("Hiyori nhé", "Hiyori please")
            while True:
                words = raw.split()
                if len(words) > 1 and _norm(words[-1]).strip(".,!?") in _TRAILING_FILLERS:
                    raw = " ".join(words[:-1]).rstrip(" ,.")
                    continue
                break
            flat = _norm(raw)
            if (not raw or len(raw) > 40 or len(flat.split()) > 5 or re.search(r"\d", flat)
                    or re.match(r"(?:chung\s+toi|we|i|toi|minh|cung|also|neu|if)\b", flat)):
                continue
            if raw not in items:
                items.append(raw)
    return items


def blank_excluded(text):
    """CLIENTREAD: the text with every excluded place blanked, so an excluded name never becomes a wanted area
    in a reader that knows no exclusions (the listing parser used by the broker paste)."""
    original, t = _aligned(text)
    if original is t or len(original) != len(t):
        return str(text or "")
    ranges = []
    _area(t, ranges)
    ranges += _list_spans(t, LIST_EXCLUSION_CUE)
    chars = list(original)
    for start, end in ranges:
        for i in range(start, min(end, len(chars))):
            if chars[i] != "\n":
                chars[i] = " "
    return "".join(chars)


def read_building_preferences(text):
    """{"preferred": [names as written], "excluded": [names as written], "districts": [...]}.

    Preferred: the list after a 'Các tòa nhà ưu tiên' / 'Preferred buildings' cue, else every catalogued
    building named outside an exclusion.  Excluded: every building after an exclusion cue.  districts: the
    districts of the located preferred buildings (client catalog only - the listing master list has no
    trustworthy location), in catalog order, only when the text names no plain district or ward."""
    original, t = _aligned(text)
    excl_items = _list_items(original, t, _list_spans(t, LIST_EXCLUSION_CUE))
    excluded = [x for x in excl_items if known_building(x)]
    pref_items = _list_items(original, t, _list_spans(t, PREFERRED_CUE))
    areas, area_excluded = _area(t)
    for entry in area_excluded:
        if entry.get("level") == "building":
            name = entry.get("alias") or entry["name"]
            span = re.search(r"(?<![a-z0-9])" + re.escape(name) + r"(?![a-z0-9])", t)
            shown = original[span.start():span.end()] if span else entry["name"]
            if not any(_norm(shown) in _norm(x) or _norm(x) in _norm(shown) for x in excluded):
                excluded.append(shown)
    preferred = list(pref_items)
    if not preferred:
        for start, end, _area_v, name, kind in _known_area_matches(t):
            if kind != "building" or any(_norm(x) == t[start:end] for x in excluded):
                continue
            if any(a <= start < b for a, b in _exclusion_spans(t)):
                continue
            shown = original[start:end]
            if shown not in preferred:
                preferred.append(shown)
        if len(preferred) < 2:
            preferred = []
    excluded_f = {_norm(x) for x in excluded}
    preferred = [x for x in preferred if _norm(x) not in excluded_f]
    plain = [m for m in _known_area_matches(t) if m[4] == "area"
             and not any(a <= m[0] < b for a, b in _exclusion_spans(t))]
    districts = []
    if preferred and not plain:
        for entry in areas:
            if entry.get("district") and entry["district"] not in districts:
                districts.append(entry["district"])
        districts = [x for x in locations.OLD_DISTRICTS if x in districts]
    return {"preferred": preferred, "excluded": excluded, "districts": districts}


_MONEY_UNIT = r"(?:tr|trieu|million|mil|mln|m)\b"
_TARGET_CAP = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*" + _MONEY_UNIT + r"[^()\n\d]{0,25}?\(?\s*(?:toi\s+da|maximum|max|up\s+to|at\s+most|"
    r"khong\s+qua|cao\s+nhat|no\s+more\s+than)\s*(?:la\s+|is\s+)?(\d+(?:[.,]\d+)?)\s*(?:" + _MONEY_UNIT + r")?")


def read_budget_target_cap(text):
    """'15 triệu/tháng (tối đa 17 triệu)' -> (15_000_000, 17_000_000); None when the text has no such pair."""
    m = _TARGET_CAP.search(_norm(text))
    if not m:
        return None
    lo, hi = (float(x.replace(",", ".")) for x in m.groups())
    if not (1 <= lo < hi <= 200):
        return None
    return int(lo * 1_000_000), int(hi * 1_000_000)


def apply_budget_target_cap(fields, text, min_key="min_price", max_key="max_price"):
    """Keep the stated target as the floor when the reader kept only the cap."""
    pair = read_budget_target_cap(text)
    if pair and fields.get(min_key) is None and fields.get(max_key) is not None and int(fields[max_key]) == pair[1]:
        fields[min_key] = pair[0]
        fields.pop("budget_approx", None)
    return fields


_LEASE_RANGE = re.compile(r"(?<![\d/])(\d{1,2})\s*(?:-|–|—|~|den|toi)\s*(\d{1,2})\s*(?:thang|months?)\b")


def read_lease_range(text):
    """(low, high) for a stated stay range ('2–3 tháng') that is the stay the shared rule reads."""
    t = _norm(unicodedata.normalize("NFC", str(text or "")))
    low = _stay_months(t)
    for m in _LEASE_RANGE.finditer(t):
        lo, hi = int(m.group(1)), int(m.group(2))
        before = t[max(0, m.start() - 25):m.start()]
        if re.search(r"(?:coc|deposit|tra\s+truoc|upfront|in\s+advance)\W*\w*\W*$", before):
            continue
        if lo < hi <= 36 and lo == low:
            return lo, hi
    return None


_CONTACT_PATTERNS = (
    ("Telegram", re.compile(r"(?:telegram|tele|tg)\s*[:\-]?\s*(@[A-Za-z0-9_]{4,32})|t\.me/([A-Za-z0-9_]{4,32})", re.I)),
    ("Telegram", re.compile(r"\btelegram\b", re.I)),
    ("Facebook Messenger", re.compile(r"(?:m\.me|(?:www\.)?facebook\.com|fb\.com)/([A-Za-z0-9_.\-]{3,60})", re.I)),
    ("Facebook Messenger", re.compile(r"\b(?:facebook|messenger|fb)\b", re.I)),
    ("Zalo", re.compile(r"\bzalo\b", re.I)),
    ("WhatsApp", re.compile(r"\b(?:whatsapp|whats\s*app|wa)\b(?=\s*[:\-]?\s*\+?\d)|\bwhatsapp\b", re.I)),
)


def read_client_contacts(text):
    """How the renter asks to be contacted, as written for the broker: ['Telegram @x', 'Facebook Messenger'].

    Broker side only: the renter bot keeps masking handles before any AI call (demand_ai.mask_contacts)."""
    value = str(text or "")
    out = []
    for label, pattern in _CONTACT_PATTERNS:
        if any(x.split(" ")[0] == label.split(" ")[0] for x in out):
            continue
        m = pattern.search(value)
        if not m:
            continue
        handle = next((g for g in m.groups() if g), None) if m.groups() else None
        if handle and label == "Telegram" and not handle.startswith("@"):
            handle = "@" + handle
        if label == "Zalo" or label == "WhatsApp":
            phone = re.search(r"(?:\+?\d[\d .\-]{7,15}\d)", value[m.end():m.end() + 25])
            handle = re.sub(r"[ .\-]", "", phone.group()) if phone else None
        out.append(f"{label} {handle}" if handle else label)
    return out


_SOFT_NEEDS = (
    ("Yên tĩnh", r"yen\s+tinh|\bquiet\b|khong\s+(?:co\s+)?tieng\s+on|\bno\s+noise\b"),
    ("Không gần công trình xây/sửa", r"cong\s+trinh\s+xay\s+dung|xay\s+dung\s+hoac\s+sua\s+chua|\bconstruction\b|\brenovation\b"),
    ("Không ẩm mốc, không mùi", r"nam\s+moc|am\s+(?:uot|moc)|\bmo(?:u)?ld\b|\bdamp(?:ness)?\b|mui\s+kho\s+chiu|unpleasant\s+smells?"),
    ("Hàng xóm yên tĩnh", r"hang\s+xom\s+yen\s+tinh|quiet\s+neighbo(?:u)?rs?"),
    ("Có phòng làm việc riêng", r"(?:goc|phong|cho)\s+lam\s+viec|home\s+office|\bworkspace\b|work\s+from\s+home|\bwfh\b"),
    ("Nội thất đẹp, hoàn thiện tốt", r"noi\s+that\s+dep|thiet\s+ke\s+(?:dep|hai\s+hoa)|interior\s+design|high[- ]quality\s+finish"),
    ("Phòng tắm vách kính", r"vach\s+kinh|glass\s+(?:partition|shower|screen)|shower\s+screen"),
    ("Nhiều ánh sáng", r"nhieu\s+anh\s+sang|anh\s+sang\s+tu\s+nhien|natural\s+light|\bbright\b"),
    ("Cặp đôi", r"cap\s+doi|\bcouple\b|vo\s+chong"),
)


def read_soft_needs(text):
    """Needs that no listing field can check (quiet, no mould, a work room...), as short Vietnamese labels."""
    t = _norm(text)
    return [label for label, pattern in _SOFT_NEEDS if re.search(pattern, t)]


def is_renter_request(text):
    t=_norm(text); accented=_accented(text)
    if _commercial_premises(t): return False
    if re.search(r"cho thue lai|sublet.*operat|van hanh.*cho thue",t): return False
    supply=bool(re.search(r"\b(?:chinh chu|owner|landlord|agent)\b.{0,45}\b(?:available|for rent|gia|price|rent)\b|\bavailable now\b",t) or
                re.search(r"\bfor rent\b.{0,45}\d+(?:[.,]\d+)?\s*(?:tr|trieu|mil(?:lion)?|mln|m|vnd|usd|\$)\b|cho thue\s+(?:a\s+)?"+DWELLING,t))
    seek=re.search(r"\b(?:can thue|can tim|dang tim|tim|muon thue|looking for|looking to rent|searching for|does anyone have|need|i need|we need)\b",t)
    if seek:
        # Preserve FILTER3's broad seeking behaviour.  Only reject when the
        # immediate grammatical object is a provider or an animal/new pet owner.
        after=t[seek.end():seek.end()+90]
        # “for rent”/“cho thuê” can describe what a seeker wants.  The other
        # cues identify an offer even after an opening seeking word.
        if re.search(r"\b(?:available|owner|gia\s+chi|price\s+only)\b", after):
            return False
        if re.match(r"\s*(?:a\s+)?roommate\b", after) and re.search(r"\b(?:share|existing|my)\b", after):
            return False
        if re.match(r"\s*(?:a|an|the)?\s*(?:agent|realtor|broker)\b",after) and not re.search(r"(?:help\s+)?find(?:\s+me)?\s+(?:an?\s+)?"+DWELLING, after): return False
        if re.match(r"\s*(?:a|an|the)?\s*(?:cleaner|plumber|service|pet\s+sitter)\b",after): return False
        if re.match(r"\s*(?:nguoi|dich vu)\s+(?:cham soc|giu|trong|don dep|sua)\b",after): return False
        after_accented=accented[seek.end():seek.end()+90]
        if re.match(r"\s*(?:a\s+)?(?:new\s+)?owner\s+for\s+(?:a\s+)?(?:cat|dog|pet)\b",after) or re.match(r"\s*(?:chó|mèo|pet)\b",after_accented): return False
        return True
    if supply: return False
    parsed=parse_client_request(text)
    # FILTER3's terse-request fallback stays narrow.  A bare "home" or "any"
    # is never enough; a bedroom requirement is independently meaningful.
    if re.search(r"\blooking\s+(?:for\s+)?(?:an?\s+)?(?:apartments?|flats?|condos?|studio|villa|house|room)\b", t): return True
    if re.search(r"\b(?:couple|dates?\s+of\s+stay)\b", t) and re.search(r"\b(?:apartment|flat|condo|studio|villa|house|room)\b", t): return True
    if re.search(r"\bany\b", t) and parsed.get("bedrooms") is not None: return True
    return bool(parsed.get("bedrooms") is not None and parsed.get("max_price") is not None and (parsed.get("district") or parsed.get("ward")))


def parse_client_request(text, reference_time=None):
    t=_norm(text); accented=_accented(text)
    if _commercial_premises(t): return {}
    bedrooms,options=_bedrooms(t); budget=read_budget(text); low,high=budget["min_price"],budget["max_price"]; people,period=budget["people"],budget["period"]; areas,excluded=_area(t); types,excluded_types=_property_types(t); out={}
    if budget["budget_approx"]: out["budget_approx"] = True
    if bedrooms is not None: out.update(bedrooms=bedrooms,bedroom_options=options)
    if low is not None: out["min_price"]=low
    if high is not None and high not in ({people[1]} if people else set()) and high != (period[1] if period else None): out["max_price"]=high
    if people:
        out.update(price_per_person=people[1],price_basis="per_person")
        if people[0]!=people[1]: out["price_per_person_range"]=people
        m=re.search(r"(?:for\s+)?(\d+)\s+(?:people|persons|nguoi)\b",t)
        if m:
            n=int(m.group(1)); out["price_for_people"]=people[1]*n
            if people[0]!=people[1]: out["price_for_people_range"]=[people[0]*n,people[1]*n]
    if period: out["period_price"]={"amount":period[1],"period":period[3]}
    if areas:
        out["areas"]=areas; out["district"],out["ward"]=areas[0]["district"],areas[0]["ward"]
    # CLIENTREAD: an excluded building outside the located catalog ("Sam Towers") is still excluded by name.
    if excluded or re.search(LIST_EXCLUSION_CUE, t):
        for name in read_building_preferences(text)["excluded"]:
            if not any(_norm(name) in (x.get("alias") or _norm(x.get("name"))) or (x.get("alias") and x["alias"] in _norm(name))
                       for x in excluded if x.get("level") == "building"):
                excluded.append({"name": name, "district": None, "ward": None, "level": "building", "alias": _norm(name)})
    if excluded: out["excluded_areas"]=excluded
    if out.get("max_price") is not None:
        apply_budget_target_cap(out, text)
    if types: out.update(property_type_options=types,property_type=types[0])
    if excluded_types: out["excluded_property_types"]=excluded_types
    if re.search(r"(?:\b(?:i|we)\s+(?:keep|have)\s+no\s+pets?\b|\b(?:no|without)\s+(?:any\s+)?(?:animals?|dogs?|cats?)\b|toi\s+(?:khong|ko)\s+nuoi\s+(?:pet|cho|meo)|khong\s+(?:co|nuoi)\s+(?:thu\s+cung|pet|cho|meo)\b|pets?\s+(?:none|no)\b|\bno\s+pets?\b(?=$|[^\w\s]))",t): out["pets"]="none"
    elif re.search(r"(?:pets?\s+not\s+allowed|no pets?\s+(?:please|building|allowed)|cam pets?)",t): out["pets"]="not_allowed"
    elif re.search(r"pet[- ]friendly|cho phep nuoi|co the nuoi|have (?:a )?(?:small )?(?:cat|dog)|with my (?:small )?(?:cat|dog)|\b(?:small )?(?:cat|dog)s?\b",t) or re.search(r"\b(?:có\s+(?:con\s+)?(?:chó|mèo)|nuôi\s+(?:chó|mèo))\b",accented): out["pets"]="allowed"
    if "pets" not in out and re.search(r"(?:bringing|bring|owner of)\s+(?:my\s+|a\s+|an\s+|one\s+|two\s+|small\s+)*(?:cat|dog|puppy|kitten)s?", t):
        out["pets"]="allowed"
    if re.search(r"full furnished|fully furnished|day du noi that",t): out["furnishing"]="full"
    elif re.search(r"unfurnished|khong noi that|nha trong",t): out["furnishing"]="empty"
    req=_requirements(t)
    if req: out["amenities"]=req
    lease_months=_stay_months(t)
    if lease_months is not None:
        out["lease_months"]=lease_months
    elif re.search(r"\b(?:short[- ]term|ngan han|\d+\s*(?:w|wk|wks|week|weeks))\b",t): out["lease_note"]="short_term"
    elif (re.search(r"\b(?:half|a half)\s+(?:a\s+)?year\b", t) and
          re.search(r"\b(?:lease|stay|rental|rent|contract|duration|term|thue|o\s+trong)\b", t) and
          not re.search(r"\b(?:year[- ]old|baby|child|daughter|son|sublet|sublease|take\s+over)\b", t)):
        out["lease_months"]=6
    elif re.search(r"\b(?:monthly\s+(?:lease|rental|contract)|month[- ]to[- ]month\s+(?:lease|rental|contract))\b", t): out["lease_note"]="long_term"
    elif re.search(r"\b(?:long[- ]term|dai han)\b",t): out["lease_note"]="long_term"
    move = read_iso_move_in(text) or _move_in_iso(t, reference_time=reference_time)
    if move: out["move_in"] = move
    # RUIFIX7 C1: the coded soft wants (MATCHCODE) are read by the broker-side reader, one rule for both flows.
    # Present (empty when absent) whenever something was read, so an edited request overwrites the old wants;
    # a text that says nothing stays {}.
    if not out:
        return out
    from db.client_rules import read_client_wants
    wants = read_client_wants(text)
    out["want_amenities"] = wants.get("want_amenities", [])
    out["want_views"] = wants.get("want_views", [])
    out["want_lease_type"] = wants.get("want_lease_type")
    out["needs_foreigner_ok"] = bool(wants.get("needs_foreigner_ok"))
    out["needs_ev"] = bool(wants.get("needs_ev"))
    # REQFIELDS (Khanh 29/11): the fields a standard listing post carries, read from the need (one reader, db.request_fields).
    from db.request_fields import read_request_fields
    fields = read_request_fields(text)
    out.update(fields)
    if fields.get("pets_required") and "pets" not in out:
        out["pets"] = "allowed"
    return out
