"""Shared harness for SLANG acceptance (Opus round 0, 08/11/2026; R21: Codex must not edit).

Spec: _spec_slang.md at the worktree root. Seeds data and renders /s/ through the RENTERUI1
harness (tests/acceptance/renterui1/rui_harness.py: real webapp/server.py route, temporary DB per
test via mt_harness.Harness, never broker_bot.db). No network: the AI translator below the
listing translation (translate._anthropic) is always replaced by a local fake.

What is pinned (owner 08/11): only the words a tenant reads - visible text, the attributes
alt / aria-label / placeholder / title / data-m-* - and the `message` field of the POST JSON.
Never markup or layout (another round is reshaping /s/).
"""
import datetime as dt
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_RUI = _HERE.parent / "renterui1"
if str(_RUI) not in sys.path:
    sys.path.insert(0, str(_RUI))

import rui_harness as R  # noqa: E402
from rui_harness import BROKER, BROKER_NAME, Harness, Web, dom, set_vn_clock, setup_broker  # noqa: E402,F401
import db  # noqa: E402

LANGS = ("vi", "en", "ko", "zh", "ru")
FOREIGN = ("en", "ko", "zh", "ru")

# Vietnamese letters (any word carrying one of these is Vietnamese, incl. the currency sign "đ").
VI_CHARS = ("àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ")
VI = re.compile("[" + VI_CHARS + VI_CHARS.upper() + "]")
VI_WORD = re.compile(r"\w*[" + VI_CHARS + VI_CHARS.upper() + r"]\w*")
LATIN_WORD = re.compile(r"(?<![A-Za-z])[A-Za-z]{3,}(?![A-Za-z])")
# Latin tokens a ko/zh/ru page may show: units and the ISO currency code.
LATIN_OK = {"kWh", "VND"}

# Proper names and brand words are not leaks (owner 08/11).
DISTRICTS = ("Ngũ Hành Sơn", "Sơn Trà", "Hải Châu", "Mân Thái",
             # SLANG2 (owner 09/11): foreign pages fold place names like the foreign post
             "Ngu Hanh Son", "Son Tra", "Hai Chau", "Man Thai")
CLIENT_NAME = "Lan"
BUILDINGS = ("Azura Gold", "Monarchy Sky", "Fiji Studio Hub", "Hilltop Unsure", "Rented Place",
             "Nha Pho One", "Phong Tro Two", "Villa Xanh")
BRAND = ("TrueNest", "Zalo", "Telegram", "WhatsApp")
LANG_SWITCH = ("Tiếng Việt", "English", "한국어", "中文", "Русский")

# Broker-written text (group D): translated by AI at link creation, checked by the D tests only.
DESC_A = "Căn hộ sáng, gần biển."
DESC_B = "Phòng khách rộng, nhiều nắng."
HL_A = ["Gần biển", "Nội thất mới"]
HL_B = ["Yên tĩnh"]
CUSTOM_AMENITY = "Sân vườn riêng"     # broker-typed, not in the amenity catalogue (owner 08/11)

FULL = dict(furnishing="full", balcony_direction="southeast", deposit_months=2, min_lease_months=6,
            electricity_price=3500, water_price=15000, management_fee=500000, pet_policy="allowed",
            view=["sea"], ward="Mân Thái",
            amenities=["pool", "elevator", "gym", "parking", "wifi", "washing_machine"])


def confirm(lid):
    """The broker confirms the saved description (DESCSRC): only then may tenants see it."""
    from db import descsrc
    row = db.get_listing(lid)
    text = (row["parsed"] or {}).get("description") or ""
    res = descsrc.confirm_description(BROKER, lid, descsrc.text_hash(text), source="slang-test")
    assert res.get("ok"), res
    return lid


def listing(name, desc=DESC_A, highlights=HL_A, confirmed=True, **over):
    lid = R.listing(name, description=desc, highlights=list(highlights), **over)
    if confirmed and desc:
        confirm(lid)
    return lid


