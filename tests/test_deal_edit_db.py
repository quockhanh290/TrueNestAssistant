"""Database contract for round-one deal edits and cancellations."""
import json
import time

import pytest

from core import config
import db
import db.deals as deals_module
from deal30_old_helpers import truenest_client
from db.validate import FieldError


BROKER = 77001
OTHER = 77002


@pytest.fixture
def deal_db(tmp_path):
    path = str(tmp_path / "deal-edit.sqlite")
    db.init_db(path)
    db.get_or_create_broker(BROKER, "broker", "Broker", path=path)
    db.get_or_create_broker(OTHER, "other", "Other", path=path)
    return path


def make_deal(path, amount=1_000_000, *, listing=None, closed_at=None):
    return db.create_deal(BROKER, client_name="Khach", listing_id=listing,
                          commission_vnd=amount, closed_at=closed_at, path=path)


def make_tn_deal(path, amount=1_000_000, *, listing=None):
    """DEAL30: a deal whose renter came from TrueNest (the only kind that owes a fee), fee switch on."""
    return db.create_deal(BROKER, client_id=truenest_client(BROKER, path), client_name="Khach", listing_id=listing,
                          commission_vnd=amount, path=path)


@pytest.fixture(autouse=True)
def _fee_on(monkeypatch):
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")


def test_edit_amount_writes_old_and_new_value_and_both_fees_in_the_same_transaction(deal_db):
    deal_id = make_tn_deal(deal_db, 10_000_001)
    result = db.update_deal(deal_id, BROKER, BROKER, "web",
                            commission_vnd=10_000_004, path=deal_db)
    log = db.audit_for_admin(0, path=deal_db)
    assert result["changed"] == ["commission_vnd"]
    assert (log[0]["old_value"], log[0]["new_value"]) == ("10000001", "10000004")
    assert (log[0]["fee_old"], log[0]["fee_new"]) == (2_500_000, 2_500_001)


@pytest.mark.real_init_db
def test_deal_edit_migration_is_idempotent_and_keeps_existing_rows(deal_db):
    deal_id = make_deal(deal_db)
    db.update_deal(deal_id, BROKER, BROKER, "web", notes="before migrate", path=deal_db)
    before = db.audit_for_admin(0, path=deal_db)
    db.init_db(deal_db)
    db.init_db(deal_db)
    assert db.get_deal(deal_id, path=deal_db)["notes"] == "before migrate"
    assert db.audit_for_admin(0, path=deal_db) == before


def test_edit_with_same_value_changes_nothing_and_writes_no_log(deal_db):
    deal_id = make_deal(deal_db)
    before = db.get_deal(deal_id, path=deal_db)
    result = db.update_deal(deal_id, BROKER, BROKER, "bot",
                            commission_vnd=1_000_000, path=deal_db)
    assert result["changed"] == []
    assert db.get_deal(deal_id, path=deal_db) == before
    assert db.audit_for_admin(0, path=deal_db) == []


def test_edit_is_refused_when_paid(deal_db):
    deal_id = make_deal(deal_db)
    assert db.mark_deal_paid(deal_id, path=deal_db)
    with pytest.raises(db.DealConflictError, match="deal_paid"):
        db.update_deal(deal_id, BROKER, BROKER, "bot", commission_vnd=2_000_000, path=deal_db)
    assert db.get_deal(deal_id, path=deal_db)["commission_vnd"] == 1_000_000
    assert db.audit_for_admin(0, path=deal_db) == []


def test_cancel_is_refused_when_paid(deal_db):
    deal_id = make_deal(deal_db)
    db.mark_deal_paid(deal_id, path=deal_db)
    with pytest.raises(db.DealConflictError, match="deal_paid"):
        db.cancel_deal(deal_id, BROKER, BROKER, "web", path=deal_db)
    assert db.get_deal(deal_id, path=deal_db)
    assert db.audit_for_admin(0, path=deal_db) == []


