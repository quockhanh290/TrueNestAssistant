"""SPLIT70 (Khanh 22-23/11): a post that lists several home types, each with its own rent.

One shared core for the bot (``b70:`` buttons) and the mini app (Cần xem actions bundle0/1/both/pick):
    unit_options(text)   rule reader, [] = do not ask (catalog posts, one-home posts)
    question(options, pronoun)   the one sentence and its buttons
    pending_question(...)   the question of a draft that has not been answered yet
    apply(broker_id, listing_id, choice, source=...)   the answer: writes the draft, makes the copies

Logic only (R24): no telegram, no HTTP, no DOM. Spec: .coord/split70/spec.md.
"""
import re
import threading
import unicodedata



DRAFT_STATUSES = ("draft", "pending_info")
BOTH_LABEL = "Cả hai, tách 2 tin"
TICK_LINE = "Muốn đăng vài loại thì mở mini app để tick."
OPEN_APP_LABEL = "Chọn vài loại trong mini app"
MIN_RENT_M, MAX_RENT_M = 1.5, 150.0
LABEL_MAX = 24

_TEXTS = {
    "gone": "Tin này không còn nữa ạ.",
    "not_found": "Em không tìm thấy tin này.",
    "bad_target": "Chọn loại căn trước ạ.",
}
_LOCK = threading.Lock()


def _fail(reason, text_vi=None):
    return {"ok": False, "reason": reason, "text_vi": text_vi or _TEXTS.get(reason, "")}


# ------------------------------------------------------------------ text helpers
def _fold(text):
    """Lower-case, accents stripped, d-bar -> d; keeps the length of an NFC text."""
    out = []
    for ch in unicodedata.normalize("NFC", str(text or "")).lower():
        if ch == "đ":
            out.append("d")
            continue
        base = unicodedata.normalize("NFD", ch)[0]
        out.append(base if base.isascii() or unicodedata.category(base)[0] in "LN" else ch)
    return "".join(out)


_ROOM = re.compile(
    r"(?<![\d.,])(?:(studio)|(phong\s*thu)|([1-9])\s*(?:pn|br|bed(?:room)?s?|phong\s*ngu))(?![a-z0-9])")


def _rooms_in(folded):
    """Distinct bedroom counts named in the text (0 = studio)."""
    found = []
    for m in _ROOM.finditer(folded):
        beds = 0 if (m.group(1) or m.group(2)) else int(m.group(3))
        if beds not in found:
            found.append(beds)
    return found


_AMT = (r"(?:\d{1,3}tr\d{1,3}k?"
        r"|\d{1,3}(?:[.,]\d{1,2})?\s{0,1}(?:tr|trieu|million|mil)(?![a-z0-9])"
        r"|\d{1,3}(?:[.,]\d{1,2})?\s{0,1}m(?![a-z0-9\u00b2\u00b3]))")
_DASH = r"(?:-|\u2013|\u2014|~|\bden\b|\bto\b)"
_RANGE = re.compile(rf"(?<![\d.,])(\d{{1,3}}(?:[.,]\d{{1,2}})?|{_AMT})\s*{_DASH}\s*({_AMT})")
_SINGLE = re.compile(rf"(?<![\d.,]){_AMT}")
_SKIP_BEFORE = re.compile(
    r"(?:\b(?:coc|deposit|dien|nuoc(?!\s+ngoai)|electric|water|phi|fee|internet|wifi|quan\s*ly|management|"
    r"giam|discount|pet|hem|ngo|kiet|rong|ngang|dai|cao|sau|rong)\b[^\n\d]{0,14})$")
_SKIP_AFTER = re.compile(
    r"\s*(?:coc|deposit|dien|nuoc|phi\b|/\s*(?:nguoi|person|m2|ngay|day|night|dem|kwh|so|khoi|m3)|per\s+(?:person|night|day))")
_ESTIMATE = re.compile(r"(?:<|\u2264|\bduoi|\bunder|\btu\b|\bfrom\b|\bkhoang|~|\bup\s*to|\btoi\s*da|\bapprox)\s*[^\d\n]{0,8}$")


def _millions(token):
    token = token.strip()
    m = re.fullmatch(r"(\d{1,3})tr(\d{1,3})k?", token)
    if m:
        return int(m.group(1)) + float("0." + m.group(2))
    m = re.match(r"(\d{1,3}(?:[.,]\d{1,2})?)", token)
    return float(m.group(1).replace(",", "."))


