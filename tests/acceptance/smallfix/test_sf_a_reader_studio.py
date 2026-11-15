"""SMALLFIX A1 acceptance: the renter reader (client_request.py) understands
"không cần studio" / "ko cần studio" and keeps studio as a choice in
"1PN hay studio đều được" / "studio cũng được, 1PN" (gate round 0, G1).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Real path (rule R7): client_request.parse_client_request is the reader's only
entry; it has no bot or web caller on f01dfb2 (callers are tests only), so the
function itself is the real path.

Sources (rule R8), measured 23/10 on f01dfb2:
  client_request.py:129 studio_negated = (not|no|khong) + optional phai|thue,
    so "khong can studio" is not a negation: "không cần studio, 2 phòng ngủ"
    reads bedrooms 0, options [0, 2]; "ko cần studio, cần 2PN" reads
    property_type studio.
  client_request.py:127-128 studio_alt needs or|hoac|/|,|- between studio and
    NPN, so "1PN hay studio đều được" reads options [1] and drops studio.
  owner 20/10 (memory project-match-fix-decisions-20-10 item 7): a client
    "studio hoặc 1PN" keeps each choice under its own rule.
  spec = _spec_smallfix.md section A.
"""
import pytest

from broker_clients import client_request as cr



def _beds(text):
    r = cr.parse_client_request(text)
    return r.get("bedrooms"), sorted(r.get("bedroom_options") or []), r.get("property_type")


def test_khong_can_studio_two_bedrooms_reads_two_bedrooms_only():
    # must-stay partners (pass on main): plain studio and "không phải studio"
    assert _beds("cần studio Sơn Trà 6tr") == (0, [0], "studio")
    assert _beds("không phải studio, 2 phòng ngủ")[:2] == (2, [2])
    assert _beds("khách cần 2PN, không cần studio")[:2] == (2, [2])
    # client_request.py:129 misses "khong can": reads (0, [0, 2], ...)
    got = _beds("không cần studio, 2 phòng ngủ, Hải Châu, 10tr")
    assert got[:2] == (2, [2]), got
    assert got[2] != "studio", got


def test_ko_can_studio_never_sets_studio_type():
    got = _beds("ko cần studio, cần 2PN")
    assert got[:2] == (2, [2]), got
    # client_request.py:129 + property type rule: reads property_type studio
    assert got[2] != "studio", got


def test_studio_also_ok_keeps_both_bedroom_choices():
    # must-stay partner (pass on main): "studio hoặc 1PN" keeps both
    assert _beds("studio hoặc 1PN, Hải Châu, 7tr")[1] == [0, 1]
    # must-stay-empty partner: a plain 1PN client gets no studio choice
    assert _beds("cần 1PN Hải Châu 7tr")[1] == [1]
    # client_request.py:127-128: "hay ... đều được" is not an alternative
    assert _beds("1PN hay studio đều được")[1] == [0, 1], _beds("1PN hay studio đều được")
    assert _beds("studio cũng được, 1PN Sơn Trà")[1] == [0, 1], _beds("studio cũng được, 1PN Sơn Trà")
