"""Read a money amount typed by a broker (commission, deal value).

The ONE reader for amounts a broker types as an answer ("15tr", "15tr5",
"1,5 tỷ", "500k", "7.500.000đ"). Rent prices inside a listing post keep
using parser.parse_price, which has to find a price inside free text; this
reader takes a short reply that should be ONLY an amount and refuses
anything it cannot read in full. It never drops part of what was typed:
an unreadable or ambiguous reply returns None so the bot asks again.

Pure module (no Telegram, no DB) so the bot and the webapp can share it.
"""
import re
import math

# unit word -> multiplier. Every word the commission step's "is this an
# amount?" filter accepts comes from here (feat_deals imports AMOUNT_WORDS),
# so the filter can never accept a word this reader cannot turn into money.
UNIT_WORDS = {
    "tỷ": 1_000_000_000, "tỉ": 1_000_000_000,
    "ty": 1_000_000_000, "ti": 1_000_000_000,
    "triệu": 1_000_000, "trieu": 1_000_000, "tr": 1_000_000,
    "củ": 1_000_000, "cu": 1_000_000, "m": 1_000_000,
    "nghìn": 1_000, "ngàn": 1_000, "nghin": 1_000, "ngan": 1_000,
    "k": 1_000,
}
# currency markers: allowed once, as the last word ("7.500.000đ",
# "15 triệu đồng"); they never multiply.
CURRENCY_WORDS = {"đ", "đồng", "dong", "vnd", "vnđ"}
AMOUNT_WORDS = frozenset(UNIT_WORDS) | frozenset(CURRENCY_WORDS)

# A bare number below this ("15") is read as "probably 15 triệu" by a
# human but is 15 đồng literally -> ambiguous -> ask again.
MIN_BARE_AMOUNT = 1000


def format_vnd(vnd):
    """Render a positive VND amount with the shared compact notation."""
    if isinstance(vnd, bool):
        return ""
    try:
        amount = float(vnd)
    except (TypeError, ValueError):
        return ""
    if not math.isfinite(amount) or amount <= 0:
        return ""
    if amount >= 1_000_000:
        text = f"{amount / 1_000_000:.1f}".rstrip("0").rstrip(".")
        return text.replace(".", ",") + "tr"
    return f"{round(amount / 1_000):.0f}k"


def format_vnd_full(vnd):
    """Render a VND value to the nearest đồng, with Vietnamese grouping."""
    if isinstance(vnd, bool):
        return "0đ"
    try:
        amount = float(vnd)
    except (TypeError, ValueError):
        return "0đ"
    if not math.isfinite(amount) or amount <= 0:
        return "0đ"
    rounded = int(math.floor(amount + 0.5))
    return f"{rounded:,}".replace(",", ".") + "đ"


# IN-21: "10~12tr" -- the stored rent stays the lower bound (filters / matching read it); the whole
# range is kept beside it and shown on the summary card and in the post text.
_RANGE_IN_TEXT = re.compile(
    r"(?<![\w.,])(\d+(?:[.,]\d+)?)\s*(?:tr|tri[eệ]u|m|million)?\s*[-–—~]\s*"
    r"(\d+(?:[.,]\d+)?)\s*(?:tr|tri[eệ]u|m|million)(?![\w])", re.I)


def price_range_in_text(text, price_vnd):
    """[low, high] when the post writes a million range whose low end is ``price_vnd``; else None."""
    if not text or not price_vnd:
        return None
    for m in _RANGE_IN_TEXT.finditer(str(text)):
        try:
            low = float(m.group(1).replace(",", ".")) * 1_000_000
            high = float(m.group(2).replace(",", ".")) * 1_000_000
        except ValueError:
            continue
        if abs(low - float(price_vnd)) < 1 and low < high <= 3 * low:
            return [int(round(low)), int(round(high))]
    return None


def shown_range(parsed):
    """The stored range, only while it still belongs to the stored price (an edit drops it)."""
    rng = (parsed or {}).get("price_range")
    price = (parsed or {}).get("price_vnd")
    if (isinstance(rng, (list, tuple)) and len(rng) == 2 and price
            and abs(float(rng[0]) - float(price)) < 1 and float(rng[1]) > float(rng[0])):
        return [rng[0], rng[1]]
    return None


def format_price_range(low, high):
    """'10–12tr' (shared million unit written once), '9,5–12tr', else both ends in full."""
    a, b = format_vnd(low), format_vnd(high)
    if a.endswith("tr") and b.endswith("tr"):
        return a[:-2] + "–" + b
    return f"{a}–{b}"


def price_text(parsed):
    """The ONE rent text for a listing (bot card, post, mini app): '12tr' or the range '10–12tr'."""
    rng = shown_range(parsed)
    if rng:
        return format_price_range(*rng)
    return format_vnd((parsed or {}).get("price_vnd"))


