"""MULTI acceptance tests, one listing selection for bot and web (owner decision 23/10 Q8).

One shared function decides which listings a broker can pick for a client and
in which order: matched listings first, then the other sendable ones. The mini
app picker shows that list; the bot shows it page by page (first page plus a
'Xem thêm' button) without passing the 6-button limit of one message.
Spec items S1..S3 of _spec_multi.md.
ACCEPTANCE FILE (R21): Codex must not edit this file.
"""
import pytest

from mt_harness import BOT_BUTTON_LIMIT, Harness


def xf(reason):
    return pytest.mark.xfail(strict=True, raises=AssertionError, reason="MULTI: " + reason)


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _web_ids(h, me, cid):
    status, body = h.web("GET", f"/api/send/listings?client_id={cid}", None, me)
    assert status == 200 and isinstance(body, dict), f"GET /api/send/listings: {status} {body!r}"
    return [str(x.get("id")) for x in body.get("items") or []]


@pytest.mark.parametrize("n_near,n_far", [(3, 2), (1, 4)])
def test_same_candidates_same_order(h, n_near, n_far):
    me = h.broker(7601)
    far = [h.listing(me, f"FAR{i}", district="Hải Châu", bedrooms=3.0) for i in range(n_far)]
    near = h.listings(me, n_near, "NEAR")
    cid = h.client(me)
    web = _web_ids(h, me, cid)
    bot, counts = h.bot_candidates(me, cid)
    assert bot == web, f"bot order {bot} differs from web order {web}"
    assert set(web[:n_near]) == {str(x) for x in near}, f"matched {near} must come first: {web}"
    assert set(web[n_near:]) == {str(x) for x in far}, f"the other sendable listings follow: {web}"
    assert max(counts) <= BOT_BUTTON_LIMIT, f"a bot picker message has {max(counts)} buttons"


def test_bot_pages_reach_everything(h):
    me = h.broker(7611)
    h.listings(me, 6, "NEAR")
    for i in range(8):
        h.listing(me, f"FAR{i}", district="Hải Châu", bedrooms=3.0)
    cid = h.client(me)
    web = _web_ids(h, me, cid)
    assert len(web) == 14, f"web must list all 14 sendable listings, got {len(web)}"
    bot, counts = h.bot_candidates(me, cid, max_pages=30)
    assert bot == web, f"bot reached {len(bot)} listings in order {bot}, web lists {web}"
    assert len(counts) > 1, "the bot must page with 'Xem thêm'"
    assert max(counts) <= BOT_BUTTON_LIMIT, f"a bot picker message has {max(counts)} buttons"


def test_unsendable_on_neither_side(h):
    me = h.broker(7621)
    good = h.listings(me, 2, "OK")
    rented = h.listing(me, "RENTED")
    h.set_status(rented, "rented")
    gone = h.listing(me, "GONE")
    h.set_status(gone, "deleted")
    h.listing(me, "DRAFT", status="draft")
    h.listing(me, "NOPHOTO", photos=False)
    far = h.listing(me, "FAR", district="Hải Châu", bedrooms=3.0)
    cid = h.client(me)
    web = _web_ids(h, me, cid)
    bot, _ = h.bot_candidates(me, cid)
    assert sorted(web) == sorted(str(x) for x in good + [far]), f"web lists {web}"
    assert bot == web, f"bot {bot} differs from web {web}"