def test_edit_and_cancel_are_refused_while_a_bill_is_waiting(deal_db):
    edit_id, cancel_id = make_deal(deal_db), make_deal(deal_db, listing="other")
    db.set_deal_bill_sent(edit_id, path=deal_db)
    db.set_deal_bill_sent(cancel_id, path=deal_db)
    with pytest.raises(db.DealConflictError, match="bill_pending"):
        db.update_deal(edit_id, BROKER, BROKER, "bot", notes="x", path=deal_db)
    with pytest.raises(db.DealConflictError, match="bill_pending"):
        db.cancel_deal(cancel_id, BROKER, BROKER, "bot", path=deal_db)
    assert db.audit_for_admin(0, path=deal_db) == []


def test_rejecting_a_bill_unlocks_the_deal(deal_db):
    deal_id = make_deal(deal_db)
    db.set_deal_bill_sent(deal_id, path=deal_db)
    assert db.clear_deal_bill_sent(deal_id, path=deal_db)
    assert db.update_deal(deal_id, BROKER, BROKER, "bot", notes="duoc",
                          path=deal_db)["changed"] == ["notes"]


@pytest.mark.parametrize("amount", [0, -1, 99_999, 5_000_000_001])
def test_zero_negative_and_out_of_range_amount_is_refused_on_edit(deal_db, amount):
    deal_id = make_deal(deal_db)
    with pytest.raises(FieldError):
        db.update_deal(deal_id, BROKER, BROKER, "web", commission_vnd=amount, path=deal_db)
    assert db.audit_for_admin(0, path=deal_db) == []


def test_edit_to_future_date_is_refused(deal_db):
    deal_id = make_deal(deal_db)
    with pytest.raises(FieldError) as exc:
        db.update_deal(deal_id, BROKER, BROKER, "web", closed_at=time.time() + 60, path=deal_db)
    assert (exc.value.field, exc.value.reason) == ("closed_at", "too_far")


def test_cancel_removes_the_row_and_keeps_a_full_snapshot_in_the_log(deal_db):
    deal_id = make_tn_deal(deal_db, 2_000_000)
    old = db.get_deal(deal_id, path=deal_db)
    assert db.cancel_deal(deal_id, BROKER, BROKER, "web", path=deal_db)
    log = db.audit_for_admin(0, path=deal_db)[0]
    assert db.get_deal(deal_id, path=deal_db) is None
    assert json.loads(log["old_value"]) == old == json.loads(log["snapshot"])
    assert (log["action"], log["field"], log["fee_old"], log["fee_new"]) == ("delete", "*", 500_000, 0)


def test_cancelled_deal_is_not_debt_and_does_not_block_reserve(deal_db):
    deal_id = make_tn_deal(deal_db)
    assert db.has_unpaid_debt(BROKER, path=deal_db)
    db.cancel_deal(deal_id, BROKER, BROKER, "bot", path=deal_db)
    assert not db.has_unpaid_debt(BROKER, path=deal_db)
    assert db.unpaid_deals(BROKER, path=deal_db) == []


def test_same_client_and_listing_can_be_recorded_again_right_after_cancel(deal_db):
    client = db.create_client(BROKER, "Khach", path=deal_db)
    first = db.create_deal(BROKER, client_id=client, listing_id="tg:again", commission_vnd=1_000_000, path=deal_db)
    assert db.cancel_deal(first, BROKER, BROKER, "web", path=deal_db)
    assert db.create_deal(BROKER, client_id=client, listing_id="tg:again", commission_vnd=1_000_000, path=deal_db)


def test_edit_does_not_move_created_at_so_the_30_day_rule_is_unchanged(deal_db):
    client = db.create_client(BROKER, "Khach", path=deal_db)
    deal_id = db.create_deal(BROKER, client_id=client, listing_id="tg:stable", commission_vnd=1_000_000, path=deal_db)
    before = db.get_deal(deal_id, path=deal_db)["created_at"]
    db.update_deal(deal_id, BROKER, BROKER, "web", notes="fixed", path=deal_db)
    assert db.get_deal(deal_id, path=deal_db)["created_at"] == before
    assert db.create_deal(BROKER, client_id=client, listing_id="tg:stable", commission_vnd=1_000_000, path=deal_db) is None


def test_mark_deal_paid_on_a_missing_or_already_paid_deal_does_nothing(deal_db):
    deal_id = make_deal(deal_db)
    assert not db.mark_deal_paid("deal:missing", path=deal_db)
    assert db.mark_deal_paid(deal_id, path=deal_db)
    assert not db.mark_deal_paid(deal_id, path=deal_db)


