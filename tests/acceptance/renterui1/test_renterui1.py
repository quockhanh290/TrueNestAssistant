"""RENTERUI1 acceptance (Opus round 0, 08/11/2026). Rule R21: Codex must not edit this file.

Spec: _spec_renterui1.md. Owner decisions Q1-Q10 (08/11/2026) are cited per test.
Meaning, not sentences (G10): data attributes fixed by the spec section "DOM contract", counts, order,
tel:/zalo links, reason codes, HTTP status and error codes. Time = shared fake clock (rui_harness).
"""
from contextlib import closing
import datetime as dt
import json
import re
import shutil
import sqlite3
import subprocess
from urllib.parse import urlparse

import pytest

from rui_harness import (BAND_HOURS, BAND_START, earliest_open_hour, hour_ts, BROKER, BROKER_NAME, BROKER_PHONE, HEX, MIN_NOTICE, STATIC, VN, ZALO,
                         Harness, Web, actionable, band_start_ts, by_attr, digits, dom, linked_css, listing,
                         set_vn_clock, setup_broker, share_page, view)
import db  # noqa: E402
from db import send_rules  # noqa: E402


BANDS = ("morning", "afternoon", "evening")
VI_MARK = re.compile("[Ạ-ỹăâđêôơưĂÂĐÊÔƠƯàáãèéìíòóùúýÀÁÃÈÉÌÍÒÓÙÚÝĩũĨŨ]")
RENTER_CSS = STATIC / "v2" / "renter.css"


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    monkeypatch.delenv("GOOGLE_MAPS_KEY", raising=False)
    set_vn_clock(h, 2026, 11, 10, 8, 0)          # Tue 10/11/2026 08:00 Vietnam
    setup_broker(h)
    return h


TG_JS = "https://telegram.org/js/telegram-web-app.js"
# ACCEPT-REDS 29/11 (INLINEMODE): owner approved 29/11 that an inline @bot result is a text message whose link
# preview shows the unit photo. Telegram needs an absolute https og:image for that. A <meta og:image/twitter:image>
# is not a resource the page loads (CLAUDE.md A.15 is about CDNs/outside sources); it points at a photo the
# TrueNest server itself serves. So exactly those two meta tags are exempt, and only when the URL host equals the
# host of the share base URL. Any other https URL (or a preview image on another host) is still outside.
_PREVIEW_META = re.compile(r'<meta\s+(?:property="og:image"|name="twitter:image")\s+content="(https://[^"]+)"\s*/?>')


def _outside_urls(html, base):
    own = urlparse(base).hostname if base else None
    page = _PREVIEW_META.sub(lambda m: "" if own and urlparse(m.group(1)).hostname == own else m.group(0), html)
    # CONTACTSET (approved 29-30/11, mock ui/mock-contactset-2026-11-29 screens 09-11): the share page draws the broker's
    # own contact buttons, Telegram (t.me) and WhatsApp (wa.me) next to Zalo. They are links the renter taps, not
    # resources the page loads, exactly like the zalo.me link that was already allowed.
    return [u for u in re.findall(r"https?://[^\s\"'()<>]+", page)
            if not (u.startswith(("https://zalo.me/", "https://t.me/", "https://wa.me/"))
                    or u.startswith("https://maps.googleapis.com/") or u == TG_JS)]


def test_q1_preview_image_on_other_host_is_outside():
    """Negative case for the 29/11 exemption: og:image/twitter:image on a foreign host stays forbidden."""
    base = "https://share.example.test"
    own = '<meta property="og:image" content="https://share.example.test/media/a.jpg">'
    tw = '<meta name="twitter:image" content="https://share.example.test/media/a.jpg">'
    assert _outside_urls(own + tw, base) == []
    for bad in ('<meta property="og:image" content="https://cdn.other.test/a.jpg">',
                '<meta name="twitter:image" content="https://share.example.test.evil.test/a.jpg">',
                '<img src="https://share.example.test/media/a.jpg">'):
        assert _outside_urls(bad, base) != [], bad
    assert _outside_urls(own, None) != [], "no share base URL -> nothing is exempt"


def _get(token, lang=None):
    with Web() as w:
        status, html = w.page(token, lang)
    assert isinstance(html, str), html
    return status, html, dom(html)


def _book_form(node):
    form = node.find(by_attr("data-form", "book"))
    assert form is not None, "no booking form (data-form=book)"
    return form


