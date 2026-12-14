"""UIPOLISH7 acceptance, round 0 (Claude Sonnet; rule R21: Codex must not edit it).
Spec: .coord/uipolish7/_task_uipolish7.md. Base main e4f6515. Items: 1 (post language bar), 2 (Chua co + tap to add, alignment),
3 (/send/clients without ids), 4 (duplicate share cards), 5 (template page sentences), 6 (donut label, notification names),
7 (avatar), 8 (first stat tile 12 px taller).
Real path: headless Chromium 390x844 against the real server (harness of tests/acceptance/multi), temp DB. Behaviour, not whole sentences (G10).
Run from the repo root of the tree under test (the root search needs bot.py above the file), or set TN_ROOT.
Guards (green on e4f6515 on purpose): names starting with test_guard_.
Layout tests run in both colour schemes (the app sets data-scheme on <html>).
"""
import math
import os
import pathlib
import re
import sys
import tempfile

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uipolish7_"), "t.db"))
import pytest  # noqa: E402


def _root():
    if os.environ.get("TN_ROOT"):
        return pathlib.Path(os.environ["TN_ROOT"])
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "geo/locations.py").exists():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))
import db  # noqa: E402
from mt_harness import Harness, Mini, VIEW  # noqa: E402

pytest.importorskip("playwright.sync_api")
SCHEMES = ("light", "dark")
V = ".view:not([hidden])"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(b):
        m = Mini(h, b)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def scheme(m, s):
    m.page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", s)
    m.settle(150)


def thin_apartment(me, name="Thin", apartment=True):
    """A listing that lacks most optional facts: the detail page has many empty rows (11 'Không xác định' on e4f6515).
    Without a property type the page shows the map hint 'Thêm tên đường...' (an apartment does not)."""
    parsed = {"district": "Sơn Trà", "building_name": name}
    if apartment:
        parsed["property_type"] = "apartment"
    return db.create_listing(me, status="submitted", photo_file_ids=["x"], raw_text="c", parsed=parsed,
                             missing_fields=["price_vnd"])


# ------------------------------------------------ 1. post language bar wraps to two rows
@pytest.mark.parametrize("s", SCHEMES)
def test_post_language_bar_wraps_in_two_rows_inside_the_screen(h, mini, s):
    me = h.broker(9201)
    lid = h.listing(me, "Post")
    m = mini(me)
    m.open("/listings/%s/post" % lid)
    m.settle(700)
    scheme(m, s)
    d = m.page.evaluate("""() => { const v = document.querySelector('.view:not([hidden])'); const c = v.querySelector('[data-langs]');
      return { sw: c.scrollWidth, cw: c.clientWidth, w: window.innerWidth,
               chips: [...c.children].map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.right), Math.round(r.top)]; }) }; }""")
    assert len(d["chips"]) == 5, d
    assert d["sw"] <= d["cw"], f"language bar still scrolls sideways: scrollWidth {d['sw']} > {d['cw']}"
    assert all(l >= 0 and r <= d["w"] for l, r, _ in d["chips"]), f"a chip leaves the 390 px screen: {d['chips']}"
    rows = sorted({t for _, _, t in d["chips"]})
    assert len(rows) == 2, f"expected exactly two rows of chips, got tops {rows}"


def test_guard_language_chip_still_switches(h, mini):
    me = h.broker(9202)
    lid = h.listing(me, "Post2")
    m = mini(me)
    m.open("/listings/%s/post" % lid)
    m.settle(700)
    m.page.click('%s [data-lang="en"]' % V)
    m.settle(400)
    assert m.page.get_attribute('%s [data-lang="en"]' % V, "aria-selected") == "true"
    assert m.page.get_attribute('%s [data-lang="vi"]' % V, "aria-selected") == "false"


# ------------------------------------------------ 2. "Chua co +" opens the right field; margins
def test_detail_has_no_unknown_wording_and_empty_rows_offer_a_plus(h, mini):
    me = h.broker(9203)
    m = mini(me)
    m.open("/listings/%s" % thin_apartment(me))
    m.settle(900)
    d = m.page.evaluate("""() => { const v = document.querySelector('.view:not([hidden])');
      const unknown = [...v.querySelectorAll('*')].filter(e => e.children.length === 0 && /Không xác định/.test(e.textContent)).length;
      const empties = [...v.querySelectorAll('[data-field], .tn-description')].filter(e => /Chưa có/.test(e.textContent)).map(e => ({ f: e.getAttribute('data-field') || 'description', plus: /\\+/.test(e.textContent), tag: e.tagName }));
      return { unknown, empties }; }""")
    assert d["unknown"] == 0, f"{d['unknown']} places still say 'Không xác định'"
    assert len(d["empties"]) >= 8, f"expected the empty rows to read 'Chưa có', got {d['empties']}"
    assert all(e["plus"] for e in d["empties"]), f"an empty row has no plus sign: {d['empties']}"
    fields = {e["f"] for e in d["empties"]}
    assert {"description", "price_vnd", "management_fee"} <= fields, fields


