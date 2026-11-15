"""SECFIX15b M4 (REPORT.md 15/11): moi gioi bi tat tieng / bi khoa khong goi duoc AI o BAT KY cua nao.

Quyet dinh 10/11 muc 9: tat tieng chan tao/AI/anh, van lam viec voi khach. Truoc ban sua: mini app chi chan
3 duong POST (_MUTED_BLOCKED), nen cac duong AI khac (GET xem truoc mo ta, tao/dich bai dang, doc khach)
van goi AI. Ban sua chan o mot cho: ai_budget (moi loi goi AI deu qua reserve) -> bot = web, va duong moi
sau nay cung tu bi chan.

Khong chan: viec dich/soan chay thay chu can (owner_context, vd khach mo /s/) -- do la khach dung, khong phai
moi gioi bi tat tieng tu thao tac; tai khoan mien tru (admin, Kevin) theo quyet dinh 04/11 + 15/11.
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sec3"))
sys.path.insert(0, str(HERE.parent / "sec1"))

import pytest  # noqa: E402

from sec1_harness import ban  # noqa: E402
from sec3_harness import BROKER, KEVIN, OTHER, app, bud, sbud, sec, world  # noqa: E402,F401


@pytest.mark.parametrize("state", [{"muted_for": 3600.0}, {"banned": True}])
def test_blocked_broker_gets_no_ai_call(bud, state):
    ban(bud.w, OTHER, **state)
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is None
    assert bud.mod.calls_today(OTHER) == 0
    assert bud.mod.reserve("listing_ai", actor=(BROKER, "broker")) is not None, "nguoi khong bi chan van goi duoc"


def test_mute_that_ended_does_not_block(bud):
    ban(bud.w, OTHER, muted_for=3600.0)
    bud.w.mp.setattr("time.time", lambda: 10 ** 10)    # mute het han tu lau
    import db.spam as spam
    assert spam.is_muted_or_banned(OTHER)[0] is False
    assert bud.mod.reserve("listing_ai", actor=(OTHER, "broker")) is not None


def test_blocked_broker_is_not_told_about_ai_caps(bud):
    ban(bud.w, OTHER, muted_for=3600.0)
    bud.mod.reserve("listing_ai", actor=(OTHER, "broker"))
    assert bud.to(OTHER) == [], "da bao tat tieng roi, khong gui them tin 'het luot AI'"


def test_work_done_for_a_muted_owner_still_runs(bud):
    """Khach mo /s/ cua can thuoc moi gioi dang bi tat tieng: dich van chay (khong phai moi gioi thao tac)."""
    ban(bud.w, OTHER, muted_for=3600.0)
    with bud.mod.owner_context(OTHER):
        assert bud.mod.reserve("translate") is not None


def test_exempt_account_is_never_blocked_by_mute(sbud):
    ban(sbud.w, KEVIN, muted_for=3600.0)
    assert sbud.mod.reserve("listing_ai", actor=(KEVIN, "broker")) is not None


def test_mini_app_description_preview_does_not_reach_ai_when_muted(app, sbud):
    """Duong GET (broker_write_refusal bo qua GET) truoc day van goi desc_ai."""
    lid = app.listing(broker=OTHER)
    ban(app, OTHER, muted_for=3600.0)
    before = len(app.ai.calls)
    status, data = app.call("GET", f"/api/post/{lid}/description-preview", uid=OTHER)
    assert status == 403 and data.get("error") == "account_blocked", (status, data)
    assert "hết lượt" not in (data.get("error_vi") or ""), "khong noi sai la het luot AI"
    assert len(app.ai.calls) == before, "moi gioi bi tat tieng van goi duoc AI qua mini app"
    assert sbud.mod.calls_today(OTHER) == 0


def test_mini_app_description_preview_works_when_not_muted(app, sbud):
    lid = app.listing(broker=OTHER)
    before = len(app.ai.calls)
    status, _ = app.call("GET", f"/api/post/{lid}/description-preview", uid=OTHER)
    assert status == 200, status
    assert len(app.ai.calls) > before, "phep thu khong do duoc gi: duong nay khong goi AI ca khi khong bi chan"
