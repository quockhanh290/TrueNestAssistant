"""WAITFIX (owner decision 10/11): (1) a price edit in progress survives a restart like
the price question does; (2) bot.on_text's early router tells the broker when a pasted
post shelves the price question (same text as _handle_answer)."""
import asyncio
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
p = str(HERE / "acceptance" / "e2efix3")
if p not in sys.path:
    sys.path.insert(0, p)

import db  # noqa: E402
from intake import feat_intake  # noqa: E402
from core import state_persistence  # noqa: E402
from e3_harness import FULL_PARSED, FakeCtx, OWNER, Harness, stored, to_user  # noqa: E402

NEW_POST = ("Cho thuê căn hộ 3 phòng ngủ 2 WC tại Sơn Trà, giá 15.000.000đ/tháng, 90m2, full nội thất cao cấp, "
            "view biển, tầng cao. Trống ngay. Cho nuôi thú cưng. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 0905333444.")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _restart(h, uid=OWNER):
    async def go():
        await state_persistence.IntakeStatePersistence().update_user_data(uid, h.ctx(uid).user_data)
        return (await state_persistence.IntakeStatePersistence().get_user_data()).get(uid) or {}
    loaded = asyncio.run(go())
    fresh = FakeCtx(h)
    fresh.user_data.update(loaded)
    h.ctxs[uid] = fresh


def _said(out):
    return " ".join(str(e.get("text") or "") for e in out)


def _count(uid=OWNER):
    return len([x for x in db.list_broker_listings(uid, limit=200) if x.get("status") != "deleted"]) + len(db.list_paste_drafts(uid))


def test_price_edit_survives_restart_and_answer_goes_to_the_listing(h):
    lid = h.listing(price_vnd=9_000_000)
    h.open_price_edit(lid)
    _restart(h)
    assert (h.ctx(OWNER).user_data.get("editing") or {}).get("field") == "price_vnd"
    before = _count()
    h.text(OWNER, "12tr")
    assert stored(lid)["price_vnd"] == 12_000_000
    assert _count() == before, "12tr must not create a held post"
    assert not h.ctx(OWNER).user_data.get("editing")


def test_pasted_post_after_restart_still_releases_the_edit(h):
    lid = h.listing(price_vnd=9_000_000)
    h.open_price_edit(lid)
    _restart(h)
    out = to_user(h.text(OWNER, NEW_POST))
    assert "vừa dán bài mới" in _said(out)
    assert stored(lid)["price_vnd"] == 9_000_000
    assert not h.ctx(OWNER).user_data.get("editing")


def test_early_router_closes_the_price_question_without_the_shelved_line(h):
    """PENDSKIP (Khanh 04/12): the "tạm gác bước nhập giá" line is gone; the open price question stays in the
    pending-question book and is asked again once after the new card (tests/test_pending_skip_04_12.py)."""
    parsed = {k: v for k, v in FULL_PARSED.items() if k != "price_vnd"}
    lid = db.create_listing(OWNER, status="pending_info", parsed=parsed, raw_text="Cho thuê căn hộ " + "x" * 60,
                            photo_file_ids=["p1", "p2", "p3"], missing_fields=["price_vnd"])
    ctx = h.ctx(OWNER)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, "price_vnd", ctx, []))
    assert (ctx.user_data.get("awaiting") or {}).get("field") == "price_vnd"
    out = to_user(h.text(OWNER, NEW_POST))
    assert "tạm gác bước nhập giá" not in _said(out)
    assert stored(lid).get("price_vnd") is None
    assert (h.ctx(OWNER).user_data.get("awaiting") or {}).get("field") != "price_vnd"


def test_no_notice_when_no_price_question_is_open(h):
    out = to_user(h.text(OWNER, NEW_POST))
    assert "tạm gác bước nhập giá" not in _said(out)
