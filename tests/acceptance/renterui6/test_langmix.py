"""LANGMIX gate (Khanh 16/11, "Anh Viet lan lon"): open EVERY renter screen with full data in a language and check that no
text of another language shows up. Names of people and buildings are data and are left out; the language list on the
language page is written in each language's own name on purpose. The broker pick screen (/pick) is Vietnamese by design."""
import pathlib
import re
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from rui6_harness import L, at_ask, booked_one, first_home_key  # noqa: E402
from rui6_harness import app, phone, rw  # noqa: E402,F401  (fixtures)

SCREENS = ["/me", "/me/privacy", "/me/profile", "/offers/{rid}", "/offers/{rid}/home/{key}", "/schedule/{rid}",
           "/booked/{rid}", "/contacts/{rid}", "/kept/{rid}", "/history/{rid}", "/request/{rid}", "/kho/{rid}",
           "/deal/{rid}/{key}", "/debrief/{rid}"]
NAMES = ("Linh Trần", "Tuấn Võ", "Mai Phạm", "Hùng Lê", "The Monarchy", "Sơn Thuỷ", "Pearl")   # people and buildings = data
VI = re.compile("[àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ]", re.I)
VI_ABBR = re.compile(r"\b(PN|WC|SĐT)\b")
EN_WORDS = re.compile(r"\b(the|and|your|you|with|for|this|that|will|from|please|how|when|not|are|is|of|home|homes|beds|baths)\b", re.I)
SKIP = re.compile(r"^[\W\d_]*$")


def _clean(text):
    for name in NAMES:
        text = text.replace(name, " ")
    return [line.strip() for line in text.split("\n") if line.strip() and not SKIP.match(line.strip())]


VI_WORDS = re.compile(r"Shortlist|shortlist|SĐT")        # Khanh 16/11: "Luu / Da luu", "So dien thoai"
EN_MON = "(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
EN_DATE_BAD = re.compile(r"\b\d{1,2}/\d{1,2}\b|\b" + EN_MON + r" \d{1,2}\b(?!,? \d{4})|(?<![A-Za-z], )\b\d{1,2} " + EN_MON + r"\b")
EN_PLURAL = re.compile(r"\b1 (beds|baths|bedrooms|bathrooms|homes|slots|hours)\b")
EMPTY_NAME = re.compile(r":\s*[.]?\s*$")


def mixed(lang, text):
    found = []
    for line in _clean(text):
        if lang == "vi" and VI_WORDS.search(line):
            found.append("vi wording: " + line[:90])
        if lang == "en":
            if EN_DATE_BAD.search(re.sub(r"Fit [0-9]/[0-9]", "", line)):
                found.append("en date style: " + line[:90])
            if EN_PLURAL.search(line):
                found.append("en singular/plural: " + line[:90])
        if EMPTY_NAME.search(line) and len(line) > 30:
            found.append("empty name slot: " + line[:90])
    for line in _clean(text):
        if lang != "vi" and (VI.search(line) or VI_ABBR.search(line)):
            found.append("vi in %s: %s" % (lang, line[:90]))
        elif lang == "vi" and EN_WORDS.search(line):
            found.append("en in vi: " + line[:90])
    return found


def test_the_scanner_itself_catches_a_mix():
    assert mixed("en", "Your rental\n2 PN · 68 m²\nNhu cầu đã khóa") == ["vi in en: 2 PN · 68 m²", "vi in en: Nhu cầu đã khóa"]
    assert mixed("vi", "Căn dành cho bạn\nYour rental\nThe Monarchy") == ["en in vi: Your rental"]
    assert mixed("ko", "침실 2 · 욕실 2 · Sơn Trà") == ["vi in ko: 침실 2 · 욕실 2 · Sơn Trà"]
    assert mixed("en", "Linh Trần\nThe Monarchy\n11 million\nSon Tra") == []
    assert mixed("vi", "Đã shortlist\nSĐT 0905") == ["vi wording: Đã shortlist", "vi wording: SĐT 0905"]
    assert mixed("en", "Wed, 4 Nov\nViewing 04/11\nViewing Nov 4\nMon, 12 Dec\nViewing 4 Nov") == ["en date style: Viewing 04/11", "en date style: Viewing Nov 4", "en date style: Viewing 4 Nov"]
    assert mixed("en", "1 baths here\n2 baths here") == ["en singular/plural: 1 baths here"]
    assert mixed("en", "Your contact is shared only with that person: .") == ["empty name slot: Your contact is shared only with that person: ."]


