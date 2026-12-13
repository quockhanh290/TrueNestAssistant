"""BOTLANG dot 1 (Khanh 09/12): English for the broker bot's private messages, from the approved tables.

One engine, one place on the wire (tgkit.lang_request): every private message the broker bot sends to a broker whose
brokers.ui_lang is 'en' goes through to_en() before it leaves. The Vietnamese text is built by the code exactly as
before, so the Vietnamese broker sees no change at all. to_en() turns a Vietnamese sentence into its approved English
only when the sentence (or one whole line of it, or a whole button label) matches an approved entry of
core/bot_text_en_data.PAIRS; anything else passes through unchanged (still Vietnamese, as before this round).

Matching, in this order:
1. the exact Vietnamese string;
2. a template: the approved Vietnamese key with its placeholders ({n}, {pn}, %s, __ADDRESS__ ...) as wildcards.
   Address words (anh/chi/ban ...) are dropped, every other captured value is carried into the English text; a
   captured value is itself translated when it is an approved piece (a day part, "còn khoảng 2 tiếng 5 phút", ...);
3. paragraph by paragraph, then line by line (a "• label — sub" menu line is split at « — »).
Messages into a shared group never come here (the wire hook only handles private chats).
"""
import re

from core import bot_text_en_data

_TOKEN = re.compile(r"\{[^{}]*\}|%[sd]|__ADDRESS__|<<\w+>>")
_PRON = re.compile(
    r"^(\{(pn|Pn|p|you|pronoun|_cap\(p\)|PRONOUN_QUESTION|pn\.(capitalize|lower)\(\)|pronoun\.capitalize\(\)"
    r"|get_pronoun\([^)]*\)(\.capitalize\(\))?)\}|__ADDRESS__|<<(pn|Pn)>>)$")

# Pieces the code glues into a sentence (approved in dot1b section A). Applied only to a captured value of the
# placeholders in _PHRASE_SLOTS, never to a whole message. English text is looked up in the table by its Vietnamese
# key, so a piece is written once (data file) and used here.
_PIECE_RULES = (
    (r"còn khoảng (\d+) tiếng", "còn khoảng {hours} tiếng"),
    (r"còn (\d+) phút", "còn {minutes} phút"),
    (r" (\d+) phút", " {remainder} phút"),
    (r"và (\d+) căn nữa", "và {n} căn nữa"),
    (r" \(chuyển tiếp từ (.+)\)", " (chuyển tiếp từ {forward_source})"),
    # 12/12: the fee line of the re-consent notice, filled by db.consent.fee_notice_text
    (r"phí giới thiệu khách (\S+) một tháng tiền nhà cho mỗi 12 tháng thuê; thời gian tính phí (\d+) ngày",
     "phí giới thiệu khách {rate} một tháng tiền nhà cho mỗi 12 tháng thuê; thời gian tính phí {n} ngày"),
    (r"phí giới thiệu khách (\S+) hoa hồng; thời gian tính phí (\d+) ngày",
     "phí giới thiệu khách {n['rate_text']} hoa hồng; thời gian tính phí {n['window_days']} ngày"),
)
_EXACT_PIECES = ("Sáng nay", "Chiều nay", "Tối nay", "Hôm qua", "Hôm nay", "Chủ nhật", "Thứ 2", "Thứ 3", "Thứ 4",
                 "Thứ 5", "Thứ 6", "Thứ 7", "Chưa gắn căn")
_PHRASE_SLOTS = ("{left}", "{_day_part(viewing['scheduled_at'], now)}", "{fwd_note}", "{_listings(viewing)}", "%s",
                 "{label}", "{counts}", "{lines}", "{changes}")
# default client name: the code writes «khách» when the name is empty (decision 09/12, dot1b section 7)
_NO_NAME = {"khách": "(no name)"}
_THE_CLIENT = {"khách": "the client"}

_ONE_WORD = ("{n}", "{days}", "{hours}", "{minutes}", "{remainder}", "{total}", "{tong}", "{gia}", "{dd/mm}", "{q}")

_state = {}


def _pairs():
    pairs = list(bot_text_en_data.PAIRS)
    try:
        from core import broker_lang
        have = {vi for vi, _ in pairs}
        pairs += [(vi, en) for vi, en in broker_lang.table().items() if vi not in have]
    except Exception:  # noqa: BLE001 - the consent/groupgate pairs are optional here
        pass
    return pairs


