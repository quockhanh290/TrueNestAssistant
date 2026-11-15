"""RAWDESC owner decisions 08/11 (Q2, Q3, Q5) + the switch-off guarantee.

Q2: updating an old listing with a new post (DUPUPDATE, db/listing_dupupdate.update_listing_from_duplicate)
    -> the AI writes again when description_source == 'ai'; a 'broker' description stays.
Q3: auto-fill AND back-fill rebuild the saved vi post unless it was edited by hand; a hand-edited post stays.
Q5: one cap of 300/day shared by every door (auto-fill, rewrite button, back-fill); cap 0 = no AI call.
Off: DESC_AI off -> schedule_autofill starts nothing, calls no AI, writes no row."""
import pytest
import sqlite3
from contextlib import closing

from rawdesc_harness import BROKER, GOOD, need, world  # noqa: F401

NEW_RAW = ("Tin mới: căn vừa sơn lại toàn bộ, thêm máy rửa chén và rèm cản sáng ở phòng ngủ, "
           "sân thượng có chỗ phơi đồ riêng.")
# RAWDESC3: features with verbatim quotes from NEW_RAW; NEW_GOOD = the vi phrases the Mô tả must carry.
NEW_FEATURES = [{"vi": "máy rửa chén", "quote": "thêm máy rửa chén"},
                {"vi": "rèm cản sáng ở phòng ngủ", "quote": "rèm cản sáng ở phòng ngủ"}]
NEW_GOOD = [f["vi"] for f in NEW_FEATURES]


def submit(lid):
    from listings import write_core
    return write_core.submit_listing(BROKER, lid, source="bot", duplicate_action="new")


def calls_rows(path):
    with closing(sqlite3.connect(path)) as conn:
        try:
            return conn.execute("SELECT COUNT(*) FROM desc_ai_calls").fetchone()[0]
        except sqlite3.OperationalError:
            return 0


def dup_update(lid, raw):
    from db.listing_dupupdate import update_listing_from_duplicate
    return update_listing_from_duplicate(BROKER, lid, parsed={}, raw_text=raw, source="bot")


# ---------------------------------------------------------------- Q2
@pytest.mark.skip(reason="DESCSRC Khanh 08/11: no AI rewrite on duplicate update (Q3)")
def test_q2_ai_description_is_rewritten_from_the_new_post(world):
    world.inline_spawn()
    lid = world.draft()
    submit(lid)
    assert GOOD[0] in world.desc(lid)
    world.ai.reply = [dict(f) for f in NEW_FEATURES]
    res = dup_update(lid, NEW_RAW)
    assert res["ok"], res
    d = world.desc(lid)
    assert NEW_GOOD[0] in d and GOOD[0] not in d, d
    assert len(world.ai.calls) == 2
    assert "máy rửa chén" in world.ai.sent_text(), "the new post must reach the AI"


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: Q2 refresh removed; descsrc test_update_from_duplicate_does_not_rewrite_description")
def test_q2_broker_description_stays_and_no_ai_call(world):
    world.inline_spawn()
    from db import listing_rules
    lid = world.draft()
    submit(lid)
    assert listing_rules.edit_listing_field(BROKER, lid, "description", "Chữ môi giới.", source="bot")["ok"]
    n = len(world.ai.calls)
    world.ai.reply = [dict(f) for f in NEW_FEATURES]
    dup_update(lid, NEW_RAW)
    assert world.desc(lid) == "Chữ môi giới." and len(world.ai.calls) == n


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: Q2 refresh removed; descsrc test_update_from_duplicate_does_not_rewrite_description")
def test_q2_broker_cleared_description_stays_empty(world):
    world.inline_spawn()
    from db import listing_rules
    lid = world.draft()
    submit(lid)
    assert listing_rules.edit_listing_field(BROKER, lid, "description", "", source="webapp")["ok"]
    n = len(world.ai.calls)
    dup_update(lid, NEW_RAW)
    assert world.desc(lid) == "" and len(world.ai.calls) == n


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: Q2 refresh removed (Q3)")
def test_q2_ai_failure_keeps_old_ai_text(world):
    from rawdesc_harness import http_error
    world.inline_spawn()
    lid = world.draft()
    submit(lid)
    world.ai.reply = http_error(500)
    dup_update(lid, NEW_RAW)
    assert GOOD[0] in world.desc(lid)


# ---------------------------------------------------------------- Q3
def _with_post(w, hand_edit):
    from db import listing_rules
    lid = w.listing(description="")
    assert listing_rules.generate_post_for(BROKER, lid, "vi")["ok"]
    if hand_edit:
        text = (w.db.get_saved_post(lid, "vi") or "") + "\n\nMôi giới tự thêm dòng này."
        assert listing_rules.save_post_edit(BROKER, lid, "vi", text)["ok"]
    return lid, w.db.get_saved_post(lid, "vi")


def _backfill_script():
    import importlib.util
    from rawdesc_harness import ROOT
    spec = importlib.util.spec_from_file_location("rawdesc_backfill_q3", ROOT / "scripts" / "rawdesc_backfill.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: back-fill removed (Q1+Q3)")