def _prices_in(folded):
    """Monthly rents read from one fragment: [(low_m, high_m|None, estimated, start)], in order."""
    out, taken = [], []

    def ok(start, end):
        before, after = folded[max(0, start - 30):start], folded[end:end + 16]
        return not _SKIP_BEFORE.search(before) and not _SKIP_AFTER.match(after)

    for m in _RANGE.finditer(folded):
        if not ok(m.start(), m.end()):
            continue
        low, high = _millions(m.group(1)), _millions(m.group(2))
        if low < high and MIN_RENT_M <= low and high <= MAX_RENT_M * 2:
            est = bool(_ESTIMATE.search(folded[max(0, m.start() - 14):m.start()]))
            out.append((low, high, est, m.start()))
            taken.append((m.start(), m.end()))
    for m in _SINGLE.finditer(folded):
        if any(a <= m.start() < b for a, b in taken) or not ok(m.start(), m.end()):
            continue
        value = _millions(m.group(0))
        if not MIN_RENT_M <= value <= MAX_RENT_M:
            continue
        est = bool(_ESTIMATE.search(folded[max(0, m.start() - 14):m.start()]))
        out.append((value, None, est, m.start()))
    out.sort(key=lambda item: item[3])
    return out


_BREAKS = re.compile(r"[\n\u2022\u25aa\u2023\u25e6|;]")
_SPLIT_BEFORE_ROOM = re.compile(
    r"\s*(?:,|&|\bva\b|\band\b)\s*(?=(?:studio|phong\s*thu|[1-9]\s*(?:pn|br|bed|phong\s*ngu))(?![a-z0-9]))")


def _fragments(text):
    """[(original, folded)] pieces of the post, cut at line ends, bullets, | ; and before "va 2PN"."""
    text = unicodedata.normalize("NFC", str(text or ""))
    folded = _fold(text)
    cuts = [0]
    for m in _BREAKS.finditer(text):
        cuts += [m.start(), m.end()]
    for m in _SPLIT_BEFORE_ROOM.finditer(folded):
        cuts += [m.start(), m.end()]
    cuts = sorted(set(cuts + [len(text)]))
    return [(text[a:b], folded[a:b]) for a, b in zip(cuts, cuts[1:]) if re.search(r"[^\W_]", text[a:b])]


_CATALOG = re.compile(
    r"danh\s*sach|khong\s*co\s*trong\s*toa|mot\s*so\s*(?:nha|can)|cac\s*(?:can|nha)\s*khac|gio\s*hang"
    r"|tong\s*hop\s*can|other\s*(?:apartments|units|properties|houses)|list\s*of\s*available")


# ------------------------------------------------------------------ labels
_LEAD = re.compile(r"^[^\w]+|^can\s+", re.I)
_TRAIL_WORDS = ("gia", "chi", "tu", "khoang", "la", "giá", "chỉ", "từ", "khoảng", "là")


def _clean_label(piece, beds):
    """The post's own words for one home type (spec 2.7)."""
    text = re.sub(r"[()\[\]]", " ", piece)
    text = re.sub(r"\s+", " ", text).strip()
    for _ in range(3):
        text = re.sub(r"^[^\w]+", "", text)
        text = re.sub(r"^c[aă]n\s+", "", text, flags=re.I)
    for _ in range(4):
        text = re.sub(r"[\s:\-\u2013\u2014,.]+$", "", text)
        parts = text.rsplit(" ", 1)
        if len(parts) == 2 and parts[1].lower() in _TRAIL_WORDS:
            text = parts[0]
    text = re.sub(r"(?<![\w.,])(\d)\s*pn\b", lambda m: m.group(1) + "PN", text, flags=re.I)
    text = re.sub(r"\bstudio\b", "Studio", text, flags=re.I)
    if len(text) > LABEL_MAX:
        cut = text[:LABEL_MAX + 1].rsplit(" ", 1)[0]
        text = cut if cut else text[:LABEL_MAX]
    return text.strip(" :-\u2013\u2014,.") or unit_label(beds)


def unit_label(beds):
    return "Studio" if beds == 0 else f"{beds}PN"


# ------------------------------------------------------------------ the reader
def _candidates(text):
    """One entry per fragment that names exactly one home type and a rent (spec 2.1-2.2, 2.6b)."""
    frags = _fragments(text)
    out, i = [], 0
    while i < len(frags):
        piece, folded = frags[i]
        rooms, prices = _rooms_in(folded), _prices_in(folded)
        label_piece = piece
        if len(rooms) == 1 and not prices and len(piece) <= 60 and i + 1 < len(frags):
            nxt_folded = frags[i + 1][1]
            nxt_prices = _prices_in(nxt_folded)
            if nxt_prices and not _rooms_in(nxt_folded):       # 2.6b: "P.202 - 2PN" + "10 trieu/thang"
                prices, i = nxt_prices, i + 1
        elif len(rooms) == 1 and prices:
            label_piece = piece[:prices[0][3]]
        if len(rooms) == 1 and prices:
            low, high, est, _start = prices[0]
            out.append({"bedrooms": rooms[0], "low": low, "high": high, "est": est, "piece": label_piece})
        i += 1
    return out