# ---------------------------------------------------------------- Q1 / Q2 tokens, fonts, URLs
def test_q1_no_hex_in_page_and_renter_css_only_tokens(h):
    a, b = listing("Azura"), listing("Monarchy")
    _, html, root = _get(share_page([a, b]))
    assert HEX.findall(html) == [], "hex colour inside the /s/ page (Q1: only tokens.css)"
    css = linked_css(root)
    # ACCEPT-REDS 27/11 (G1): /s/ moved to the v3 `cl` palette (owner 19/11, commit 1c1c9968) -> tokens come from
    # /static/v3/tokens.css (+ share3.css); the intent (tokens before renter.css, no hex) is unchanged.
    assert "/static/v3/tokens.css" in css and "/static/v2/renter.css" in css, sorted(css)
    hrefs = list(css)
    assert hrefs.index("/static/v3/tokens.css") < hrefs.index("/static/v2/renter.css")
    renter = RENTER_CSS.read_text(encoding="utf-8")
    assert HEX.findall(renter) == []
    token_css = css["/static/v3/tokens.css"] + css.get("/static/v3/share3.css", "")
    defined = set(re.findall(r"(--[\w-]+)\s*:", token_css + renter))
    used = set(re.findall(r"var\(\s*(--[\w-]+)", renter))
    assert used and not (used - defined) - {u for u in used if u.startswith("--tg-")}, sorted(used - defined)
    # Q1: no outside URL except the signed Google map (none here: no key) and the zalo.me link.
    # ACCEPT-REDS 27/11 (G1): one more allowed URL, Telegram's official script (63de681e, D2 26/11, CLAUDE.md A.15); same-origin /static/ scripts (day-picker, UX-FIX-CAL) are fine.
    tg_js = TG_JS
    outside = _outside_urls(html, send_rules.public_base_url())
    assert outside == [], outside
    for script in root.find_all(lambda n: n.tag == "script"):
        assert "http" not in " ".join(script.texts) and (script.get("src") or "") in ("", tg_js) or script.get("src").startswith("/static/"), "script loads/calls outside URL"


def test_q1_three_self_hosted_fonts(h):
    _, _, root = _get(share_page([listing("Azura")]))
    css = "\n".join(linked_css(root).values())
    faces = re.findall(r"@font-face\s*\{([^}]*)\}", css)
    families = {re.search(r"font-family:\s*['\"]?([^;'\"]+)", f).group(1) for f in faces}
    assert {"Be Vietnam Pro", "Space Grotesk", "JetBrains Mono"} <= families, families
    for url in re.findall(r"url\(([^)]+)\)", "".join(faces)):
        url = url.strip("'\"")
        assert url.startswith("/static/v2/fonts/") and (STATIC / url[len("/static/"):]).is_file(), url


def test_q2_scheme_follows_os_preference(h):
    """Q2: /s/ is outside Telegram -> data-scheme from prefers-color-scheme, set before the CSS paints."""
    _, html, root = _get(share_page([listing("Azura")]))
    script = root.find(lambda n: n.tag == "script" and n.get("data-role") == "scheme")
    assert script is not None, "no scheme script (data-role=scheme)"
    # ACCEPT-REDS 27/11 (G1): tokens file is now v3 (owner 19/11, commit 1c1c9968).
    assert html.index('data-role="scheme"') < html.index("/static/v3/tokens.css")
    node = shutil.which("node")
    assert node, "node not installed"
    code = " ".join(script.texts)
    for light, expected in ((True, "light"), (False, "dark")):
        harness = ("var attrs={};var listeners=[];"
                   "var document={documentElement:{setAttribute:function(k,v){attrs[k]=v;},"
                   "dataset:new Proxy({}, {set:function(o,k,v){attrs['data-'+k]=v;return true;}})}};"
                   "var window={matchMedia:function(q){return {matches:/light/.test(q)?%s:!%s,media:q,"
                   "addEventListener:function(e,f){listeners.push(f);},addListener:function(f){listeners.push(f);}};}};"
                   "var matchMedia=window.matchMedia;" % (str(light).lower(), str(light).lower())
                   + code + ";console.log(JSON.stringify(attrs));")
        out = subprocess.run([node, "-e", harness], capture_output=True, text=True, timeout=20)
        assert out.returncode == 0, out.stderr
        assert json.loads(out.stdout.strip().splitlines()[-1]).get("data-scheme") == expected
    # V9: the OS switches while the page is open -> the listener flips data-scheme.
    flip = ("var attrs={};var listeners=[];"
            "var document={documentElement:{setAttribute:function(k,v){attrs[k]=v;},"
            "dataset:new Proxy({}, {set:function(o,k,v){attrs['data-'+k]=v;return true;}})}};"
            "var window={matchMedia:function(q){return {matches:/light/.test(q),media:q,"
            "addEventListener:function(e,f){listeners.push(f);},addListener:function(f){listeners.push(f);}};}};"
            "var matchMedia=window.matchMedia;" + code +
            ";var before=attrs['data-scheme'];listeners.forEach(function(f){f({matches:false,media:'(prefers-color-scheme: light)'});});"
            "console.log(JSON.stringify([before,attrs['data-scheme'],listeners.length]));")
    out = subprocess.run([node, "-e", flip], capture_output=True, text=True, timeout=20)
    assert out.returncode == 0, out.stderr
    before, after, n_listeners = json.loads(out.stdout.strip().splitlines()[-1])
    assert n_listeners >= 1 and (before, after) == ("light", "dark")


