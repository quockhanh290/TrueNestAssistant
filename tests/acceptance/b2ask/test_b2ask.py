"""B2ASK acceptance (owner decision 26/10 L2, measured on sim L2 29/10).

Every question the bot asks about a missing listing field names the listing (shared display
name) and its price, so a broker with several drafts knows which one is meant. Measured: only
the last single question had "Căn <name> <price>:"; the first of two questions
("Cọc bao nhiêu tháng ạ?") named nothing."""
import asyncio
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "groupb"))
from gb_harness import OWNER, Harness  # noqa: E402

import db  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    from intake import feat_intake

    async def _no_sleep(*_a, **_k):
        return None
    monkeypatch.setattr(feat_intake.asyncio, "sleep", _no_sleep)
    yield harness
    harness.close()


def _context(lid):
    from db import listing_rules
    from core.utils import fmt_price
    parsed = db.get_listing(lid)["parsed"]
    return listing_rules.listing_display_name(parsed), fmt_price(parsed["price_vnd"])


def _ask(h, lid, field, remaining):
    from intake import feat_intake
    n = len(h.outbox)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, field, h.ctx(OWNER), remaining))
    return [m["text"] for m in h.outbox[n:] if m["kind"] == "send"]


@pytest.mark.parametrize("field, remaining", [
    ("deposit_months", ["pet_policy"]),          # two groups: first question
    ("deposit_months", []),                       # one field
    ("furnishing", ["deposit_months"]),           # one grouped message
])
def test_every_question_names_the_listing_and_price(h, field, remaining):
    lid = h.listing(building_name="Monarchy", deposit_months=None, pet_policy=None,
                    furnishing=None)
    name, price = _context(lid)
    texts = _ask(h, lid, field, remaining)
    assert texts, "bot phải gửi câu hỏi"
    assert name in texts[0] and price in texts[0], texts[0]


def test_listing_without_building_still_named(h):
    lid = h.listing(building_name=None, street="Lê Văn Duy", deposit_months=None,
                    pet_policy=None)
    name, price = _context(lid)
    assert name == "2PN · Lê Văn Duy, Sơn Trà"
    texts = _ask(h, lid, "deposit_months", ["pet_policy"])
    assert name in texts[0] and price in texts[0], texts[0]


def test_question_text_still_asks_the_field(h):
    lid = h.listing(building_name="Monarchy", deposit_months=None)
    texts = _ask(h, lid, "deposit_months", [])
    assert "Cọc bao nhiêu tháng" in texts[0]
