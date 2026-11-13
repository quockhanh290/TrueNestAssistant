"""UIPOLISH5 acceptance, parts F (review step /send/review) and G (missing chip on the list card).

Written by Claude Sonnet; rule R21: Codex must not edit it. Spec: .coord/uipolish5/_task_uipolish5.md, F, G and
"Spec gaps closed". Same real path as test_uipolish5.py (headless Chromium 390x844, real server, temp DB, real
send functions). Meaning, not whole sentences (G10): the owner-decided chip words ("+ giá" ...) and the native
language names are the only exact texts, because the owner fixed them.

Guard tests (green on main on purpose, they must stay green): test_hand_typed_link_placeholder_still_replaced_in_place,
test_final_message_never_exceeds_1000_characters (x2), test_two_listings_sent_message_has_link_and_compare_line (x5, a
box that still holds the placeholders already works), test_link_labels_come_from_the_template_table_of_the_send_language (x5),
test_single_line_text_gets_the_link_after_it, test_review_without_address_shows_reminder_instead_of_hint,
test_card_without_missing_fields_has_no_chip, test_card_title_tap_opens_detail,
test_tap_on_free_space_of_the_info_area_opens_detail, test_card_has_no_button_inside_a_link.

RESULT ON main 8802f90: 52 tests = 33 red + 19 green (the guards above). Every red was read: the reason is the missing
behaviour (links still in the preview, bare label with no address, own link blocks the share link, no text_limit,
preview block and unstyled box present, mark still on the photo, no chips), not a setup error.
"""
import os
import pathlib
import re
import sys
import tempfile
from urllib.parse import quote

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="uipolish5fg_"), "t.db"))

import pytest  # noqa: E402


def _find_root():
    here = pathlib.Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "bot.py").exists() and (parent / "locations.py").exists():
            return parent
    raise RuntimeError("repo root not found")


ROOT = _find_root()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(ROOT / "webapp"))

import db  # noqa: E402
import api  # noqa: E402
from db import send_rules, send_message  # noqa: E402
from mt_harness import Harness, Mini, VIEW, HTTPS_BASE  # noqa: E402

pytest.importorskip("playwright.sync_api")

LANGS = ("vi", "en", "ko", "zh", "ru")
NATIVE = {"vi": "Tiếng Việt", "en": "English", "ko": "한국어", "zh": "中文", "ru": "Русский"}
TOKEN = "tok5fg"
ROOT_URL = HTTPS_BASE + "/s/" + TOKEN


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker):
        m = Mini(h, broker)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def load(m, path, ready):
    m.open(path)
    try:
        m.page.wait_for_selector(VIEW + " " + ready, state="visible", timeout=6000)
    except Exception as exc:  # noqa: BLE001
        raise AssertionError(f"{path}: {ready!r} never appeared (path now {m.path()})") from exc
    m.settle(300)


# ------------------------------------------------------------------ F server
def _setup(h, uid, n):
    me = h.broker(uid)
    lids = h.listings(me, n)
    cid = h.client(me, "Lan")
    return me, cid, lids


def _rows(lids):
    return [db.get_listing(x) for x in lids]


def _nonempty(text):
    return [ln for ln in text.splitlines() if ln.strip()]


def _labelled(text):
    return [ln for ln in text.splitlines() if ln.lstrip().startswith(("🔗", "📊"))]


def _preview(me, cid, lids, lang, template):
    r = send_rules.preview_send(me, lids, cid, lang=lang, template=template)
    assert r["ok"], r
    return r


def _build(cid, lids, lang, text, base=HTTPS_BASE, template="greet"):
    return send_message.build_client_message(db.get_client(cid), _rows(lids), "chị", lang,
                                             base_url=base, token=TOKEN if base else None,
                                             template=template, text=text)


@pytest.mark.parametrize("n", [1, 2])
@pytest.mark.parametrize("template", list(send_message.TEMPLATE_KEYS))
def test_preview_text_has_no_links_labels_or_double_gaps(h, n, template):
    me, cid, lids = _setup(h, 8601 + n, n)
    for lang in LANGS:
        t = _preview(me, cid, lids, lang, template)["text"]
        assert "{link}" not in t and "{compare_link}" not in t, (lang, t)
        assert "http" not in t, (lang, t)
        assert not _labelled(t), f"{lang}: link label line left in the box: {t!r}"
        assert "\n\n\n" not in t, f"{lang}/{template}: double blank gap where the links were: {t!r}"


