"""BOTLANG (Khanh 10/12): which lines of an English broker's bot message are still Vietnamese, and their "shape"."""
import atexit
import logging
import re
import threading

_VI = set("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")
_URL = re.compile(r"(?:https?://|www\.|t\.me/)\S+")
_USER = re.compile(r"(?<![\w@])@\w{3,}")
_QUOTE = re.compile(r"«[^»]*»|\"[^\"]*\"|“[^”]*”")
_NUM = re.compile(r"\+?\d+(?:[.,:/\- ]?\d+)*")
_WORD = re.compile(r"[^\W\d_][\w'’-]*")
_LABEL = re.compile(r"^([^:\n]{1,40}): \S.*$")


def has_vietnamese(line):
    return any(ch in _VI for ch in line.lower())


def shape_of(line):
    """The line with the data taken out, so the same sentence with other data gives the same shape. In order: links ->
    {url}; @name -> {user}; text in «…» / "…" -> {q}; the part after "Label: " -> {v}; digit runs (1.234.567, 12,5,
    phone numbers, 10:30, 3/12; done before the label step) -> {n}; capitalised words not at the start of the line or a sentence -> {X} (a run of
    them is one {X}). Limits: a capitalised word that is not a name (a brand, an acronym) also becomes {X}; a name
    written in lower case stays; a sentence containing a colon is cut at the first one; digits inside a word's own
    spelling are not kept. The text itself is never stored."""
    s = _URL.sub("{url}", line.strip())
    s = _USER.sub("{user}", s)
    s = _QUOTE.sub("{q}", s)
    s = _NUM.sub("{n}", s)
    m = _LABEL.match(s)
    if m:
        s = m.group(1) + ": {v}"

    def cap(mo):
        w = mo.group(0)
        if not w[0].isupper():
            return w
        before = s[:mo.start()]
        if re.search(r"[\w}]", before) is None or before.rstrip().endswith((".", "!", "?")):
            return w
        return "{X}"

    s = _WORD.sub(cap, s)
    s = re.sub(r"\{X\}(?: \{X\})+", "{X}", s)
    return s[:300]


def vietnamese_lines(text):
    """The lines of text that still carry Vietnamese letters."""
    return [ln for ln in text.split("\n") if ln.strip() and has_vietnamese(ln)]


_LOG = logging.getLogger(__name__)
_MAX_SHAPES = 2000
_FLUSH_EVERY = 15
_counts = {}
_lock = threading.Lock()
_thread = None


def log_misses(items):
    """items: [(kind, text)] of what is about to be sent. Adds each Vietnamese line's shape to an in-memory counter
    (no database here: this runs on the bot's event loop). A background thread flushes it. Never raises."""
    try:
        seen = set()
        for kind, text in items:
            for ln in vietnamese_lines(text):
                seen.add((shape_of(ln), kind))
        if not seen:
            return
        with _lock:
            for key in seen:
                if key in _counts:
                    _counts[key] += 1
                elif len(_counts) < _MAX_SHAPES:
                    _counts[key] = 1
        _start()
    except Exception:  # noqa: BLE001 - logging a miss never blocks a send
        pass


def flush():
    """Write the counter to the database in one transaction and empty it. A failure drops that batch (log.debug)."""
    with _lock:
        batch = [(sh, k, n) for (sh, k), n in _counts.items()]
        _counts.clear()
    if not batch:
        return
    try:
        from db import bot_lang_misses
        bot_lang_misses.record_many(batch)
    except Exception:  # noqa: BLE001
        _LOG.debug("bot_lang_misses flush failed", exc_info=True)


def _reset():
    """Test helper: forget what is waiting in memory."""
    with _lock:
        _counts.clear()


def _loop():
    stop = threading.Event()
    while not stop.wait(_FLUSH_EVERY):
        flush()


def _start():
    global _thread
    if _thread is None:
        with _lock:
            if _thread is None:
                _thread = threading.Thread(target=_loop, name="bot-lang-misses", daemon=True)
                _thread.start()
                atexit.register(flush)