class _Entry:
    __slots__ = ("vi", "en", "regex", "caps", "pcts", "en_tokens", "weight", "special")

    def __init__(self, vi, en):
        self.vi, self.en = vi, en
        tokens = list(_TOKEN.finditer(vi))
        parts, pos = [], 0
        self.caps = {}            # token text -> first group index (non-pronoun)
        self.pcts = []            # group indexes of %s that are not an address word
        for i, m in enumerate(tokens):
            parts.append(re.escape(vi[pos:m.start()]))
            tok = m.group(0)
            word = _PRON.match(tok) or tok in _ONE_WORD
            parts.append(r"(\S+?)" if word else "(.*?)")      # an address word or a number is one word
            if not _PRON.match(tok):
                if tok in ("%s", "%d"):
                    before = vi[max(0, m.start() - 9):m.start()]
                    if not (before.endswith("của ") or before.endswith("danh mục ")):
                        self.pcts.append(i)
                else:
                    self.caps.setdefault(tok, i)
            pos = m.end()
        parts.append(re.escape(vi[pos:]))
        self.weight = len(_TOKEN.sub("", vi))
        self.regex = re.compile("".join(parts), re.S) if tokens else None
        self.en_tokens = [m for m in _TOKEN.finditer(en)]
        self.special = _THE_CLIENT if "dẫn {client_name} đi xem" in vi else (
            _NO_NAME if "Khách: {client_name}" in vi else None)

    def render(self, m):
        out, pos, n_pct = [], 0, 0
        for t in self.en_tokens:
            out.append(self.en[pos:t.start()])
            tok = t.group(0)
            if tok in ("%s", "%d"):
                idx = self.pcts[n_pct] if n_pct < len(self.pcts) else None
                n_pct += 1
                val = m.group(idx + 1) if idx is not None else tok
                out.append(_piece(val, "%s", None))
            elif tok in self.caps:
                val = m.group(self.caps[tok] + 1)
                out.append(_piece(val, tok, self.special if tok == "{client_name}" else None))
            else:
                out.append(tok)            # unknown token: left as written (the test lists these)
            pos = t.end()
        out.append(self.en[pos:])
        return "".join(out)


def _load():
    if _state:
        return _state
    exact, regexes, pieces = {}, [], {}
    for vi, en in _pairs():
        exact.setdefault(vi, en)
        entry = _Entry(vi, en)
        if entry.regex is not None and entry.weight >= 3:
            regexes.append(entry)
    regexes.sort(key=lambda e: -e.weight)
    _state.update(exact=exact, regexes=regexes)
    return _state


def _piece(value, token, special):
    """English for one captured value: its approved sentence, or a glued piece, else the value as it is."""
    st = _load()
    if special and value in special:
        return special[value]
    # ENALL2 12/12: «Căn {id}» (a listing without a title, morning brief) and a «, »-joined list of labels
    # («Cần hỏi thêm: ngân sách, khu vực»): each label is looked up on its own.
    m = re.fullmatch(r"Căn (\d+)", value or "")
    if m:
        return "Listing " + m.group(1)
    if token == "{labels}" and ", " in (value or "") and value not in st["exact"]:
        parts = value.split(", ")
        outs = [st["exact"].get(p, p) for p in parts]
        if outs != parts:
            return ", ".join(outs)
    if token in ("{hint}", "{tail}") and value not in st["exact"]:      # {tail}: ENALL3, a whole glued sentence
        return _whole(value) or value
    en = st["exact"].get(value)
    if en is not None and value in _EXACT_PIECES + ("Chưa gắn căn", "khách", "Hôm nay"):
        return en
    if token in _PHRASE_SLOTS:
        return _residual(_phrases(value))
    return en if en is not None and token != "%s" else _residual(value)


# ENALL3 12/12 (item 4): Vietnamese the code glues in at run time (a weekday, «buổi chiều», «3 ngày trước», a status
# or a missing-field label) inside a value carried into an English sentence, or left on a line no entry matched. The
# value is cut at its separators and each piece that is itself approved (bot table first, then the approved mini app
# table webapp.broker_text.EN, so the bot says what the app says) or a run-time shape below becomes English; any other
# piece (a name, an address, text the broker typed) stays as written.
_VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I)
_SEG = re.compile(r"( · | — | – |, |; |: |\n| \(|\(|\)|\.$)")
_MARK = re.compile(r"([^\w\s<{(]+\s+)(\S.*)", re.S)
_BAND_EN = {"sáng": "morning", "chiều": "afternoon", "tối": "evening"}


def _n_unit(n, one, many):
    return "%s %s" % (n, one if str(n) == "1" else many)