@pytest.mark.parametrize("lang", LANGS)
def test_one_listing_sent_message_has_link_before_last_line_and_no_compare(h, lang):
    me, cid, lids = _setup(h, 8610, 1)
    text = _preview(me, cid, lids, lang, "greet")["text"]
    msg = _build(cid, lids, lang, text)
    lines = _nonempty(msg)
    hits = [i for i, ln in enumerate(lines) if ROOT_URL in ln]
    assert len(hits) == 1, f"{lang}: share link must appear exactly once: {msg!r}"
    assert hits[0] == len(lines) - 2, f"{lang}: link line must sit just before the last line: {lines}"
    assert lines[-1] == _nonempty(text)[-1], "the closing line must stay last"
    assert "#so-sanh" not in msg, f"{lang}: one listing must not get a compare line: {msg!r}"


@pytest.mark.parametrize("lang", LANGS)
def test_two_listings_sent_message_has_link_and_compare_line(h, lang):
    me, cid, lids = _setup(h, 8611, 2)
    text = _preview(me, cid, lids, lang, "greet")["text"]
    msg = _build(cid, lids, lang, text)
    lines = _nonempty(msg)
    i_link = [i for i, ln in enumerate(lines) if ROOT_URL in ln and "#so-sanh" not in ln]
    i_cmp = [i for i, ln in enumerate(lines) if "#so-sanh" in ln]
    assert len(i_link) == 1 and len(i_cmp) == 1, f"{lang}: expected one link line and one compare line: {lines}"
    assert i_link[0] < i_cmp[0] < len(lines) - 1, f"{lang}: both must sit before the closing line: {lines}"
    assert "\n\n\n" not in msg


@pytest.mark.parametrize("lang", LANGS)
def test_link_labels_come_from_the_template_table_of_the_send_language(h, lang):
    me, cid, lids = _setup(h, 8612, 2)
    ref = send_message.fill_template("greet", lang, db.get_client(cid), _rows(lids), "chị",
                                     {"url": "SENT_URL_X", "compare_url": "SENT_CMP_X"})
    want_link = next(ln for ln in ref.splitlines() if "SENT_URL_X" in ln).replace("SENT_URL_X", "")
    want_cmp = next(ln for ln in ref.splitlines() if "SENT_CMP_X" in ln).replace("SENT_CMP_X", "")
    msg = _build(cid, lids, lang, _preview(me, cid, lids, lang, "greet")["text"])
    assert want_link + ROOT_URL in msg.splitlines(), f"{lang}: expected label line {want_link!r}: {msg!r}"
    assert want_cmp + ROOT_URL + "#so-sanh" in msg.splitlines(), f"{lang}: expected compare label {want_cmp!r}: {msg!r}"
    if lang == "vi":
        assert "Photos and details" not in msg and "Compare" not in msg, "English label inside a Vietnamese message"


def test_single_line_text_gets_the_link_after_it(h):
    me, cid, lids = _setup(h, 8613, 1)
    lines = _nonempty(_build(cid, lids, "vi", "Em gửi chị căn này nhé"))
    assert len(lines) == 2 and lines[0] == "Em gửi chị căn này nhé" and ROOT_URL in lines[1], lines


@pytest.mark.parametrize("n", [1, 2])
def test_no_public_address_adds_no_bare_label(h, n):
    me, cid, lids = _setup(h, 8614 + n, n)
    h.set_base("")
    text = _preview(me, cid, lids, "vi", "greet")["text"]
    msg = _build(cid, lids, "vi", text, base=None)
    assert not _labelled(msg), f"label with no link: {msg!r}"
    assert "{link}" not in msg and "{compare_link}" not in msg
    assert "\n\n\n" not in msg


def test_typed_placeholder_without_address_leaves_no_bare_label_line(h):
    me, cid, lids = _setup(h, 8616, 2)
    text = "Chào chị\n🔗 Xem ảnh và chi tiết: {link}\n📊 So sánh 2 căn: {compare_link}\nCảm ơn chị"
    msg = _build(cid, lids, "vi", text, base=None)
    assert not _labelled(msg), f"bare label line kept: {msg!r}"
    assert "Chào chị" in msg and "Cảm ơn chị" in msg


