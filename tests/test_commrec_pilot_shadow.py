"""COMMREC 29/11 (Khanh, item 3): a TrueNest deal recorded in trial mode stores the fee it would have owed
(TRUENEST_FEE_RATE x commission) for statistics. Admin page only: never a debt, never in a broker answer."""
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))

import db  # noqa: E402
from db import gate  # noqa: E402
from deal30_harness import ADMIN, COMMISSION, OWNER, h, record, truenest_renter  # noqa: E402,F401


def _pilot_deal(h):
    lid = h.listing(building_name="Toà Dùng Thử")
    tn = truenest_renter(h, [lid])
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    return deal


def test_trial_truenest_deal_stores_shadow_fee_but_owes_nothing(h):
    deal = _pilot_deal(h)
    assert (deal["fee_reason"], int(deal["fee_vnd"] or 0)) == ("pilot", 0), deal
    assert deal["fee_shadow_vnd"] == round(COMMISSION * 0.25), deal
    assert db.unpaid_deals(OWNER) == [] and db.has_unpaid_debt(OWNER) is False
    assert gate.fee_owed_for_deal(deal) is False


def test_own_client_deal_has_no_shadow_fee(h):
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    cid = db.create_client(OWNER, name="Khách Riêng", phone="0911222333", status="new")
    _r, deal = record(h, client_id=cid, listing_id=h.listing(building_name="Toà Riêng"))
    assert (deal["fee_reason"], int(deal["fee_shadow_vnd"] or 0)) == ("own_client", 0), deal


def test_shadow_follows_commission_edit(h):
    deal = _pilot_deal(h)
    db.update_deal(deal["id"], OWNER, OWNER, "web", commission_vnd=20_000_000)
    assert db.get_deal(deal["id"])["fee_shadow_vnd"] == 5_000_000


def test_admin_page_sees_total_broker_never_does(h):
    deal = _pilot_deal(h)
    from webapp import api_admin, api_clients_deals
    body, status = api_admin.get_settings_api(ADMIN)
    assert status == 200 and body["pilot_fee_shadow"] == {"deals": 1, "total_vnd": 2_500_000}, body.get("pilot_fee_shadow")
    assert api_admin.get_settings_api(OWNER)[1] == 403
    for body, _s in (api_clients_deals.list_deals_api(OWNER), api_clients_deals.get_deal_api(OWNER, deal["id"])):
        text = json.dumps(body, ensure_ascii=False, default=str)
        assert "shadow" not in text and "3000000" not in text, text[:400]
