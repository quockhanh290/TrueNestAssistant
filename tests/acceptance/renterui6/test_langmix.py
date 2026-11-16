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
        p.page.wait_for_timeout(500)
        text = p.page.evaluate("() => document.body.innerText")
        if len(text) < 20:
            empty.append(template)
        problems += ["%s: %s" % (template, item) for item in mixed(lang, text)]
    assert not empty, "control: these screens showed (almost) nothing: " + str(empty)
    assert not problems, "\n".join(problems)