def test_brokers_own_link_does_not_stop_the_share_link(h):
    me, cid, lids = _setup(h, 8617, 1)
    msg = _build(cid, lids, "vi", "Chào chị\nXem thêm tại https://zalo.me/broker123\nCảm ơn chị")
    assert ROOT_URL in msg, f"share link missing because of the broker's own link: {msg!r}"
    assert "https://zalo.me/broker123" in msg


def test_hand_typed_link_placeholder_still_replaced_in_place(h):
    """Guard: a placeholder typed by hand is replaced where it stands and is not added a second time."""
    me, cid, lids = _setup(h, 8618, 1)
    msg = _build(cid, lids, "vi", "Chào chị\nXem: {link}\nCảm ơn chị")
    assert msg == f"Chào chị\nXem: {ROOT_URL}\nCảm ơn chị", msg


def test_preview_returns_text_limit_that_leaves_room_for_links(h):
    me, cid, lids = _setup(h, 8619, 2)
    r = _preview(me, cid, lids, "vi", "greet")
    assert isinstance(r.get("text_limit"), int), "preview must return text_limit"
    assert 0 < r["text_limit"] < r["max_chars"] == 1000, r["text_limit"]


@pytest.mark.parametrize("n", [1, 2])
def test_final_message_never_exceeds_1000_characters(h, n):
    """Guard on main (the cap is met by luck there); after the change text_limit keeps it true."""
    me, cid, lids = _setup(h, 8620 + n, n)
    limit = _preview(me, cid, lids, "vi", "greet").get("text_limit") or 900
    text = ("Chào chị. " * 200)[:limit - 1] + "."
    msg = _build(cid, lids, "vi", text)
    assert len(msg) <= 1000, f"final message has {len(msg)} characters"


def test_web_send_message_follows_the_same_rules(h):
    me, cid, lids = _setup(h, 8625, 1)
    text = _preview(me, cid, lids, "vi", "greet")["text"]
    code, body = h.web_send(me, cid, lids, "vi", template="greet", text=text)
    assert code == 200, body
    lines = _nonempty(body["message"])
    assert "/s/" in lines[-2] and "#so-sanh" not in body["message"], lines


# ------------------------------------------------------------------ F page
REVIEW_JS = r"""() => {
  const v = document.querySelector('.view:not([hidden])');
  const ta = v.querySelectorAll('textarea');
  const t = ta[0];
  const cs = t ? getComputedStyle(t) : null;
  const box = (e) => { const r = e.getBoundingClientRect(); return {l: r.left, r: r.right, t: r.top, b: r.bottom, w: r.width, h: r.height}; };
  const probe = (c) => { const d = document.createElement('div'); d.style.background = c; document.body.appendChild(d); const x = getComputedStyle(d).backgroundColor; d.remove(); return x; };
  const body = v.querySelector('[data-review-body]');
  const blocks = body ? Array.from(body.children).map(box) : [];
  const counter = v.querySelector('[data-counter]');
  const lang = Array.from(v.querySelectorAll('[data-lang]')).map((e) => ({code: e.getAttribute('data-lang'), text: e.innerText.trim(),
      pressed: e.getAttribute('aria-pressed'), sw: e.scrollWidth, cw: e.clientWidth, r: e.getBoundingClientRect().right, l: e.getBoundingClientRect().left}));
  const tpl = Array.from(v.querySelectorAll('[data-template]')).map((e) => ({key: e.getAttribute('data-template'), pressed: e.getAttribute('aria-pressed'),
      selected: e.getAttribute('aria-selected'), current: e.getAttribute('aria-current')}));
  return {nTa: ta.length, preview: v.querySelectorAll('[data-preview], .tn-review-preview').length, value: t ? t.value : null,
    maxlength: t ? t.getAttribute('maxlength') : null,
    taBox: t ? box(t) : null, sh: t ? t.scrollHeight : 0, ch: t ? t.clientHeight : 0,
    font: cs ? cs.fontFamily : '', bg: cs ? cs.backgroundColor : '',
    tokens: [probe('var(--c-surface)'), probe('var(--c-bg)'), probe('var(--c-card)')],
    frParent: t ? !!t.closest('.tn-fr') : false, frBg: t && t.closest('.tn-fr') ? getComputedStyle(t.closest('.tn-fr')).backgroundColor : '',
    blocks: blocks, lang: lang, tpl: tpl,
    counter: counter ? {cls: counter.className, box: box(counter)} : null,
    result: (v.querySelector('[data-result]') || {}).className || null,
    remove: Array.from(v.querySelectorAll('[data-remove]')).map((e) => e.className),
    text: v.innerText};
}"""


