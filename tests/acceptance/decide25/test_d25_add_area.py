"""DECIDE25: "thêm Hải Châu" ADDS an area to the client need (owner 25/10, E2E C5).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision 25/10: "thêm <khu>" keeps the old area and adds the new one, and
matching uses both. Measured on main dce9b81 (rule R8):
read_client_requirements("thêm Hải Châu") == {"district": "Hải Châu"};
db.client_rules.merge_requirements (db/client_rules.py:431-497) replaces district
and ward and sets accepted_areas = [] whenever the edit names a district
(lines 452-455), so the old area is lost (E2E C5: Sơn Trà replaced by Hải Châu).
Storage convention for two areas (READER-EN2, commit c73ccc2): district and
ward empty, the areas in accepted_areas; matching reads accepted_areas first
(db/matching.py:308-312).
Real path: the bot edit step ("client:editfield:<id>:requirements" through
bot.on_callback, feat_clients.py:1361) and the typed text through bot.on_text,
which calls merge_requirements + db.update_client (feat_clients.py:1454-1457).
"""
import pytest

import db
from d25_harness import OWNER, XF, Harness

SON_TRA, HAI_CHAU = "Sơn Trà", "Hải Châu"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.broker(OWNER, "anh", "pro")
    harness.cid = db.create_client(
        OWNER, name="Khách C5", phone="0911000505", requirements_raw="2PN Sơn Trà 8-13tr",
        requirements={"bedrooms": 2, "accepted_bedrooms": [2], "district": SON_TRA,
                      "min_price": 8_000_000, "max_price": 13_000_000})
    yield harness
    harness.close()


def _edit_need(h, text):
    h.tap(OWNER, f"client:editfield:{h.cid}:requirements")
    h.text(OWNER, text)
    return db.get_client(h.cid, broker_id=OWNER)


def _areas(row):
    found = set()
    for item in [row.get("district")] + list(row.get("accepted_areas") or []):
        if isinstance(item, dict):
            item = item.get("district") or item.get("ward")
        if item:
            found.add(str(item))
    return found


def test_them_hai_chau_keeps_son_tra_and_adds_hai_chau(h):
    row = _edit_need(h, "thêm Hải Châu")
    assert _areas(row) == {SON_TRA, HAI_CHAU}, f"C5: areas after 'thêm Hải Châu' = {_areas(row)}"


def test_added_area_matches_listings_in_both_districts(h):
    son_tra = h.listing(OWNER, district=SON_TRA)
    hai_chau = h.listing(OWNER, district=HAI_CHAU)
    row = _edit_need(h, "thêm Hải Châu")
    from db import matching
    passed = {lid for lid in (son_tra, hai_chau)
              if matching._passes_hard(db.get_listing(lid), row)}   # db/matching.py:287
    assert passed == {son_tra, hai_chau}, f"C5: listings passing the area rule: {passed}"


def test_add_area_keeps_budget_and_bedrooms(h):
    row = _edit_need(h, "thêm Hải Châu")
    assert _areas(row) == {SON_TRA, HAI_CHAU}
    assert row.get("budget_max") == 13_000_000 and row.get("accepted_bedrooms") == [2], row


# ---------------------------------------------------------------- controls (green on main, must stay green)

def test_doi_sang_hai_chau_still_replaces_the_area(h):
    row = _edit_need(h, "đổi sang Hải Châu")
    assert _areas(row) == {HAI_CHAU}, _areas(row)


def test_them_without_an_area_leaves_the_area_alone(h):
    # rule R17: "thêm" before a non-area word must not touch the areas
    row = _edit_need(h, "thêm 1 phòng ngủ")
    assert _areas(row) == {SON_TRA}, _areas(row)