# ---------------------------------------------------------------- Q3 list
def iter_parents(node):
    while node.parent is not None:
        node = node.parent
        yield node


def test_q3_list_broker_card_and_chat_rows(h):
    ids = [listing("Azura", price=9_000_000.0), listing("Monarchy", price=12_500_000.0),
           listing("Hilton", price=15_000_000.0, status="rented")]
    _, _, root = _get(share_page(ids))
    lst = view(root, "v-list")
    # Khanh 08/12: mẫu C bỏ thẻ số MG, thay Q15 08/11 (SREDESIGN fbe29e86): the list opens with the «picked for you» block (avatar + name), no broker card.
    assert lst.find(by_attr("data-broker-card")) is None, "Khanh 08/12: mẫu C bỏ thẻ số MG, thay Q15 08/11"
    picked = lst.find(lambda n: "s2-mb" in n.get("class", "").split())
    assert picked is not None and BROKER_NAME in picked.text()
    rows = lst.find_all(lambda n: n.tag == "a" and re.fullmatch(r"can-\d+", n.get("data-go", "")))
    assert [r.get("data-go") for r in rows] == ["can-1", "can-2", "can-3"]
    for row in rows:
        assert row.find(lambda n: n.tag == "img") is not None, "row without photo on the left"
        # MOCKB 15/11: mau B draws the first home as a big feature card whose price sits in the card, just under
        # the photo link (not inside it); other homes keep the chat-style row with the price inside.
        scope = row if row.find(by_attr("data-price")) is not None else next(
            a for a in iter_parents(row) if a.tag == "article" and a.get("data-feature") is not None)
        price = scope.find(by_attr("data-price"))
        assert price is not None and re.search(r"\d", price.text())
        chip = row.find(by_attr("data-status"))
        assert chip is not None and chip.get("data-status") in ("open", "uncertain", "rented")
        assert not row.find_all(lambda n: n.tag == "button"), "list rows have no buttons"
    assert [r.find(by_attr("data-status")).get("data-status") for r in rows] == ["open", "open", "rented"]
    assert lst.find(by_attr("data-actionbar")) is None, "s1 has no bottom bar"


# ---------------------------------------------------------------- Q5 detail
def test_q5_no_bottom_bar_call_icon_in_broker_box_and_form_is_the_action(h):
    """01/12: bo thanh day. Icon goi tron nam trong box moi gioi (tel:), form dat lich la hanh dong chinh."""
    _, html, root = _get(share_page([listing("Azura")]))
    det = view(root, "v-can-1")
    assert root.find_all(by_attr("data-actionbar")) == []
    call = det.find(by_attr("data-broker-card")).find(
        lambda n: n.tag == "a" and n.get("data-action") == "call" and n.get("data-contact") == "phone")
    assert call is not None and call.get("href") == f"tel:{BROKER_PHONE}"
    assert _book_form(det) is not None, "the booking form is the main action"
    assert not [n for n in actionable(det) if n.get("href", "").startswith("tg://")]


def test_q5_no_phone_means_no_call_icon(h):
    db.update_broker(BROKER, phone="")
    _, _, root = _get(share_page([listing("Azura")]))
    det = view(root, "v-can-1")
    assert root.find_all(by_attr("data-actionbar")) == []
    assert det.find(lambda n: n.tag == "a" and n.get("data-action") == "call") is None
    assert not any(n.get("href", "").startswith("tel:") for n in det.walk() if n.tag == "a")
    assert _book_form(det) is not None