def _review(h, mini, uid, n=2, base=True):
    me, cid, lids = _setup(h, uid, n)
    if not base:
        h.set_base("")
    m = mini(me)
    load(m, "/send/review?ids=" + quote(",".join(lids), safe=",") + "&client=" + quote(cid, safe=""), "textarea")
    return m, me, cid, lids


def test_review_has_one_box_and_no_preview_block(h, mini):
    m, *_ = _review(h, mini, 8630)
    d = m.page.evaluate(REVIEW_JS)
    assert d["nTa"] == 1, f"{d['nTa']} text boxes"
    assert d["preview"] == 0, "the duplicate preview block is still there"


def test_review_box_holds_words_only(h, mini):
    m, *_ = _review(h, mini, 8631)
    d = m.page.evaluate(REVIEW_JS)
    assert "http" not in d["value"] and "{link}" not in d["value"] and "{compare_link}" not in d["value"], d["value"]


def test_review_box_is_full_width_grows_and_has_no_inner_scroll(h, mini):
    m, *_ = _review(h, mini, 8632)
    d = m.page.evaluate(REVIEW_JS)
    assert d["taBox"]["w"] >= 390 * 0.8, f"box is only {d['taBox']['w']}px wide"
    assert d["taBox"]["h"] >= 150, f"box is only {d['taBox']['h']}px high"
    assert d["sh"] <= d["ch"] + 1, f"inner scrollbar: scrollHeight {d['sh']} > clientHeight {d['ch']}"
    assert d["frParent"], "box is not wrapped in the form field (.tn-fr) look"


def test_review_box_is_styled_not_browser_default(h, mini):
    m, *_ = _review(h, mini, 8633)
    d = m.page.evaluate(REVIEW_JS)
    assert "Be Vietnam" in d["font"], f"box uses the browser font: {d['font']}"
    ok = d["bg"] in d["tokens"] or d["bg"] in ("rgba(0, 0, 0, 0)", "transparent", d["frBg"])
    assert ok, f"background {d['bg']} is neither transparent nor a token colour {d['tokens']}"


def test_review_language_chips_are_native_names_whole_and_current_is_pressed(h, mini):
    m, *_ = _review(h, mini, 8634)
    d = m.page.evaluate(REVIEW_JS)
    assert [x["code"] for x in d["lang"]] == list(LANGS)
    assert [x["text"] for x in d["lang"]] == [NATIVE[c] for c in LANGS], d["lang"]
    for x in d["lang"]:
        assert x["sw"] <= x["cw"] + 1 and 0 <= x["l"] and x["r"] <= 390, f"chip cut at 390px: {x}"
    assert [x["code"] for x in d["lang"] if x["pressed"] == "true"] == ["vi"]
    assert all(x["pressed"] in ("true", "false") for x in d["lang"])


def test_review_current_template_is_marked(h, mini):
    m, *_ = _review(h, mini, 8635)
    d = m.page.evaluate(REVIEW_JS)
    cur = [t for t in d["tpl"] if "true" in (t["pressed"], t["selected"], t["current"])]
    assert len(d["tpl"]) == 3 and len(cur) == 1 and cur[0]["key"] == "greet", d["tpl"]


def test_review_blocks_do_not_overlap_and_are_spaced(h, mini):
    m, *_ = _review(h, mini, 8636)
    d = m.page.evaluate(REVIEW_JS)
    bl = sorted([b for b in d["blocks"] if b["h"] > 0], key=lambda b: b["t"])
    assert len(bl) >= 4, bl
    for a, b in zip(bl, bl[1:]):
        assert b["t"] >= a["b"] - 1, f"blocks overlap: {a} / {b}"


def test_review_counter_hint_and_remove_button_use_design_classes(h, mini):
    m, *_ = _review(h, mini, 8637)
    d = m.page.evaluate(REVIEW_JS)
    assert "tn-hint" in d["counter"]["cls"], d["counter"]
    assert d["counter"]["box"]["r"] >= d["taBox"]["r"] - 24, "counter is not right aligned under the box"
    assert d["counter"]["box"]["t"] >= d["taBox"]["b"] - 1
    assert "tn-hint" in (d["result"] or ""), d["result"]
    assert d["remove"] and all("tn-btn--soft" in c and "tn-btn--sm" in c for c in d["remove"]), d["remove"]


