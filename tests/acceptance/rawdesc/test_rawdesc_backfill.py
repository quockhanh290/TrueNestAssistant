"""RAWDESC one-time back-fill of old listings (owner 08/11, code-spec 5).

scripts/rawdesc_backfill.py main(argv) -> exit code.  Fills ONLY listings whose description is empty,
that the broker never cleared/edited by hand, whose source has enough text; --dry-run writes nothing;
a real run copies the DB first; the flag DESC_AI must be on."""
import pytest

pytestmark = pytest.mark.skip(reason="DESCSRC Khanh 08/11: back-fill writes unconfirmed AI text; removed (Q1+Q3)")
import importlib.util
import sqlite3
from contextlib import closing

from rawdesc_harness import BROKER, GOOD, GOOD_FEATURES, RAW_SHORT, ROOT, need, world  # noqa: F401


def script():
    path = ROOT / "scripts" / "rawdesc_backfill.py"
    assert path.exists(), "scripts/rawdesc_backfill.py chưa có (code-spec 5)"
    spec = importlib.util.spec_from_file_location("rawdesc_backfill_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rows(path):
    with closing(sqlite3.connect(path)) as conn:
        return conn.execute("SELECT id, parsed FROM tg_listings ORDER BY id").fetchall()


def setup_mix(w):
    from db import listing_rules
    ids = {
        "eligible": w.listing(description=""),
        "eligible_pending": w.listing(description="", status="pending_info"),
        "has_text": w.listing(description="Mô tả môi giới viết."),
        "short": w.listing(raw=RAW_SHORT, description=""),
        "deleted": w.listing(description="", status="deleted"),
        "cleared": w.listing(description="Chữ cũ."),
    }
    # The broker cleared the box on purpose: never refill (owner 08/11 "không đụng căn đã sửa tay").
    assert listing_rules.edit_listing_field(BROKER, ids["cleared"], "description", "", source="webapp")["ok"]
    return ids


def test_dry_run_writes_nothing_and_makes_no_backup(world, tmp_path):
    mod = script()
    setup_mix(world)
    before = rows(world.path)
    code = mod.main(["--db", world.path, "--dry-run"])
    assert code == 0
    assert rows(world.path) == before
    assert not list(tmp_path.glob("*bak-rawdesc*"))
    assert world.ai.calls == [], "dry run must not spend AI calls"


def test_real_run_fills_only_eligible_and_backs_up_first(world, tmp_path):
    mod = script()
    ids = setup_mix(world)
    n_before = len(rows(world.path))
    code = mod.main(["--db", world.path])
    assert code == 0
    assert GOOD[0] in world.desc(ids["eligible"])
    assert GOOD[0] in world.desc(ids["eligible_pending"])
    assert world.desc(ids["has_text"]) == "Mô tả môi giới viết."
    assert world.desc(ids["short"]) == ""
    assert world.desc(ids["deleted"]) == ""
    assert world.desc(ids["cleared"]) == ""
    assert len(world.ai.calls) == 2, len(world.ai.calls)
    backups = list(tmp_path.glob("*bak-rawdesc*"))
    assert len(backups) == 1, backups
    with closing(sqlite3.connect(str(backups[0]))) as conn:
        old = dict(conn.execute("SELECT id, parsed FROM tg_listings").fetchall())
    assert len(old) == n_before and '"description": ""' in old[ids["eligible"]].replace('":""', '": ""')


def test_second_run_is_a_no_op(world):
    mod = script()
    setup_mix(world)
    assert mod.main(["--db", world.path]) == 0
    calls = len(world.ai.calls)
    after = rows(world.path)
    assert mod.main(["--db", world.path]) == 0
    assert len(world.ai.calls) == calls and rows(world.path) == after


def test_flag_off_refuses(world, monkeypatch, tmp_path):
    mod = script()
    ids = setup_mix(world)
    monkeypatch.setenv("DESC_AI", "0")
    assert mod.main(["--db", world.path]) != 0
    assert world.desc(ids["eligible"]) == "" and world.ai.calls == []
    assert not list(tmp_path.glob("*bak-rawdesc*"))


def test_ai_failure_leaves_listing_empty_and_run_continues(world):
    from rawdesc_harness import http_error
    mod = script()
    a = world.listing(description="")
    b = world.listing(description="")
    seen = []

    def reply(body):
        seen.append(1)
        return http_error(500) if len(seen) == 1 else [dict(f) for f in GOOD_FEATURES]
    world.ai.reply = reply
    assert mod.main(["--db", world.path]) == 0
    filled = [x for x in (a, b) if GOOD[0] in world.desc(x)]
    assert len(filled) == 1, (world.desc(a), world.desc(b))


def test_backfill_uses_the_same_shared_function(world, monkeypatch):
    """One function for bot, web, intake and back-fill: patching db.rawdesc.draft_from_source changes
    what the script writes."""
    rawdesc = need("db.rawdesc", "draft_from_source")  # noqa: F841
    import db.rawdesc as rd
    mod = script()
    lid = world.listing(description="")
    monkeypatch.setattr(rd, "draft_from_source",
                        lambda listing, **k: {"ok": True, "kind": "ok", "text": "Câu thử chung một hàm."})
    assert mod.main(["--db", world.path]) == 0
    assert world.desc(lid) == "Câu thử chung một hàm."
