"""MULTI acceptance tests, message templates (owner decision 23/10 Q2).

Three templates (keys greet, short, viewing) on the bot and the mini app,
filled by ONE shared fill function. The wording is drafted in
docs/design/multi-send-2026-10-23.md and awaits the owner's approval, so these
tests pin structure only: three choices, the same output on bot and web for the
same input, the text is editable on the mini app, 1000 character cap.
Spec items T1..T7 of _spec_multi.md.
ACCEPTANCE FILE (R21): Codex must not edit this file.
"""
import pytest

from mt_harness import (BOT_BUTTON_LIMIT, LANGS, MAX_CHARS, TEMPLATES, Harness, Mini, buttons,
                        layout, order_of, wait_until)


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason="MULTI: " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _setup(h, uid):
    me = h.broker(uid)
    ids = h.listings(me, 3, "TPL")
    cid = h.client(me)
    return me, ids, cid


TAGS = ["TPLTOA0", "TPLTOA1", "TPLTOA2"]


def test_preview_offers_three_templates(h):
    me, ids, cid = _setup(h, 7501)
    status, body = h.web("POST", "/api/send/preview",
                         {"listing_ids": ids[:2], "client_id": cid, "lang": "vi"}, me)
    assert status == 200 and isinstance(body, dict), f"preview: {status} {body!r}"
    keys = [t.get("key") for t in body.get("templates") or []]
    assert keys == list(TEMPLATES), f"templates must be exactly {TEMPLATES}: {keys}"
    assert all((t.get("label") or "").strip() for t in body["templates"]), "every template needs a label"
    assert body.get("template") == "greet", f"default template is greet: {body.get('template')!r}"
    assert body.get("max_chars") == MAX_CHARS, f"max_chars must be {MAX_CHARS}: {body.get('max_chars')!r}"
    text = body.get("text") or ""
    assert "{link}" not in text and "{compare_link}" not in text and "http" not in text
    assert len(text) <= MAX_CHARS
    assert isinstance(body.get("text_limit"), int) and 0 < body["text_limit"] < MAX_CHARS
    assert h.share_page_count() == 0 and h.sent_ids(cid) == [], "preview must create and record nothing"


def test_bot_template_menu(h):
    me, ids, cid = _setup(h, 7511)
    since = h.compose(me, cid, ids[:2], "vi")
    composed = [m for m in h.to(me, since) if m.get("markup") is not None]
    assert composed, "setup: no composed message"
    kb = buttons(composed[-1])
    assert len(kb) <= BOT_BUTTON_LIMIT, f"composed message has {len(kb)} buttons > {BOT_BUTTON_LIMIT}"
    assert any(d == "send2client:tplmenu" for _t, d in kb), f"no template button on the composed message: {kb}"
    _msg, menu = h.bot_template_copy(me, "short")
    keys = [d.split(":")[-1] for _t, d in menu if d.startswith("send2client:tpl:")]
    assert keys == list(TEMPLATES), f"bot template menu must offer {TEMPLATES}: {menu}"
    assert len(menu) <= BOT_BUTTON_LIMIT, f"template menu has {len(menu)} buttons"


@pytest.mark.parametrize("lang", LANGS)
@pytest.mark.parametrize("key", TEMPLATES)
def test_template_bot_equals_web(h, key, lang):
    me, ids, cid = _setup(h, 7521)
    order = [ids[2], ids[0]]
    h.compose(me, cid, order, lang)
    bot_msg, _menu = h.bot_template_copy(me, key)
    assert bot_msg, f"[{key}/{lang}] the bot gave no message"
    status, body = h.web_send(me, cid, order, lang=lang, template=key)
    assert status == 200, f"[{key}/{lang}] web: {status} {body!r}"
    web_msg = body.get("message") or ""
    assert h.normalize(web_msg) == h.normalize(bot_msg), \
        f"[{key}/{lang}] web differs from bot:\n{web_msg!r}\nvs\n{bot_msg!r}"
    assert order_of(web_msg, TAGS) == ["TPLTOA2", "TPLTOA0"], f"[{key}/{lang}] tick order lost"
    assert len(h.normalize(web_msg)) <= MAX_CHARS, f"[{key}/{lang}] message over {MAX_CHARS} chars"


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_templates_differ(h, lang):
    me, ids, cid = _setup(h, 7531)
    outs = {}
    for key in TEMPLATES:
        status, body = h.web_send(me, cid, ids[:2], lang=lang, template=key)
        assert status == 200, f"[{key}] {status} {body!r}"
        outs[key] = h.normalize(body.get("message") or "")
        assert layout(outs[key])["numbers"] == [1, 2], f"[{key}] both listings must be numbered: {outs[key]!r}"
    assert len(set(outs.values())) == 3, f"[{lang}] templates must differ: {outs}"