def test_each_empty_row_opens_the_edit_form_on_its_own_field(h, mini):
    me = h.broker(9204)
    lid = thin_apartment(me)
    m = mini(me)
    m.open("/listings/%s" % lid)
    m.settle(900)
    fields = m.page.evaluate("""() => [...document.querySelectorAll('.view:not([hidden]) [data-field], .view:not([hidden]) .tn-description')]
        .filter(e => /Chưa có/.test(e.textContent)).map(e => e.getAttribute('data-field') || 'description')""")
    assert len(fields) >= 8, fields
    bad = []
    for f in dict.fromkeys(fields):
        m.open("/listings/%s" % lid)
        m.settle(700)
        sel = ".view:not([hidden]) .tn-description" if f == "description" else '.view:not([hidden]) .tn-row[data-field="%s"]' % f
        m.page.click(sel)
        m.settle(900)
        url = m.page.url
        row_ok = m.page.evaluate("""(f) => { const r = document.querySelector('.view:not([hidden]) [data-row="' + f + '"]');
            if (!r) return false; const b = r.getBoundingClientRect(); return b.bottom > 0 && b.top < window.innerHeight; }""", f)
        if "/edit" not in url or ("field=" + f) not in url or not row_ok:
            bad.append((f, url.split("/v2")[-1], row_ok))
    assert not bad, f"empty rows that do not open their own field: {bad}"


@pytest.mark.parametrize("s", SCHEMES)
def test_map_hint_and_description_text_sit_14px_inside_the_card_edge(h, mini, s):
    me = h.broker(9205)
    m = mini(me)
    m.open("/listings/%s" % thin_apartment(me, apartment=False))
    m.settle(900)
    scheme(m, s)
    d = m.page.evaluate("""() => { const v = document.querySelector('.view:not([hidden])');
      const hint = v.querySelector('.tn-map-hint'); const desc = v.querySelector('.tn-description');
      if (!hint || !desc) return null;
      const rows = [...v.querySelectorAll('.tn-rows')].filter(r => r.compareDocumentPosition(hint) & Node.DOCUMENT_POSITION_FOLLOWING).pop();
      const range = document.createRange(); range.selectNodeContents(hint);
      const hl = range.getBoundingClientRect().left; const dr = document.createRange(); dr.selectNodeContents(desc.querySelector('[data-desc]'));
      return { hint: hl - rows.getBoundingClientRect().left, desc: dr.getBoundingClientRect().left - desc.getBoundingClientRect().left,
               fs: [getComputedStyle(hint).fontSize, getComputedStyle(desc).fontSize] }; }""")
    assert d is not None, "map hint or description missing (setup)"
    assert abs(d["hint"] - 14) <= 1, f"map hint text is {d['hint']} px from the edge of its rows, wanted 14"
    assert abs(d["desc"] - 14) <= 1, f"description text is {d['desc']} px from the card edge, wanted 14"


def test_guard_filled_row_keeps_its_value_and_has_no_plus(h, mini):
    me = h.broker(9206)
    m = mini(me)
    m.open("/listings/%s" % h.listing(me, "Full"))
    m.settle(900)
    t = m.page.evaluate("""() => { const e = document.querySelector('.view:not([hidden]) .tn-row[data-field="price_vnd"]'); return e ? e.textContent : null; }""")
    assert t and "Chưa có" not in t and "9" in t, t


# ------------------------------------------------ 3. /send/clients without ids
def test_send_clients_without_ids_says_no_listing_chosen_and_offers_the_list(h, mini):
    m = mini(h.broker(9207))
    m.open("/send/clients")
    m.settle(1200)
    assert m.page.url.split("?")[0].rstrip("/").endswith("/send/clients"), f"the page was pushed away: {m.page.url}"
    txt = m.page.inner_text(VIEW)
    assert "Chưa chọn căn nào" in txt, txt[:200]
    m.page.click('%s [data-go="/listings"]' % V)
    m.settle(600)
    assert m.page.url.split("?")[0].rstrip("/").endswith("/listings"), m.page.url


