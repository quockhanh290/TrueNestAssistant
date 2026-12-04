"""REDFIX2: a whole post pasted while the bot waits for a price (intake question or
price edit) is a new post, not a price answer. After PARSER5 dropped junk building
names, price_answer_is_new_post is False for 4 real gold posts; the two call sites
use post_is_full_post (>= 40 chars + new-post fields, or >= 120 chars) instead."""
import asyncio
import hashlib
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
for sub in ("acceptance/e2efix3", "acceptance/money2"):
    p = str(HERE / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

import db  # noqa: E402
from intake import feat_intake  # noqa: E402
from e3_harness import (FULL_PARSED, FakeChat, FakeMessage, FakeUpdate, FakeUser, OWNER, Harness, 
                        count_listings, paste_reached_new_listing_flow, stored, to_user)  # noqa: E402

KEYS = ["8a777e9d384d", "61c454e60764", "ce67164be2ab", "f54351aba820"]


def _gold():
    import test_money2
    out = {}
    for name, text in test_money2._posts():
        k = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
        if name == "gold_posts" and k in KEYS:
            out[k] = text
    return out


GOLD = _gold()


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _ask_price(h):
    parsed = {k: v for k, v in FULL_PARSED.items() if k != "price_vnd"}
    lid = db.create_listing(OWNER, status="pending_info", parsed=parsed,
                            raw_text="Cho thuê căn hộ " + "x" * 60,
                            photo_file_ids=["p1", "p2", "p3"], missing_fields=["price_vnd"])
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("awaiting", None)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, "price_vnd", ctx, []))
    assert (ctx.user_data.get("awaiting") or {}).get("field") == "price_vnd"
    return lid


def _said(out):
    return " ".join(str(e.get("text") or "") for e in out)


def test_gold_sources_present():
    assert sorted(GOLD) == sorted(KEYS)


def _answer_directly(h, text):
    """Call feat_intake._handle_answer itself (bot.on_text has an earlier router that also releases new posts)."""
    ctx = h.ctx(OWNER)
    msg = FakeMessage(h, FakeChat(OWNER), FakeUser(OWNER), text=text)
    cursor = len(h.outbox)

    async def go():
        return await feat_intake._handle_answer(FakeUpdate(message=msg), ctx, ctx.user_data["awaiting"], text)
    res = asyncio.run(go())
    return res, to_user(h.outbox[cursor:])


@pytest.mark.parametrize("key", KEYS)
def test_intake_price_question_releases_a_pasted_gold_post(h, key):
    lid = _ask_price(h)
    res, out = _answer_directly(h, GOLD[key])
    assert res is False
    # PENDSKIP (Khanh 04/12): the «Em tạm gác bước nhập giá… vừa dán bài mới» line is gone; the post is
    # released silently here and the price question is asked again with C1 right after the new post's card
    # (tests/test_pending_skip_04_12.py::TestPricePasteReleasedThenAskedAgain).
    assert "tạm gác" not in _said(out), _said(out)[:200]
    assert stored(lid).get("price_vnd") is None
    assert (h.ctx(OWNER).user_data.get("awaiting") or {}).get("field") != "price_vnd"
    # through the whole bot (on_text) with the price question open again: the post is not eaten
    _ask_price(h)
    before = count_listings()
    h.text(OWNER, GOLD[key])
    assert paste_reached_new_listing_flow(OWNER, GOLD[key], before), "the pasted post goes the new-post way"


@pytest.mark.parametrize("key", KEYS)
def test_price_edit_releases_a_pasted_gold_post(h, key):
    lid = h.listing()
    h.open_price_edit(lid)
    out = to_user(h.text(OWNER, GOLD[key]))
    assert "vừa dán bài mới" in _said(out), _said(out)[:200]
    assert stored(lid)["price_vnd"] == 12_000_000
    assert "editing" not in h.ctx(OWNER).user_data


@pytest.mark.parametrize("typed,price", [("12tr", 12_000_000), ("12 triệu/tháng", 12_000_000),
                                         ("giá 12tr cọc 1 tháng", None)])
def test_short_price_answers_still_go_the_price_way_intake(h, typed, price):
    lid = _ask_price(h)
    out = to_user(h.text(OWNER, typed))
    assert "vừa dán bài mới" not in _said(out)
    assert stored(lid).get("price_vnd") == price
    if price is None:   # unreadable: the question stays open
        assert (h.ctx(OWNER).user_data.get("awaiting") or {}).get("field") == "price_vnd"


@pytest.mark.parametrize("typed,price", [("12tr", 12_000_000), ("12 triệu/tháng", 12_000_000),
                                         ("giá 12tr cọc 1 tháng", None)])
def test_short_price_answers_still_go_the_price_way_edit(h, typed, price):
    lid = h.listing(price_vnd=9_000_000)
    h.open_price_edit(lid)
    out = to_user(h.text(OWNER, typed))
    assert "vừa dán bài mới" not in _said(out)
    assert stored(lid)["price_vnd"] == (price or 9_000_000)
    if price is None:
        assert (h.ctx(OWNER).user_data.get("editing") or {}).get("field") == "price_vnd"
