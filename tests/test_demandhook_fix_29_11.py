"""DEMANDHOOK fix round (review of aabd27f9): regression tests for items 1-6 + invite-link script.

Each test goes through the product function the review named; items are numbered as in the brief.
"""
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

import db  # noqa: E402
from db import demand_counts, intake_events, remind_digests  # noqa: E402
from core import config  # noqa: E402

GATES = ROOT / "scripts" / "ops" / "demandhook_gates.py"
GROUP_MID = 2 ** 52 + 5          # core/group_intake.py:31 GROUP_MID_BASE = 2 ** 52


def _gates_mod():
    spec = importlib.util.spec_from_file_location("dh_gates_fix", GATES)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def dbpath(monkeypatch, tmp_path):
    path = os.path.join(str(tmp_path), "fix.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    return path


# ---------------------------------------------------------------- 1. buttons keep their place
def _brief(**kw):
    args = dict(
        today_lines=["• Tin cần làm mới — 5 căn quá 14 ngày"], sections=[],
        task_buttons=[], checklist_lines=["1. a", "2. b", "3. c"],
        checklist_buttons=[{"text": "Việc %d" % i, "callback_data": "chk:%d" % i} for i in range(3)],
        stale_count=5, notify_followup=True, notify_digest=True, stale_listing_ids=["L1"],
        demand_lines=["Hôm qua 12 người đang tìm thuê ở Đà Nẵng"],
        demand_buttons=[{"text": "📝 Chuyển tiếp thêm căn", "callback_data": "menu:new"}])
    args.update(kw)
    return remind_digests.build_morning_brief("anh", args.pop("today_lines"), args.pop("sections"), **args)


def test_block_button_and_digest_off_survive_four_stale_buttons_and_three_leftovers():
    text, specs = _brief()
    labels = [s["text"] for s in specs]
    assert "📝 Chuyển tiếp thêm căn" in labels, labels      # db/remind_digests.py reserved slot
    assert "Tắt bản tin sáng" in labels, labels            # db/remind_digests.py reserved slot
    assert labels.count("Xử lý tin cũ") == 1, labels
    assert len(specs) <= 6, labels                          # five old buttons + the block's one


def test_no_block_keeps_old_five_button_cap_and_digest_off():
    _text, specs = _brief(demand_lines=[], demand_buttons=[])
    labels = [s["text"] for s in specs]
    assert len(labels) == 5 and labels[-1] == "Tắt bản tin sáng", labels


# ---------------------------------------------------------------- 2. Hội An
def _window(districts):
    cell = {"districts": districts, "people": 9, "bed_min": 1, "bed_max": 2, "budget_bucket_m": 9}
    return {"windows": {"7d": {"people_total": 9, "cells": [cell]}}}


def test_hoi_an_is_a_district_everywhere(dbpath):
    assert demand_counts.canon_district("hoi_an") == "Hội An"
    assert demand_counts.canon_district("Hội An") == "Hội An"
    assert demand_counts.parse_area_code("ref_77__k_hoi_an") == "hoi_an"
    assert demand_counts.parse_area_code("k_nowhere") is None
    window = _window(["Hội An"])["windows"]["7d"]
    assert demand_counts.count_people(window, ["Hội An"]) == 9
    db.get_or_create_broker(8101, "hoian", "Hoi An MG")
    demand_counts.set_area_code(8101, "hoi_an")
    text = demand_counts.onboarding_text(_window(["Hội An"]), 8101, "anh")
    assert text and "có tính Hội An" in text and "9 người" in text, text


# ---------------------------------------------------------------- 3 + 4. file checks
def _file(tmp_path, **over):
    import datetime as dt
    now = dt.datetime(2026, 11, 29, 8, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    data = {"schema": 1, "generated_at": now.isoformat(), "windows": {"24h": {"people_total": 3, "cells": []}}}
    data.update(over)
    path = tmp_path / "c.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return str(path), now.timestamp()


def test_future_stamp_beyond_five_minutes_is_broken(tmp_path):
    path, ts = _file(tmp_path)
    assert demand_counts.load_counts(path, now=ts - 4 * 60) is not None     # 4 min ahead: clock skew
    assert demand_counts.load_counts(path, now=ts - 6 * 60) is None         # 6 min ahead: broken
    assert demand_counts.load_counts(path, now=ts + 3600) is not None       # an hour old: still fresh


@pytest.mark.parametrize("schema", [True, 1.0, "1", None])
def test_schema_must_be_a_real_integer_one(tmp_path, schema):
    path, ts = _file(tmp_path, schema=schema)
    assert demand_counts.load_counts(path, now=ts) is None


def test_schema_integer_one_still_loads(tmp_path):
    path, ts = _file(tmp_path)
    assert demand_counts.load_counts(path, now=ts)["schema"] == 1


# ---------------------------------------------------------------- 5. A3 per saved listing
def _ev(uid, kind, at, **kw):
    assert intake_events.record_intake_event(broker_id=uid, kind=kind, received_at=at, **kw)


def test_a3_counts_listings_not_events(dbpath):
    uid, t = 8201, 1_700_000_000.0
    db.get_or_create_broker(uid, "u", "U")
    # listing L1: group post made of three events (text + two photos) in one batch -> counts once
    _ev(uid, "text", t + 1, message_id=GROUP_MID, batch_id="b1")
    _ev(uid, "photo", t + 2, message_id=GROUP_MID + 1, batch_id="b1")
    _ev(uid, "photo", t + 3, message_id=GROUP_MID + 2, batch_id="b1")
    _ev(uid, "callback", t + 10, callback_data="cfm:save:L1")
    _ev(uid, "callback", t + 11, callback_data="cfm:save:L1")                # double tap
    # listing L2: private post, then a typed answer (door awaiting) that must not enter the denominator
    _ev(uid, "text", t + 20, message_id=500)
    _ev(uid, "text", t + 21, message_id=501, door="awaiting")
    _ev(uid, "callback", t + 30, callback_data="stray:yes:L2")
    gate = _gates_mod().compute_gates(dbpath)[uid]["A3"]
    assert gate == pytest.approx(0.5), gate          # 1 of 2 saved listings came through a group


def test_a3_no_saved_listing_is_none(dbpath):
    uid = 8202
    db.get_or_create_broker(uid, "u", "U")
    _ev(uid, "text", 1_700_000_000.0, message_id=GROUP_MID)
    assert _gates_mod().compute_gates(dbpath)[uid]["A3"] is None


# ---------------------------------------------------------------- 6. A4 per listing
def test_a4_counts_only_questions_the_bot_asked(dbpath):
    uid, t = 8301, 1_700_000_000.0
    db.get_or_create_broker(uid, "u", "U")
    # L1: edit / add_hl / hl_done are the broker's own choice -> not questions -> quiet
    for i, data in enumerate(("cfm:edit:L1", "cfm:add_hl:L1", "cfm:hl_done:L1", "cfm:edit:L1")):
        _ev(uid, "callback", t + i, callback_data=data)
    _ev(uid, "callback", t + 10, callback_data="cfm:save:L1")
    # L2: two area taps -> 2 questions -> not quiet
    _ev(uid, "callback", t + 20, callback_data="cfm:area1:L2")
    _ev(uid, "callback", t + 21, callback_data="cfm:area2:L2")
    _ev(uid, "callback", t + 30, callback_data="cfm:save:L2")
    # L3: one area tap + one typed answer (door awaiting) = 2 questions -> not quiet
    _ev(uid, "callback", t + 40, callback_data="cfm:area0:L3")
    _ev(uid, "text", t + 41, message_id=9, door="awaiting")
    _ev(uid, "callback", t + 50, callback_data="stray:yes:L3")
    # L4: one question only -> quiet
    _ev(uid, "callback", t + 60, callback_data="cfm:area0:L4")
    _ev(uid, "callback", t + 70, callback_data="cfm:save:L4")
    gate = _gates_mod().compute_gates(dbpath)[uid]["A4"]
    assert gate == pytest.approx(0.5), gate          # L1, L4 quiet of four


def test_a4_double_save_tap_counts_the_listing_once(dbpath):
    uid, t = 8302, 1_700_000_000.0
    db.get_or_create_broker(uid, "u", "U")
    _ev(uid, "callback", t, callback_data="cfm:save:L1")
    _ev(uid, "callback", t + 1, callback_data="cfm:save:L1")
    assert _gates_mod().compute_gates(dbpath)[uid]["A4"] == 1.0


# ---------------------------------------------------------------- 8. invite link script
def _link(*args):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "ops" / "make_invite_link.py"), *args],
                          capture_output=True, text=True, encoding="utf-8", cwd=str(ROOT))


def test_invite_link_script_prints_and_validates():
    ok = _link("--bot", "@truenest_bot", "--ref", "123", "--area", "hoi_an")
    assert ok.returncode == 0 and ok.stdout.strip() == "https://t.me/truenest_bot?start=ref_123__k_hoi_an", ok
    ok2 = _link("--bot", "truenest_bot", "--ref", "ref_123", "--area", "ngu_hanh_son")
    assert ok2.stdout.strip() == "https://t.me/truenest_bot?start=ref_123__k_ngu_hanh_son", ok2
    bad = _link("--bot", "truenest_bot", "--ref", "123", "--area", "nowhere")
    assert bad.returncode == 2 and bad.stdout == "", bad
