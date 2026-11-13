"""RUIFIX7 E4 (bot side) - the T1 step and the deal_check message say "deposited / signed" the same way.

World-free: the two real bot builders (feat_renter.followup_content, feat_renter_outbox._content) are called with
their DB lookups replaced by fixed answers, so no server / event loop is left behind for the Playwright tests.
Web side: test_rf7_e_small.py::test_e4_web_t1_and_deal_screen_say_deposited_the_same_way.
"""
import json

import pytest

from rf7_harness import LANGS

RID = "rr:rf7e4000001"
KEY = "hk0000000001"
LID = "tg:rf7e4listing"


@pytest.fixture
def builders(monkeypatch):
    from renter import feat_renter
    from renter import feat_renter_outbox
    from renter import renter_deal_check
    from renter import renter_followup
    monkeypatch.setattr(renter_followup, "home_context", lambda uid, rid, key: {"listing_id": LID})
    monkeypatch.setattr(renter_followup, "seen_count", lambda rid, lid: 0)
    monkeypatch.setattr(feat_renter, "_followup_title", lambda lid, lang: "Home A")
    monkeypatch.setattr(renter_deal_check, "home_label", lambda lid, path=None: "Home A")
    from db import renter                      # RUIFIX8 gate: the deal_check message now carries the home's web key
    monkeypatch.setattr(renter, "offer_code", lambda rid, kind, target, path=None: KEY)
    return feat_renter, feat_renter_outbox


@pytest.mark.parametrize("lang", LANGS)
def test_e4_bot_t1_and_deal_check_say_deposited_the_same_way(builders, lang):
    feat_renter, feat_renter_outbox = builders
    _body, markup = feat_renter.followup_content(1, RID, KEY, lang, "progress", source="t1", debrief=False)
    t1 = [b.text for row in markup.inline_keyboard for b in row if ":d:" in (b.callback_data or "")]
    row = {"kind": "notice:deal_check", "payload": json.dumps({"listing_id": LID})}
    _b, mk = feat_renter_outbox._content(row, {"id": RID, "language": lang, "renter_telegram_id": 1})
    dc = [b.text for r in mk.inline_keyboard for b in r if (b.callback_data or "").split(":")[3:4] == ["d"]]
    assert len(t1) == 1 and len(dc) == 1, (t1, dc)
    assert t1 == dc, (lang, t1, dc)