def unit_options(text):
    """The home types a post offers, each with its rent, in post order; [] = do not ask."""
    folded_all = _fold(text)
    if not folded_all or _CATALOG.search(folded_all):
        return []
    items = _candidates(text)
    if not items:
        return []
    merged = []
    for it in items:
        same = [m for m in merged if m["bedrooms"] == it["bedrooms"]]
        if any(m["low"] == it["low"] and m["high"] == it["high"] for m in same):
            continue                                              # 2.3: same rooms + same rent (two languages)
        if it["est"] and any(not m["est"] for m in same):
            continue                                              # "tu 6tr5" in the title, the body has the range
        merged.append(it)
    exact = [m for m in merged if not m["est"] and m["high"] is None]
    if not exact or len({m["bedrooms"] for m in merged}) < 2:     # 2.5 / 2.4
        return []
    count = {}
    for m in merged:
        count[m["bedrooms"]] = count.get(m["bedrooms"], 0) + 1
    options = []
    for m in merged:
        label = unit_label(m["bedrooms"]) if count[m["bedrooms"]] == 1 else _clean_label(m["piece"], m["bedrooms"])
        options.append({"bedrooms": m["bedrooms"], "label": label,
                        "price_vnd": int(round(m["low"] * 1_000_000)),
                        "price_max_vnd": int(round(m["high"] * 1_000_000)) if m["high"] is not None else None})
    seen = {}
    for opt in options:                                           # 2.7: two equal labels -> " (1)", " (2)"
        seen[opt["label"]] = seen.get(opt["label"], 0) + 1
    index = {}
    for opt in options:
        if seen[opt["label"]] > 1:
            index[opt["label"]] = index.get(opt["label"], 0) + 1
            opt["label"] = f"{opt['label']} ({index[opt['label']]})"
    return options


# ------------------------------------------------------------------ the sentence
def _num(value):
    return ("%g" % round(value, 3)).replace(".", ",")


def price_words(option):
    low = option["price_vnd"] / 1_000_000
    if option.get("price_max_vnd"):
        return f"{_num(low)}\u2013{_num(option['price_max_vnd'] / 1_000_000)} triệu"
    return f"{_num(low)} triệu"


def _item_words(option):
    return f"{option['label']} {price_words(option)}"


def _pronoun(pronoun):
    pronoun = str(pronoun or "").strip()
    if not pronoun:
        from db.brokers import broker_pronoun
        pronoun = broker_pronoun()
    return pronoun[0].upper() + pronoun[1:]


def question(options, pronoun):
    """(text, [(button label, key)]) for the 2-type question of decision 70 or the 3+ one (spec 3)."""
    options = list(options or [])
    n = len(options)
    if n == 2:
        text = (f"Bài này có {_item_words(options[0])} và {_item_words(options[1])}. "
                f"{_pronoun(pronoun)} muốn đăng căn nào?")
    else:
        text = (f"Bài này có {n} loại căn: " + ", ".join(_item_words(o) for o in options) +
                f". {_pronoun(pronoun)} muốn đăng căn nào?")
    buttons = [(f"{o['label']} · {price_words(o)}", str(i)) for i, o in enumerate(options)]
    buttons.append((BOTH_LABEL, "both") if n == 2 else (f"Tất cả, tách {n} tin", "all"))
    return text, buttons


def is_answered(listing):
    return bool(((listing or {}).get("parsed") or {}).get("bundle70"))


def pending_question(broker_id, listing, pronoun=None):
    """{"options", "text", "buttons", "multi"} while this draft has an unanswered question, else None."""
    if (not listing or listing.get("broker_id") != broker_id or listing.get("status") not in DRAFT_STATUSES
            or is_answered(listing)):
        return None
    options = unit_options(listing.get("raw_text") or "")
    if len(options) < 2:
        return None
    if pronoun is None:
        try:
            from core.utils import get_pronoun
            pronoun = get_pronoun(broker_id)
        except Exception:
            pronoun = ""
    text, buttons = question(options, pronoun)
    return {"options": options, "text": text, "buttons": buttons, "multi": len(options) >= 3}


