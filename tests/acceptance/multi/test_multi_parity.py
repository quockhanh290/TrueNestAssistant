"""MULTI acceptance tests, bot = mini app (gate round 0, G1; feedback-bot-web-parity).

The same broker, client, listings, tick order and language must give the same
client message on the bot (Copy tin nhắn) and on the mini app (the text handed
to Telegram's share box and the text put on the clipboard by Sao chép nội dung),
links compared after normalising the page token. The one-line notices (dead
page replaced, no public address) must be the same sentence on both sides.
Spec items P1..P3 of _spec_multi.md.
ACCEPTANCE FILE (R21): Codex must not edit this file.
"""
import pytest

from db import share as share_db

from mt_harness import LANGS, Harness, Mini, clean_text, order_of, wait_until

pytest.importorskip("playwright.sync_api")


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason="MULTI: " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _lines_since(h, uid, since, exclude=()):
    out = []
    for t in h.texts(uid, since):
        if t in exclude:
            continue
        out.extend(clean_text(t).splitlines())
    return out


def _review(m, ids, cid):
    m.open("/listings")
    m.board_select(ids)
    m.press_main("board: Tiếp", expect=r"^Tiếp")
    m.choose_client(cid)
    m.wait("[data-review]", "review screen rows")


@pytest.mark.parametrize("lang", LANGS)
def test_web_message_equals_bot_copy(h, lang):
    me = h.broker(7401)
    ids = h.listings(me, 3, "PAR")
    tags = [f"PARTOA{i}" for i in range(3)]
    cid = h.client(me)
    order = [ids[2], ids[0], ids[1]]
    want_tags = [tags[2], tags[0], tags[1]]
    h.compose(me, cid, order, lang)
    bot_msg, _ = h.copy(me)
    assert bot_msg, "setup: the bot composed no client message"
    assert order_of(bot_msg, tags) == want_tags, f"setup: bot order {order_of(bot_msg, tags)}"
    m = Mini(h, me)
    try:
        _review(m, order, cid)
        if lang != "vi":
            m.lang(lang)
        m.tap_text("Sao chép nội dung", "Sao chép nội dung", exact=True)
        assert wait_until(lambda: m.tg()["copied"]), "Copy put nothing on the clipboard"
        m.press_main("review: Gửi cho khách", expect=r"Gửi cho khách")
        assert wait_until(lambda: m.share_texts()), "nothing handed to Telegram"
        copied = m.tg()["copied"][-1]
        shared = m.share_texts()[-1]["text"]
    finally:
        m.close()
    want = h.normalize(bot_msg)
    assert h.normalize(copied) == want, f"[{lang}] clipboard differs from the bot:\n{copied!r}\nvs\n{bot_msg!r}"
    assert h.normalize(shared) == want, f"[{lang}] share text differs from the bot:\n{shared!r}\nvs\n{bot_msg!r}"
    assert order_of(shared, tags) == want_tags, f"[{lang}] web order {order_of(shared, tags)} != tick order"


def test_dead_page_notice_same_sentence(h):
    me = h.broker(7411)
    ids = h.listings(me, 2, "DEAD")
    cid = h.client(me)
    lang_since = h.compose(me, cid, ids, "vi")
    preview = set(_lines_since(h, me, lang_since))
    first, _ = h.copy(me)
    old = h.tokens(first or "")
    assert old, "setup: the bot message has no link"
    assert share_db.cancel_share_page(old[0], me), "setup: cancel the bot page"
    since = h.tap(me, "send2client:copy")
    msgs = [t for t in h.texts(me, since) if h.tokens(t)]
    extra = sorted({l for l in _lines_since(h, me, since, exclude=msgs)
                    if l not in preview and l not in clean_text(msgs[-1] if msgs else "").splitlines()})
    assert len(extra) == 1, f"setup: one notice line expected on the bot, got {extra}"
    _, b1 = h.web_send(me, cid, ids)
    tok = b1.get("token")
    assert tok and share_db.cancel_share_page(tok, me), "setup: cancel the web page"
    _, b2 = h.web_send(me, cid, ids, session_token=tok)
    assert clean_text(b2.get("notice") or "") == extra[0], \
        f"web notice {b2.get('notice')!r} differs from the bot line {extra[0]!r}"


def test_no_address_reminder_visible(h):
    me = h.broker(7421)
    ids = h.listings(me, 2, "NOADDR")

    def bot_lines(base):
        h.set_base(base)
        cid = h.client(me)
        since = h.compose(me, cid, ids, "vi")
        h.copy(me)
        h.tap(me, "send2client:sent")
        return set(_lines_since(h, me, since))

    good = bot_lines("https://share.example.test")
    bad = bot_lines("http://localhost:8080")
    extra = sorted(bad - good)
    assert len(extra) == 1, f"setup: one reminder line expected on the bot, got {extra}"
    cid = h.client(me, "Web")
    m = Mini(h, me)
    try:
        _review(m, ids, cid)
        m.press_main("review: Gửi cho khách", expect=r"Gửi cho khách")
        assert wait_until(lambda: m.share_texts()), "the send must still go through"
        shown = m.all_text() + "\n" + (m.toast() or "")
        handed = m.share_texts()[-1]["text"] + m.share_texts()[-1]["url"]
    finally:
        m.close()
    assert extra[0] in shown, f"the bot reminder line {extra[0]!r} is not shown on the mini app"
    assert "/s/" not in handed, f"a /s/ link was handed out without a public address: {handed!r}"
