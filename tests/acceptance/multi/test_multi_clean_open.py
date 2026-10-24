"""MULTI gate round 6: the open items of the MULTI gate round 5 report that had no test yet.

Every case is strict xfail for the lane MULTI-CLEAN and fails by AssertionError on the
round 6 code. The item numbers are the ones of the round 4/5 gate reports (10, 12, 15,
16, 18 and the missing "show old listings" toggle on the listing picker). These are source
and contract checks because the items are structural (dead code, a second rule kept in a
page or a route); a behaviour test for each belongs to MULTI-CLEAN when it removes them.
"""
import inspect
import os
import re

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))


def _src(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
        return fh.read()


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError,
                             reason="MULTI-CLEAN (MULTI gate r6): " + reason)


@xf("item 10: 'Gửi không chọn khách' sends without an Idempotency-Key")
def test_no_client_send_carries_an_idempotency_key():
    js = _src("webapp/static/v2/pages-more.js")
    m = re.search(r"closest\('\[data-client-none\]'\)\)\s*API\.createShare\((\{[^}]*\})\s*(,\s*\w+)?\)", js)
    assert m, "fixture: the no-client handler calls API.createShare"
    assert m.group(2), "API.createShare for the no-client send has no idempotency key argument"


@xf("item 10: the no-client busy lock data-send-busy is set and never released")
def test_no_client_busy_lock_is_released():
    js = _src("webapp/static/v2/pages-more.js")
    assert "setAttribute('data-send-busy', '1')" in js, "fixture: the lock exists"
    assert "removeAttribute('data-send-busy')" in js or "setAttribute('data-send-busy', '0')" in js, \
        "the busy lock is never released, a second tap after an error does nothing"


# item 12: fixed in MULTI round 7 (mark removed by the gate in round 8)
def test_client_page_send_has_no_dead_code_after_return():
    js = _src("webapp/static/v2/pages-more.js")
    dead = re.search(r"App\.go\('/send/review'[^\n]*\n\s*return;\s*\n\s*sending = true", js)
    assert dead is None, "send() keeps an unreachable API.createShare block after return;"


@xf("item 15: webapp/server.py keeps a /api/share special case in _ownership_ok")
def test_ownership_check_has_no_share_route_special_case():
    from webapp import server
    body = inspect.getsource(server._ownership_ok)
    assert '"/api/share"' not in body, "_ownership_ok still skips the listing check for /api/share"


@xf("item 15: pages-listings.js still guesses sendable listings from a status list")
def test_listing_picker_does_not_guess_sendable_by_status():
    js = _src("webapp/static/v2/pages-listings.js")
    assert "['rented', 'draft', 'pending_info', 'deleted']" not in js, \
        "the picker falls back to its own status list instead of the server's sendable ids"


@xf("item 15: feat_sendclient._candidates keeps its own listing query on refusal")
def test_bot_candidates_have_no_own_query():
    import feat_sendclient
    body = inspect.getsource(feat_sendclient._candidates)
    assert "list_broker_listings" not in body, "the bot fallback queries listings itself"


@xf("item 16: send_message keeps the setdefault loop that copies vi into missing languages")
def test_templates_have_no_setdefault_vi_fallback():
    from db import send_message
    src = inspect.getsource(send_message)
    assert "setdefault(_lang" not in src, "a missing language silently becomes Vietnamese"


@xf("item 18: the page map in navigation-2026-10-17.md does not list the send routes")
def test_navigation_page_map_lists_the_send_routes():
    doc = _src("docs/design/navigation-2026-10-17.md")
    assert "/send/clients" in doc and "/send/review" in doc, \
        "the owner-approved page map has no choose-client or review page"


@xf("stale toggle: send_listing_options always includes old listings, the picker has no toggle")
def test_send_listing_options_lets_the_picker_hide_old_listings():
    from db import send_rules
    params = inspect.signature(send_rules.send_listing_options).parameters
    assert "include_stale" in params, \
        "send_listing_options hard-codes include_stale=True, so 'Hiện cả căn cũ' is gone"


# NEW r6: fixed in MULTI round 8 (mark removed by the gate in round 8)
def test_review_send_error_keeps_the_tier_prompt():
    js = _src("webapp/static/v2/pages-more.js")
    start = js.index("App.route('/send/review'")
    end = js.index("App.route(", start + 10)
    review = js[start:end]
    assert "API.createShare(" in review, "fixture: the review page sends"
    assert "UI.isTier(" in review, \
        "a 402 on the review page is a plain toast; main's send paths opened the upgrade prompt"
