"""DATALOSS E10: a mini app edit form opened before a bot edit must not put
an old value back over the newer one without a word.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Source (rule R8): E2E check E10 (TrueNestE2E docs/e2e-checks/E_S.md:129-137),
run C:\\tmp\\e2e_run\\latest-report.json: "PUT mang giá cũ 9.5tr trả HTTP 200
và ghi giá về 9,500,000 không cảnh báo".

Measured on main f030ddc:
  - the real edit form sends ONLY the fields the broker changed
    (pages-forms.js:453 listingBody(values, changed, true), forms.js:198
    changedNames against the values loaded at open).  A stale form whose
    broker changed only the area sends {area_m2} and the bot's new price
    stays (control below).  The E2E payload "old price 9.5tr + area" cannot
    come from the real form: that half of E10 is a wrong check.
  - what is real: the broker changes the SAME field in the stale form.
    webapp/api.py:484-488 compares the sent value with the current row only
    (old == value -> skip), so 9.8tr typed over a form that showed 9.5tr
    replaces the bot's 10tr with no notice.  Owner question Q2; these tests
    follow the recommendation: the form sends, per changed field, the value it
    loaded ("expected"); when the row no longer holds that value the server
    writes nothing and answers 409 "conflict" with error_vi.
"""
import pytest

import db
from dl_harness import OWNER, Harness, stored



@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _bot_sets_price(h, lid, text="10tr"):
    h.tap(OWNER, f"editfield:{lid}:price_vnd:0:s:a")
    assert (h.ctx(OWNER).user_data.get("editing") or {}).get("field") == "price_vnd", "setup: bot price edit not open"
    h.text(OWNER, text)
    assert stored(lid)["price_vnd"] == 10_000_000, "setup: bot price edit did not save"


def test_stale_same_field_edit_is_refused_with_conflict(h):
    lid = h.listing()
    status, _ = h.web("GET", f"/api/listing/{lid}")          # app opens: 9.5tr
    assert status == 200
    _bot_sets_price(h, lid)                                  # bot: 10tr
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"price_vnd": 9_800_000},
        "expected": {"price_vnd": 9_500_000}})
    assert stored(lid)["price_vnd"] == 10_000_000, "stale form overwrote the newer bot price"
    assert status == 409, f"want 409 conflict, got {status} {body}"
    assert isinstance(body, dict) and body.get("error") == "conflict"
    assert (body.get("error_vi") or "").strip(), "conflict without a Vietnamese sentence"


def test_conflict_writes_nothing_of_the_request(h):
    lid = h.listing()
    _bot_sets_price(h, lid)
    status, _body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"area_m2": 45, "price_vnd": 9_800_000},
        "expected": {"area_m2": 40, "price_vnd": 9_500_000}})
    assert status == 409
    assert stored(lid)["area_m2"] == 40, "a conflicting request half-wrote the row"


def test_mini_app_form_sends_the_loaded_value_of_each_changed_field(h):
    lid = h.listing()
    res = h.run_page("/listings/:id/edit", {"id": lid},
                     [{"type": {"name": "area_m2", "value": "45"}},
                      {"click": "Lưu thay đổi"}])
    puts = [r for r in res["requests"] if r["method"] == "PUT"]
    assert puts, f"setup: the form sent no PUT ({res['clicked']})"
    body = puts[-1]["body"] or {}
    expected = body.get("expected") or {}
    assert set(expected) == set(body.get("fields") or {}), (
        f"expected must cover exactly the changed fields: {body}")
    assert float(expected["area_m2"]) == 40.0, f"expected must be the value loaded at open: {expected}"


# ----------------------------------------------------------------- controls
# Not xfail: pass on main and must stay green.

def test_control_stale_form_other_field_keeps_bot_price(h):
    lid = h.listing()
    _bot_sets_price(h, lid)
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"area_m2": 45}})
    assert status == 200, body
    assert stored(lid)["price_vnd"] == 10_000_000
    assert stored(lid)["area_m2"] == 45


def test_control_matching_expected_still_saves(h):
    lid = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid}", {
        "fields": {"price_vnd": 9_800_000},
        "expected": {"price_vnd": 9_500_000}})
    assert status == 200, body
    assert stored(lid)["price_vnd"] == 9_800_000


def test_control_request_without_expected_keeps_old_contract(h):
    """Old open forms (cached script) send no expected: keep saving as main."""
    lid = h.listing()
    _bot_sets_price(h, lid)
    status, _ = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": 9_800_000}})
    assert status == 200
    assert stored(lid)["price_vnd"] == 9_800_000
    assert db.get_listing(lid)["status"] == "submitted"
