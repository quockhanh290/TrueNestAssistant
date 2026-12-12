"""AVAIL L3 hồi quy: answer_ask phải gọi luật đăng lại TRƯỚC khi đóng câu hỏi.
Căn đã thuê + MG nợ phí quá hạn bấm «Còn trống»: bị cổng nợ chặn -> câu hỏi vẫn mở, căn vẫn rented,
không có câu A4/A5 nào tới môi giới (text rỗng, kind = debt_overdue)."""
import sqlite3
from contextlib import closing

from khoreview_harness import A, world  # noqa: F401
from test_avail_l3 import T, _add, _asks, _can, on, trio, PHOTOS  # noqa: F401


def _open_inline_ask(world):
    from db import availability
    lid = _add(world, "ka", A, PHOTOS)
    out = availability.inline_followup(A, lid, "vi")
    assert out and out["ask_id"]
    return lid, out["ask_id"]


def test_debt_refusal_keeps_the_ask_open_and_the_home_rented(world, on, monkeypatch):
    from db import availability, listing_rules
    lid, ask_id = _open_inline_ask(world)
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET status='rented' WHERE id=?", (lid,))
        conn.commit()
    monkeypatch.setattr(listing_rules, "debt_refusal",
                        lambda *a, **k: {"ok": False, "kind": "debt_overdue", "debt": {"count": 1}, "submitted": False})
    out = availability.answer_ask(A, ask_id, "available")
    assert out["ok"] is False
    assert out.get("kind") == "debt_overdue"
    assert T("A4", can=_can(world, lid)) not in out["text"]
    assert out["text"] == ""
    assert world.listing(lid)["status"] == "rented"
    ask = [r for r in _asks(world) if r["id"] == ask_id][0]
    assert ask["answered_at"] is None and ask["answer"] is None


def test_submitted_home_still_closes_the_ask_with_a4(world, on):
    from db import availability
    lid, ask_id = _open_inline_ask(world)
    out = availability.answer_ask(A, ask_id, "available")
    assert out["ok"] is True and out["text"] == T("A4", can=_can(world, lid))
    ask = [r for r in _asks(world) if r["id"] == ask_id][0]
    assert ask["answered_at"] is not None and ask["answer"] == "available"
    assert availability.answer_ask(A, ask_id, "available")["text"] == T("A16")
