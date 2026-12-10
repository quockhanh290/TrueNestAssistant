"""SOFTREQ: client wishes outside the structured listing fields (owner 30/11/2026).

Nine fixed keys are read from the client's free text (requirements_raw, or the
renter's original_text for a self-posted request). The broker who owns a listing
answers Co / Khong / Khong chac per listing; answers are stored per listing and
reused for every later client. Nothing is ever excluded: "Khong" ranks a listing
lower with a note, "Co" ranks it higher. The listing's broker only ever sees the
fixed labels below, never the client's text, name, phone or notes.

Pure domain module (R24): no telegram, no HTTP, no DOM.
"""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
import unicodedata
from contextlib import closing
from functools import lru_cache

from .core import _now, connect

KEYS = ("near_beach", "quiet", "no_construction", "no_mold", "near_amenities",
        "private_kitchen", "workspace", "car", "private_bath")

LABEL_VI = {
    "near_beach": "Gần biển", "quiet": "Yên tĩnh", "no_construction": "Không gần công trình",
    "no_mold": "Không ẩm mốc", "near_amenities": "Gần chợ, siêu thị, cà phê",
    "private_kitchen": "Bếp riêng", "workspace": "Chỗ làm việc", "car": "Chỗ để ô tô",
    "private_bath": "Phòng tắm riêng",
}
LABEL_EN = {
    "near_beach": "Close to the beach", "quiet": "Quiet", "no_construction": "No construction nearby",
    "no_mold": "No damp or mold", "near_amenities": "Shops & cafés nearby",
    "private_kitchen": "Private kitchen", "workspace": "Workspace", "car": "Car parking",
    "private_bath": "Private bathroom",
}
LABEL_RU = {
    "near_beach": "Рядом с пляжем", "quiet": "Тихо", "no_construction": "Без стройки поблизости",
    "no_mold": "Без сырости и плесени", "near_amenities": "Магазины и кафе рядом",
    "private_kitchen": "Отдельная кухня", "workspace": "Рабочее место", "car": "Парковка для автомобиля",
    "private_bath": "Отдельная ванная",
}
LABEL_ZH = {
    "near_beach": "靠近海滩", "quiet": "安静", "no_construction": "附近无施工",
    "no_mold": "无潮湿霉菌", "near_amenities": "附近有商店和咖啡馆",
    "private_kitchen": "独立厨房", "workspace": "工作区", "car": "汽车停车位", "private_bath": "独立浴室",
}
LABEL_KO = {
    "near_beach": "해변 근처", "quiet": "조용함", "no_construction": "주변 공사 없음",
    "no_mold": "습기와 곰팡이 없음", "near_amenities": "상점과 카페 근처",
    "private_kitchen": "전용 주방", "workspace": "업무 공간", "car": "자동차 주차 공간", "private_bath": "전용 욕실",
}
ANSWERS = ("y", "n", "u")
ANSWER_WORD = {"vi": {"y": "có", "n": "không", "u": "chưa rõ"},
               "en": {"y": "yes", "n": "no", "u": "not sure"}}
TITLE = {"vi": "Khách cần thêm", "en": "Client also wants"}
SUB = {"vi": "Căn này có đáp ứng không? Bỏ trống vẫn gửi được.",
       "en": "Does this home fit? You can leave it blank."}
CHOICE = {"vi": {"y": "Có", "n": "Không", "u": "Không chắc"},
          "en": {"y": "Yes", "n": "No", "u": "Not sure"}}
BOT_LINE = {"vi": "Khách cần thêm: {labels} — trả lời khi gửi căn.",
            "en": "Client also wants: {labels} — answer when you send."}

UNSURE_TTL = 7 * 86400          # "Khong chac" is unanswered again after 7 days
RANK_YES = 3.0                  # raw-score points per "Co"
RANK_NO = -8.0                  # per "Khong": ranks lower, never excludes

VIRTUAL_PREFIX = "renter-client:"


class SoftreqError(Exception):
    """kind: not_found (missing or not the owner) / bad_key / bad_answer."""

    def __init__(self, kind):
        super().__init__(kind)
        self.kind = kind


# ---------------------------------------------------------------- extraction
def _fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    return "".join(ch for ch in text if unicodedata.category(ch) != "Mn")