def test_q5_broker_card_full_phone_and_zalo_in_content(h):
    _, html, root = _get(share_page([listing("Azura")]))
    det = view(root, "v-can-1")
    card = det.find(by_attr("data-broker-card"))
    assert card is not None and BROKER_NAME in card.text()
    assert BROKER_PHONE in digits(card.text()), "full phone number must be visible (Q5, Q9)"
    hrefs = [n.get("href", "") for n in card.walk() if n.tag == "a"]
    assert f"https://zalo.me/{ZALO}" in hrefs and f"tel:{BROKER_PHONE}" in hrefs
    assert card.find(by_attr("data-actionbar")) is None
    assert "•" not in card.text() and not re.search(r"\d{2}xx|x{3}", card.text()), "masked phone (Q9)"


def test_q5_price_strip_is_main_question_and_spec_grid(h):
    _, _, root = _get(share_page([listing("Azura", price=12_500_000.0)]))
    det = view(root, "v-can-1")
    main = det.find(by_attr("data-q", "main"))
    assert main is not None and re.search(r"12[,.]5", main.text()), "price strip = data-q=main"
    grid = det.find(by_attr("data-specs"))
    assert grid is not None
    items = [c for c in grid.children if c.tag not in ("#root",)]
    with_icon = [c for c in items if c.find(lambda n: n.tag == "svg") is not None and c.text()]
    assert len(with_icon) >= 4, len(with_icon)
    gallery = det.find(by_attr("data-gallery"))
    # SREDESIGN fbe29e86 (07/12, mau D): big 4:3 photos + a strip of small photos (alt="", inside .gal-strip buttons);
    # the 3 photos are the big ones, the strip repeats them as thumbnails.
    big = [n for n in gallery.find_all(lambda n: n.tag == "img") if n.get("alt")] if gallery is not None else []
    assert gallery is not None and len(big) == 3, len(big)


# ---------------------------------------------------------------- Q6 booking grid
@pytest.mark.parametrize("utc_hour, vn_day_shift", [(20, 1), (0, 0), (22, 1)])
def test_q6_grid_three_quick_day_chips_three_bands_vietnam_clock(h, utc_hour, vn_day_shift):
    """R12: at 20:00/22:00 UTC the host date (Calgary or UTC) is one day behind Vietnam."""
    target = dt.datetime(2026, 11, 10, utc_hour, 30, tzinfo=dt.timezone.utc).timestamp()
    from rui_harness import _REAL_TIME
    h.offset = target - _REAL_TIME()
    vn_today = dt.datetime.fromtimestamp(target, VN).date()
    assert vn_today == dt.date(2026, 11, 10 + vn_day_shift)
    _, _, root = _get(share_page([listing("Azura")]))
    form = _book_form(view(root, "v-can-1"))
    # ACCEPT-REDS 27/11 (G2): owner 24/11 (docs/specs/ux-fix-cal-2026-11-24.md, commit 1690eb07) replaced the
    # 7-day strip with 3 quick chips (today/tomorrow/day after, Vietnam clock) + "other day"; the 7 slot groups stay.
    days = [n.get("data-day") for n in form.find_all(lambda n: n.get("data-day") and not n.get("data-band"))]
    expect = [(vn_today + dt.timedelta(days=i)).isoformat() for i in range(7)]
    assert days == expect[:3], days
    assert form.find(by_attr("data-day-more")) is not None
    bands = form.find_all(by_attr("data-band"))
    assert sorted((b.get("data-day"), b.get("data-band")) for b in bands) == sorted(
        (d, b) for d in expect for b in BANDS)
    for b in bands:
        first = earliest_open_hour(dt.date.fromisoformat(b.get("data-day")), b.get("data-band"), target)
        disabled = "disabled" in b.attrs or b.get("aria-disabled") == "true"
        assert disabled == (first is None), (b.get("data-day"), b.get("data-band"))
        if first is not None:   # Q13: the chip names the earliest valid hour
            assert b.get("data-from") == f"{first:02d}:00" and f"{first:02d}:00" in b.text(), b.get("data-from")


