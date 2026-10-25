"""CLIENTBR-WEB gate round 3 (24/10/2026).

ACCEPTANCE FILE (rule R21): written by the gate.  Codex must not edit, rename,
skip or xfail it; make it pass by changing product code only.

NEW 1: a client whose stored choice is an "or more" value other than the 4PN+
chip (the bot paste stores "5+" for "cần 5PN", parser.parse_query, owner 24/10:
a single count from 4 to 10 is "n+") shows that choice as an extra chip on the
mini app edit form (pages-forms.js extraOptions, spec 3.1).  Saving the form
after adding another chip must send that stored value back as it is, so the
server keeps it; today the page turns every value that is not "studio" or "4+"
into Number(x), "5+" becomes NaN, JSON sends null and the server refuses the
whole save (db/clients.py _validated_choice_lists: null -> out_of_range).

NEW 2: owner 24/10 (gate round 2 R1 (b)): a text with one single bedroom count
from 4 to 10 stores "n+"; ranges and alternatives are recognised on bedroom
counts only.  Today the range/alternative detector of parser.parse_query takes
any punctuation between two digits followed by a bedroom unit, so an area
written just before the count ("80m2, 4PN", "100m2, 4 phòng ngủ") or a date
("1/11, 4PN") reads as an alternative and stores exact [4].
"""
import pytest

import db
from cbw_harness import FORM_GROUP, OWNER, SAVE_EDIT, Harness, chip_group, last_request

R3 = "CLIENTBR-WEB gate r3: "


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_edit_form_keeps_a_stored_or_more_choice_when_another_chip_is_added(h):
    cid = h.client(bedrooms=5, accepted_bedrooms=["5+"])
    assert db.get_client(cid)["accepted_bedrooms"] == ["5+"]
    res = h.edit_form(cid, [])
    chips = chip_group(res["snapshots"][-1]["html"])
    # db/client_rules.py bedroom_choice_text: "5+" -> "5PN+", shown as an extra chip
    assert chips.get("5PN+") is True, chips
    res = h.edit_form(cid, [{"chip": "3PN", "group": FORM_GROUP}, {"click": SAVE_EDIT}])
    put = last_request(res, "PUT", f"/api/client/{cid}")
    assert put is not None, res["requests"]
    sent = put["body"]["fields"].get("accepted_bedrooms")
    assert sent is not None and "5+" in sent and 3 in sent, put
    row = db.get_client(cid)
    assert sorted(map(str, row["accepted_bedrooms"])) == ["3", "5+"], row
    assert row["bedrooms"] == 3, row


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
def test_extra_chip_label_follows_its_own_value_whatever_the_stored_order(h):
    # db/client_rules.merge_requirements stores client_bedroom_choices(client) + ["studio"],
    # so a "5+" client who then also takes a studio is stored ["5+", "studio"];
    # bedroom_choice_labels returns the labels sorted (Studio first), and the page
    # picks labels[i] with i the index in the unsorted stored list.
    cid = h.client(bedrooms=5, accepted_bedrooms=["5+", "studio"])
    res = h.edit_form(cid, [])
    chips = chip_group(res["snapshots"][-1]["html"])
    # db/client_rules.py bedroom_choice_text: "5+" -> "5PN+", "studio" -> "Studio"
    assert chips.get("5PN+") is True and chips.get("Studio") is True, chips


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("need", ["Cần nhà 80m2, 4PN", "Cần căn 100m2, 4 phòng ngủ", "Dọn vào 1/11, 4PN"])
def test_one_count_after_an_area_or_date_still_gives_four_plus(h, need):
    row = h.bot_paste_client(OWNER, "Anh Tâm 0905111222 " + need)
    assert row is not None
    assert row["accepted_bedrooms"] == ["4+"], row


# CLIENTBR-WEB gate r4: strict xfail mark removed, the test passes on the lane.
@pytest.mark.parametrize("need", ["Cần nhà 12PN", "Cần nhà 12PN+", "Cần ít nhất 12 phòng ngủ"])
def test_bot_paste_of_a_count_above_ten_replies_like_main(h, need):
    # gate r2 R2 / spec 3.7: a count above ten stays as main handles it.  Main
    # d8ef632 (measured by the gate on a copy of main with this harness) saves
    # nothing and replies "Số phòng ngủ từ 0 đến 10 phòng, bạn nhập lại giúp em
    # nhé." (field label db/client_rules.py:165 "bedrooms": "từ 0 đến 10 phòng").
    # The lane's db/client_rules.read_client_requirements adds accepted_bedrooms
    # [12], db/clients._validated_choice_lists refuses it as accepted_bedrooms
    # out_of_range, and the FieldError escapes the bot handler: no reply at all.
    try:
        row = h.bot_paste_client(OWNER, "Anh Tâm 0905111222 " + need)
    except Exception as exc:  # the defect is a raise inside the bot handler
        raise AssertionError(f"bot paste raised {exc!r}") from exc
    assert row is None, row
    texts = [m.get("text") or "" for m in h.outbox]
    assert any("từ 0 đến 10 phòng" in t for t in texts), texts[-3:]


# Guards that stay green (gate r3 mutations G1 and G5 survived the round 2 tests):
# "từ aPN đến bPN" is the range a..b (gate r2 R1, parser.parse_query "tu ... den" loop);
# an "or more" phrase above ten stays as main reads it (gate r2 R2, spec 3.7).
@pytest.mark.parametrize("need,want", [("Cần 2PN hoặc 4PN", [2, 4]), ("Cần 2-4PN", [2, 3, 4]),
                                       ("Cần nhà 4PN, 80m2", ["4+"]),
                                       ("Cần từ 2PN đến 4PN", [2, 3, 4]),
                                       ])
def test_guard_bedroom_alternatives_and_single_count(h, need, want):
    row = h.bot_paste_client(OWNER, "Anh Tâm 0905111222 " + need)
    assert row is not None
    assert row["accepted_bedrooms"] == want, row
