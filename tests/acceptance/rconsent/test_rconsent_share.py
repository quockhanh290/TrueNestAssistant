"""RENTERCONSENT, the public booking form /s/<token> (spec section 1.3, Q3 «ô tích bắt buộc, mặc định trống», section 4
items 11 and 14). Real HTTP route POST /s/<token>/book through webapp/server.py (ux_fix_2026_11_23 harness)."""
import pathlib
import re
import sys

import pytest

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("ux_fix_2026_11_23", "renterui1", "multi"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from ux_harness import BAND, DAY, PHONE, Web, listing, q, share_page, world  # noqa: E402
from rconsent_harness import LANGS, RC10, RC11, RC12, parse, plain, prod  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[3]
FETCH_IN_SHARE_ON_MAIN = 9        # 5 on origin/main 180d7e0a; 7 since e438d270 (SASKQ UI): postAsk (/ask) and postQuestions (/questions) are two separate endpoints, not mergeable; 7 measured on bc2c4690; 9 since 3cb291b3 (LISTINGREPORT L1 /seen beacon fallback) + 49955e7d (M-MAUD /m/ Telegram handoff), measured on 77364f05


def _post(h, consent=..., lang="vi"):
    lid = listing("RCONSENT Toa A")
    token = share_page([lid], lang=lang)
    body = {"listing_id": lid, "name": "Khach Thu", "phone": PHONE, "note": "", "preferred_date": DAY,
            "band": BAND, "lang": lang, "contact_channel": "zalo"}
    if consent is not ...:
        body["consent"] = consent
    with Web() as w:
        status, out = w.call("POST", f"/s/{token}/book", body)
    return status, out


def _page(lang):
    lid = listing("RCONSENT Toa B")
    token = share_page([lid], lang=lang)
    with Web() as w:
        status, page = w.page(token, lang)
    assert status == 200 and isinstance(page, str)
    return page


@pytest.mark.parametrize("consent", [..., False, None, "true", 1, "1"])
def test_booking_without_a_true_consent_is_refused_and_writes_nothing(monkeypatch, tmp_path, consent):
    h = world(monkeypatch, tmp_path)
    status, out = _post(h, consent)
    assert status == 400, (status, out)
    assert out.get("error") == "consent_required" and out.get("field") == "consent", out
    assert q(h, "SELECT COUNT(*) AS n FROM share_bookings")[0]["n"] == 0


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_booking_with_consent_keeps_the_proof_on_the_row(monkeypatch, tmp_path, lang):
    h = world(monkeypatch, tmp_path)
    status, out = _post(h, True, lang=lang)
    assert status == 200, (status, out)
    rows = q(h, "SELECT * FROM share_bookings")
    assert len(rows) == 1
    row = rows[0]
    assert row.get("consent_version") == prod("db.consent").PRIVACY_VERSION
    assert row.get("consent_lang") == lang
    import time
    assert row.get("consent_at") is not None
    assert abs(float(row["consent_at"]) - time.time()) < 120     # time.time is the harness clock here


@pytest.mark.parametrize("lang", LANGS)
def test_form_has_an_empty_consent_box_with_the_approved_words(monkeypatch, tmp_path, lang):
    world(monkeypatch, tmp_path)
    page = _page(lang)
    tags = parse(page)
    boxes = [a for t, a in tags.tags if t == "input" and a.get("name") == "consent"]
    assert len(boxes) >= 1, "no input name=consent in the booking form"
    for a in boxes:
        assert a.get("type") == "checkbox"
        assert "checked" not in a, "the box must start empty"
    text = plain(re.sub(r'<a href="/legal/privacy[^"]*"[^>]*>|</a>', "", page))  # Khanh 07/12: the link sits inside the sentence
    assert RC10[lang] in text
    links = [(a, t) for a, t in tags.anchors if "/legal/privacy" in (a.get("href") or "")]
    assert any(t == RC12[lang] for _a, t in links), links
    # Khanh 07/12: the policy name inside the sentence is the only policy link of the form (no repeated name after it).
    assert RC12[lang] in RC10[lang]
    assert len(links) == 1, links
    assert plain(page).count(RC12[lang]) == 1, "the policy name appears once"
    assert RC11[lang] in html_unescaped(page), "the untick error sentence must reach the page script"
    assert 'data-error="consent"' in page


def html_unescaped(page):
    import html
    return html.unescape(page).replace("\\u00ab", "«")


def test_page_script_checks_the_box_before_sending():
    src = (ROOT / "webapp" / "share.py").read_text(encoding="utf-8")
    start = src.index("function submitBooking(")
    body = src[start:src.index("postBook(body)", start)]
    assert "consent" in body, "submitBooking must read the consent box before postBook"
    assert re.search(r"consent\s*:", body) or "body.consent" in body, "the request body carries consent"


def test_no_new_colour_codes_or_fetch_in_share_page():
    """CLAUDE.md gate: colours only through tokens, calls only through the existing helper."""
    for rel in ("webapp/share.py", "webapp/share_text.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert not re.findall(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b", src), rel
    share = (ROOT / "webapp" / "share.py").read_text(encoding="utf-8")
    assert share.count("fetch(") <= FETCH_IN_SHARE_ON_MAIN
    assert "consent" in share      # the feature is there (keeps this test red until the form exists)