def test_q6_band_labels_come_from_client_text_map(h):
    lid = listing("Azura")
    token = share_page([lid])
    labels = {}
    for lang in ("vi", "en"):
        _, _, root = _get(token, lang)
        form = _book_form(view(root, "v-can-1"))
        first = form.find(by_attr("data-band")).get("data-day")
        labels[lang] = [b.text() for b in form.find_all(
            lambda n: n.get("data-band") and n.get("data-day") == first)]
    assert len(set(labels["vi"])) == 3 and all(labels["vi"]) and all(VI_MARK.search(t) for t in labels["vi"])
    assert len(set(labels["en"])) == 3 and not any(VI_MARK.search(t) for t in labels["en"]), labels


def _post(w, token, lid, n, **extra):
    # VIEWINGTIME 1a (Khanh quyết 03/12): /s/ bắt chọn kênh; gửi sẵn «call» để test chỉ đo luật ngày + buổi.
    body = {"listing_id": lid, "name": "Lan", "phone": f"09{n:08d}", "lang": "vi", "contact_channel": "call",
            "consent": True}  # RCONSENT C13: /s/ chi nhan consent JSON true
    body.update(extra)
    return w.call("POST", f"/s/{token}/book", body)


def test_q6_server_checks_band(h):
    """Q6 + R14: wrong band -> 400 with a Vietnamese reason; right band stored with the booking."""
    now = set_vn_clock(h, 2026, 11, 10, 8, 0)
    lid = listing("Azura")
    token = share_page([lid])
    today, d1 = "2026-11-10", "2026-11-11"
    with Web() as w:
        bad = [
            _post(w, token, lid, 1, preferred_date=today, band="morning"),    # 09:00 < 12:00 -> too soon
            _post(w, token, lid, 2, preferred_date=d1, band="night"),          # unknown band
            _post(w, token, lid, 3, band="afternoon"),                         # band without a date
            _post(w, token, lid, 4, preferred_date="2026-11-17", band="morning"),  # 8th day
            _post(w, token, lid, 5, preferred_date=d1, band=["morning"]),      # wrong type
        ]
        good = _post(w, token, lid, 6, preferred_date=today, band="afternoon")
    codes = [b[1].get("error") for b in bad]
    assert [b[0] for b in bad] == [400] * 5, bad
    assert codes[0] == "band_too_soon" and codes[1] == "invalid_band" and codes[4] == "invalid_band", codes
    assert codes[2] in ("invalid_band", "invalid_date") and codes[3] in ("band_out_of_range", "invalid_date")
    assert all(VI_MARK.search(b[1].get("error_vi") or "") for b in bad)
    assert good[0] == 200 and good[1].get("ok"), good
    rows = db.list_share_bookings(token=token)
    assert [(r["preferred_date"], r.get("preferred_band"), r.get("preferred_from")) for r in rows] == [
        (today, "afternoon", "13:00")]


@pytest.mark.parametrize("hour, minute", [(5, 30), (14, 30), (23, 50)])
def test_q6_same_rule_as_cb3_mini_app(h, hour, minute):
    """R24 + Q13 (owner 08/11): /s/ accepts (day, band) exactly when CB3's server accepts at least one hour
    of the band, and stores the earliest such hour.

    renter_schedule._valid_slots (renter_schedule.py:32) is the CB3 mini app authority (POST
    /api/renter/schedule). 05:30 and 14:30 straddle a band (some hours of it free, its start not).
    """
    from renter import renter_schedule
    now = set_vn_clock(h, 2026, 11, 10, hour, minute)
    lid = listing("Azura")
    token = share_page([lid])
    today = dt.datetime.fromtimestamp(now, VN).date()
    n = 100
    with Web() as w:
        for i in range(7):
            day = today + dt.timedelta(days=i)
            for band in BANDS:
                n += 1
                status, body = _post(w, token, lid, n, preferred_date=day.isoformat(), band=band)
                ok_hours = [hr for hr in BAND_HOURS[band]
                            if renter_schedule._valid_slots([hour_ts(day, hr)], now) is not None]
                assert (status == 200) == bool(ok_hours), (day, band, status, body)
                if ok_hours:
                    row = [r for r in db.list_share_bookings(token=token) if r["phone"] == f"09{n:08d}"]
                    assert len(row) == 1 and row[0].get("preferred_from") == f"{ok_hours[0]:02d}:00", row


