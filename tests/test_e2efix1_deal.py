"""E2EFIX1: a deal rents only its broker's attached listing."""
import db
import db.deals as deals
import pytest

A, B = 91011, 91012


@pytest.fixture(autouse=True)
def db_ready():
    db.init_db()


def _setup():
    db.get_or_create_broker(A, "a", "A")
    db.get_or_create_broker(B, "b", "B")


def _listing(owner, status="submitted"):
    return db.create_listing(owner, status=status,
                             parsed={"district": "Ngu Hanh Son", "bedrooms": 1},
                             photo_file_ids=["p"])


def test_deal_rents_owned_listing_and_cancel_does_not_reopen():
    _setup()
    lid = _listing(A)
    did = deals.create_deal(A, client_name="Khach", listing_id=lid,
                            commission_vnd=1_000_000)
    assert did and db.get_listing(lid)["status"] == "rented"
    assert deals.delete_deal(did)
    assert db.get_listing(lid)["status"] == "rented"


def test_foreign_listing_is_never_changed_by_deal():
    _setup()
    lid = _listing(B)
    did = deals.create_deal(A, client_name="Khach", listing_id=lid,
                            commission_vnd=1_000_000)
    assert did and db.get_listing(lid)["status"] == "submitted"


def test_duplicate_return_result_is_safe_and_reports_no_rental():
    _setup()
    client = db.create_client(A, "Khach")
    lid = _listing(A)
    first = deals.create_deal(A, client_id=client, listing_id=lid,
                              commission_vnd=1_000_000)
    assert first
    duplicate = deals.create_deal(A, client_id=client, listing_id=lid,
                                  commission_vnd=1_000_000,
                                  return_result=True)
    assert duplicate == {"deal_id": None, "listing_rented": False,
                         "listing_transition_failed": False}


def test_create_deal_path_rents_listing_in_same_database(tmp_path, monkeypatch):
    path = str(tmp_path / "deal-path.sqlite")
    db.init_db(path)
    db.get_or_create_broker(A, "a", "A", path=path)
    lid = db.create_listing(A, status="submitted", parsed={"district": "Hai Chau"},
                            path=path)
    result = deals.create_deal(A, client_name="Khach", listing_id=lid,
                               commission_vnd=1_000_000, path=path,
                               return_result=True)
    assert result["listing_rented"] is True
    assert db.get_listing(lid, path=path)["status"] == "rented"
    assert db.get_listing(lid) is None


def test_create_deal_path_foreign_listing_stays_unchanged(tmp_path, monkeypatch):
    path = str(tmp_path / "foreign-deal.sqlite")
    db.init_db(path)
    db.get_or_create_broker(A, "a", "A", path=path)
    db.get_or_create_broker(B, "b", "B", path=path)
    lid = db.create_listing(B, status="submitted", parsed={"district": "Hai Chau"},
                            path=path)
    result = deals.create_deal(A, client_name="Khach", listing_id=lid,
                               commission_vnd=1_000_000, path=path,
                               return_result=True)
    # db/listing_rules.py:130 and manual db/gate.py:92-99: ownership is shared.
    assert result["listing_rented"] is False
    assert db.get_listing(lid, path=path)["status"] == "submitted"


def test_listing_transition_failure_does_not_lose_deal_or_client_result(monkeypatch):
    _setup()
    client = db.create_client(A, "Khach")
    lid = _listing(A)
    with monkeypatch.context() as changed:
        import db.listing_rules as listing_rules
        changed.setattr(listing_rules, "change_listing_status",
                        lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
        result = deals.create_deal(A, client_id=client, listing_id=lid,
                                   commission_vnd=1_000_000,
                                   return_result=True)
    assert result["deal_id"] and not result["listing_rented"]
    assert result["listing_transition_failed"] is True
    assert db.get_deal(result["deal_id"])["listing_id"] == lid
    assert db.get_client(client)["status"] == "new"