def test_review_box_maxlength_is_the_server_text_limit(h, mini):
    m, me, cid, lids = _review(h, mini, 8638)
    d = m.page.evaluate(REVIEW_JS)
    code, body = h.web("POST", "/api/send/preview", {"listing_ids": lids, "client_id": cid, "lang": "vi", "template": "greet"}, me)
    assert code == 200 and body.get("text_limit"), body
    assert int(d["maxlength"]) == body["text_limit"], f"maxlength {d['maxlength']} != text_limit {body['text_limit']}"


def test_review_with_address_shows_the_auto_link_hint(h, mini):
    m, *_ = _review(h, mini, 8639)
    assert "tự gắn" in m.page.evaluate(REVIEW_JS)["text"], "no hint that the links are added on send"


def test_review_without_address_shows_reminder_instead_of_hint(h, mini):
    m, *_ = _review(h, mini, 8640, base=False)
    d = m.page.evaluate(REVIEW_JS)
    assert "tự gắn" not in d["text"], "the 'links are attached' hint is shown although there is no public address"
    assert send_rules.REMINDER_LINE in d["text"], "the reminder is not shown"


# ------------------------------------------------------------------ G list card
FULL = {"district": "Sơn Trà", "bedrooms": 2.0, "bathrooms": 2.0, "price_vnd": 9_000_000.0, "area_m2": 60.0,
        "furnishing": "full", "amenities": ["pool", "gym", "parking"], "available_from": "2026-11-01",
        "primary_phone": "0905123456"}
CHIP_TEXT = {"price_vnd": "+ giá", "bedrooms": "+ PN", "bathrooms": "+ WC", "area_m2": "+ m²",
             "amenities": "+ tiện ích", "available_from": "+ ngày trống", "photos": "+ ảnh"}
ROW_OF = {"price_vnd": ".tn-lc__price-row", "bedrooms": ".tn-specs", "bathrooms": ".tn-specs", "area_m2": ".tn-specs",
          "amenities": ".tn-tags--amenities", "available_from": ".tn-lc__fo", "photos": ".tn-lc__fo"}


def _make(uid, tag, drop=(), photos=4):
    parsed = {k: v for k, v in FULL.items() if k not in drop}
    parsed["building_name"] = tag
    return db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-{tag}-{i}" for i in range(photos)],
                             raw_text=f"Cho thue {tag}", parsed=parsed, missing_fields=[])


def server_missing(lid):
    return [x["field"] for x in api.listing_summary(db.get_listing(lid))["quality_missing"]]


CARDS_JS = r"""() => Array.from(document.querySelectorAll('.view:not([hidden]) .tn-lc')).map((c) => {
  const card = c.getBoundingClientRect(); const pad = parseFloat(getComputedStyle(c).paddingRight) || 0;
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const chips = Array.from(c.querySelectorAll('.tn-lc__gap')).filter(vis).map((e) => {
    const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    const rowSel = ['.tn-lc__price-row', '.tn-specs', '.tn-tags--amenities', '.tn-lc__fo'].find((s) => e.closest(s));
    e.scrollIntoView({block: 'center'}); const q = e.getBoundingClientRect(); const hit = [[0, -15], [0, 15], [0, 0]].every(([dx, dy]) => { const t = document.elementFromPoint(q.left + q.width / 2 + dx, q.top + q.height / 2 + dy); return t && e.contains(t); });
    return {text: (e.innerText || '').replace(/\s+/g, ' ').trim(), row: rowSel || null, fs: cs.fontSize, pfs: getComputedStyle(e.parentElement).fontSize,
      bs: cs.borderTopStyle, h: Math.round(r.height), hit32: hit, inLink: !!e.closest('a'), field: e.getAttribute('data-edit-field'),
      photoLink: e.getAttribute('data-photo-link'), aria: e.getAttribute('aria-label')};
  });
  const ph = c.querySelector('.tn-ph');
  const onPhoto = ph ? ph.querySelectorAll('[data-edit-field], [data-photo-link], .tn-lc__missing-mark').length : 0;
  const photoText = ph ? /thiếu/i.test(ph.innerText || '') : false;
  const over = Array.from(c.querySelectorAll('.tn-lc__info *, .tn-lc__fo *')).filter(vis)
    .filter((e) => e.getBoundingClientRect().right > card.right - pad + 1).map((e) => e.className || e.tagName);
  const rowsCut = Array.from(c.querySelectorAll('.tn-specs, .tn-tags--amenities, .tn-lc__price-row, .tn-lc__availability'))
    .filter((e) => e.scrollWidth > e.clientWidth + 1).map((e) => e.className);
  return {id: c.getAttribute('data-id'), chips: chips, onPhoto: onPhoto, photoText: photoText, over: over, rowsCut: rowsCut,
    badge: !!c.querySelector('.tn-lc__photo-badge'), btnInA: c.querySelectorAll('a button, a [role=button]').length,
    markClass: c.querySelectorAll('.tn-lc__missing-mark').length};
})"""