# ------------------------------------------------------------------ the answer
def _indexes(choice, n):
    """Sorted option indexes for a choice, or None when it is not usable."""
    if isinstance(choice, str):
        if choice in ("both", "all"):
            return list(range(n))
        if choice.isdigit() and int(choice) < n:
            return [int(choice)]
        return None
    if isinstance(choice, (list, tuple)) and choice:
        if not all(isinstance(c, str) and c.isdigit() and int(c) < n for c in choice):
            return None
        return sorted({int(c) for c in choice})
    return None


def _answer_text(choice, idx):
    if isinstance(choice, str) and (choice in ("both", "all") or len(idx) == 1):
        return choice if choice in ("both", "all") else str(idx[0])
    return ",".join(str(i) for i in idx)


def _parsed_for(parsed, option, mark):
    out = dict(parsed)
    out["bedrooms"] = option["bedrooms"]
    out["price_vnd"] = option["price_vnd"]
    if option.get("price_max_vnd"):
        out["price_range"] = [option["price_vnd"], option["price_max_vnd"]]
    else:
        out.pop("price_range", None)
    guessed = [f for f in (out.get("guessed_fields") or []) if f not in ("price_vnd", "bedrooms")]
    if guessed:
        out["guessed_fields"] = guessed
    else:
        out.pop("guessed_fields", None)
    if option["bedrooms"] > 0 and out.get("property_type") == "studio":
        out["property_type"] = "apartment"
    out["bundle70"] = mark
    return out


def apply(broker_id, listing_id, choice, *, source, **_kw):
    """LISTINGHIST: the broker's own answer to the several-home-types question (split / pick one), so every
    write of it, copies included, is 'broker_edit' by that broker."""
    from db import listing_history
    with listing_history.change_source("broker_edit", actor_id=broker_id):
        return _apply(broker_id, listing_id, choice, source=source, **_kw)


def _apply(broker_id, listing_id, choice, *, source, **_kw):
    """Answer the question of one draft. ``choice``: "0".."n", "both", "all" or a list of index strings.

    Writes bedrooms + rent (+ range) on the draft, and makes one copy (same text, same photo entries and
    hashes, nothing fetched again) for every further chosen type. Idempotent: an answered, deleted or
    foreign draft is refused and nothing is created."""
    import db
    with _LOCK:
        row = db.get_listing(listing_id)
        if not row or row.get("broker_id") != broker_id:
            return _fail("not_found")
        if row.get("status") not in DRAFT_STATUSES or is_answered(row):
            return _fail("gone")
        options = unit_options(row.get("raw_text") or "")
        if len(options) < 2:
            return _fail("gone")
        idx = _indexes(choice, len(options))
        if not idx:
            return _fail("bad_target")
        answer = _answer_text(choice, idx)
        chosen = [options[i] for i in idx]
        base = dict(row.get("parsed") or {})
        missing = [m for m in (row.get("missing_fields") or []) if m not in ("bedrooms", "price_vnd")]
        sibling_ids = []
        for option in chosen[1:]:
            new_id, _dropped = db.create_listing(
                broker_id, raw_text=row.get("raw_text") or "", photos=list(row.get("photos") or []),
                parsed=_parsed_for(base, option, {"answer": answer, "sibling": listing_id, "siblings": []}),
                missing_fields=missing, status="draft", content_hash=row.get("content_hash"), lenient=True,
                source_channel=row.get("source_channel"))
            db.update_listing(new_id, parsed=_parsed_for(base, option, {"answer": answer, "sibling": listing_id,
                                                                        "siblings": []}),
                              photo_hashes=dict(row.get("photo_hashes") or {}),
                              photo_phashes=dict(row.get("photo_phashes") or {}))
            sibling_ids.append(new_id)
        db.update_listing(listing_id, missing_fields=missing, parsed=_parsed_for(
            base, chosen[0], {"answer": answer, "sibling": sibling_ids[0] if sibling_ids else None,
                              "siblings": list(sibling_ids)}))
        for new_id in sibling_ids:
            sib = db.get_listing(new_id)
            mark = dict((sib.get("parsed") or {}).get("bundle70") or {})
            mark["siblings"] = [listing_id] + [s for s in sibling_ids if s != new_id]
            parsed = dict(sib.get("parsed") or {})
            parsed["bundle70"] = mark
            db.update_listing(new_id, parsed=parsed)
    if len(chosen) > 1:
        text = (f"Em tách thành {len(chosen)} tin: " + ", ".join(_item_words(o) for o in chosen) +
                ". Xác nhận từng tin nhé.")
    else:
        text = f"Em ghi {_item_words(chosen[0])} cho tin này."
    return {"ok": True, "listing_id": listing_id, "sibling_ids": sibling_ids, "answer": answer,
            "chosen": chosen, "text_vi": text, "source": source}
