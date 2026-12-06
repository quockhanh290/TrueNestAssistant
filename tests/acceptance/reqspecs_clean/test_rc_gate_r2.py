"""NEW gate tests, REQSPECS-CLEAN round 2 (gate, 23/10/2026).

Each strict xfail test reproduces a product bug found by the round 2 gate on the merged
tree (main d6936a2 plus the lane diff). The coordinator removes the markers at merge.
The plain tests are guards that pass today and must keep passing after the fix.
Synthetic phrases only, no RentInDanang post text.
"""
import pytest

import db
from intake import parser
from core import utils

UNSET = 9_402_302
REASON_SEND = "REQSPECS-CLEAN gate r2: unset broker, tenant address must be anh/chị"
REASON_LEASE = "REQSPECS-CLEAN gate r2: HĐ n năm after a line break, an emoji or a word reads empty"


def _unset_broker():
    db.init_db()
    db.get_or_create_broker(UNSET, "rcgate2", "RC gate 2")
    assert (db.get_broker(UNSET) or {}).get("pronoun") in (None, "")
    return UNSET


# 1. Owner decision (brief round 2, item 10): when the broker has not chosen a pronoun,
#    the message the broker sends to a TENANT addresses the tenant as "anh/chị", never
#    "chị" alone and never "bạn". On main d6936a2 the builder is
#    db/send_message.py build_client_message, line 141:
#    "... nhu cầu của {'anh' if pn == 'anh' else 'chị'} đây ạ:". The lane fixed a copy of
#    the old function in feat_sendclient.py and a 12-line stub db/send_message.py made on
#    the old base 2d7f582; neither reaches main, where feat_sendclient only aliases the
#    db.send_message builder.
def test_rc_gate2_client_message_unset_broker_says_anh_chi():
    from db.send_message import build_client_message
    msg = build_client_message({"name": "Lan"}, [], utils.get_pronoun(_unset_broker()), "vi")
    assert msg.splitlines()[0] == "Chào Lan! Em có 0 căn phù hợp với nhu cầu của anh/chị đây ạ:"


def test_rc_gate2_bot_alias_unset_broker_says_anh_chi():
    from broker_clients import feat_sendclient
    msg = feat_sendclient._build_client_message({"name": "Lan"}, [], utils.get_pronoun(_unset_broker()), "vi")
    assert msg.splitlines()[0] == "Chào Lan! Em có 0 căn phù hợp với nhu cầu của anh/chị đây ạ:"


@pytest.mark.parametrize("pn", ["anh", "chị"])
def test_rc_gate2_client_message_chosen_pronoun_keeps_main_behaviour(pn):
    # Guard: a broker who chose anh or chị keeps today's behaviour on main.
    from db.send_message import build_client_message
    msg = build_client_message({"name": "Lan"}, [], pn, "vi")
    assert msg.splitlines()[0] == "Chào Lan! Em có 0 căn phù hợp với nhu cầu của anh/chị đây ạ:"


# 2. G4 corpus, round 1 item 2 not finished. parser.parse_deposit_lease still whitelists
#    what may stand before "hd" ((?:^|[|.!?:;/–—•\-])\s*hd\b, ^ without MULTILINE), so a
#    contract term on its own line, after an emoji or after a plain word is lost.
#    On the 9,960 RentInDanang posts: 2 posts 12 -> empty against main (a "HĐ 1 năm"
#    line after a line break, and after a pin emoji). Main reads all three below.
HD_YEARS = [("Giá 14 triệu/tháng\nHĐ 1 năm – cọc 1 tháng", 12),
            ("Giá 14tr 📌 HĐ 1 năm – cọc 1 tháng", 12),
            ("Nội thất đầy đủ HĐ 1 năm", 12)]


@pytest.mark.parametrize("text,months", HD_YEARS)
def test_rc_gate2_contract_years_after_any_boundary_are_read(text, months):
    assert parser.parse_listing(text)["fields"].get("min_lease_months") == months


@pytest.mark.parametrize("text", ["full HD 2 năm", "Tivi full HD 2 năm tuổi", "Màn hình Full HD 3 năm",
                                  "đã cho thuê 3 năm nay"])
def test_rc_gate2_screen_and_past_rental_years_stay_empty(text):
    # Guard: the only exclusions round 1 item 2 asked for.
    assert "min_lease_months" not in parser.parse_listing(text)["fields"]