def _cards(m):
    m.wait(".tn-lc", "listing cards")
    return {c["id"]: c for c in m.page.evaluate(CARDS_JS)}


def _board(h, mini, uid, specs):
    me = h.broker(uid)
    ids = {k: _make(me, k.upper() + "TOA", **v) for k, v in specs.items()}
    m = mini(me)
    load(m, "/listings", ".tn-lc")
    return m, ids


SPECS = {"full": {}, "price": {"drop": ("price_vnd",)}, "specs3": {"drop": ("bedrooms", "bathrooms", "area_m2")},
         "bedonly": {"drop": ("bathrooms", "area_m2")}, "amen": {"drop": ("amenities",)},
         "date": {"drop": ("available_from",)}, "multi": {"drop": ("bathrooms", "area_m2", "amenities")}}


def test_no_missing_mark_on_the_photo(h, mini):
    m, ids = _board(h, mini, 8701, SPECS)
    for lid, c in _cards(m).items():
        assert c["onPhoto"] == 0 and not c["photoText"] and c["markClass"] == 0, f"missing data still drawn on the photo: {c}"


def test_each_missing_field_has_exactly_one_chip_in_its_own_row(h, mini):
    m, ids = _board(h, mini, 8702, SPECS)
    cards = _cards(m)
    for key, lid in ids.items():
        want = [f for f in server_missing(lid) if f in CHIP_TEXT and not (f == "photos" and cards[lid]["badge"])]
        got = cards[lid]["chips"]
        assert sorted(c["text"] for c in got) == sorted(CHIP_TEXT[f] for f in want), f"{key}: chips {[c['text'] for c in got]} for missing {want}"
        for f in want:
            chip = next(c for c in got if c["text"] == CHIP_TEXT[f])
            assert chip["row"] == ROW_OF[f], f"{key}: chip {chip['text']} sits in {chip['row']}, expected {ROW_OF[f]}"


def test_card_without_missing_fields_has_no_chip(h, mini):
    """Guard: a complete listing has no chip (and no mark) on main and after."""
    m, ids = _board(h, mini, 8703, {"full": {}})
    c = _cards(m)[ids["full"]]
    assert server_missing(ids["full"]) == [] and c["chips"] == [] and c["markClass"] == 0, c


def test_chip_looks_like_the_row_dashed_small_and_tappable(h, mini):
    m, ids = _board(h, mini, 8704, SPECS)
    seen = 0
    for c in _cards(m).values():
        for chip in c["chips"]:
            seen += 1
            assert chip["fs"] == chip["pfs"], f"chip text size {chip['fs']} differs from its row {chip['pfs']}: {chip}"
            assert chip["bs"] == "dashed", f"chip border is {chip['bs']}: {chip}"
            assert chip["h"] <= 26, f"chip is taller than a text row: {chip}"
            assert chip["hit32"], f"chip has less than a 32 px tap area: {chip}"
    assert seen >= 8, f"too few chips to judge ({seen}); chips are not drawn yet"


def test_card_has_no_button_inside_a_link(h, mini):
    """Guard: on main the mark sits on the photo outside the link; after the change chips must not move into it."""
    m, ids = _board(h, mini, 8705, SPECS)
    for c in _cards(m).values():
        assert c["btnInA"] == 0 and not any(x["inLink"] for x in c["chips"]), f"button inside a link: {c}"


