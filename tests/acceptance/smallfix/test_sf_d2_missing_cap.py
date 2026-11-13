"""SMALLFIX D2 acceptance: the bot's "at most N question messages, then the
mini app form" cap reads config.MAX_MISSING_QUESTIONS instead of a fixed two
(gate round 0, G1). Behaviour at the default (2) does not change.

Owner 23/10 (round 0b): wire the constant in. Codex never edits this file
(R21).

Real path (rule R7): feat_intake._ask_missing, the function every intake
path calls to ask missing required fields (feat_intake.py:1393-1469; the
same entry tests/test_required_listing_specs.py:303 uses).

Sources (rule R8), measured 23/10 on f01dfb2:
  config.py:26 MAX_MISSING_QUESTIONS = 2 has no reader anywhere in the repo.
  feat_intake.py:1409-1422 hardcodes one message or a two-bin packing, each
    message at most 6 buttons; bedrooms (5 buttons) + furnishing (3) need
    two messages.
  owner 20/10 (memory project-overflow-to-miniapp-20-10): more than 2
    question messages hands off to the mini app form.
"""
import asyncio

import pytest

from core import config
from intake import feat_intake
from sf_harness import OWNER, Harness



@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _ask(h, lid, fields):
    ctx = h.ctx(OWNER)
    ctx.user_data.pop("awaiting", None)
    cursor = len(h.outbox)
    asyncio.run(feat_intake._ask_missing(OWNER, OWNER, lid, fields[0], ctx, fields[1:]))
    return ctx.user_data["awaiting"]["field"], h.texts(h.outbox[cursor:])


def test_cap_of_one_hands_two_message_questions_to_the_form(h):
    fields = ["bedrooms", "furnishing"]
    lid = h.listing(status="pending_info", drop=fields)
    # must-stay partner (passes on main): default 2 asks in the bot
    assert config.MAX_MISSING_QUESTIONS == 2
    field, text = _ask(h, lid, fields)
    assert field == "bedrooms" and "Căn còn thiếu" not in text, (field, text)
    lid2 = h.listing(status="pending_info", drop=fields)
    h.mp.setattr(config, "MAX_MISSING_QUESTIONS", 1)
    field, text = _ask(h, lid2, fields)
    # feat_intake.py:1409-1422 ignores the constant: still asks bedrooms
    assert field == "web_required_fields", (field, text)
    assert "Căn còn thiếu" in text, text


def test_cap_of_one_still_asks_a_single_message_in_the_bot(h):
    fields = ["furnishing", "available_from"]                 # 3 + 1 buttons
    lid = h.listing(status="pending_info", drop=fields)
    h.mp.setattr(config, "MAX_MISSING_QUESTIONS", 1)
    field, text = _ask(h, lid, fields)
    # must-stay-empty partner: one message fits, no handoff
    assert field == "furnishing" and "Căn còn thiếu" not in text, (field, text)
    # and the two-message case of the first test is the one that hands off
    lid2 = h.listing(status="pending_info", drop=["bedrooms", "furnishing"])
    field, _ = _ask(h, lid2, ["bedrooms", "furnishing"])
    assert field == "web_required_fields", field
