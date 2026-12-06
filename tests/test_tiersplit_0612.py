"""TIERSPLIT acceptance (Khanh 06/12/2026).

1. Dashboard statistics (trend tiles, charts, month totals) are Premium: gate feature "dashboard" in db/gate.py
   FEATURE_TIER with the admin switch TIER_PREMIUM_DASHBOARD. The deal log and commission stay Free.
   Free opening Dashboard gets the shared tier refusal (dashboard_locked), shown as the existing Premium prompt.
   Trial (pilot mode, personal trial) still opens it.
2. Cross-broker for Free (Khanh 06/12 final): posting 3 uses for life, receiving unlimited (no consumption).
"""
import os
import re

import pytest

from core import config
import db
from db import gate, renter, settings, trial
from db.match import create_match_request
from webapp import api
from webapp import api_clients_deals as api2

FREE, OTHER, POSTER = 7101, 7102, 7103
ADMIN = 7999
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


@pytest.fixture
def world(tmp_path, monkeypatch):
    path = str(tmp_path / "tiersplit.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.delenv("UNLIMITED_TELEGRAM_IDS", raising=False)
    db.init_db()
    for uid in (FREE, OTHER, POSTER):
        db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    db.get_or_create_broker(renter.PLATFORM_BROKER_ID, "platform", "Platform")
    listing = db.create_listing(FREE, status="submitted",
                                parsed={"price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"},
                                raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
    return path, listing


def _today(uid):
    body, code = api.get_today(uid)
    assert code == 200, body
    return body


def _assert_locked(body):
    lock = body.get("dashboard_locked")
    assert lock, body.keys()
    assert lock["error"] == "tier_required" and lock["feature"] == "dashboard"
    assert lock["required_tier"] == "premium"
    assert lock["error_vi"] == "Thống kê Dashboard cần gói Premium."
    assert body["trends"] is None and body["month_summary"] is None


def _assert_open(body):
    assert body.get("dashboard_locked") is None
    assert isinstance(body["trends"], dict) and set(body["trends"]) == {"today", "7d", "30d"}
    assert isinstance(body["month_summary"], dict)


# ------------------------------------------------------------------ 1. Dashboard

def test_dashboard_is_a_premium_feature_with_admin_switch(world):
    path, _ = world
    assert gate.FEATURE_TIER["dashboard"] == "premium"
    assert gate.FEATURE_TIER["commission"] == "free"          # deal log + commission stay Free
    assert settings.get("TIER_PREMIUM_DASHBOARD", path) is True
    assert gate.feature_refusal(FREE, "dashboard") is not None
    assert gate.feature_refusal(FREE, "commission") is None


def test_free_cannot_see_dashboard_statistics_but_keeps_home(world):
    body = _today(FREE)
    _assert_locked(body)
    assert body["counts"]["listings"] == 1                   # home screen data is still served
    assert "today_items" in body and "viewings" in body


def test_free_can_still_record_and_list_deals(world):
    cid = db.create_client(FREE, name="Lan", requirements={"bedrooms": 2})
    body, code = api2.create_deal_api(FREE, {"client_id": cid, "commission_amount": 5_000_000})
    assert code in (200, 201), body
    lst, code = api2.list_deals_api(FREE)
    assert code == 200, lst
    assert lst.get("error") != "tier_required"


def test_premium_sees_dashboard(world):
    db.set_tier(FREE, "premium")
    _assert_open(_today(FREE))


def test_admin_switch_off_opens_dashboard_to_free(world):
    path, _ = world
    settings.set("TIER_PREMIUM_DASHBOARD", False, ADMIN, path=path)
    assert gate.feature_refusal(FREE, "dashboard") is None
    _assert_open(_today(FREE))
    settings.set("TIER_PREMIUM_DASHBOARD", True, ADMIN, path=path)
    _assert_locked(_today(FREE))


def test_pilot_mode_still_opens_dashboard(world):
    path, _ = world
    assert gate.set_pilot_mode(ADMIN, True, path=path)["kind"] == "ok"
    _assert_open(_today(FREE))


def test_personal_trial_still_opens_dashboard(world):
    assert gate.start_personal_trial(FREE)["kind"] == "started"
    _assert_open(_today(FREE))


def test_dashboard_screens_show_the_shared_premium_prompt():
    for rel in ("webapp/static/v3/pages-hub.js", "webapp/static/v2/pages-hub.js"):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
            src = fh.read()
        route = src[src.index("App.route('/dashboard'"):]
        m = re.search(r"if \(d\.dashboard_locked\) return [^;\n]*UI\.tierPrompt\(\{ code: 'tier_required'[^;\n]*"
                      r"data: d\.dashboard_locked", route)
        assert m, rel
        # the gate answers before any statistics block is drawn
        assert m.start() < route.index("UI.load(body") + 400 and m.start() < route.index("return dash" if "v3" in rel
                                                                                       else "dashboardToday(d) +"), rel
# ------------------------------------------------------------------ 2. cross-broker (Khanh chốt 06/12)
# Free: POSTING 3 uses for life (unchanged); RECEIVING unlimited, nothing consumed. Premium unlimited for both.
from db.match import create_match_request  # noqa: E402


def _request(owner):
    cid = db.create_client(owner, name="Lan", requirements={"bedrooms": 2, "district": "Hải Châu"})
    return create_match_request(owner, cid, "2PN Hải Châu")


def _propose(uid, listing):
    rid = _request(OTHER)
    hold = api.hold_xbroker_slot(uid, rid)
    if hold[1] != 200:
        return hold
    return api.submit_propose(uid, rid, [listing])


def test_trial_limits_post_three_receive_unlimited():
    assert trial.TRIAL_LIMITS["xbroker_post"] == 3
    assert trial.TRIAL_TIER["xbroker_match"] == "free"
    assert trial.TRIAL_TIER["xbroker_post"] == "premium"


def test_free_receiver_fourth_and_tenth_proposal_pass_without_consuming(world):
    _, listing = world
    for n in range(1, 11):
        body, code = _propose(FREE, listing)
        assert code == 200, (n, body)
    assert trial.get_trial_usage(FREE, "xbroker_match") == 0
    assert trial.check_trial(FREE, "xbroker_match") == (True, -1)


def test_free_receiver_with_old_used_count_is_not_blocked(world):
    _, listing = world
    for _ in range(5):                                   # a Free broker who used up the old 3 trials
        trial.increment_trial_usage(FREE, "xbroker_match")
    body, code = _propose(FREE, listing)
    assert code == 200, body


def test_free_lead_notice_has_no_trial_count(world):
    from db import matching
    assert matching.receiver_may_get_lead(FREE, {"broker_id": OTHER}) == (True, None)


def test_free_poster_fourth_post_still_refused(world):
    from db import xbroker
    for _ in range(2):
        trial.increment_trial_usage(POSTER, "xbroker_post")
    assert xbroker.posting_refusal(POSTER) is None              # 3rd post allowed
    trial.increment_trial_usage(POSTER, "xbroker_post")
    ref = xbroker.posting_refusal(POSTER)                       # 4th refused with the existing sentence
    assert ref == {"reason": "trial_exhausted",
                   "text_vi": "Đã dùng hết 3 lượt thử đăng tìm liên môi giới. Nâng gói Premium để đăng tiếp nhé."}


def test_premium_cross_broker_unlimited(world):
    db.set_tier(POSTER, "premium")
    for _ in range(5):
        trial.increment_trial_usage(POSTER, "xbroker_post")
    assert trial.check_trial(POSTER, "xbroker_post") == (True, -1)
    assert trial.check_trial(POSTER, "xbroker_match") == (True, -1)