def test_q3_backfill_rebuilds_vi_post_not_hand_edited(world):
    lid, before = _with_post(world, hand_edit=False)
    assert GOOD[0] not in before
    assert _backfill_script().main(["--db", world.path]) == 0
    assert GOOD[0] in world.desc(lid)
    assert GOOD[0] in (world.db.get_saved_post(lid, "vi") or "")


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: back-fill removed (Q1+Q3)")
def test_q3_backfill_keeps_hand_edited_post(world):
    lid, before = _with_post(world, hand_edit=True)
    assert _backfill_script().main(["--db", world.path]) == 0
    assert GOOD[0] in world.desc(lid), "the description is still written"
    assert world.db.get_saved_post(lid, "vi") == before


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: auto-fill removed (Q3)")
def test_q3_autofill_keeps_hand_edited_post(world):
    world.inline_spawn()
    lid, before = _with_post(world, hand_edit=True)
    need("db.rawdesc").autofill_if_empty(lid)
    assert GOOD[0] in world.desc(lid)
    assert world.db.get_saved_post(lid, "vi") == before


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: auto-fill removed (Q3)")
def test_q3_autofill_rebuilds_post_not_hand_edited(world):
    world.inline_spawn()
    lid, _ = _with_post(world, hand_edit=False)
    need("db.rawdesc").autofill_if_empty(lid)
    assert GOOD[0] in (world.db.get_saved_post(lid, "vi") or "")


# ---------------------------------------------------------------- Q5
@pytest.mark.skip(reason="DESCSRC Khanh 08/11: auto-fill removed; only the button spends the cap")
def test_q5_cap_shared_autofill_then_rewrite_button(world, monkeypatch):
    world.inline_spawn()
    monkeypatch.setenv("AI_BROKER_DAILY_CAP", "1")
    rawdesc = need("db.rawdesc")
    a = world.draft()
    submit(a)
    assert len(world.ai.calls) == 1
    b = world.listing(description="Mô tả cũ.")
    res = rawdesc.preview_rewrite(BROKER, b)
    assert not res["ok"] and res["kind"] == "cap", res
    assert res.get("error_vi")
    assert len(world.ai.calls) == 1


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: auto-fill removed; rewrite_from_source saved without preview")
def test_q5_cap_shared_rewrite_then_autofill(world, monkeypatch):
    world.inline_spawn()
    monkeypatch.setenv("AI_BROKER_DAILY_CAP", "1")
    rawdesc = need("db.rawdesc")
    b = world.listing(description="Mô tả cũ.")
    assert rawdesc.rewrite_from_source(BROKER, b, source="bot", confirm=True)["ok"]
    a = world.draft()
    submit(a)
    assert len(world.ai.calls) == 1 and world.desc(a) == ""


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: uses auto-fill and rewrite_from_source (saved without preview)")
def test_q5_cap_zero_means_no_ai_anywhere(world, monkeypatch):
    world.inline_spawn()
    monkeypatch.setenv("AI_BROKER_DAILY_CAP", "0")
    rawdesc = need("db.rawdesc")
    a = world.draft()
    submit(a)
    b = world.listing(description="")
    assert not rawdesc.preview_rewrite(BROKER, b)["ok"]
    assert not rawdesc.rewrite_from_source(BROKER, b, source="bot", confirm=True)["ok"]
    assert world.ai.calls == [] and world.desc(a) == "" and world.desc(b) == ""


def test_q5_old_cap_is_replaced_by_the_shared_ai_caps(world, monkeypatch):
    """SEC3a (10/11): the 300-a-day description cap is gone; the shared per-account caps replace it."""
    settings = need("db.settings")
    assert "DESC_AI_DAILY_CAP" not in settings.REGISTRY
    assert settings.get("AI_BROKER_DAILY_CAP") == 100 and settings.get("AI_RENTER_DAILY_CAP") == 10


# ---------------------------------------------------------------- switch off
@pytest.mark.skip(reason="DESCSRC Khanh 08/11: schedule_autofill removed (Q3)")
def test_flag_off_schedule_starts_nothing_and_writes_nothing(world, monkeypatch):
    rawdesc = need("db.rawdesc")
    started = []
    monkeypatch.setattr(rawdesc, "_spawn", lambda fn, *a, **k: (started.append(fn), fn(*a, **k)))
    monkeypatch.setenv("DESC_AI", "0")
    lid = world.listing(description="")
    rows_before = calls_rows(world.path)
    rawdesc.schedule_autofill(lid)
    assert started == [] and world.ai.calls == []
    assert world.desc(lid) == "" and calls_rows(world.path) == rows_before
    assert rawdesc.description_source(lid) in (None, "")


def test_flag_off_submit_path_writes_no_call_row(world, monkeypatch):
    world.inline_spawn()
    monkeypatch.setenv("DESC_AI", "0")
    lid = world.draft()
    assert submit(lid)["kind"] == "submitted"
    assert world.ai.calls == [] and calls_rows(world.path) == 0 and world.desc(lid) == ""
