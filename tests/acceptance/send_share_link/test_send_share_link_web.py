"""SENDLINK acceptance tests, mini app side and missing public address
(gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything here; make these pass in product code.

Web entry: POST /api/share through the real HTTP server (webapp/server.py:325),
called the way the mini app calls it (pages-more.js:104-105) plus the new
"lang" field (spec 3.3). The composed text is the "message" field (spec 3.3).

Owner answers 23/10: the public address is the running tunnel address already
configured (WEBAPP_URL / webapp_url.txt); a domain later is a configuration
change only. Only when that address is missing, localhost, 127.0.0.1 or plain
http (WEBAPP_DEV=1 included, Q5): send without a link, create no page, queue
one admin notice per Vietnam day through the outbox, and show the broker one
reminder line. Q3: no broker phone in any client message. Q8 default: a share
without a client still composes the message with the greeting without a name.
"""
import datetime as _dt
import json

import pytest

from sl_harness import (BROKER_PHONE, COMPARE_FRAGMENT, HTTPS_BASE, LANGS,
                        OWNER_PHONE, Harness, clean_lines, layout, strip_tags)


def xfail(why):
    return pytest.mark.xfail(strict=True, raises=AssertionError,
                             reason="SENDLINK: " + why)


A = 81601
ADMIN = 4242424

BAD_BASES = ("", "http://localhost:8080", "http://share.example.test",
             "https://localhost:8080", "https://127.0.0.1:8443")
# (base, WEBAPP_DEV) pairs: every bad base without the dev flag, plus the dev
# flag on with local bases (Q5 23/10: the dev flag never allows a local link).
NO_LINK_CASES = ([(b, None) for b in BAD_BASES]
                 + [("http://localhost:8080", "1"), ("https://127.0.0.1:8443", "1")])


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _message(body):
    assert isinstance(body, dict), f"not a JSON object: {body!r}"
    msg = body.get("message")
    assert isinstance(msg, str) and msg, "POST /api/share returned no composed message"
    return msg


def _bad_base(h, monkeypatch, base, dev):
    h.set_base(base)
    if dev is None:
        monkeypatch.delenv("WEBAPP_DEV", raising=False)
    else:
        monkeypatch.setenv("WEBAPP_DEV", dev)


# ---------------------------------------------------------------- web message
@pytest.mark.parametrize("n", (1, 2, 4))
@pytest.mark.parametrize("lang", LANGS)
def test_web_message_has_the_returned_link_in_the_decided_place(h, lang, n):
    assert len(LANGS) == 5
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, n)
    status, body = h.web_send(A, cid, lids, lang)
    assert status == 200, body
    msg = _message(body)
    assert body.get("url") == f"{HTTPS_BASE}/s/{body.get('token')}"
    lay = layout(msg, h.link_re())
    assert lay["numbers"] == list(range(1, n + 1))
    assert set(h.tokens(msg)) == {body["token"]}
    assert len(lay["main"]) == 1 and lay["last_block"] < lay["main"][0] < lay["closing"]
    assert (len(lay["compare"]) == 1) == (n >= 2)
    assert (COMPARE_FRAGMENT in msg) == (n >= 2)
    assert OWNER_PHONE not in msg and BROKER_PHONE not in msg
    assert h.page_lang(body["token"]) == lang


def test_web_share_without_client_composes_a_nameless_message(h):
    h.broker(A)
    lids = h.listings(A, 2)
    status, body = h.web("POST", "/api/share",
                         {"listing_ids": lids, "title": "Gợi ý"}, A)
    assert status == 200, body
    msg = _message(body)
    lay = layout(msg, h.link_re())
    assert lay["numbers"] == [1, 2]
    assert set(h.tokens(msg)) == {body["token"]}
    # Nameless greeting of the existing Vietnamese template (feat_sendclient.py:398).
    assert lay["lines"][0].startswith("Chào anh/chị!")
    assert BROKER_PHONE not in msg and OWNER_PHONE not in msg
    page = h.page_any(body["token"])
    assert page["client_id"] is None and page.get("lang") == "vi"

def test_web_retry_with_same_key_makes_one_page(h):
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    s1, b1 = h.web_send(A, cid, lids, "vi", idem="sendlink-retry-key")
    s2, b2 = h.web_send(A, cid, lids, "vi", idem="sendlink-retry-key")
    assert s1 == s2 == 200
    assert _message(b1) == _message(b2)
    assert b1["token"] == b2["token"]
    assert [p["token"] for p in h.pages(A)] == [b1["token"]]
    ids = h.sent_ids(cid)
    assert sorted(ids) == sorted(lids) and len(ids) == len(set(ids))


def test_web_second_send_gets_a_new_page(h):
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    s1, b1 = h.web_send(A, cid, lids, "vi")
    s2, b2 = h.web_send(A, cid, lids, "vi")
    assert s1 == s2 == 200
    assert b1["token"] != b2["token"]
    assert set(h.tokens(_message(b2))) == {b2["token"]}
    assert len(h.pages(A)) == 2