def test_q6_broker_notice_has_day_and_band(h):
    set_vn_clock(h, 2026, 11, 10, 8, 0)
    lid = listing("Azura")
    token = share_page([lid])
    with Web() as w:
        status, _ = _post(w, token, lid, 7, preferred_date="2026-11-12", band="evening")
    assert status == 200
    with closing(sqlite3.connect(h.db_path)) as conn, conn:
        rows = [json.loads(p) for (p,) in conn.execute(
            "SELECT payload FROM outbox_notifications WHERE ntype='booking_created'")]
    assert len(rows) == 1 and rows[0].get("preferred_band") == "evening"
    from db.viewings import format_share_booking_lines
    text = "\n".join(format_share_booking_lines(rows[0]))
    assert "12/11" in text and re.search(r"\btối\b", text, re.I) and "18:00" in text, text


def test_q6_q8_form_sent_and_failure_states(h):
    _, _, root = _get(share_page([listing("Azura")]))
    form = _book_form(view(root, "v-can-1"))
    sent = form.find(by_attr("data-state", "sent")) or view(root, "v-can-1").find(by_attr("data-state", "sent"))
    err = form.find(by_attr("data-state", "error"))
    assert sent is not None and "hidden" in sent.attrs
    assert sent.find(by_attr("data-slot", "day")) is not None and sent.find(by_attr("data-slot", "band")) is not None
    assert err is not None and "hidden" in err.attrs
    assert err.find(lambda n: n.tag == "button" and n.get("data-action") == "retry") is not None
    names = {n.get("name") for n in form.walk() if n.tag in ("input", "textarea")}
    assert {"name", "phone", "note"} <= names and not form.find(lambda n: n.get("type") == "date")


# ---------------------------------------------------------------- Q7 report
def test_q7_report_exactly_five_reasons_no_detail_box(h):
    from db.share import REPORT_REASONS
    _, _, root = _get(share_page([listing("Azura")]))
    form = view(root, "v-can-1").find(by_attr("data-form", "report"))
    assert form is not None
    values = [n.get("value") for n in form.walk() if n.tag == "input" and n.get("type") == "radio"]
    assert values == list(REPORT_REASONS)
    assert form.find(lambda n: n.tag == "textarea") is None
    err = form.find(by_attr("data-state", "error"))
    assert err is not None and err.find(lambda n: n.tag == "button" and n.get("data-action") == "retry") is not None


# ---------------------------------------------------------------- Q8 states
def test_q8_status_pages(h):
    from db import share as share_db
    a, b = listing("Azura"), listing("Monarchy")
    cancelled = share_page([a])
    share_db.cancel_share_page(cancelled, BROKER)
    removed = share_page([b])
    db.set_listing_status(b, "deleted")
    cases = [(cancelled, 410, "expired"), ("nope-token-0", 404, "not_found"), (removed, 410, "empty")]
    for token, code, state in cases:
        status, html, root = _get(token)
        assert status == code, (token, status)
        node = root.find(by_attr("data-page-state"))
        assert node is not None and node.get("data-page-state") == state, (token, state)
        assert node.find(lambda n: n.tag == "svg") is not None
        assert node.find(lambda n: n.tag == "h1") and node.find(lambda n: n.tag == "p")
        assert HEX.findall(html) == []


def test_q8_rented_single_is_status_card_without_bar_or_form(h):
    _, _, root = _get(share_page([listing("Azura", status="rented")]))
    det = view(root, "v-can-1")
    assert det.find(by_attr("data-status", "rented")) is not None
    assert root.find(by_attr("data-actionbar")) is None
    assert det.find(lambda n: n.tag == "input" and n.get("name") == "phone") is None
    assert det.find(by_attr("data-broker-card")) is not None, "rented card still shows how to reach the broker"


# ---------------------------------------------------------------- Q4 compare kept, Q10 no tab/FAB
def test_q4_q10_compare_in_b_frame_no_tabbar(h):
    ids = [listing("Azura"), listing("Monarchy")]
    _, html, root = _get(share_page(ids))
    cmp_view = view(root, "v-so-sanh")
    table = cmp_view.find(lambda n: n.tag == "table")
    assert table is not None
    heads = [n for n in table.walk() if n.tag == "a" and n.get("href", "").startswith("#can-")]
    assert [a.get("href") for a in heads] == ["#can-1", "#can-2"]
    assert cmp_view.find(by_attr("data-card")) is not None, "compare table sits in a B card (data-card)"
    assert root.find(lambda n: n.get("role") == "tablist" or n.get("data-fab") is not None) is None
    assert root.find_all(by_attr("data-actionbar")) == []   # thanh day da bo (01/12)