_RUNTIME_PIECES = (
    (re.compile(r"(\d+) ngày trước"), lambda m: _n_unit(m.group(1), "day", "days") + " ago"),
    (re.compile(r"(\d+) giờ trước"), lambda m: _n_unit(m.group(1), "hour", "hours") + " ago"),
    (re.compile(r"(\d+) phút trước"), lambda m: _n_unit(m.group(1), "minute", "minutes") + " ago"),
    (re.compile(r"(\d+) ngày"), lambda m: _n_unit(m.group(1), "day", "days")),
    (re.compile(r"(\d+) căn"), lambda m: _n_unit(m.group(1), "listing", "listings")),
    (re.compile(r"[Bb]uổi (sáng|chiều|tối)"), lambda m: _BAND_EN[m.group(1)]),
    (re.compile(r"(\d[\d.,]*) ?tr"), lambda m: m.group(1) + "M"),
    (re.compile(r"(\d[\d.,]*) ?triệu"), lambda m: m.group(1) + "M"),
    (re.compile(r"từ (\d{1,2}:\d\d)"), lambda m: "from " + m.group(1)),
    (re.compile(r"(.+?) lúc (\d{1,2}:\d\d)"), lambda m: _residual(m.group(1)) + " at " + m.group(2)),
)


def _app_table():
    if "app" not in _state:
        try:
            from webapp.broker_text import EN
            _state["app"] = {vi: en for vi, en in EN.items() if not _TOKEN.search(vi) and "{" not in vi}
        except Exception:  # noqa: BLE001 - the mini app table is optional here
            _state["app"] = {}
    return _state["app"]


def _segment_en(seg):
    ex = _load()["exact"]
    en = ex.get(seg)
    if en is None:
        en = _app_table().get(seg)
    if en is None:
        for rx, fn in _RUNTIME_PIECES:
            m = rx.fullmatch(seg)
            if m:
                return fn(m)
    if en is None:
        m = _MARK.fullmatch(seg)          # «• label», «✅ label»: a bullet / emoji in front of an approved piece
        if m:
            rest = _segment_en(m.group(2))
            if rest is not None:
                return m.group(1) + rest
    return en


def _residual(value):
    """The run-time Vietnamese pieces of a value in English (see above); the value itself when nothing is known."""
    if not isinstance(value, str) or not value:
        return value
    if not _VI.search(value):          # «1.5tr», «500đ»: only a run-time shape, never a table entry
        for rx, fn in _RUNTIME_PIECES:
            m = rx.fullmatch(value.strip())
            if m:
                return value[:len(value) - len(value.lstrip())] + fn(m) + value[len(value.rstrip()):]
        return value
    whole = _segment_en(value.strip())
    if whole is not None:
        return value[:len(value) - len(value.lstrip())] + whole + value[len(value.rstrip()):]
    out = []
    for part in _SEG.split(value):
        if not part or _SEG.fullmatch(part) or not _VI.search(part):
            out.append(part)
            continue
        core = part.strip()
        en = _segment_en(core) if core else None
        out.append(part.replace(core, en, 1) if en is not None else part)
    return "".join(out)


def _glued_line(x):
    y = _line(x)
    if y == x and not x.startswith("• "):
        y = _phrases(x)
    return y


def _phrases(value):
    st = _load()
    ex = st["exact"]
    if value in ex and value not in _EXACT_PIECES:
        return ex[value]
    if "\n" in value or value.startswith("• "):   # a glued list (task lines, listing lines): line by line
        return "\n".join(_glued_line(x) for x in value.split("\n"))
    if value in ex and value in _EXACT_PIECES:
        return ex[value]
    out = value
    for word in _EXACT_PIECES:
        if word in out:
            out = re.sub(r"(?<!\w)%s(?!\w)" % re.escape(word), ex.get(word, word), out)
    for rx, key in _PIECE_RULES:
        en = ex.get(key)
        if en is None:
            continue
        out = re.sub(rx, lambda m, en=en: _fill_piece(en, m), out)
    out = _area_phrase(out, ex)
    return out


def _fill_piece(en, m):
    groups = list(m.groups())
    return _TOKEN.sub(lambda t: groups.pop(0) if groups else t.group(0), en, count=len(groups) or 1)


def _area_phrase(text, ex):
    for rx, key in ((r"ở (.+?) hoặc (.+)", "ở {X} hoặc {Y}"), (r"có tính (.+)", "có tính {X}")):
        m = re.fullmatch(rx, text)
        if m and key in ex:
            en = ex[key]
            for name, val in zip(("{X}", "{Y}"), m.groups()):
                en = en.replace(name, val)
            return en
    if text == "ở Đà Nẵng" and "ở Đà Nẵng" in ex:
        return ex["ở Đà Nẵng"]
    return text


