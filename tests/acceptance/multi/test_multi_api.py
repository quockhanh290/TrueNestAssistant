"""MULTI acceptance tests, web API layer (gate round 0, G1).

Real path: the real webapp/server.py HTTP server, demo auth, temp DB.
Spec items are named in each reason (A1..A12 of _spec_multi.md).
ACCEPTANCE FILE (R21): Codex must not edit this file.
"""
import pytest

from db import client_rules
from db import share as share_db

from mt_harness import CAP, GONE_TEXT, TIER_TEXT_FREE, Harness


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason="MULTI: " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _ids(items):
    return [str(x.get("id")) for x in items]


# ---------------------------------------------------------------- A1-A4 send/listings
def test_send_listings_only_own_sendable(h):
    me, other = h.broker(7101), h.broker(7102)
    good = h.listings(me, 2, "OK")
    rented = h.listing(me, "RENTED")
    h.set_status(rented, "rented")
    draft = h.listing(me, "DRAFT", status="draft")
    gone = h.listing(me, "GONE")
    h.set_status(gone, "deleted")
    nophoto = h.listing(me, "NOPHOTO", photos=False)
    foreign = h.listing(other, "FOREIGN")
    status, body = h.web("GET", "/api/send/listings", None, me)
    assert status == 200, f"GET /api/send/listings answered {status}: {body!r}"
    assert isinstance(body, dict) and body.get("max_listings") == CAP, \
        f"max_listings must be the shared cap {CAP}: {body!r}"
    got = _ids(body.get("items") or [])
    assert sorted(got) == sorted(str(x) for x in good), \
        f"only own sendable listings expected {good}, got {got} " \
        f"(rented {rented}, draft {draft}, deleted {gone}, no photo {nophoto}, foreign {foreign})"


def test_send_listings_matched_first_and_suggested(h):
    me = h.broker(7111)
    far = [h.listing(me, f"FAR{i}", district="Hải Châu", bedrooms=3.0) for i in range(2)]
    near = h.listings(me, 4, "NEAR")          # Sơn Trà, 2PN, under 15tr: match the client
    cid = h.client(me)
    status, body = h.web("GET", f"/api/send/listings?client_id={cid}", None, me)
    assert status == 200, f"answered {status}: {body!r}"
    got = _ids(body.get("items") or [])
    assert sorted(got) == sorted(str(x) for x in far + near), f"all sendable listings expected, got {got}"
    first = got[:len(near)]
    assert sorted(first) == sorted(str(x) for x in near), \
        f"matching listings {near} must come before the others, order was {got}"
    sug = [str(x) for x in (body.get("suggested_ids") or [])]
    assert len(sug) == 3 and set(sug) <= {str(x) for x in near}, \
        f"suggested_ids must be 3 of the matching listings {near}, got {sug}"
    assert (body.get("client") or {}).get("id") in (cid, str(cid)), f"client echoed: {body.get('client')!r}"


def test_send_listings_free_broker_refused(h):
    me = h.broker(7121, tier="free")
    expected = h.listings(me, 2)
    status, body = h.web("GET", "/api/send/listings", None, me)
    assert status == 200, f"Free broker may use the picker, got {status}: {body!r}"
    assert sorted(_ids(body.get("items") or [])) == sorted(str(x) for x in expected), body
    assert body.get("max_listings") == CAP, body


def test_send_listings_cancelled_and_foreign_client(h):
    me, other = h.broker(7131), h.broker(7132)
    h.listings(me, 2)
    cancelled = h.client(me, "Huy", status="cancelled")
    foreign = h.client(other, "Mai")
    status, body = h.web("GET", f"/api/send/listings?client_id={cancelled}", None, me)
    assert status == 400 and isinstance(body, dict), f"cancelled client: {status} {body!r}"
    assert body.get("error") == "client_cancelled" and \
        body.get("error_vi") == client_rules.CLIENT_CANCELLED_REFUSAL_TEXT, f"cancelled client: {body!r}"
    status, body = h.web("GET", f"/api/send/listings?client_id={foreign}", None, me)
    assert status == 404, f"foreign client must be 404, got {status}: {body!r}"


# ---------------------------------------------------------------- A5 send/clients
def test_send_clients(h):
    me, other = h.broker(7141), h.broker(7142)
    a = h.client(me, "Lan")
    c = h.client(me, "Huy", status="cancelled")
    h.client(other, "Mai")
    status, body = h.web("GET", "/api/send/clients", None, me)
    assert status == 200 and isinstance(body, dict), f"GET /api/send/clients: {status} {body!r}"
    rows = {str(r.get("id")): r for r in body.get("clients") or []}
    assert set(rows) == {str(a), str(c)}, f"own clients only, got {sorted(rows)}"
    assert rows[str(a)].get("selectable") is True, f"open client must be selectable: {rows[str(a)]!r}"
    assert rows[str(c)].get("selectable") is False and \
        rows[str(c)].get("reason_vi") == client_rules.CLIENT_CANCELLED_REFUSAL_TEXT, \
        f"cancelled client must be unselectable with the bot text: {rows[str(c)]!r}"