def test_card_rows_stay_inside_the_card_at_390(h, mini):
    m, ids = _board(h, mini, 8706, SPECS)
    cards = _cards(m)
    assert any(c["chips"] for c in cards.values()), "no chips drawn, nothing to measure"
    for lid, c in cards.items():
        assert not c["over"], f"{lid}: elements go past the card padding: {c['over']}"
        assert not c["rowsCut"], f"{lid}: a row overflows sideways: {c['rowsCut']}"


def _tap_chip(m, lid, text):
    pos = m.page.evaluate(r"""([id, t]) => { const c = Array.from(document.querySelectorAll('.view:not([hidden]) .tn-lc')).find((x) => x.getAttribute('data-id') === id);
      const e = Array.from(c.querySelectorAll('.tn-lc__gap')).find((x) => (x.innerText || '').replace(/\s+/g, ' ').trim() === t);
      if (!e) return null; const r = e.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; }""", [lid, text])
    assert pos, f"no chip {text!r} on the card"
    m.page.mouse.click(pos[0], pos[1])
    m.settle(600)


def _focused_row(m, field):
    m.wait(f'[data-row="{field}"]', f"form row {field}")
    return m.page.evaluate("(f) => { const r = document.querySelector('.view:not([hidden]) [data-row=\"' + f + '\"]'); return !!r && r.contains(document.activeElement); }", field)


def test_chip_tap_opens_its_own_field_not_the_first_missing_one(h, mini):
    m, ids = _board(h, mini, 8707, {"multi": SPECS["multi"]})
    lid = ids["multi"]
    assert {"bathrooms", "area_m2", "amenities"} <= set(server_missing(lid)), server_missing(lid)
    for text, field in (("+ m²", "area_m2"), ("+ WC", "bathrooms"), ("+ tiện ích", "amenities")):
        load(m, "/listings", ".tn-lc")
        _tap_chip(m, lid, text)
        assert "edit" in m.path(), f"{text}: expected the edit form, got {m.path()}"
        assert _focused_row(m, field), f"{text} must focus its own field {field}"


def test_photo_chip_keeps_the_bot_link(h, mini, monkeypatch):
    import config
    monkeypatch.setattr(config, "BOT_USERNAME", "TrueNestTestBot")
    me = h.broker(8708)
    lid = _make(me, "PHOTOTOA", photos=1)
    assert server_missing(lid)[0] == "photos"
    m = mini(me)
    load(m, "/listings", ".tn-lc")
    c = _cards(m)[lid]
    if c["badge"]:
        assert not [x for x in c["chips"] if x["text"] == "+ ảnh"], "a photo badge is shown, so no photo chip"
        return
    chip = next((x for x in c["chips"] if x["text"] == "+ ảnh"), None)
    assert chip, f"no photo chip: {c['chips']}"
    assert chip["row"] == ".tn-lc__fo" and chip["photoLink"] and not chip["field"], chip


def test_card_title_tap_opens_detail(h, mini):
    """Guard: tapping the title still opens the listing detail."""
    m, ids = _board(h, mini, 8709, {"multi": SPECS["multi"]})
    pos = m.page.evaluate(r"""(id) => { const c = Array.from(document.querySelectorAll('.view:not([hidden]) .tn-lc')).find((x) => x.getAttribute('data-id') === id);
      const r = c.querySelector('h2').getBoundingClientRect(); return [r.left + 20, r.top + r.height / 2]; }""", ids["multi"])
    m.page.mouse.click(pos[0], pos[1])
    m.settle(600)
    assert "/listings/" in m.path() and "edit" not in m.path(), m.path()


def test_tap_on_free_space_of_the_info_area_opens_detail(h, mini):
    """Stretched link: the empty right end of a row still opens the detail, not a chip."""
    m, ids = _board(h, mini, 8710, {"multi": SPECS["multi"]})
    pos = m.page.evaluate(r"""(id) => { const c = Array.from(document.querySelectorAll('.view:not([hidden]) .tn-lc')).find((x) => x.getAttribute('data-id') === id);
      const r = c.querySelector('.tn-addr, .tn-specs').getBoundingClientRect(); return [r.right - 6, r.top + r.height / 2]; }""", ids["multi"])
    m.page.mouse.click(pos[0], pos[1])
    m.settle(600)
    assert "/listings/" in m.path() and "edit" not in m.path(), m.path()
