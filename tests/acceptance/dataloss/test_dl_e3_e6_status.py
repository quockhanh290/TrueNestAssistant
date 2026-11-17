"""DATALOSS E3 and E6: status changes and listing deletion.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Source (rule R8): E2E checks E3 and E6 (TrueNestE2E docs/e2e-checks/
E_S.md:47-57 and 83-94), run C:\\tmp\\e2e_run\\latest-report.json.

E6 is a wrong check (spec 5): the bot already asks once
(feat_listings.delete_listing 540-563, "✅ Xóa luôn" / "❌ Giữ lại") and the
mini app already asks with PF.confirm before PUT status=deleted
(pages-listings.js:73).  The check wants the API itself to hold a pending
confirmation, which is not how the repo rule works (CLAUDE.md A12: the mini
app asks with showConfirm).  The controls below pin today's bot behaviour.

E3 is not data loss: "🔑 Đã cho thuê" is undone by "✅ Đánh dấu còn trống"
(feat_listings.py:437-440) and db.set_listing_status (db/listings.py:212-256)
changes only status, updated_at and the audit row; the round trip keeps every
field (control below).  Whether it should ask first and invite "Ghi deal" is
owner question Q3; the one xfail test follows the recommendation (no
question, a "Ghi deal" button on the result).
"""
import pytest

import db
from dl_harness import OWNER, Harness, buttons, find_button, photo_total, stored, to_user



@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def test_rented_result_offers_record_deal(h):
    lid = h.listing()
    out = h.tap(OWNER, f"setstatus:{lid}:rented:0:s:a")
    assert db.get_listing(lid)["status"] == "rented"
    datas = [getattr(b, "callback_data", "") or "" for e in to_user(out) for b in buttons(e)]
    assert any(d.startswith("deal:") for d in datas), f"no Ghi deal button after Đã cho thuê: {datas}"


# ----------------------------------------------------------------- controls

def test_control_rented_round_trip_keeps_every_field(h):
    lid = h.listing(photos=3)
    before = dict(stored(lid))
    h.tap(OWNER, f"setstatus:{lid}:rented:0:s:a")
    assert db.get_listing(lid)["status"] == "rented"
    h.tap(OWNER, f"setstatus:{lid}:submitted:0:s:a")
    assert db.get_listing(lid)["status"] == "submitted"
    assert stored(lid) == before
    assert photo_total(lid) == 3


def test_control_bot_delete_asks_once_and_keep_keeps(h):
    lid = h.listing()
    out = h.tap(OWNER, f"delete:{lid}:0:s:a")
    assert db.get_listing(lid)["status"] == "submitted", "first tap must only ask"
    keep = find_button(out, "giữ lại")
    assert keep, "no Giữ lại button"
    h.tap(OWNER, keep.callback_data)
    assert db.get_listing(lid)["status"] == "submitted"


def test_control_bot_delete_confirm_deletes(h):
    lid = h.listing()
    out = h.tap(OWNER, f"delete:{lid}:0:s:a")
    go = find_button(out, "xoá luôn", "xóa luôn")
    assert go, "no Xóa luôn button"
    h.tap(OWNER, go.callback_data)
    assert db.get_listing(lid)["status"] == "deleted"
    status, _ = h.web("GET", f"/api/listing/{lid}")
    assert status == 404