def english_price(value):
    """English price form shared by TPLEN templates and the client message:
    'VND 12M', 'VND 12.5M', 'VND 800k' ('[price]' when missing)."""
    compact = format_vnd(value)
    if not compact:
        return "[price]"
    if compact.endswith("tr"):
        compact = compact[:-2] + "M"
    return "VND " + compact.replace(",", ".")


def parse_price_answer(text):
    """Read one listing price answer, including decimal millions."""
    if text is None:
        return None
    s = str(text).strip().lower()
    if not s:
        return None
    # A leading minus is a rejected amount, not punctuation that the free-text
    # listing parser may discard.  Keep this shared reader authoritative for
    # both Telegram and the mini app.
    if re.match(r"^-\s*\d", s):
        return None
    if re.search(r"(?:trieu|tr|ty|ti|k|nghin|m|cu)\s*$", s):
        value = parse_money(s)
        if value is not None:
            return value
    if re.fullmatch(r"\d+(?:[.,]\d+)?", s):
        parts = re.split(r"[.,]", s)
        if len(parts) == 2 and len(parts[1]) in (1, 2) and len(parts[0]) < 4:
            return int(round(float(s.replace(',', '.')) * 1_000_000))
        if len(parts) == 2 and len(parts[0]) >= 4:
            return int(round(float(s.replace(',', '.'))))
        value = _number(s, with_unit=False)
        if value is not None and value >= MIN_BARE_AMOUNT:
            return int(value)
    value = parse_money(s)
    if value is not None:
        return value
    # The listing parser below intentionally finds a price inside free text.
    # For an answer, first prove that the first clause is wholly price-shaped;
    # later clauses/lines may still contain the broker's note.
    first = s.splitlines()[0]
    first = re.split(r"[,;.!?]\s+", first, maxsplit=1)[0].strip()
    first = re.sub(
        r"^(?:(?:gi[aá](?:\s+m[oớ]i|\s+thu[eê]|\s+cho\s+thu[eê])?|"
        r"thu[eê]|cho\s+thu[eê]|rent|price|t[aầ]m|kho[aả]ng)\s*[:=.\-]?\s*)",
        "", first, count=1)
    suffix = re.compile(
        r"\s*(?:/(?:tháng|thang|th|1\s*tháng|1\s*thang)|"
        r"(?:mỗi|moi|một|mot|1)\s+(?:tháng|thang)|tháng|thang|month|"
        r"nhé|nhe|nha|ạ|a|thôi|thoi|(?:có\s+)?thương\s+lượng|"
        r"(?:co\s+)?thuong\s+luong|tl|\(tl\))?[\s.!?;,:]*$")
    previous = None
    while first != previous:
        previous = first
        first = suffix.sub("", first).strip()

    shaped = parse_money(first) is not None
    if not shaped:
        range_match = re.fullmatch(
            r"(?:t[uừ]\s+)?(.+?)\s*(?:-|–|—|~|đ[eế]n|den|t[oớ]i)\s*(.+)", first)
        if range_match:
            low, high = range_match.groups()
            shaped = (parse_money(high) is not None and
                      (parse_money(low) is not None or
                       re.fullmatch(r"\d+(?:[.,]\d+)?", low.strip()) is not None))
    if not shaped:
        shaped = re.fullmatch(r"(?:\$\s*\d+(?:[.,]\d+)?|\d+(?:[.,]\d+)?\s*(?:\$|usd))", first) is not None
    if not shaped:
        return None
    # Keep the historical free-text reader used by the bot for amounts with
    # surrounding words.
    from intake.parser import parse_price
    value, _confidence = parse_price(s)
    return None if value is None else int(value)

_TOKEN = re.compile(r"\s*(?:(\d+(?:[.,]\d+)*)|([^\W\d_]+))", re.UNICODE)


def _tokenize(t):
    """[('num', '15'), ('word', 'tr'), ...] or None if a stray char is
    left (e.g. '$', '+', '-')."""
    out, pos = [], 0
    t = t.rstrip()
    while pos < len(t):
        m = _TOKEN.match(t, pos)
        if not m or m.end() == pos:
            return None
        if m.group(1):
            out.append(("num", m.group(1)))
        else:
            out.append(("word", m.group(2)))
        pos = m.end()
    return out


def _number(s, with_unit):
    """Value of a number token, or None if ambiguous.

    '7.500.000' / '7,500,000' -> 7500000 (thousand groups)
    '1,5' / '1.25'            -> decimal, only meaningful before a unit
    '1.500'                   -> thousand group when bare; ambiguous
                                 (1,5 or 1500?) before a unit -> None
    A grouped number before a unit ('7.500.000k') is ambiguous too: it is
    either a typo or 7,5 tỷ, and a wrong guess is a wrong deal -> None.
    """
    seps = re.findall(r"[.,]", s)
    if not seps:
        return int(s)
    parts = re.split(r"[.,]", s)
    if len(seps) == 1:
        frac = parts[1]
        if len(frac) == 3:
            if with_unit:
                return None
            return int(parts[0] + frac)
        if not with_unit:
            return None
        return float(parts[0] + "." + frac)
    # several separators: must be one kind, 1-3 leading digits, 3-digit groups
    if len(set(seps)) != 1 or not (1 <= len(parts[0]) <= 3) \
            or any(len(p) != 3 for p in parts[1:]):
        return None
    if with_unit:
        return None
    return int("".join(parts))