def test_q13_partial_morning_opens_from_ten(h):
    """Q13 (owner 08/11): at 05:30 Vietnam 09:00 is too soon but 10:00/11:00 are fine -> morning open from 10:00."""
    set_vn_clock(h, 2026, 11, 10, 5, 30)
    _, _, root = _get(share_page([listing("Azura")]))
    form = _book_form(view(root, "v-can-1"))
    chip = form.find(lambda n: n.get("data-band") == "morning" and n.get("data-day") == "2026-11-10")
    assert chip is not None and "disabled" not in chip.attrs and chip.get("aria-disabled") != "true"
    assert chip.get("data-from") == "10:00" and "10:00" in chip.text()


# ---------------------------------------------------------------- Q11 date without band
def test_q11_date_only_booking_is_rejected_band_required(h):
    """Q11 (08/11) replaced by UX-FIX2 (owner 24/11, docs/specs/ux-fix2-2026-11-24.md lines 85/91, commit d6fcee72):
    a date without a band -> 400 band_required and nothing is written (no booking, no broker notice)."""
    set_vn_clock(h, 2026, 11, 10, 8, 0)
    lid = listing("Azura")
    token = share_page([lid])
    with Web() as w:
        status, body = _post(w, token, lid, 11, preferred_date="2026-11-12")
    assert status == 400 and body.get("error") == "band_required", (status, body)
    assert db.list_share_bookings(token=token) == []
    with closing(sqlite3.connect(h.db_path)) as conn, conn:
        n = conn.execute("SELECT COUNT(*) FROM outbox_notifications WHERE ntype='booking_created'").fetchone()[0]
    assert n == 0


# ---------------------------------------------------------------- Q12 natural expiry
def test_q12_naturally_expired_link_is_410_expired_not_404(h):
    """Q12 (owner 08/11): 30-day TTL passed -> 410 + expired screen (ask the broker for a new link);
    an unknown token stays 404 not_found. Told apart by data-page-state, not by sentences."""
    token = share_page([listing("Azura")])
    h.move_clock(31 * 86400)
    status, html, root = _get(token)
    assert status == 410, status
    node = root.find(by_attr("data-page-state"))
    assert node is not None and node.get("data-page-state") == "expired"
    assert node.find(lambda n: n.tag == "svg") is not None
    assert node.find(lambda n: n.tag == "h1") is not None and node.find(lambda n: n.tag == "p") is not None
    status2, _, root2 = _get("unknown-token-x")
    node2 = root2.find(by_attr("data-page-state"))
    assert status2 == 404 and node2 is not None and node2.get("data-page-state") == "not_found"