def no_network(monkeypatch, fake=None):
    """Replace the AI call below listing translation; translation switched on; caches empty."""
    from core import config
    from ai import translate
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_MAPS_KEY", raising=False)
    monkeypatch.setattr(config, "TRANSLATION_ENABLED", True, raising=False)
    monkeypatch.setattr(translate, "_anthropic", fake or (lambda text, target_lang, source_lang="vi": None))
    translate.clear_cache()


class FakeAI:
    """Deterministic stand-in for the AI translator. Every word that carries a Vietnamese letter
    becomes PREFIX[lang] + its length, so the result is plainly in the target script and never
    Vietnamese. Records every call (text, lang)."""
    PREFIX = {"en": "tx", "ko": "번역", "zh": "译", "ru": "пер"}

    def __init__(self, fail=False, delay=0.0):
        self.calls = []
        self.fail = fail
        self.delay = delay

    def __call__(self, text, target_lang, source_lang="vi"):
        self.calls.append((text, target_lang))
        if self.delay:
            import time as _t
            _t.sleep(self.delay)
        if self.fail:
            return None
        return self.expect(text, target_lang)

    @classmethod
    def expect(cls, text, lang):
        return VI_WORD.sub(lambda m: cls.PREFIX[lang] + str(len(m.group())), text)

    def count(self, piece, lang):
        return sum(1 for text, lg in self.calls if lg == lang and piece in text)


# ---------------------------------------------------------------- world
def build_world(h):
    """Every /s/ state SLANG scans. Returns {state: token}."""
    a = listing("Azura Gold", price=12_500_000, **FULL)
    b = listing("Monarchy Sky", desc=DESC_B, highlights=HL_B, price=14_000_000,
                **dict(FULL, pet_policy="not_allowed", furnishing="basic",
                       balcony_direction="northwest", view=["city"]))
    c = listing("Fiji Studio Hub", price=8_000_000, property_type="studio", bedrooms=0.0,
                available_from="2026-12-20", **FULL)
    u = listing("Hilltop Unsure", price=9_500_000, status="uncertain", **FULL)
    rent = listing("Rented Place", price=11_000_000, status="rented", **FULL)
    for i in range(8):                      # market comparables: same district, same bedrooms
        R.listing(f"Comp{i}", price=11_000_000 + i * 600_000)
    gone = listing("Gone", **FULL)
    h1 = listing("Nha Pho One", price=20_000_000, property_type="house", district="Hải Châu",
                 **dict(FULL, electricity_price="giá nhà nước", house_floors=3))
    h2 = listing("Phong Tro Two", price=3_000_000, property_type="room", district="Hải Châu",
                 bedrooms=1.0)
    h3 = listing("Villa Xanh", price=60_000_000, property_type="villa", district="Ngũ Hành Sơn",
                 bedrooms=4.0)
    cid = db.create_client(BROKER, name=CLIENT_NAME, phone="0905999888")
    tokens = {
        "multi": R.share_page([a, b, c, u]),          # list + 4 details + compare + uncertain + dated
        "single": R.share_page([a]),                  # detail + booking form + market price
        "rented": R.share_page([rent]),
        "types": R.share_page([h1, h2, h3]),          # house / room / villa, state electricity price
        "client": db.create_share_page(BROKER, [a, b], title=f"Căn cho {CLIENT_NAME}",
                                       client_id=cid),  # title + pronoun as the send flow makes them
        "expired": db.create_share_page(BROKER, [a], ttl_days=-1),
        "empty": R.share_page([gone]),
        "not_found": "nosuchtoken1",
    }
    db.update_listing(gone, status="deleted")
    return {"tokens": tokens, "ids": dict(a=a, b=b, c=c, u=u, rent=rent, h1=h1, h2=h2, h3=h3,
                                         gone=gone), "client": cid}


# ---------------------------------------------------------------- reading the page
_ATTRS = ("alt", "aria-label", "placeholder", "title")