def parse_money(text):
    """Amount in VND (int) for a short typed amount, or None.

    Reads: 15tr, 15 triệu, 15tr5 (= 15,5 triệu), 15 triệu 500 nghìn,
    1 tỷ / 1 tỉ / 1,5 tỷ / 1 tỷ 2, 500k, 500 nghìn/ngàn, 15 củ, 15m,
    15000000, 7.500.000, 7500000đ, 7.500.000 vnd, 15 triệu đồng.
    None for anything ambiguous or not fully readable.
    """
    if text is None:
        return None
    t = str(text).strip().lower()
    if not t or "\n" in t:
        return None
    toks = _tokenize(t)
    if not toks:
        return None
    if toks[-1][0] == "word" and toks[-1][1] in CURRENCY_WORDS:
        toks = toks[:-1]
    if not toks or toks[0][0] != "num":
        return None
    # group into (number, unit-or-None)
    comps = []
    i = 0
    while i < len(toks):
        kind, val = toks[i]
        if kind != "num":
            return None          # two words in a row, or a currency mid-way
        unit = None
        if i + 1 < len(toks) and toks[i + 1][0] == "word":
            unit = toks[i + 1][1]
            if unit not in UNIT_WORDS:
                return None
            i += 2
        else:
            i += 1
        comps.append((val, unit))

    # one bare number: a fully written amount
    if len(comps) == 1 and comps[0][1] is None:
        n = _number(comps[0][0], with_unit=False)
        if n is None or n < MIN_BARE_AMOUNT:
            return None
        return int(n)

    total = 0
    prev_mult = None
    prev_was_decimal = False
    for idx, (num, unit) in enumerate(comps):
        if unit is None:
            # trailing digits after a unit: "15tr5" = 15,5tr, "1 tỷ 2" =
            # 1,2 tỷ, "2tr500" = 2,5tr. Only plain digits, last position.
            if idx != len(comps) - 1 or prev_mult is None \
                    or prev_was_decimal or not num.isdigit() or len(num) > 3:
                return None
            total += int(num) * prev_mult / (10 ** len(num))
            break
        if prev_was_decimal:
            return None          # "1,5 tỷ 200 triệu": which one is meant?
        mult = UNIT_WORDS[unit]
        n = _number(num, with_unit=True)
        if n is None:
            return None
        if prev_mult is not None:
            # units must go down, and each part must fit under the one
            # before it ("15 triệu 1500 nghìn" is not an amount)
            if mult >= prev_mult or n * mult >= prev_mult:
                return None
        total += n * mult
        prev_mult = mult
        prev_was_decimal = isinstance(n, float)
    total = int(round(total))
    return total if total > 0 else None


def looks_like_amount(text, max_len=30):
    """True for a short single-line reply made only of digits and the
    amount words above (used to tell an amount from a pasted listing)."""
    t = (text or "").strip().lower()
    if not t or len(t) > max_len or "\n" in t:
        return False
    if not re.search(r"\d", t):
        return False
    words = re.findall(r"[^\W\d_]+", t)
    return all(w in AMOUNT_WORDS for w in words)


_NEG_AMOUNT = re.compile(
    r"(?<![\w.,/:+-])-\d[\d.,]*\s*"
    r"(?:(?:trieu|tr|cu|ty|ti|nghin|ngan|k|m|d|dong|vnd)(?![a-z0-9])|(?=\s|$|[,;.!?]))")


def has_negative_amount(text):
    """True when a typed reply carries a money amount with a leading minus
    ("-5 triệu", "giá -5tr", "-5000000"). The shared rule for the Telegram card
    reply path; the mini app form path rejects the same strings in
    parse_price_answer. A range ("10-12tr"), a phone ("0901-234-567") or a
    dash between words ("12tr - full") has a digit/word right before the dash
    or none right after it, so it is not an amount with a minus."""
    import unicodedata
    folded = "".join(c for c in unicodedata.normalize("NFD", str(text or "").lower())
                     if unicodedata.category(c) != "Mn").replace("đ", "d")
    for m in _NEG_AMOUNT.finditer(folded):
        before = folded[:m.start()]
        if re.search(r"\d\s*(?:trieu|tr|cu|ty|ti|nghin|ngan|k|m|d)?\s*$", before):
            continue  # "10 -12tr": a range, not a negative amount
        tail = m.group(0)
        has_unit = bool(re.search(r"[a-z]\s*$", tail))
        digits = re.sub(r"\D", "", tail)
        if has_unit or len(digits) >= 4:
            return True
    return False