@pytest.mark.parametrize("lang", ["vi", "en", "ko"])
def test_no_screen_mixes_in_another_language(app, rw, phone, lang):
    s = booked_one(app, rw)
    at_ask(s, L)
    key = first_home_key(app, s.rid)
    p = phone(lang=lang)
    problems, empty = [], []
    for template in SCREENS:
        path = "/v2" + template.format(rid=s.rid, key=key)
        p.page.goto(p.base + path, wait_until="domcontentloaded")
        p.page.wait_for_function("() => document.body.innerText.length > 20 && !document.querySelector('[data-skeleton],[data-loading]')",
                                 timeout=20000)
        # TESTSPEED 17/11: was a fixed 500 ms; wait until the text length has not changed for 3 samples 100 ms apart
        p.page.evaluate("""() => new Promise(resolve => { let last = -1, same = 0;
          const tick = () => { const n = document.body.innerText.length; same = n === last ? same + 1 : 0; last = n;
            if (same >= 3) resolve(true); else setTimeout(tick, 100); }; tick(); })""")
        text = p.page.evaluate("() => document.body.innerText")
        if len(text) < 20:
            empty.append(template)
        problems += ["%s: %s" % (template, item) for item in mixed(lang, text)]
    assert not empty, "control: these screens showed (almost) nothing: " + str(empty)
    assert not problems, "\n".join(problems)


# ---------------------------------------------------------------------------------------------------------------------
# ERR400LANG (Khanh 16/11): the renter APIs answer 400/409 with codes, never a fixed Vietnamese sentence. The renter screens
# draw their own wording in the app language; a Vietnamese sentence in `reason` / `error_vi` would leak to non-Vietnamese viewers.

import ast
import pathlib as _pl
import re as _re

_VI_LETTERS = _re.compile("[àáạảãâấầậẩẫăắằặẳẵèéẹẻẽêếềệểễìíịỉĩòóọỏõôốồộổỗơớờợởỡùúụủũưứừựửữỳýỵỷỹđĐ]", _re.I)
_RENTER_API_FILES = ("webapp/api_renter.py", "renter/renter_offers.py", "renter/renter_kept.py", "renter/renter_debrief.py",
                     "renter/broker_review.py", "renter/renter_schedule.py", "renter/renter_stock.py", "renter/renter_hub.py")
_CODE_KEYS = {"reason", "error", "error_vi", "message", "msg", "detail"}
_ROOT = _pl.Path(__file__).resolve().parents[3]


def _vietnamese_codes(source):
    """Every {"reason"/"error"/...: "<Vietnamese text>"} entry and every raise ValueError("<Vietnamese text>") in a module."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if (isinstance(key, ast.Constant) and key.value in _CODE_KEYS and isinstance(value, ast.Constant)
                        and isinstance(value.value, str) and _VI_LETTERS.search(value.value)):
                    found.append((key.value, value.value))
        elif isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) and getattr(node.exc.func, "id", "") == "ValueError":
            for arg in node.exc.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and _VI_LETTERS.search(arg.value):
                    found.append(("ValueError", arg.value))
    return found


def test_renter_api_answers_carry_codes_not_vietnamese_sentences():
    bad = []
    for rel in _RENTER_API_FILES:
        path = _ROOT / rel
        if path.exists():
            bad += [(rel,) + item for item in _vietnamese_codes(path.read_text(encoding="utf-8"))]
    assert not bad, "fixed Vietnamese in a renter API answer: %s" % bad


def test_the_scanner_sees_a_vietnamese_reason_and_a_vietnamese_value_error():
    src = 'def f():\n    raise ValueError("Khu vực không hợp lệ")\n    return {"error": "bad_field", "reason": "Dữ liệu không hợp lệ"}, 400\n'
    assert _vietnamese_codes(src) == [("ValueError", "Khu vực không hợp lệ"), ("reason", "Dữ liệu không hợp lệ")] or \
        sorted(_vietnamese_codes(src)) == sorted([("ValueError", "Khu vực không hợp lệ"), ("reason", "Dữ liệu không hợp lệ")])
    assert _vietnamese_codes('x = {"reason": "bad_area"}') == []


def test_a_bad_offers_filter_answers_with_a_code_not_a_sentence(app, rw):
    from webapp import api_renter
    rid, _, _ = rw.one_home_request(L, lang="en")
    seen = []
    for kwargs in ({"price_max": "abc"}, {"price_max": "-5"}, {"area": "no-such-area"}):
        body, status = api_renter.get_offers(9100001, rid, **kwargs)
        seen.append((status, body.get("reason")))
        assert status == 400 and not _VI_LETTERS.search(str(body)), (kwargs, body)
    assert seen == [(400, "bad_price_max"), (400, "bad_price_max"), (400, "bad_area")], seen