def test_log_rows_survive_deleting_the_deal(deal_db):
    deal_id = make_deal(deal_db)
    db.update_deal(deal_id, BROKER, BROKER, "web", notes="log", path=deal_db)
    db.cancel_deal(deal_id, BROKER, BROKER, "web", path=deal_db)
    assert len(db.audit_for_admin(0, path=deal_db)) == 2


def test_edit_by_another_broker_is_not_found_and_writes_no_log(deal_db):
    deal_id = make_deal(deal_db)
    assert db.update_deal(deal_id, OTHER, OTHER, "web", notes="forged", path=deal_db) is None
    assert db.get_deal(deal_id, path=deal_db)["notes"] == ""
    assert db.audit_for_admin(0, path=deal_db) == []


def test_audit_failure_rolls_back_the_deal_edit_in_the_same_transaction(deal_db, monkeypatch):
    deal_id = make_deal(deal_db)
    monkeypatch.setattr(deals_module, "_audit", lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("audit down")))
    with pytest.raises(RuntimeError, match="audit down"):
        db.update_deal(deal_id, BROKER, BROKER, "web", notes="must roll back", path=deal_db)
    assert db.get_deal(deal_id, path=deal_db)["notes"] == ""
    assert db.audit_for_admin(0, path=deal_db) == []


def test_fee_reconciliation_uses_each_deals_rounded_fee_and_persists_rate(deal_db, monkeypatch):
    ids = [make_tn_deal(deal_db, value, listing=f"tg:{i}")
           for i, value in enumerate((15_000_000, 8_000_000, 20_000_000))]
    before = sum(round(value * .25) for value in (15_000_000, 8_000_000, 20_000_000))
    db.update_deal(ids[0], BROKER, BROKER, "web", commission_vnd=12_000_000, path=deal_db)
    db.cancel_deal(ids[1], BROKER, BROKER, "web", path=deal_db)
    db.update_deal(ids[2], BROKER, BROKER, "web", commission_vnd=25_000_000, path=deal_db)
    audit = db.audit_for_admin(0, BROKER, path=deal_db)
    delta = sum(row["fee_new"] - row["fee_old"] for row in audit)
    after = sum(round(d["commission_vnd"] * .25) for d in db.unpaid_deals(BROKER, path=deal_db))
    assert (before, delta, after, before + delta) == (10_750_000, -1_500_000, 9_250_000, 9_250_000)
    assert sum(d["commission_vnd"] for d in db.unpaid_deals(BROKER, path=deal_db)) == 37_000_000
    assert all(row["fee_rate"] == .25 for row in audit)
    monkeypatch.setattr(config, "PLATFORM_FEE_RATE", .20)
    assert all(row["fee_rate"] == .25 for row in db.audit_for_admin(0, BROKER, path=deal_db))


def test_ownership_paid_bill_and_audit_guards_have_mutation_proofs(deal_db, monkeypatch):
    """In-process removals show why the normal guard tests must stay red."""
    paid_id, bill_id, owned_id = make_deal(deal_db), make_deal(deal_db, listing="bill"), make_deal(deal_db, listing="owned")
    db.mark_deal_paid(paid_id, path=deal_db)
    db.set_deal_bill_sent(bill_id, path=deal_db)
    monkeypatch.setattr(deals_module, "_EDIT_GUARDS", "1 = 1")
    db.update_deal(paid_id, BROKER, BROKER, "web", notes="paid mutation", path=deal_db)
    db.update_deal(bill_id, BROKER, BROKER, "web", notes="bill mutation", path=deal_db)
    assert db.get_deal(paid_id, path=deal_db)["notes"] == "paid mutation"
    assert db.get_deal(bill_id, path=deal_db)["notes"] == "bill mutation"
    monkeypatch.setattr(deals_module, "_OWNERSHIP_GUARD", "1 = ?")
    db.update_deal(owned_id, 1, 1, "web", notes="owner mutation", path=deal_db)
    assert db.get_deal(owned_id, path=deal_db)["notes"] == "owner mutation"
