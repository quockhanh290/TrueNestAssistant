"""PASTE-NOPHOTO acceptance, bot = web (gate round 0, rule G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Spec section 4 item 10 and T14: the web has no paste path; it refuses a
listing without photos with reason no_photo (webapp/api.py:495-498). The bot
keeps the pasted text but, like the web, creates no listing row. One photo
rule for both: photo_rules.can_save.
"""
import asyncio

import pytest

from pnp_harness import Harness, fake_post



@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def test_bot_keeps_post_while_web_refuses_same_listing_with_no_photo(h):
    from webapp import api
    uid = h.broker(7160)

    async def go():
        await h.text(uid, fake_post("PNPPARITY"))
        await h.settle(uid)
    asyncio.run(go())

    assert h.is_kept("PNPPARITY")
    assert h.listing_rows(uid) == 0
    body, status = api.create_listing(uid, {"fields": {
        "price_vnd": 12_000_000, "district": "Sơn Trà",
        "primary_phone": "0905123456"}})
    assert (status, body.get("error")) == (400, "no_photo")  # api.py:495-498
    assert h.listing_rows(uid) == 0
    assert h.is_kept("PNPPARITY")   # the web refusal leaves the kept post alone