# Patterns measured 30/11 (.coord/softreq-2026-11-30/measure_keys.py, precision >= 90 %).
# They run on folded text (no diacritics, lower case). neighbou?rs? is written
# neighbo(?:u)?rs? so no diacritic-stripping scan mistakes it for Vietnamese text.
_PATTERNS = {
    "quiet": r'yen\s+tinh|\b(?:quiet|peaceful|calm)\s+(?:area|neighbo(?:u)?rhood|street|place|location|building|environment|surroundings|at\s+night|alley|zone|spot|side|residential)|\b(?:area|neighbo(?:u)?rhood|street|location|building|apartment)\s+(?:that\s+is\s+|should\s+be\s+|must\s+be\s+|is\s+)?(?:very\s+)?(?:quiet|peaceful|calm)\b|\bnot\s+noisy|\bminimal\s+noise|\blow\s+noise|(?:somewhere|somewhere\s+very|ideally|preferably|must\s+be|needs?\s+to\s+be|should\s+be|want|looking\s+for)\s+(?:a\s+)?(?:very\s+)?quiet\b|khong\s+(?:co\s+)?(?:tieng\s+)?on\s+ao|khong\s+on\b|it\s+on\b',
    "near_beach": r'gan\s+bien|near\s+(?:the\s+)?(?:beach|sea)|walk(?:ing)?(?:\s+distance)?\s+to\s+(?:the\s+)?(?:beach|sea)|(?:close|closer)\s+to\s+(?:the\s+)?(?:beach|sea)|bai\s+bien|(?:\d+\s*(?:min|phut)\w*\s+(?:walk\s+)?(?:to|from|di\s+bo\s+(?:toi|ra)))\s+(?:the\s+)?(?:beach|bien)|beach\s*side|distance\s+to\s+the\s+beach',
    "no_construction": r'(?:no|not|without|away from|avoid|free of|near|nearby|next to)\s+(?:any\s+)?(?:\w+\s+){0,2}(?:construction|building work|drilling)|construction\s+(?:site|area|work|noise|nearby)s?|cong\s+trinh\s+(?:xay|dang|gan)|khong\s+(?:gan\s+)?(?:co\s+)?(?:cong\s+trinh|xay\s+dung)|xay\s+dung\s+hoac\s+sua',
    "no_mold": r'nam\s+moc|am\s+(?:uot|moc)|\bmo(?:u)?ld\b|\bdamp(?:ness)?\b|mui\s+kho\s+chiu|unpleasant\s+smells?',
    "workspace": r'(?:goc|phong|cho)\s+lam\s+viec|home\s+office|\bworkspace\b|work\s+from\s+home|\bwfh\b',
    "near_amenities": r'gan\s+cho\b(?!\s+(?:lam|cua|minh|em|anh))|sieu\s+thi|supermarkets?|\bgrocer(?:y|ies)|convenience\s+stores?|cua\s+hang\s+tien\s+loi|\bmini\s*marts?|\bwin\s*mart|lotte\s*mart|\bcoop\s*mart|(?:near|close\s+to|walking\s+distance\s+to|around)\s+(?:\w+\s+){0,2}(?:markets?|shops?|cafes?|restaurants?|eateries)|(?:markets?|shops?|cafes?|restaurants?|eateries)\s+(?:nearby|around|close)|(?:quan\s+(?:an|cafe)|ca\s+phe)\s+(?:gan|xung\s+quanh)',
    "car": r'(?:cho|noi|bai|san|co)\s+(?:(?:de|dau|do|gui)\s+){1,2}(?:xe\s+)?(?:o\s*to|oto)|(?:(?:de|dau|do|gui)\s+){1,2}(?:xe\s+)?(?:o\s*to|oto)|(?:dau|de|do)\s+(?:o\s*to|oto)|(?:o\s*to|oto)\s+(?:vao|toi|do|di)|(?:hem|kiet|duong)\s+(?:rong\s+)?(?:o\s*to|oto)|parking\s+(?:space\s+)?(?:for\s+)?(?:a\s+|my\s+|the\s+|our\s+)?cars?\b|\bcar\s*(?:park|parking|space)|co\s+san\s+(?:o\s*to|oto)|ham\s+(?:de\s+)?xe\s+(?:o\s*to|oto)|(?:o\s*to|oto)\s+(?:vao\s+)?duoc',
    "private_kitchen": r'bep\s+rieng|private\s+kitchen|own\s+kitchen|separate\s+kitchen|bep\s+khong\s+chung',
    "private_bath": r'(?:wc|toilet|phong\s+tam|nha\s+ve\s+sinh)\s+(?:rieng|khep\s+kin)|(?:private|own|ensuite|en-suite|attached)\s+(?:bath(?:room)?|toilet|wc)|\bensuite|\ben-suite',
}
_COMPILED = {key: re.compile(pattern) for key, pattern in _PATTERNS.items()}

# "no cafes nearby" style: a negation just before the amenity phrase is not a wish
# (measured 30/11: 2 of 20 near_amenities hits were such sentences).
_NEG_BEFORE = re.compile(r"(?:\bno|\bnot|\bwithout|\bavoid|\bkhong|\bko|\bchang|\bfar\s+from|\baway\s+from)\W+(?:\w+\W+){0,3}$")


def _amenity_hit(folded):
    for match in _COMPILED["near_amenities"].finditer(folded):
        if not _NEG_BEFORE.search(folded[max(0, match.start() - 28):match.start()]):
            return True
    return False