def test_guard_send_clients_with_ids_still_lists_clients(h, mini):
    me = h.broker(9208)
    lid = h.listing(me, "Snd")
    h.client(me, name="Lan")
    m = mini(me)
    m.open("/send/clients?ids=%s" % lid)
    m.settle(900)
    assert "Gửi không chọn khách" in m.page.inner_text(VIEW)


# ------------------------------------------------ 4. duplicate share cards
def test_shares_with_the_same_title_tell_apart_by_time_and_listing_count(h, mini):
    me = h.broker(9209)
    cid = h.client(me, name="Khách Thử 02")
    a, b, c = h.listing(me, "Sa"), h.listing(me, "Sb"), h.listing(me, "Sc")
    assert h.web_send(me, cid, [a], lang="vi", template="greet")[0] == 200
    assert h.web_send(me, cid, [b, c], lang="vi", template="greet")[0] == 200
    m = mini(me)
    m.open("/shares")
    m.settle(900)
    cards = m.page.evaluate("""() => [...document.querySelectorAll('.view:not([hidden]) .tn-sh')]
        .map(e => [e.querySelector('.tn-sh__t b').textContent.trim(), e.querySelector('.tn-sh__t .tn-hint').textContent.trim()])""")
    assert len(cards) == 2 and cards[0][0] == cards[1][0], cards
    subs = [s for _, s in cards]
    assert subs[0] != subs[1], f"two cards, same title, same second line: {subs}"
    assert all(re.search(r"\d{1,2}:\d{2}", s) for s in subs), f"second line has no time: {subs}"
    counts = sorted(re.findall(r"(\d+) căn", s)[0] for s in subs if re.search(r"(\d+) căn", s))
    assert counts == ["1", "2"], f"second line must say how many listings: {subs}"
    assert all("Khách Thử 02" not in s for s in subs), f"second line repeats the client name already in the title: {subs}"


def test_guard_single_share_keeps_its_created_date(h, mini):
    me = h.broker(9210)
    cid = h.client(me, name="Khách Riêng")
    assert h.web_send(me, cid, [h.listing(me, "Sd")], lang="vi", template="greet")[0] == 200
    m = mini(me)
    m.open("/shares")
    m.settle(900)
    sub = m.page.inner_text(VIEW + " .tn-sh .tn-sh__t .tn-hint")
    assert "tạo" in sub, sub


# ------------------------------------------------ 5. template page sentences start with a capital
def test_template_page_sentences_start_with_a_capital(h, mini):
    m = mini(h.broker(9211))
    m.open("/tools/templates")
    m.settle(900)
    lines = [ln.strip() for ln in m.page.inner_text(VIEW).splitlines() if ln.strip()]
    bad = []
    for ln in lines:
        if "." not in ln and "?" not in ln and "!" not in ln:
            continue
        for sent in re.split(r"(?<=[.!?])\s+", ln):
            first = sent[:1]
            if first.isalpha() and first != first.upper():
                bad.append(sent[:50])
    assert not bad, f"sentences that start in lower case: {bad}"


def test_guard_client_templates_keep_blanks_and_forms_of_address(h, mini):
    m = mini(h.broker(9212))
    m.open("/tools/templates")
    m.settle(900)
    txt = m.page.inner_text(VIEW)
    assert "[số phòng]" in txt and "anh/chị" in txt and "Em là" in txt, txt[:300]


# ------------------------------------------------ 6. donut label and notification names
@pytest.mark.parametrize("s", SCHEMES)
def test_donut_texts_stay_inside_the_ring_hole(h, mini, s):
    m = mini(h.broker(9213))
    m.open("/profile/notifications")
    m.settle(900)
    scheme(m, s)
    d = m.page.evaluate("""() => { const svg = [...document.querySelectorAll('.view:not([hidden]) svg')].find(s => s.querySelector('.tn-arc')); if (!svg) return null; const b = svg.getBoundingClientRect();
      const arcs = [...svg.querySelectorAll('.tn-arc')]; if (!arcs.length) return null;
      const a = arcs[0]; const r = parseFloat(a.getAttribute('r')), sw = parseFloat(getComputedStyle(a).strokeWidth);
      const k = b.width / 88; const cx = b.left + 44 * k, cy = b.top + 44 * k;
      const worst = [...svg.querySelectorAll('text')].map(t => { const q = t.getBoundingClientRect();
         const far = Math.max(...[[q.left, q.top], [q.right, q.top], [q.left, q.bottom], [q.right, q.bottom]].map(p => Math.hypot(p[0] - cx, p[1] - cy)));
         return [t.textContent, far / k]; });
      return { inner: r - sw / 2, worst, text: svg.textContent }; }""")
    assert d is not None, "no ring drawn (setup)"
    assert "8/8" in d["text"], d   # 8 muc tu 51060bb4 (PILOTBUG: notify_pilot, Khanh duyet)
    over = [(t, round(f, 1)) for t, f in d["worst"] if f > d["inner"] - 1]
    assert not over, f"text reaches the ring (inner radius {d['inner']}): {over}"


