"""NEW gate tests, REQSPECS-CLEAN round 1 (gate, 23/10/2026).

Each test reproduces a product bug found by the round 1 gate on the merged tree
(main af8b7c9 plus the lane diff). Strict xfail until fixed; the coordinator removes
the markers at merge. Synthetic phrases only, no RentInDanang post text.
"""
import pytest

import db
from intake import parser
from core import utils
from parity_helpers import web_call


# 1. A "small pet" phrase read small_only on main (parser.py parse_pet, branch
#    small\s*pets? on af8b7c9) and in the gate reference; the lane made it empty
#    unless a policy word is somewhere in the text. 7 RentInDanang posts moved
#    small_only -> empty ("Small pets only", "Support for small pets" shapes).
SMALL_ONLY = ["small pets only", "Support for small pets", "Small pets supported", "small pets"]


@pytest.mark.parametrize("text", SMALL_ONLY)
def test_rc_gate_small_pet_phrase_keeps_small_only(text):
    assert parser.parse_pet(text)[0] == "small_only"


# 2. On main, "on request" / "subject to approval" next to a pet word read ask
#    (parser.py parse_pet on af8b7c9). The lane deleted that rule: these now read
#    empty, or allowed when "allowed" is also present. 1 post moved ask -> empty.
ASK = ["pets on request", "pet approval on request", "pets allowed subject to approval"]


@pytest.mark.parametrize("text", ASK)
def test_rc_gate_on_request_reads_ask(text):
    assert parser.parse_pet(text)[0] == "ask"


# 3. Over-broad negation (M20 class): a pet word followed by "không" or "no"
#    about something else is read not_allowed, which inverts the meaning
#    (R17: an empty field beats a false value). On main all of these read allowed.
NOT_A_REFUSAL = ["thú cưng không vấn đề", "thú cưng không sao", "thú cưng không giới hạn",
                 "nuôi thú cưng không phụ thu", "pets: no extra fee", "no pet fee"]


@pytest.mark.parametrize("text", NOT_A_REFUSAL)
def test_rc_gate_negation_about_something_else_is_not_a_refusal(text):
    assert parser.parse_pet(text)[0] != "not_allowed"


# 4. The lane reads "ko nuôi" / "k nuôi" and "không + pet word", but not the short
#    forms "ko pet" / "k pet". 3 real "no pets" posts read empty instead of
#    not_allowed (the gate reference read them not_allowed).
KO_PET = ["ko pet", "k pet", "Không nhận xe điện, k pet", "ko thú cưng"]


@pytest.mark.parametrize("text", KO_PET)
def test_rc_gate_short_negation_with_pet_word_reads_not_allowed(text):
    assert parser.parse_pet(text)[0] == "not_allowed"


# 5. Vietnamese policy words missing from the lane's policy list. Owner Q6: a pet
#    word reads allowed with a policy word before or after it. These read allowed on
#    main and in the gate reference; the lane reads them empty (4 posts).
VI_POLICY = ["thân thiện với thú cưng", "chào đón thú cưng", "có thể nuôi thú cưng",
             "thú cưng thoải mái", "Okey pets"]


@pytest.mark.parametrize("text", VI_POLICY)
def test_rc_gate_common_policy_word_reads_allowed(text):
    assert parser.parse_pet(text)[0] == "allowed"


UNSET = 9_402_301


def _unset_broker():
    db.init_db()
    db.get_or_create_broker(UNSET, "rcgate", "RC gate")
    assert (db.get_broker(UNSET) or {}).get("pronoun") in (None, "")
    return UNSET


# 6. Owner Q4: a broker with no pronoun is addressed "bạn" everywhere. The pilot
#    end message (feat_match.py:935-939 passes utils.get_pronoun) coerces any value
#    outside anh / chị / anh/chị to "anh" (feat_payment.py:93), so the new "bạn"
#    default becomes "anh" again.
def test_rc_gate_pilot_end_text_uses_ban_for_unset_broker():
    from account import feat_payment
    text = feat_payment.pilot_ended_text("Free", utils.get_pronoun(_unset_broker()))
    # feat_payment.py:94 "Giai đoạn thử nghiệm đã kết thúc, {pronoun} nhé."
    assert text.startswith("Giai đoạn thử nghiệm đã kết thúc, bạn nhé.")


# 7. The client message (db/send_message.py:141) picks the client's address from the
#    broker pronoun: "anh" if pn == "anh" else "chị". With the new "bạn" default every
#    client of an unset broker is now called "chị" (it was "anh" on main). The lane
#    changed what renters read without a rule for it (R13 client text).
def test_rc_gate_client_message_does_not_guess_chi_for_unset_broker():
    from db.send_message import build_client_message
    msg = build_client_message({"name": "Lan"}, [], utils.get_pronoun(_unset_broker()), "vi")
    first = msg.splitlines()[0]
    # db/send_message.py:141 first line "Chào {cname}! Em có {n} căn hợp với nhu cầu của ..."
    assert "nhu cầu của chị" not in first


# 8. Owner Q4 says bot and mini app alike. GET /api/profile returns
#    b.get("pronoun") or "anh" (webapp/api_clients_deals.py:874), bypassing
#    utils.get_pronoun, so the mini app still shows an unset broker as "anh".
def test_rc_gate_web_profile_pronoun_default_is_ban():
    uid = _unset_broker()
    status, body = web_call("GET", "/api/profile", None, uid)
    assert status == 200
    # Owner Q6 (23/10, ERR1-CLEAN): an unset broker gets no pre-selected chip, so the
    # profile returns an empty pronoun; texts still address them as "bạn". Never "anh".
    assert body["pronoun"] == ""


# 9. G4 corpus: the lane's new year reading in parser.parse_deposit_lease accepts
#    "HĐ" only at the start or after . ! ? : ; / -, so a contract term after "|",
#    an en dash or a bullet is lost. 5 of 9,960 posts changed, all 5 worse
#    (4 times 12 -> empty, 1 time 36 -> empty), every one a real "HĐ 1 năm" or
#    "HĐ 3 năm" contract line.
HD_YEARS = [("10 triệu/tháng | HĐ 1 năm – cọc 1 tháng", 12),
            ("Full nội thất – HĐ 1 năm", 12),
            ("Giá 9 triệu/tháng – HĐ 3 năm.", 36)]


@pytest.mark.parametrize("text,months", HD_YEARS)
def test_rc_gate_contract_years_after_separator_are_read(text, months):
    got = parser.parse_listing(text)["fields"].get("min_lease_months")
    assert got == months