@lru_cache(maxsize=4096)
def _extract(text):
    folded = _fold(text)
    found = []
    for key in KEYS:
        if key == "near_amenities":
            hit = _amenity_hit(folded)
        else:
            hit = bool(_COMPILED[key].search(folded))
        if hit:
            found.append(key)
    return tuple(found)


def extract_keys(text):
    """Keys named in free text, in KEYS order."""
    return list(_extract(str(text or "")))


def _hash(text):
    return hashlib.sha1(str(text or "").encode("utf-8")).hexdigest()[:12]


def stored_value(text):
    """clients.soft_keys column content for a requirements_raw text."""
    return json.dumps({"h": _hash(text), "k": extract_keys(text)}, ensure_ascii=False)


_RENTER_TTL = 30.0
_renter_cache = {}
_renter_lock = threading.Lock()


def _renter_keys(client_id):
    """Stored wishes of a self-posted renter request behind a virtual client."""
    now = time.time()
    with _renter_lock:
        hit = _renter_cache.get(client_id)
        if hit and now - hit[0] < _RENTER_TTL:
            return hit[1]
    keys = []
    try:
        from . import renter
        row = renter.get_request(client_id[len(VIRTUAL_PREFIX):])
        fields = (row or {}).get("parsed_fields") or {}
        keys = renter_keys(fields, (row or {}).get("original_text"))
    except Exception:       # missing table / row reads as no wishes (R14)
        keys = []
    with _renter_lock:
        _renter_cache[client_id] = (now, keys)
    return list(keys)


def renter_keys(fields, original_text, include_free=True):
    """Renter wishes: a stored list wins (including []); old rows fall back to safe free text.
    RFREE 09/12: the wishes read from the "Anything else?" text (free_text_keys) join the chips for matching;
    the form shows only the chips (include_free=False) so unticking a chip never fights a stored reading."""
    fields = fields if isinstance(fields, dict) else {}
    extra = set(fields.get("free_text_keys") or []) if include_free and isinstance(fields.get("free_text_keys"), list) else set()
    if "softreq_keys" in fields and isinstance(fields.get("softreq_keys"), list):
        return [key for key in KEYS if key in set(fields["softreq_keys"]) | extra]
    amenities = [str(value).strip().lower() for value in (fields.get("amenities") or [])
                 if isinstance(value, str)]
    mapped = []
    if "near beach" in amenities:
        mapped.append("near_beach")
    if "quiet" in amenities:
        mapped.append("quiet")
    free = " ".join(amenities)
    return [key for key in KEYS if key in set(extract_keys(original_text) + extract_keys(free) + mapped) | extra]


def forget_renter(request_id):
    """Invalidate the short virtual-client wish cache after a request save."""
    with _renter_lock:
        _renter_cache.pop(VIRTUAL_PREFIX + str(request_id), None)


def client_keys(client):
    """The softreq keys this client (or request criteria dict) has."""
    client = client or {}
    def _at(key):  # item access: not a matching-policy field read
        try:
            return client[key] if key in client else None
        except Exception:
            return None
    cid = str(_at("id") or "")
    if cid.startswith(VIRTUAL_PREFIX):
        return _renter_keys(cid)
    raw = _at("requirements_raw") or ""
    stored = _at("soft_keys")
    if stored:
        try:
            saved = json.loads(stored)
            if saved.get("h") == _hash(raw):
                return [k for k in KEYS if k in (saved.get("k") or [])]
        except (ValueError, TypeError, AttributeError):
            pass
    return extract_keys(raw)


def request_keys(request):
    """Keys of a match request row: via its client (broker client or renter virtual client)."""
    client_id = (request or {}).get("client_id")
    if not client_id:
        return client_keys(request)
    cid = str(client_id)
    if cid.startswith(VIRTUAL_PREFIX):
        return _renter_keys(cid)
    from .clients import get_client
    return client_keys(get_client(cid) or {})