def _whole(text):
    st = _load()
    en = st["exact"].get(text)
    if en is not None:
        return en
    lead = text[:len(text) - len(text.lstrip())]
    tail = text[len(text.rstrip()):]
    core = text.strip()
    if core and core != text:
        en = st["exact"].get(core)
        if en is not None:
            return lead + en + tail
    for entry in st["regexes"]:
        m = entry.regex.fullmatch(text)
        if m:
            return entry.render(m)
    return None


def _dot_piece(x):
    ex = _load()["exact"]
    m = re.fullmatch(r"(\d+)PN", x)
    if m and "{n}PN" in ex:
        return ex["{n}PN"].replace("{n}", m.group(1))
    m = re.fullmatch(r"<([\d.,]+) tr", x)
    if m and "<{n} tr" in ex:
        return ex["<{n} tr"].replace("{n}", m.group(1))
    return _whole(x) or _phrases(x)


def _part(p):
    """One part of a menu line: a whole sentence, or the « · »-joined bits of a client / viewing summary."""
    got = _whole(p)
    if got is not None:
        return got
    if " · " in p:
        return " · ".join(_dot_piece(x) for x in p.split(" · "))
    return _dot_piece(p)


def _line(line):
    got = _whole(line)
    if got is not None:
        return got
    bullet = "• "
    if line.startswith(bullet):
        body = line[len(bullet):]
        got = _whole(body)
        if got is not None:
            return bullet + got
        if " — " in body:
            pieces = body.split(" — ")
            outs = [_part(p) for p in pieces]
            if any(o != p for o, p in zip(outs, pieces)):
                return bullet + " — ".join(outs)
        phr = _part(body)
        if phr != body:
            return bullet + phr
    got = _subject_line(line)
    return _residual(line) if got == line else got


def _subject_line(line):
    """ENALL2 12/12: «{listing}: {question}» (intake._ask_missing puts the listing name before an approved question):
    the question by its approved English, the listing name as on the English cards (db.market.copy.listing_title).
    Only when the part after «: » is itself an approved sentence."""
    left, sep, right = line.partition(": ")
    if not sep or not left or len(left) > 90:
        return line
    right_en = _whole(right)
    if right_en is None:
        return line
    name = left[4:] if left.startswith("Căn ") and not left.startswith("Căn hộ") else left
    try:
        from db.market.copy import listing_title
        name = listing_title(name, "en")
    except Exception:  # noqa: BLE001 - the name stays as written
        pass
    return name + sep + right_en


def to_en(text):
    """The approved English of a Vietnamese bot text, or the text itself when no approved English matches."""
    if not isinstance(text, str) or not text:
        return text
    got = _whole(text)
    if got is not None:
        return got
    if "\n\n" in text:
        paras = text.split("\n\n")
        outs = [to_en(p) for p in paras]
        if outs != paras:
            return "\n\n".join(outs)
    if "\n" in text:
        lines = text.split("\n")
        outs = [_line(line) for line in lines]
        if outs != lines:
            return "\n".join(outs)
        return text
    return _line(text)


def button_to_en(label):
    return to_en(label)


def markup_to_en(markup):
    """reply_markup as the Bot API dict (or JSON string): every button label through to_en. Returns (new, changed)."""
    import json
    raw = markup
    if isinstance(markup, str):
        try:
            markup = json.loads(markup)
        except ValueError:
            return raw, False
    if not isinstance(markup, dict):
        return raw, False
    changed = False
    for key in ("inline_keyboard", "keyboard"):
        rows = markup.get(key)
        if not isinstance(rows, list):
            continue
        for ri, row in enumerate(rows):
            if not isinstance(row, list):
                continue
            for ci, btn in enumerate(row):
                if isinstance(btn, dict) and isinstance(btn.get("text"), str):
                    new = to_en(btn["text"])
                    if new != btn["text"]:
                        btn["text"] = new
                        changed = True
                elif isinstance(btn, str):
                    new = to_en(btn)
                    if new != btn:
                        row[ci] = new
                        changed = True
    if changed and isinstance(raw, str):
        return json.dumps(markup, ensure_ascii=False), True
    return markup, changed


def en_of(vi_prefix):
    """The approved English of the table entry whose Vietnamese key starts with vi_prefix (code that builds an English
    message directly, e.g. the welcome of an English broker)."""
    for vi, en in _load()["exact"].items():
        if vi.startswith(vi_prefix):
            return en
    raise KeyError(vi_prefix)
