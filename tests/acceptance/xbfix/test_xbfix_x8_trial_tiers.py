"""XBFIX-1 item X8: Pro is unlimited for cross-broker matching, like Max (owner H14 21/10, again 25/10).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main dce9b81 (rule R8): db/trial.py:14 TRIAL_TIER["xbroker_match"]
= "max", so check_trial (db/trial.py:113-130) gives a Pro broker (True, 3);
GET /api/trial/xbroker_match (webapp/api.py:731-743) returns remaining 3 and
required_tier "max". E2E X8 measured the same: {'allowed': True, 'remaining':
3, 'required_tier': 'max'}. The proposal counting and the hold block (H15) are
held by tests/test_xbroker_trial.py (strict xfail today, their marks are
removed by the lane, see _spec_xbfix.md).
"""
import pytest

import db
from db import trial
from webapp import api
from xbfix_harness import HOLDER, OWNER, PROPOSER, XF, Harness


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OWNER, "anh", "pro")
    harness.broker(HOLDER, "anh", "max")
    harness.broker(PROPOSER, "anh", "free")
    yield harness
    harness.close()


def test_pro_broker_has_unlimited_cross_broker_matching(h):
    assert trial.check_trial(OWNER, "xbroker_match") == (True, -1)


def test_pro_trial_status_on_web_is_unlimited_and_names_pro(h):
    body, code = api.get_trial(OWNER, "xbroker_match")
    assert code == 200 and body["remaining"] == -1, body
    # TIERSPLIT 06/12 (365fe132, db/trial.py TRIAL_TIER): receiving cross-broker requests is unlimited on every plan,
    # so the gate names the "free" tier (it was "max", then "premium" after the two-plan switch).
    assert body["required_tier"] == "free", body


# ---------------------------------------------------------------- controls (green on main, must stay green)

def test_max_broker_stays_unlimited(h):
    assert trial.check_trial(HOLDER, "xbroker_match") == (True, -1)


def test_free_broker_still_starts_with_three_trials(h):
    """TIERSPLIT 06/12 (365fe132): RECEIVING (xbroker_match) is unlimited on Free too; the 3 uses for life moved to
    POSTING a request (xbroker_post)."""
    assert trial.check_trial(PROPOSER, "xbroker_match") == (True, -1)
    assert trial.check_trial(PROPOSER, "xbroker_post") == (True, 3)
    body, code = api.get_trial(PROPOSER, "xbroker_post")
    assert code == 200 and body["remaining"] == 3 and body["limit"] == 3