# ---------------------------------------------------------------- Q14 no-JS light palette
def _vars(block):
    return dict((k.strip(), v.strip()) for k, v in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", block))


def test_q14_tokens_light_palette_twice_identical(h):
    """Q14 (coordinator 08/11): tokens.css also carries @media (prefers-color-scheme: light) with the same light
    palette as :root[data-scheme="light"], scoped to :root:not([data-scheme]) so the mini app is unchanged."""
    css = (STATIC / "v2" / "tokens.css").read_text(encoding="utf-8")
    light = re.search(r':root\[data-scheme="light"\]\s*\{([^}]*)\}', css)
    media = re.search(r"@media\s*\(\s*prefers-color-scheme\s*:\s*light\s*\)\s*\{\s*([^{]*)\{([^}]*)\}", css)
    assert light is not None, "light palette block missing"
    assert media is not None, "no prefers-color-scheme light block in tokens.css"
    assert ":not([data-scheme])" in media.group(1).replace(" ", ""), media.group(1)
    a, b = _vars(light.group(1)), _vars(media.group(2))
    assert a and a == b, sorted(set(a.items()) ^ set(b.items()))[:6]
    assert "color-scheme:light" in media.group(2).replace(" ", "")


# ---------------------------------------------------------------- Q15 list broker card
def test_q15_list_broker_card_full_phone_and_zalo(h):
    """Khanh 08/12: mẫu C bỏ thẻ số MG, thay Q15 08/11. Q15 (owner 08/11) put the full number, tel: and Zalo on a broker card on top of the list; mau C
    (SREDESIGN fbe29e86) keeps only avatar + name there. The number, tel: and Zalo stay in each home's broker box."""
    _, html, root = _get(share_page([listing("Azura"), listing("Monarchy")]))
    lst = view(root, "v-list")
    assert lst.find(by_attr("data-broker-card")) is None, "Khanh 08/12: mẫu C bỏ thẻ số MG, thay Q15 08/11"
    lst_hrefs = [n.get("href", "") for n in lst.walk() if n.tag == "a"]
    assert not [x for x in lst_hrefs if x.startswith("tel:") or "zalo.me" in x], lst_hrefs
    for vid in ("v-can-1", "v-can-2"):
        card = view(root, vid).find(by_attr("data-broker-card"))
        assert card is not None, vid
        assert BROKER_PHONE in digits(card.text()), vid
        hrefs = [n.get("href", "") for n in card.walk() if n.tag == "a"]
        assert f"tel:{BROKER_PHONE}" in hrefs and f"https://zalo.me/{ZALO}" in hrefs, (vid, hrefs)


# ---------------------------------------------------------------- Q9 mock-only data stays out (G12 V2, V13)
def test_q9_no_mock_only_data_one_broker_card_per_view(h):
    ids = [listing("Azura"), listing("Monarchy")]
    _, html, root = _get(share_page(ids))
    for vid in ("v-list", "v-can-1", "v-can-2"):
        node = view(root, vid)
        # Khanh 08/12: mẫu C bỏ thẻ số MG, thay Q15 08/11: the list has no broker card, each home keeps exactly one.
        assert len(node.find_all(by_attr("data-broker-card"))) == (0 if vid == "v-list" else 1), vid
        text = node.text()
        # MOCKB 15/11: mau B has a days-left chip on the list; it is real (computed from the page's expiry,
        # data-expires), not the mock's invented "14 days". Only a chip without that mark counts as mock data.
        for real in node.find_all(by_attr("data-expires")):
            text = text.replace(real.text(), "")
        assert not re.search(r"\b\d(?:[.,]\d)?\s*/\s*5\b", text), (vid, "x/5 score")
        assert not re.search(r"\b17\s*M\b", text), (vid, "market price from the mock")
        assert not re.search(r"\b(còn|left)\s+\d+\s+(ngày|days?)\b", text, re.I), (vid, "days-left chip")
    for vid in ("v-can-1", "v-can-2"):
        node = view(root, vid)
        assert node.find(by_attr("data-actionbar")) is None
        outside = [n for n in actionable(node) if n.get("href", "").startswith("tg://")]
        assert outside == [], "message-broker link"
        call = node.find(by_attr("data-broker-card")).find(
            lambda n: n.tag == "a" and n.get("data-action") == "call")
        assert call is not None and call.get("href", "").startswith("tel:")


def test_q9_no_zalo_means_no_zalo_link_and_list_card_unmasked(h):
    db.update_broker(BROKER, zalo="")
    _, html, root = _get(share_page([listing("Azura"), listing("Monarchy")]))
    assert "zalo.me" not in html
    # Khanh 08/12: mẫu C bỏ thẻ số MG, thay Q15 08/11: the unmasked number is checked on each home's broker box (the list has none).
    for vid in ("v-can-1", "v-can-2"):
        card = view(root, vid).find(by_attr("data-broker-card"))
        assert card is not None and BROKER_PHONE in digits(card.text()), vid
        assert "•" not in card.text() and not re.search(r"\d{2}xx|x{3}", card.text()), vid


# ---------------------------------------------------------------- Q2 / Must not happen 9 (G12 V3)
def test_q2_new_tokens_present(h):
    # The lane must add the renter variables (Q2): at least the price sizes and the soft accents.
    # "No change to app2.css / existing token values" is checked by the gate on the lane diff.
    import subprocess as sp
    base = "91ef1b2"
    out = sp.run(["git", "show", f"{base}:webapp/static/v2/tokens.css"], cwd=str(STATIC.parents[1]), capture_output=True)
    assert out.returncode == 0, out.stderr[:200]
    old_tokens = out.stdout.decode("utf-8")
    new_tokens = (STATIC / "v2" / "tokens.css").read_text(encoding="utf-8")

    def root_vars(css):
        out = {}
        for sel, body in re.findall(r"(:root(?:\[data-scheme=\"light\"\])?)\s*\{([^}]*)\}", css):
            if sel == ":root":
                out.update(_vars(body))
        return out
    added = set(root_vars(new_tokens)) - set(root_vars(old_tokens))
    assert {"--t-price-xl", "--acc-blue-soft"} <= added, sorted(added)[:10]
