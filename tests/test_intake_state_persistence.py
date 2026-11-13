"""Research 6/11 (inbox): the intake's waiting states lived only in RAM and
were lost on every restart; duplicate questions never expired (21 were left
open after their drafts were deleted). Owner popup 06/11: fix the base now."""
import asyncio
import time

from core import config
import db
from core import state_persistence as sp


def _db(tmp_path, monkeypatch):
    path = str(tmp_path / "s.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(path)
    return path


def _run(coro):
    return asyncio.run(coro)


def test_waiting_states_survive_a_restart(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    user_data = {
        "confirming": {"listing_id": "tg:a", "forward_source": "Kênh A"},
        "confirming_queue": [{"listing_id": "tg:b"}, {"listing_id": "tg:c"}],
        "stray_photos": {"tg:a": {"file_ids": ["f1", "f2"], "listing_id": "tg:a"}},
        "forward_join": {"kind": "photos", "draft_id": "pd:1", "at": 1.5},
        "editing_post": {"x": 1},              # not an intake waiting state
    }
    _run(sp.IntakeStatePersistence().update_user_data(42, user_data))
    loaded = _run(sp.IntakeStatePersistence().get_user_data())   # new process
    assert loaded[42]["confirming"]["listing_id"] == "tg:a"
    assert [q["listing_id"] for q in loaded[42]["confirming_queue"]] == ["tg:b", "tg:c"]
    assert loaded[42]["stray_photos"]["tg:a"]["file_ids"] == ["f1", "f2"]
    assert loaded[42]["forward_join"]["draft_id"] == "pd:1"
    assert "editing_post" not in loaded[42]


def test_value_that_is_not_json_is_skipped_not_fatal(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    user_data = {"confirming": {"listing_id": "tg:a"}, "dup_check": {"obj": object()}}
    _run(sp.IntakeStatePersistence().update_user_data(7, user_data))
    loaded = _run(sp.IntakeStatePersistence().get_user_data())
    assert loaded[7] == {"confirming": {"listing_id": "tg:a"}}


def test_cleared_states_are_cleared_after_restart(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    p = sp.IntakeStatePersistence()
    _run(p.update_user_data(7, {"confirming": {"listing_id": "tg:a"}}))
    _run(p.update_user_data(7, {"editing_post": {"field": "price"}}))
    assert 7 not in _run(sp.IntakeStatePersistence().get_user_data())


def test_bot_builds_with_the_persistence(monkeypatch):
    import bot
    seen = {}

    class _Builder:
        def token(self, _):
            return self

        def post_init(self, _):
            return self

        def persistence(self, value):
            seen["p"] = value
            return self

        def build(self):
            raise SystemExit("stop after build")

    monkeypatch.setattr(bot.Application, "builder", staticmethod(lambda: _Builder()))
    monkeypatch.setattr(bot, "_single_instance_lock", lambda: None)
    monkeypatch.setattr(config, "BOT_TOKEN", "1:x", raising=False)
    monkeypatch.setattr(bot.config, "BOT_TOKEN", "1:x", raising=False)
    monkeypatch.setattr(bot.db, "init_db", lambda *a, **k: None)
    try:
        bot.main()
    except SystemExit:
        pass
    assert isinstance(seen.get("p"), sp.IntakeStatePersistence)


def _draft(uid):
    return db.create_listing(uid, raw_text="x", photo_file_ids=["p"],
                             parsed={"bedrooms": 1}, status="draft")


def test_duplicate_questions_expire_after_three_days_or_when_post_is_gone(tmp_path, monkeypatch):
    _db(tmp_path, monkeypatch)
    live = _draft(9)
    fresh = db.create_duplicate_hold(9, live, "listing", ["tg:old"])
    old = db.create_duplicate_hold(9, live, "listing", ["tg:old"])
    orphan = db.create_duplicate_hold(9, "tg:deleted", "listing", ["tg:old"])
    answered = db.create_duplicate_hold(9, "tg:deleted", "listing", ["tg:old"])
    db.mark_duplicate_hold(9, answered["token"], status="answered")
    conn = db.connect()
    conn.execute("UPDATE listing_duplicate_holds SET created_at=? WHERE token=?",
                 (time.time() - 3 * 86400 - 60, old["token"]))
    conn.commit()
    conn.close()
    assert db.expire_duplicate_holds() == 2
    status = {t: db.get_duplicate_hold(9, t)["status"]
              for t in (fresh["token"], old["token"], orphan["token"], answered["token"])}
    assert status == {fresh["token"]: "open", old["token"]: "expired",
                      orphan["token"]: "expired", answered["token"]: "answered"}