def tenant_strings(html):
    """[(kind, text)]: visible text nodes and tenant-read attributes; script/style excluded."""
    out = []

    def walk(node):
        if node.tag in ("script", "style"):
            return
        for k, v in node.attrs.items():
            if v and (k in _ATTRS or k.startswith("data-m-")):
                out.append(("attr:" + k, v))
        for t in node.texts:
            t = re.sub(r"\s+", " ", t).strip()
            if t:
                out.append(("text", t))
        for c in node.children:
            walk(c)

    walk(dom(html))
    return out


def script_literals(html):
    root = dom(html)
    lits = []
    for s in root.find_all(lambda n: n.tag == "script"):
        js = "".join(s.texts)
        lits.extend(m.group(2) for m in re.finditer(r"""(["'`])((?:\\.|(?!\1).)*?)\1""", js))
    return lits


def _strip_allowed(s, extra=()):
    for item in sorted(set(DISTRICTS + BUILDINGS + BRAND + LANG_SWITCH + (BROKER_NAME, CLIENT_NAME)
                           + tuple(extra)), key=len, reverse=True):
        s = s.replace(item, " ")
    return s


def leak_reason(lang, s, extra=()):
    """None, or why `s` is not in `lang` (Vietnamese letters; English words on ko/zh/ru)."""
    t = _strip_allowed(s, extra)
    if VI.search(t):
        return "vi"
    if lang in ("ko", "zh", "ru"):
        words = [w for w in LATIN_WORD.findall(t) if w not in LATIN_OK and not re.fullmatch(r"Comp\d", w)]
        if words or re.search(r"(?<![A-Za-z])BR(?![A-Za-z])", t):
            return "en"
    return None


def broker_text_allowed(lang):
    """Group D strings (broker data) and the existing 'no automatic translation' note."""
    from db.translations import FALLBACK_LABELS
    return tuple([DESC_A, DESC_B] + HL_A + HL_B + [CUSTOM_AMENITY, FALLBACK_LABELS.get(lang, "")])


def leaks(lang, html, allow_broker_text=True):
    extra = broker_text_allowed(lang) if allow_broker_text else ()
    return sorted({(k, s, r) for k, s in tenant_strings(html) if (r := leak_reason(lang, s, extra))})


def get(token, lang):
    with Web() as w:
        status, html = w.page(token, lang)
    assert isinstance(html, str), html
    return status, html


# ---------------------------------------------------------------- POST
def post_cases(token, a, gone):
    today = dt.date(2026, 11, 10)
    d = lambda n: (today + dt.timedelta(days=n)).isoformat()
    base = {"listing_id": a, "name": "Nguyen", "phone": "0905111222"}
    return [
        ("ok", "book", token, dict(base, preferred_date=d(2), band="evening")),
        ("dup", "book", token, dict(base, preferred_date=d(2), band="evening")),
        ("noname", "book", token, dict(base, name="")),
        ("badphone", "book", token, dict(base, phone="12")),
        ("badband", "book", token, dict(base, preferred_date=d(3), band="zzz")),
        ("range", "book", token, dict(base, preferred_date="2099-01-01", band="morning")),
        ("soon", "book", token, dict(base, preferred_date=d(0), band="morning")),
        ("past", "book", token, dict(base, preferred_date=d(-1))),
        ("baddate", "book", token, dict(base, preferred_date="2026-02-30")),
        ("badlisting", "book", token, dict(base, listing_id=gone)),
        ("token", "book", "nosuchtoken1", base),
        ("report_ok", "report", token, {"listing_id": a, "reason": "price_wrong"}),
        ("report_badreason", "report", token, {"listing_id": a, "reason": ""}),
        ("report_badlisting", "report", token, {"listing_id": "zzz", "reason": "price_wrong"}),
    ]


def post(kind, token, body, lang):
    import share
    share._rate_hits.clear()
    share._invalid_rate_hits.clear()
    fn = share.handle_booking if kind == "book" else share.handle_report
    return fn(token, dict(body, lang=lang))