def test_notification_names_are_plain_words(h, mini):
    m = mini(h.broker(9214))
    m.open("/profile/notifications")
    m.settle(900)
    txt = m.page.inner_text(VIEW)
    labels = m.page.evaluate("""() => [...document.querySelectorAll('.view:not([hidden]) .switch')].map(s => s.getAttribute('aria-label'))""")
    assert len(labels) == 8 and len(set(labels)) == 8, labels   # + notify_pilot (51060bb4)
    assert "Lead phù hợp" not in txt and "Lượt dùng thử" not in txt, f"jargon still on screen: {labels}"


def test_empty_xbroker_page_does_not_point_at_the_old_notification_name(h, mini):
    m = mini(h.broker(9215))
    m.open("/xbroker")
    m.settle(900)
    txt = m.page.inner_text(VIEW)
    assert "Chưa có yêu cầu nào" in txt, txt[:200]
    assert "Lead phù hợp" not in txt, txt


def test_guard_switch_still_toggles(h, mini):
    m = mini(h.broker(9216))
    m.open("/profile/notifications")
    m.settle(900)
    sw = m.page.locator(V + " .switch").first
    before = sw.get_attribute("aria-checked")
    sw.click()
    m.settle(500)
    assert sw.get_attribute("aria-checked") != before


# ------------------------------------------------ 7. avatar letter
AV = """() => { const f = n => { const t = document.createElement('div'); t.innerHTML = TrueNestUI.avatar(n); return t.textContent; };
   return { a: f('Khách Thử 02'), b: f('Anh 2'), c: f('Nguyễn Văn 3'), d: f('Thu Hà'), e: f('Lan'), g: f('Phòng 101 B'), h: f('2BR'), n: f('12') }; }"""


def test_avatar_skips_words_that_are_only_digits(h, mini):
    m = mini(h.broker(9217))
    m.open("/dashboard")
    m.settle(600)
    r = m.page.evaluate(AV)
    assert (r["a"], r["b"], r["c"]) == ("T", "A", "V"), r
    assert len(r["n"]) == 1, r


def test_guard_avatar_keeps_last_word_rule(h, mini):
    m = mini(h.broker(9218))
    m.open("/dashboard")
    m.settle(600)
    r = m.page.evaluate(AV)
    assert (r["d"], r["e"], r["g"], r["h"]) == ("H", "L", "B", "2"), r


# ------------------------------------------------ 8. stat tiles all start at the same height
@pytest.mark.parametrize("s", SCHEMES)
@pytest.mark.parametrize("path", ["/dashboard", "/shares"])
def test_first_stat_tile_is_not_taller_than_the_others(h, mini, s, path):
    me = h.broker(9219)
    cid = h.client(me, name="Khách Tile")
    assert h.web_send(me, cid, [h.listing(me, "Tl")], lang="vi", template="greet")[0] == 200
    m = mini(me)
    m.open(path)
    m.settle(900)
    scheme(m, s)
    t = m.page.evaluate("""() => [...document.querySelectorAll('.view:not([hidden]) .tn-tiles > *')].map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.top), Math.round(b.height)]; })""")
    assert len(t) == 3, t
    assert len({x[0] for x in t}) == 1 and len({x[1] for x in t}) == 1, f"tiles differ in top/height: {t}"
    gap = m.page.evaluate("""() => { const g = document.querySelector('.view:not([hidden]) .tn-tiles'); const n = g.nextElementSibling;
        return n ? n.getBoundingClientRect().top - g.getBoundingClientRect().bottom : null; }""")
    assert gap is None or gap >= 8, f"the block under the tiles lost its spacing: {gap}"
