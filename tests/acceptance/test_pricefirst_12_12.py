"""PRICEFIRST acceptance (Opus, 12/12/2026). Khanh popup 12/12: «Hỏi giá trước 4 điều khoản».

Bug measured on main ba19c8ab / 05fa0ddf: a new broker's first save of a post with NO price and
missing some of the four default terms. After «✅ Đúng rồi, lưu tin» the DEFAULTS1 question
(«Bước 1/4 · Cọc mấy tháng?», intake/defaults_onboard.py maybe_ask) came BEFORE the price question;
the defaults question holds no waiting state (spec 6.4), so «13tr» typed by the broker fell through to
the off-topic help text and the price was lost silently (draft with price NULL).

Rule now: a listing that still lacks the price is asked the price first (the existing question,
word for word); once the price is taken and stored, the one-time defaults question comes. A post that
has its price behaves exactly as before (defaults question right after «Đúng rồi»).
Real paths only: feat_intake._process_buffer + bot.on_callback / bot.on_text with the fake Telegram
objects of tests/acceptance/groupb/gb_harness.py. No AI (LISTING_AI=0).
"""
import asyncio
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "groupb"))
from gb_harness import OWNER, Harness, buttons  # noqa: E402

import db  # noqa: E402
from db import listing_defaults as LD  # noqa: E402

PRICE_Q = "Giá thuê bao nhiêu một tháng ạ?"
STEP1 = "Bước 1/4"
DECLINE = "không dùng mặc định"
# no price; has «trống ngay» but no deposit, minimum lease or pets -> the defaults question applies
NOPRICE = "Cho thuê căn hộ 2PN Sơn Trà, 65m2, full nội thất, 2 WC, trống ngay. LH 0901234567"
WITHPRICE = NOPRICE.replace(" LH", " Giá 12tr/tháng. LH")


@pytest.fixture
def h(monkeypatch, tmp_path):
    monkeypatch.setenv("LISTING_AI", "0")
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _paste(h, text):
    from intake import feat_intake
    before = {l["id"] for l in db.list_broker_listings(OWNER, limit=1000, statuses=None)}
    buf = {"chat_id": OWNER, "texts": [text], "photos": ["pf-1", "pf-2", "pf-3"]}

    async def go():
        await feat_intake._process_buffer(OWNER, buf, h.ctx(OWNER))
        await h._drain()
    asyncio.run(go())
    new = [l["id"] for l in db.list_broker_listings(OWNER, limit=1000, statuses=None)
           if l["id"] not in before]
    assert len(new) == 1, f"setup: the paste made {len(new)} listings"
    h.tap(OWNER, f"cfm:hl_done:{new[0]}")
    return new[0]


def _texts(entries):
    return [e.get("text") or "" for e in entries]


def _defaults_question(entries):
    hits = [e for e in entries if any(DECLINE in (getattr(b, "text", "") or "").lower()
                                      for b in buttons(e))]
    return hits[-1] if hits else None


def test_missing_price_is_asked_before_the_defaults_and_the_typed_price_is_kept(h):
    lid = _paste(h, NOPRICE)
    assert LD.should_ask_onboarding(OWNER, db.get_listing(lid).get("parsed") or {}), \
        "setup: this broker must still be due the one-time defaults question"
    after_save = h.tap(OWNER, f"cfm:save:{lid}")
    said = " | ".join(_texts(after_save))
    assert STEP1 not in said, f"defaults question came before the price question: {said!r}"
    assert PRICE_Q in said, f"the existing price question was not asked: {said!r}"

    after_price = h.text(OWNER, "13tr")
    said = " | ".join(_texts(after_price))
    row = db.get_listing(lid)
    assert (row.get("parsed") or {}).get("price_vnd") == 13_000_000, \
        f"typed price lost: parsed={row.get('parsed')!r}; bot said {said!r}"
    q = _defaults_question(after_price)
    assert q is not None and STEP1 in (q.get("text") or ""), \
        f"after the price the defaults question (Bước 1/4) must come: {said!r}"
    assert "13tr" in said, f"the price must be acknowledged: {said!r}"

    # the defaults answer resumes the save: the price stays, the flow goes on
    out = h.tap(OWNER, f"ldf:n:-:{lid}")
    assert (db.get_listing(lid).get("parsed") or {}).get("price_vnd") == 13_000_000
    assert out, "declining the defaults must resume the save"
    assert STEP1 not in " | ".join(_texts(out)), "the defaults question must not come twice"


def test_post_with_price_gets_the_defaults_question_right_after_save_control(h):
    """Control: unchanged behaviour when the price is there."""
    lid = _paste(h, WITHPRICE)
    after_save = h.tap(OWNER, f"cfm:save:{lid}")
    said = " | ".join(_texts(after_save))
    q = _defaults_question(after_save)
    assert q is not None and STEP1 in (q.get("text") or ""), said
    assert PRICE_Q not in said, said
