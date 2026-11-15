"""SEC3b section 3: albums restored at start-up count against the broker's own AI cap (ai_budget.acting_as).
Spec: tests/acceptance/sec3b/spec.md section 3.  Needs SEC3a (ai_budget.py): this branch rebases on sec3 first.
ACCEPTANCE FILE (R21): do not edit/skip/xfail.
"""
import asyncio

from sec3b_harness import bot_world, need
from pron_harness import run

A, B = 7841, 7842


def _rows(uid, mg, n):
    return [{"file_id": f"SEC3B_{uid}_{i}", "caption": "", "media_group_id": mg, "forward_source": None,
             "message_id": 200 + i, "chat_id": uid, "sent_at": 0} for i in range(n)]


def _setup(monkeypatch, tmp_path, *, fail_uid=None):
    ai_budget = need("ai.ai_budget")
    for name in ("acting_as", "current_actor"):
        if not hasattr(ai_budget, name):
            need("ai.ai_budget", name)
    from intake import feat_intake
    h = bot_world(monkeypatch, tmp_path)
    h.broker(A, "anh")
    h.broker(B, "chị")
    groups = [{"broker_id": A, "photos": _rows(A, "SEC3B_GA", 2)},
              {"broker_id": B, "photos": _rows(B, "SEC3B_GB", 2)}]
    monkeypatch.setattr(feat_intake.pending_albums, "take_pending_albums", lambda *a, **k: groups)
    seen, later, tasks = [], [], []

    async def fake_album_photo(update, ctx, uid, msg, file_id, *a, **k):
        actor = ai_budget.current_actor()
        seen.append((uid, file_id, actor[:2] if actor else None))

        async def flush():                       # the album's later processing (quiet window, AI read)
            await asyncio.sleep(0)
            actor2 = ai_budget.current_actor()
            later.append((uid, actor2[:2] if actor2 else None))
        tasks.append(asyncio.ensure_future(flush()))
        if uid == fail_uid:
            raise RuntimeError("SEC3b test: album failed")
    monkeypatch.setattr(feat_intake, "_handle_album_photo", fake_album_photo)
    return ai_budget, feat_intake, h, seen, later, tasks


def test_each_restored_album_runs_as_its_broker(monkeypatch, tmp_path):
    ai_budget, feat_intake, h, seen, later, tasks = _setup(monkeypatch, tmp_path)

    async def go():
        assert ai_budget.current_actor() is None
        await feat_intake.restore_pending_albums(h.ctx(A).bot, h.ctx)
        await asyncio.gather(*tasks)
        assert ai_budget.current_actor() is None, "xong hàm: người gọi bên ngoài giữ nguyên"
    run(go())
    h.close()
    assert [s[2] for s in seen] == [(A, "broker")] * 2 + [(B, "broker")] * 2, seen
    assert sorted(later) == sorted([(A, (A, "broker"))] * 2 + [(B, (B, "broker"))] * 2), \
        "tác vụ tạo trong nhóm thừa hưởng người gọi của nhóm"


def test_a_failing_album_does_not_leak_its_broker(monkeypatch, tmp_path):
    ai_budget, feat_intake, h, seen, later, tasks = _setup(monkeypatch, tmp_path, fail_uid=A)

    async def go():
        await feat_intake.restore_pending_albums(h.ctx(A).bot, h.ctx)
        await asyncio.gather(*tasks)
        assert ai_budget.current_actor() is None
    run(go())
    h.close()
    assert [s[2] for s in seen if s[0] == B] == [(B, "broker")] * 2, seen
    assert seen[0][2] == (A, "broker"), seen


def test_an_outer_caller_is_restored_after(monkeypatch, tmp_path):
    ai_budget, feat_intake, h, seen, later, tasks = _setup(monkeypatch, tmp_path)

    async def go():
        with ai_budget.acting_as(1, "system"):
            await feat_intake.restore_pending_albums(h.ctx(A).bot, h.ctx)
            assert ai_budget.current_actor()[:2] == (1, "system")
        await asyncio.gather(*tasks)
    run(go())
    h.close()
    assert {s[2] for s in seen} == {(A, "broker"), (B, "broker")}, seen