def test_edited_text_rules(h):
    me, ids, cid = _setup(h, 7541)
    text = "Chào Lan, em gửi chị hai căn đẹp nhé: {link}\nChị xem rồi báo em ạ."
    status, body = h.web_send(me, cid, ids[:2], text=text)
    assert status == 200, f"edited send: {status} {body!r}"
    msg = body.get("message") or ""
    tok = h.tokens(msg)
    assert tok and h.normalize(msg) == text.replace("{link}", "<LINK>"), \
        f"edited text must be sent as typed with the link filled: {msg!r}"
    before = h.share_page_count()
    s2, b2 = h.web_send(me, cid, ids[:2], text="x" * (MAX_CHARS + 1) + "{link}")
    assert s2 == 400 and (b2.get("error_vi") or ""), f"over the cap must be refused with a sentence: {s2} {b2!r}"
    s3, b3 = h.web_send(me, cid, ids[:2], text="Gọi {client_phone} nhé {link}")
    assert s3 == 400 and (b3.get("error_vi") or ""), f"unknown slot must be refused: {s3} {b3!r}"
    assert h.share_page_count() == before, "refused edited sends must create no page"


def _review(m, ids, cid):
    m.open("/listings")
    m.board_select(ids)
    m.press_main("board: Tiếp", expect=r"^Tiếp")
    m.choose_client(cid)
    m.wait("[data-review]", "review screen rows")


def test_review_templates_and_edit(h):
    pytest.importorskip("playwright.sync_api")
    me, ids, cid = _setup(h, 7551)
    m = Mini(h, me)
    try:
        _review(m, ids[:2], cid)
        keys = m.page.eval_on_selector_all(".view:not([hidden]) [data-template]",
                                           "els => els.map(e => e.getAttribute('data-template'))")
        assert keys == list(TEMPLATES), f"review must offer {TEMPLATES}: {keys}"
        box = m.page.locator(".view:not([hidden]) textarea[data-message]")
        assert box.count() == 1, "one editable message box expected"
        first = box.first.input_value()
        m.tap('[data-template="short"]', "template short")
        assert box.first.input_value() != first, "picking a template must change the text"
        box.first.fill("Chào Lan, căn này hợp chị lắm {link} nhé.")
        box.first.blur()  # the bottom bar hides while a text field has focus (owner decision 30/10)
        m.press_main("Gửi cho khách", expect=r"Gửi cho khách")
        assert wait_until(lambda: m.share_texts()), "nothing handed to Telegram"
        shared = m.share_texts()[-1]["text"]
    finally:
        m.close()
    assert h.normalize(shared) == "Chào Lan, căn này hợp chị lắm <LINK> nhé.", f"edited text not sent as typed: {shared!r}"


def test_review_cap(h):
    pytest.importorskip("playwright.sync_api")
    me, ids, cid = _setup(h, 7561)
    m = Mini(h, me)
    try:
        _review(m, ids[:1], cid)
        box = m.page.locator(".view:not([hidden]) textarea[data-message]")
        assert box.count() == 1, "one editable message box expected"
        box.first.fill("y" * (MAX_CHARS + 100) + " {link}")
        kept = len(box.first.input_value())
        mb = m.main_button()
        if kept > MAX_CHARS and mb and not mb["disabled"]:
            m.tap(".actionbar__btn--main", "Gửi with too long text")
        handed = m.share_texts()
    finally:
        m.close()
    assert kept <= MAX_CHARS or not handed, f"{kept} characters went out (cap {MAX_CHARS})"
    assert all(len(h.normalize(s["text"])) <= MAX_CHARS for s in handed), "a text over the cap was handed out"