@pytest.mark.parametrize("code", ("xx", "fr"))
def test_web_unknown_language_falls_back_to_vi(h, code):
    h.broker(A)
    lids = h.listings(A, 2)
    c1, c2 = h.client(A), h.client(A)
    s1, vi = h.web_send(A, c1, lids, "vi")
    s2, other = h.web_send(A, c2, lids, code)
    assert s1 == 200 and s2 == 200, (s1, s2)
    assert h.normalize(_message(other)) == h.normalize(_message(vi))
    assert h.page_lang(other["token"]) == "vi"


# ---------------------------------------------------------------- D3 / Q4 / Q5
@pytest.mark.parametrize("base,dev", NO_LINK_CASES)
def test_bot_without_public_address_sends_without_link(h, monkeypatch, base, dev):
    assert len(NO_LINK_CASES) == 7
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    _bad_base(h, monkeypatch, base, dev)
    since = h.compose(A, cid, lids, "vi")
    msg = h.copy(A)
    assert isinstance(msg, str) and msg, "no client message without a public address"
    lay = layout(msg, h.link_re(HTTPS_BASE))
    assert lay["numbers"] == [1, 2], "the message lost its listings"
    h.tap(A, "send2client:sent")
    seen = "\n".join(h.texts(A, since))
    for bad in ("/s/", "localhost", "127.0.0.1", COMPARE_FRAGMENT):
        assert bad not in seen, f"{bad!r} shown to the broker without a public address"
    assert h.client_row(cid).get("status") == "sent", "the send was not recorded"
    assert sorted(h.sent_ids(cid)) == sorted(lids)
    assert h.pages(A) == [], "a page was created without a public address"


@pytest.mark.parametrize("base,dev", NO_LINK_CASES)
def test_web_without_public_address_sends_without_link(h, monkeypatch, base, dev):
    h.broker(A)
    cid = h.client(A)
    lids = h.listings(A, 2)
    _bad_base(h, monkeypatch, base, dev)
    status, body = h.web_send(A, cid, lids, "vi")
    assert status == 200, body
    raw = json.dumps(body, ensure_ascii=False)
    for bad in ("localhost", "127.0.0.1", "/s/"):
        assert bad not in raw, f"{bad!r} in the web reply without a public address"
    assert not body.get("url")
    msg = _message(body)
    assert layout(msg, h.link_re(HTTPS_BASE))["numbers"] == [1, 2]
    assert h.client_row(cid).get("status") == "sent"
    assert sorted(h.sent_ids(cid)) == sorted(lids)
    assert h.pages(A) == [], "a page was created without a public address"


def test_missing_public_address_broker_sees_one_reminder_line(h):
    h.broker(A)
    lids = h.listings(A, 2)

    def bot_lines(base):
        h.set_base(base)
        cid = h.client(A)
        since = h.compose(A, cid, lids, "vi")
        h.copy(A)
        h.tap(A, "send2client:sent")
        # 72529800 (SENTCONFIRM, 02/12): the "Em da ghi gui N can..." confirmation differs with and without a link by
        # design (link: the client books through it; no link: the old sentence). It is not the reminder line.
        return {l for l in h.lines_since(A, since) if not l.startswith("Em đã ghi gửi")}

    good = bot_lines(HTTPS_BASE)
    bad = bot_lines("http://localhost:8080")
    extra = sorted(bad - good)
    assert len(extra) == 1, f"expected one reminder line on the bot, got {extra}"
    assert not any(bad in extra[0] for bad in ("/s/", "localhost", "127.0.0.1")), \
        f"the reminder line shows an address: {extra[0]!r}"
    status, body = h.web_send(A, h.client(A), lids, "vi")
    assert status == 200, body
    texts = [clean_lines(strip_tags(v)) for k, v in body.items()
             if isinstance(v, str) and k not in ("message", "token", "url", "title")]
    assert [extra[0]] in texts, \
        f"the web reply does not carry the bot's reminder line {extra[0]!r}: {body}"


def test_missing_public_address_tells_the_admin_once_per_vietnam_day(h, monkeypatch):
    from core import config
    from db import vntime
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    h.broker(A)
    lids = h.listings(A, 2)
    # 23:30 on 23/10 in Vietnam = 16:30 UTC 23/10 (host Calgary: 10:30 23/10).
    h.set_clock(vntime.to_ts(_dt.datetime(2026, 10, 23, 23, 30)))

    def bot_send():
        h.compose(A, h.client(A), lids, "vi")
        h.copy(A)
        h.tap(A, "send2client:sent")

    start = h.outbox_total()
    bot_send()
    assert h.outbox_total() == start, "a normal https send queued an outbox row"
    h.set_base("http://localhost:8080")
    bot_send()
    first_day = h.outbox_total()
    assert first_day == start + 1, f"first send without address queued {first_day - start}"
    assert h.web_send(A, h.client(A), lids, "vi")[0] == 200
    bot_send()
    assert h.outbox_total() == first_day, "a second notice on the same Vietnam day"
    # 00:30 on 24/10 in Vietnam, still 23/10 on the host and in UTC.
    h.move_clock(3600)
    assert h.web_send(A, h.client(A), lids, "vi")[0] == 200
    assert h.outbox_total() == first_day + 1, "no notice on the next Vietnam day"
    since = h.run_outbox()
    to_admin = [m for m in h.outbox[since:] if m["chat_id"] == ADMIN]
    assert len(to_admin) == 2, f"the dispatcher delivered {len(to_admin)} admin notices"
    assert h.unsent_notifications() == 0, "an admin notice stayed pending"
