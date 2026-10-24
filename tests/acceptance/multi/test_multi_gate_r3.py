"""MULTI gate round 3: NEW tests for product bugs the gate reproduced (G1).

ACCEPTANCE FILE (R21): Codex must not edit this file; the gate removes a
marker once the test passes. Each test was shown red by an AssertionError on
the merged tree (main 956a648 plus the round 3 hand-in).
R3N1  Mẫu ngắn and Mẫu nhắc xem nhà in en, ko, zh, ru put the Vietnamese
      pronoun (chị, Anh/chị) into the foreign text ("I am sending chị 2 properties").
R3N2  A send without a client in en, ko, zh, ru now greets "Hi anh/chị!";
      SENDLINK sent "Hi! I found ..." (spec O6: the nameless greeting is unchanged).
R3N3  One listing in English reads "1 properties" (SENDLINK: "1 property").
R3N4  The preview template labels are the raw template bodies with slots,
      not Mẫu chào, Mẫu ngắn, Mẫu nhắc xem nhà (round 1 item 6).
R3N5  An edited text without {link} goes out without the link line (spec O3).
R3N6  An empty edited text is accepted: empty message, a page and a recorded send.
R3N7  A fresh review (no session token) gets the dead-page notice only because an
      older page for the same client and set expired; nothing was replaced (B7).
R3N8  Bot: picking a template after a ticked listing was dropped shows the
      refusal text; a language change reopens the picker (round 1 item 12c).
R3N9  Bot: a template tap with no compose session says the client is gone
      ("Khách này không còn nữa.") instead of the session-expired text of s2c_lang.
R3N10 Mini app: a double tap on Gửi không chọn khách makes two pages.
R3N11 Mini app: when the review preview failed (network), Gửi cho khách is still
      enabled and sends an empty message.
R3N12 Mini app: the client-first picker main button must read Xem lại (n) (B5).
"""
import re

import pytest

from mt_harness import Harness, Mini

