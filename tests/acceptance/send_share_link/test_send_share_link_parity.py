"""SENDLINK acceptance: bot = mini app (owner rule 18/10, spec T5).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything here; make these pass in product code.

Each side is driven through its own real entry (bot.on_callback for
send2client:start/toggle/done/lang/copy/sent; POST /api/share over HTTP).
The shared function is never called directly, otherwise the test agrees with
itself (spec section 5, note under T5).
"""
import pytest

from sl_harness import BROKER_PHONE, LANGS, TTL, Harness


def xfail(why):
    return pytest.mark.xfail(strict=True, raises=AssertionError,
                             reason="SENDLINK: " + why)


A = 81701
CONFIGS = (1, 2, 4)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _client_fields(h, cid):
    row = h.client_row(cid)
    return {"status": row.get("status"),
            "sent": sorted(x.get("id") for x in row.get("sent_listings") or []),
            "touched": bool(row.get("last_contact_at"))}


@pytest.mark.parametrize("n", CONFIGS)
@pytest.mark.parametrize("lang", LANGS)
def test_bot_and_web_send_the_same_message_and_page(h, lang, n):
    assert len(LANGS) == 5 and len(CONFIGS) >= 3     # T16
    h.broker(A, pronoun="chị")
    lids = h.listings(A, n)
    c_bot, c_web = h.client(A, name="Lan"), h.client(A, name="Lan")

    h.compose(A, c_bot, lids, lang)
    bot_msg = h.copy(A) or ""
    h.tap(A, "send2client:sent")
    status, body = h.web_send(A, c_web, lids, lang, name="Lan")
    assert status == 200, body
    web_msg = body.get("message") if isinstance(body, dict) else None

    bot_tokens, web_tokens = h.tokens(bot_msg), h.tokens(web_msg or "")
    assert bot_tokens and web_tokens, "a side sent no link"
    assert h.normalize(bot_msg) == h.normalize(web_msg), "bot and web messages differ"
    assert _client_fields(h, c_bot) == _client_fields(h, c_web)
    assert _client_fields(h, c_bot)["sent"] == sorted(lids)
    bot_page, web_page = h.page_any(bot_tokens[0]), h.page_any(web_tokens[0])
    assert bot_page["title"] == web_page["title"], "page titles differ"
    assert bot_page["expires_at"] - bot_page["created_at"] == TTL
    assert web_page["expires_at"] - web_page["created_at"] == TTL
    assert sorted(bot_page["listing_ids"]) == sorted(web_page["listing_ids"]) == sorted(lids)
    assert bot_page["client_id"] == c_bot and web_page["client_id"] == c_web
    # Q2 default 23/10: the page stores the language of the send.
    assert bot_page.get("lang") == web_page.get("lang") == lang
    # Q3 23/10: no broker phone in the client message on either side.
    assert BROKER_PHONE not in bot_msg and BROKER_PHONE not in (web_msg or "")