# ---------------------------------------------------------------- A6-A9 one page per review session
def test_session_token_reused_on_language_change(h):
    me = h.broker(7151)
    ids = h.listings(me, 2)
    cid = h.client(me)
    s1, b1 = h.web_send(me, cid, ids, lang="vi")
    assert s1 == 200, f"first send: {s1} {b1!r}"
    s2, b2 = h.web_send(me, cid, ids, lang="en", session_token=b1.get("token"))
    assert s2 == 200, f"second send: {s2} {b2!r}"
    assert b2.get("token") == b1.get("token"), \
        f"a language change in one session must reuse the page: {b1.get('token')} then {b2.get('token')}"
    assert len(h.pages(me)) == 1, f"one page expected, got {len(h.pages(me))}"
    assert (h.page_any(b1["token"]) or {}).get("lang") == "en", \
        f"page language must be the last one chosen: {h.page_any(b1['token'])!r}"
    assert "<LINK>" in h.normalize(b2.get("message") or ""), \
        f"the reply must carry the composed message with the page link: {b2!r}"


def test_session_token_not_reused_elsewhere(h):
    me, other = h.broker(7161), h.broker(7162)
    ids = h.listings(me, 3)
    cid, cid2 = h.client(me, "Lan"), h.client(me, "Hoa")
    _, b1 = h.web_send(me, cid, ids[:2])
    tok = b1.get("token")
    assert tok, f"first send must give a token: {b1!r}"
    _, same = h.web_send(me, cid, ids[:2], lang="en", session_token=tok)
    assert same.get("token") == tok, \
        f"precondition: the session mechanism must reuse the page for the same set: {same!r}"
    _, b2 = h.web_send(me, cid, ids[1:], session_token=tok)
    assert b2.get("token") and b2.get("token") != tok, f"different set must get a new page: {b2!r}"
    _, b3 = h.web_send(me, cid2, ids[:2], session_token=tok)
    assert b3.get("token") and b3.get("token") != tok, f"another client must get a new page: {b3!r}"
    oids = h.listings(other, 2, "OTH")
    ocid = h.client(other)
    s4, b4 = h.web_send(other, ocid, oids, session_token=tok)
    assert s4 == 200 and b4.get("token") and b4.get("token") != tok, \
        f"another broker must never reuse my page: {s4} {b4!r}"
    assert (h.page_any(tok) or {}).get("broker_id") == me, "my page must stay mine"


def test_dead_session_page_replaced_with_notice(h):
    me = h.broker(7171)
    ids = h.listings(me, 2)
    cid = h.client(me)
    _, b1 = h.web_send(me, cid, ids)
    tok = b1.get("token")
    assert tok and share_db.cancel_share_page(tok, me), "setup: cancel the first page"
    s2, b2 = h.web_send(me, cid, ids, lang="vi", session_token=tok)
    assert s2 == 200, f"resend after the page died: {s2} {b2!r}"
    assert b2.get("token") and b2.get("token") != tok and h.live(b2["token"]), \
        f"a dead page must be replaced by a live one: {b2!r}"
    notice = (b2.get("notice") or "").strip()
    assert notice and "\n" not in notice, f"exactly one notice line expected: {notice!r}"
    assert tok not in (b2.get("message") or ""), "the message must not carry the dead link"


@pytest.mark.parametrize("what", ["deleted", "rented"])
def test_refusal_names_the_unusable_listing(h, what):
    me = h.broker(7181)
    ids = h.listings(me, 3)
    cid = h.client(me)
    h.set_status(ids[1], what)
    before = h.share_page_count()
    status, body = h.web_send(me, cid, ids)
    assert status == 400 and isinstance(body, dict), f"{what} listing must refuse: {status} {body!r}"
    assert [str(x) for x in body.get("listing_ids") or []] == [str(ids[1])], \
        f"refusal must name exactly the {what} listing {ids[1]}: {body!r}"
    assert body.get("error_vi") == GONE_TEXT, f"refusal text must stay the bot's: {body!r}"
    assert h.share_page_count() == before, "no page may be created for a refused send"
    assert h.sent_ids(cid) == [], f"nothing may be recorded: {h.sent_ids(cid)}"


# ---------------------------------------------------------------- A10 single source of the cap
def test_cap_single_source(h, monkeypatch):
    from broker_clients import feat_sendclient
    from db import send_rules
    assert not hasattr(feat_sendclient, "MAX_PICK"), \
        "feat_sendclient.MAX_PICK duplicates the cap; read send_rules.SEND_MAX_LISTINGS"
    monkeypatch.setattr(send_rules, "SEND_MAX_LISTINGS", 3)
    me = h.broker(7191)
    h.listings(me, 5)
    status, body = h.web("GET", "/api/send/listings", None, me)
    assert status == 200 and body.get("max_listings") == 3, f"cap must follow the shared value: {status} {body!r}"


# ---------------------------------------------------------------- A11 base address
def test_no_public_address(h):
    me = h.broker(7201)
    ids = h.listings(me, 2)
    cid = h.client(me)
    h.set_base("http://127.0.0.1:8080")
    status, body = h.web("GET", f"/api/send/listings?client_id={cid}", None, me)
    assert status == 200, f"picker must work without a public address: {status} {body!r}"
    s2, b2 = h.web_send(me, cid, ids)
    assert s2 == 200 and (b2.get("message") or ""), f"send must still compose: {s2} {b2!r}"
    assert "/s/" not in json_text(b2), f"no /s/ link without a public address: {b2!r}"


def json_text(obj):
    import json
    return json.dumps(obj, ensure_ascii=False)
