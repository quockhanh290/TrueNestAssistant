"""GROUPD item S5 (mini app and server half): the send uses the client's language.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8):
  - POST /api/send/preview and POST /api/share default to "vi" when the body
    has no lang (webapp/server.py:350-352 and the /api/share route,
    r.body.get("lang", "vi"); webapp/api.py:879 and :889 lang="vi";
    db/send_rules.py:117 and :160 lang="vi"); the preview answer has no lang;
  - the mini app review page starts with lang = 'vi' (pages-more.js:119) and
    paints five plain buttons vi/en/ko/zh/ru with no pressed state (:128);
  - nothing stores the chosen language on the client.
Bot = mini app (owner rule 18/10): the same client and listing give the same
English message on the bot (3 taps, test_gd_s1) and on POST /api/share.
Owner question Q2 of _spec_groupd.md: tests follow the proposed answer A
(the language picked for a send becomes the client's language).
"""
import pytest

import db
from gd_harness import (OTHER, OWNER, XF, Harness, composed_text, language_of,
                        make_client, send_taps, share_lang)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OTHER, "chị", "pro")
    harness.lid = harness.listing(building_name="Toa Lang")
    yield harness
    harness.close()


def test_web_preview_without_lang_uses_the_client_language(h):
    cid = make_client(language="en")
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [h.lid], "client_id": cid})
    assert s == 200, body
    assert body["text"].startswith("Hi "), body["text"]
    assert body.get("lang") == "en", sorted(body)


def test_web_share_without_lang_uses_the_client_language(h):
    cid = make_client(language="en")
    s, body = h.web("POST", "/api/share", {"listing_ids": [h.lid], "client_id": cid})
    assert s == 200, body
    assert body["message"].startswith("Hi "), body["message"]
    assert share_lang(body["token"]) == "en"


def test_web_share_with_a_language_remembers_it_on_the_client(h):
    cid = make_client(language=None)
    s, body = h.web("POST", "/api/share", {"listing_ids": [h.lid], "client_id": cid, "lang": "ko"})
    assert s == 200, body
    assert language_of(cid) == "ko"


def test_control_preview_never_writes_the_client_language(h):
    cid = make_client(language=None)
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [h.lid], "client_id": cid, "lang": "ko"})
    assert s == 200, body
    assert language_of(cid) in (None, "<no language column>")


def test_control_unknown_client_web_share_stays_vietnamese(h):
    cid = make_client(language=None)
    s, body = h.web("POST", "/api/share", {"listing_ids": [h.lid], "client_id": cid})
    assert s == 200, body
    assert body["message"].startswith("Chào "), body["message"]


def test_bot_and_web_compose_the_same_english_message(h):
    cid = make_client(language="en")
    bot_msg = composed_text(send_taps(h, cid, h.lid))
    assert bot_msg is not None, "the bot asked for a language"
    bot_msg = bot_msg.split("\n\n<i>")[0]
    s, body = h.web("POST", "/api/share", {"listing_ids": [h.lid], "client_id": cid})
    assert s == 200, body
    # the two sends make two pages; compare without the link token
    import re
    strip = lambda t: re.sub(r"/s/[A-Za-z0-9_\-]+", "/s/T", t)
    assert strip(bot_msg) == strip(body["message"])


# ---------------------------------------------------------------- mini app screen
def _review(h, cid, steps):
    return h.run_page("/send/review", {"__query": {"ids": h.lid, "client": cid}}, steps)


def _shares(res):
    return [r for r in res["requests"] if r["method"] == "POST" and r["url"].split("?")[0] == "/api/share"]


def test_mini_app_review_starts_in_the_client_language(h):
    cid = make_client(language="en")
    res = _review(h, cid, [{"click": "Sao chép nội dung"}])
    first = res["snapshots"][0]["html"]
    assert "Hi Probe Client" in first, first[:1500]
    assert 'data-lang="en"' in first and 'aria-pressed="true"' in first.split('data-lang="en"', 1)[1][:80], first[:1500]
    shares = _shares(res)
    assert len(shares) == 1, [r["url"] for r in res["requests"]]
    assert shares[0]["body"].get("lang") == "en", shares[0]["body"]


def test_control_mini_app_review_of_unknown_client_is_vietnamese(h):
    cid = make_client(language=None)
    res = _review(h, cid, [])
    assert "Chào Probe Client" in res["snapshots"][0]["html"]