GONE_CLIENT = "Khách này không còn nữa."          # db/client_rules.py client-not-found sentence (probe r3)
SESSION_EXPIRED = "Phiên gửi tin hết hạn"          # feat_sendclient.py s2c_lang, no session (line 375 on the hand-in)
LABELS = {"greet": "Mẫu chào", "short": "Mẫu ngắn", "viewing": "Mẫu nhắc xem nhà"}   # spec O3 / O6


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason="MULTI gate r3: " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    made = []

    def make(broker, **kw):
        m = Mini(h, broker, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def _setup(h, uid, n=3, pronoun="chị"):
    me = h.broker(uid, pronoun=pronoun)
    ids = h.listings(me, n, "GQ")
    cid = h.client(me)
    return me, ids, cid


def _preview(h, me, ids, cid, lang, key):
    body = {"listing_ids": ids, "lang": lang, "template": key}
    if cid:
        body["client_id"] = cid
    s, out = h.web("POST", "/api/send/preview", body, me)
    assert s == 200, f"preview {key}/{lang}: {s} {out}"
    return out


@pytest.mark.parametrize("key", ["short", "viewing"])
@pytest.mark.parametrize("lang", ["en", "ko", "zh", "ru"])
def test_foreign_templates_have_no_vietnamese_pronoun(h, key, lang):
    me, ids, cid = _setup(h, 7951)
    text = _preview(h, me, ids[:2], cid, lang, key)["text"]
    # Latin-letter boundaries only, so "Chị想看" in Chinese is caught too
    hits = re.findall(r"(?i)(?<![A-Za-zÀ-ỹ/])(anh/chị|anh|chị)(?![A-Za-zÀ-ỹ/])", text)
    # spec O6: other languages are translated from the approved Vietnamese
    assert not hits, f"[{key}/{lang}] Vietnamese pronoun in a {lang} message: {hits} in {text!r}"


@pytest.mark.parametrize("lang,head", [("en", "Hi! "), ("ko", "안녕하세요! "), ("zh", "您好！"),
                                        ("ru", "Здравствуйте! ")])
def test_send_without_client_keeps_the_nameless_greeting(h, lang, head):
    me, ids, _cid = _setup(h, 7961)
    s, body = h.web_send(me, None, ids[:2], lang)
    assert s == 200, body
    first = (body.get("message") or "").splitlines()[0]
    # db/send_message.py build_client_message on main 956a648 (SENDLINK): nameless head per language
    assert first.startswith(head), f"[{lang}] nameless greeting changed: {first!r}"


@pytest.mark.parametrize("key", ["greet", "short", "viewing"])
def test_one_listing_reads_singular_in_english(h, key):
    me, ids, cid = _setup(h, 7971)
    text = _preview(h, me, ids[:1], cid, "en", key)["text"]
    assert "1 properties" not in text, f"[{key}] {text.splitlines()[0]!r}"


def test_preview_template_labels_are_the_approved_names(h):
    me, ids, cid = _setup(h, 7981)
    out = _preview(h, me, ids[:2], cid, "vi", "greet")
    got = {t.get("key"): t.get("label") for t in out.get("templates") or []}
    assert got == LABELS, f"template labels: {got}"


def test_edited_text_without_link_gets_the_link_line(h):
    me, ids, cid = _setup(h, 7991)
    s, body = h.web_send(me, cid, ids[:2], "vi", text="Chào Lan, em gửi chị 2 căn nhé")
    assert s == 200, body
    toks = h.tokens(body.get("message"))
    # spec O3: if the broker deleted {link}, the link line is added at the end
    assert toks and toks[0] == body.get("token"), f"no link line added: {body.get('message')!r}"


def test_empty_edited_text_is_refused_and_nothing_is_created(h):
    me, ids, cid = _setup(h, 8001)
    s, body = h.web_send(me, cid, ids[:2], "vi", text="")
    assert s == 400, f"empty text must be refused: {s} {body}"
    assert not h.pages(me) and not h.sent_ids(cid), "a refused send created a page or a record"


def test_fresh_review_gets_no_dead_page_notice(h):
    me, ids, cid = _setup(h, 8011)
    s, first = h.web_send(me, cid, ids[:2], "vi")
    assert s == 200, first
    h.move_clock(31 * 86400)          # the first page expires (db/share.py SHARE_TTL_DAYS 30)
    s, fresh = h.web_send(me, cid, ids[:2], "vi")      # new review: no session_token
    assert s == 200, fresh
    assert not fresh.get("notice"), f"fresh review replaced nothing but got notice {fresh.get('notice')!r}"


def test_bot_template_after_dropped_listing_reopens_the_picker(h):
    me, ids, cid = _setup(h, 8021)
    h.compose(me, cid, ids[:2], "vi")
    h.tap(me, "send2client:tplmenu")
    h.set_status(ids[1], "rented")      # dropped since picking (not sendable any more)
    since = h.tap(me, "send2client:tpl:short")
    texts = [t for t in h.texts(me, since) if t]
    # same shared path as feat_sendclient.s2c_lang: the picker reopens with the rest (1/4)
    assert any("1/4" in t for t in texts), f"picker not reopened after the template tap: {texts}"


@pytest.mark.parametrize("data", ["send2client:tpl:short", "send2client:tplmenu"])
def test_bot_template_tap_without_session_says_expired(h, data):
    me, _ids, _cid = _setup(h, 8031)
    since = h.tap(me, data)
    texts = [t for t in h.texts(me, since) if t]
    assert texts and GONE_CLIENT not in texts[-1], f"wrong reason for a lost session: {texts}"
    assert SESSION_EXPIRED in texts[-1], f"expected the s2c_lang session-expired text: {texts}"


def test_no_client_row_double_tap_makes_one_page(h, mini):
    me, ids, _cid = _setup(h, 8041)
    m = mini(me)
    m.open("/listings")
    m.board_select([ids[0]])
    m.press_main("board: Tiếp", expect=r"^Tiếp")
    m.wait("[data-client-none]", "choose-client: no-client row")
    m.page.evaluate("() => { const b = document.querySelector('.view:not([hidden]) [data-client-none]');"
                    " b.click(); b.click(); }")
    m.settle(800)
    assert len(h.pages(me)) == 1, f"double tap on Gửi không chọn khách made {len(h.pages(me))} pages"


def test_send_disabled_when_preview_failed(h, mini):
    me, ids, cid = _setup(h, 8051)

    def hook(route):
        if route.request.url.split("?")[0].endswith("/api/send/preview"):
            route.abort()
            return True
        return False
    m = mini(me, route_hook=hook)
    m.open("/listings")
    m.board_select(ids[:2])
    m.press_main("board: Tiếp", expect=r"^Tiếp")
    m.tap(f'[data-client="{cid}"]', "choose-client: client row")
    m.settle(500)
    mb = m.main_button()
    if mb and not mb["disabled"]:
        m.tap(".actionbar__btn--main", "review: Gửi cho khách")
        m.settle(500)
    assert not h.pages(me) and not h.sent_ids(cid), \
        f"a send went out from a review with no message (main button {mb})"


def test_client_first_picker_main_button_reads_xem_lai(h, mini):
    me, ids, cid = _setup(h, 8061)
    m = mini(me)
    m.open(f"/clients/{cid}/matches")
    m.wait("[data-pick]", "picker cards")
    m.tap(f'[data-pick="{ids[0]}"]', "picker: pick")
    mb = m.main_button()
    assert mb and re.match(r"^Xem lại \(1\)$", mb["text"]), f"picker main button: {mb}"