def migrate(conn):
    """listing_softreq table, clients.soft_keys column + backfill."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS listing_softreq ("
        " listing_id TEXT NOT NULL, key TEXT NOT NULL, answer TEXT NOT NULL,"
        " broker_id INTEGER NOT NULL, answered_at REAL NOT NULL,"
        " PRIMARY KEY (listing_id, key))")
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(clients)")}
    if "soft_keys" not in cols:
        conn.execute("ALTER TABLE clients ADD COLUMN soft_keys TEXT NOT NULL DEFAULT ''")
        for row in conn.execute(
                "SELECT id, requirements_raw FROM clients WHERE requirements_raw <> ''").fetchall():
            if str(row["id"]).startswith(VIRTUAL_PREFIX):
                continue
            conn.execute("UPDATE clients SET soft_keys = ? WHERE id = ?",
                         (stored_value(row["requirements_raw"]), row["id"]))


# ---------------------------------------------------------------- answers
def effective_answers(listing_id, *, now=None, path=None):
    """{key: 'y'|'n'|'u'}; a 'u' older than 7 days no longer counts as an answer."""
    now = _now() if now is None else now
    try:
        with closing(connect(path)) as conn:
            rows = conn.execute(
                "SELECT key, answer, answered_at FROM listing_softreq WHERE listing_id = ?",
                (listing_id,)).fetchall()
    except Exception:                # missing table reads as the safe default
        return {}
    out = {}
    for row in rows:
        if row["answer"] == "u" and now - float(row["answered_at"] or 0) >= UNSURE_TTL:
            continue
        if row["key"] in KEYS and row["answer"] in ANSWERS:
            out[row["key"]] = row["answer"]
    return out


def set_answers(listing_id, broker_id, answers, *, now=None, path=None):
    """Store answers for a listing. Only the listing's owner may write (checked here)."""
    from .listings import get_listing
    listing = get_listing(listing_id, path=path) if path else get_listing(listing_id)
    if not listing or listing.get("broker_id") != broker_id:
        raise SoftreqError("not_found")
    clean = {}
    for key, answer in (answers or {}).items():
        if key not in KEYS:
            raise SoftreqError("bad_key")
        if answer not in ANSWERS:
            raise SoftreqError("bad_answer")
        clean[key] = answer
    now = _now() if now is None else now
    with closing(connect(path)) as conn:
        for key, answer in clean.items():
            conn.execute(
                "INSERT INTO listing_softreq (listing_id, key, answer, broker_id, answered_at)"
                " VALUES (?, ?, ?, ?, ?) ON CONFLICT(listing_id, key) DO UPDATE SET"
                " answer = excluded.answer, broker_id = excluded.broker_id,"
                " answered_at = excluded.answered_at",
                (listing_id, key, answer, broker_id, now))
        conn.commit()
    return effective_answers(listing_id, now=now, path=path)


def unanswered_keys(keys, answers):
    """Keys with no Co/Khong and no fresh Khong chac."""
    return [k for k in keys if k not in answers]


# ---------------------------------------------------------------- ranking hook
def rank_delta(keys, answers):
    return sum(RANK_YES if answers.get(k) == "y" else RANK_NO if answers.get(k) == "n" else 0.0
               for k in keys)


def answer_line(keys, answers, lang="vi"):
    """«Yên tĩnh: có · Chỗ để ô tô: không · Gần biển: chưa rõ»; '' when nothing was answered."""
    if not any(k in answers for k in keys):
        return ""
    labels = LABEL_EN if lang == "en" else LABEL_VI
    words = ANSWER_WORD["en" if lang == "en" else "vi"]
    return " · ".join(f"{labels[k]}: {words[answers.get(k, 'u')]}" for k in keys)


def annotate(item, listing, client):
    """Hook called by db.matching._fit_fields for every (listing, client) pair.

    Adds item['softreq_line'] (vi) / ['softreq_line_en'] and moves raw_score/score
    by the answers. No keys on the client: returns at once, no query.
    """
    keys = client_keys(client)
    if not keys:
        return
    answers = effective_answers((listing or {}).get("id"))
    line = answer_line(keys, answers)
    if line:
        item["softreq_line"] = line
        item["softreq_line_en"] = answer_line(keys, answers, "en")
    delta = rank_delta(keys, answers)
    if delta and "raw_score" in item:
        item["raw_score"] = item["raw_score"] + delta
        item["score"] = max(0.0, min(100.0, round(item["raw_score"], 1)))


# ---------------------------------------------------------------- texts / blocks
def labels_text(keys, lang="vi"):
    labels = LABEL_EN if lang == "en" else LABEL_VI
    return ", ".join(labels[k] for k in keys)


def bot_line(keys, answers_by_listing, lang="vi"):
    """One text line for the bot lead / match notice, '' unless some key lacks an answer
    for at least one of the listings. answers_by_listing: {listing_id: {key: answer}}."""
    missing = []
    for key in keys:
        if any(key not in answers for answers in answers_by_listing.values()):
            missing.append(key)
    if not missing:
        return ""
    return BOT_LINE["en" if lang == "en" else "vi"].format(labels=labels_text(missing, lang))


def listing_block(listing_id, keys, lang="vi", *, now=None):
    """Mini-app block data for one listing: only fixed labels and the stored answers."""
    if not keys:
        return None
    answers = effective_answers(listing_id, now=now)
    labels = LABEL_EN if lang == "en" else LABEL_VI
    lg = "en" if lang == "en" else "vi"
    return {"title": TITLE[lg], "sub": SUB[lg], "choices": CHOICE[lg],
            "keys": [{"key": k, "label": labels[k], "answer": answers.get(k)} for k in keys]}
