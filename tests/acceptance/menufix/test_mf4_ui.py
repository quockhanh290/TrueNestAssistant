"""MENUFIX item 4 (Khanh 10/11), mini app:
(a) the commission field of /v2/deals/<id> shows the amount with thousands separators in the same style as
    the other money fields (forms.js moneyFormat: 2000000 -> "2.000.000", used for every type:'money'
    field at forms.js:252); saving still stores the right whole number;
(b) /welcome while loading shows a skeleton shaped like the hub's loading skeleton (Khanh 10/11, Q1 = B:
    registered brokers land on the hub), not a list of avatar rows (today: UI.skRows(3,'av'), pages-hub.js:91/96).
Spec section 4. The /welcome tests check only the loading state and the unregistered card: GEOLITE changes
what a registered broker sees after loading (redirect to the hub), so nothing here depends on it.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Real path (R7): the real pages-lists.js / pages-hub.js routes in node (mf_page.js) against the real
webapp/server.py; deals are created with db.create_deal and read back with db.get_deal.
"""
import re

import pytest

import db
from mf_harness import Harness

STRANGER = 7899          # no broker row -> /api/today says registered=false (webapp/api.py today handler)


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _deal(h, amount):
    cid = h.client(name="Khách Hoa Hồng")
    deal_id = db.create_deal(7801, client_id=cid, commission_vnd=amount)
    assert db.get_deal(deal_id), "fixture: deal not stored"
    return deal_id


def _field_value(html, name):
    m = re.search(r'<input[^>]*\bname="' + name + r'"[^>]*>', html)
    assert m, f"no input {name} in page:\n{html[:2000]}"
    v = re.search(r'\bvalue="([^"]*)"', m.group(0))
    return v.group(1) if v else ""


def _puts(res):
    return [r for r in res["requests"] if r.get("method") == "PUT" and "/api/deal/" in (r.get("url") or "")]


def _stored(deal_id):
    return int(db.get_deal(deal_id)["commission_vnd"])


@pytest.mark.parametrize("amount,shown", [(2_000_000, "2.000.000"), (14_500_000, "14.500.000"),
                                          (950_000, "950.000")])
def test_mf4a_commission_field_shows_thousands_separators(h, amount, shown):
    # Expected text = forms.js moneyFormat (dot every 3 digits), the style of every other money field.
    # blocks: M4.1 keep esc(String(d.commission_vnd)) at pages-lists.js:530 (bare "2000000").
    deal_id = _deal(h, amount)
    res = h.run_page("/deals/:id", {"id": deal_id}, [])
    assert _field_value(res["snapshots"][-1]["html"], "commission_amount") == shown


def test_mf4a_untouched_formatted_amount_is_not_a_change(h):
    # edge: the field now reads "2.000.000" while the deal says 2000000; tapping save without editing
    # must not send a commission change. blocks: M4.2 format the display but keep the raw string compare
    # at pages-lists.js:513 (every save would rewrite the amount).
    deal_id = _deal(h, 2_000_000)
    res = h.run_page("/deals/:id", {"id": deal_id}, [{"click": "Lưu thay đổi"}])
    assert res["clicked"] == ["bottom:main"], res["clicked"]          # the save button was really pressed
    # pages-lists.js:551: nothing changed -> toast "Chưa có thay đổi để lưu." and no request.
    assert _puts(res) or any("Chưa có thay đổi" in t for t in res["toasts"]), res["toasts"]
    assert all("commission_amount" not in (r.get("body") or {}) for r in _puts(res)), _puts(res)
    assert _stored(deal_id) == 2_000_000


@pytest.mark.parametrize("typed", ["2.500.000", "2500000", "2,5tr"])
def test_mf4a_saving_a_new_amount_stores_the_whole_number(h, typed):
    # The three ways other money fields accept (forms.js moneyRead/moneyParse). blocks: M4.3 send the
    # formatted text through a parser that reads "2.500.000" as 2.5; M4.4 drop the save of the amount.
    deal_id = _deal(h, 2_000_000)
    res = h.run_page("/deals/:id", {"id": deal_id},
                     [{"type": {"name": "commission_amount", "value": typed}}, {"click": "Lưu thay đổi"}])
    assert _puts(res), (res["toasts"], res["requests"][-3:])
    assert _stored(deal_id) == 2_500_000, (typed, _puts(res))


# ---------------------------------------------------------------- (b) /welcome skeleton
def _loading(h, uid):
    res = h.run_page("/welcome", {}, [], uid=uid)
    return res["snapshots"][0]["html"], res["snapshots"][-1]["html"]


def _row_sig(html):
    """Skeleton shape: the ordered row classes inside the 'Đang tải' status regions."""
    assert 'aria-label="Đang tải"' in html, html[:1500]
    return re.findall(r'class="(tn-row[^"]*)"', html)


def test_mf4b_welcome_skeleton_is_shaped_like_the_hub(h):
    # Khanh 10/11 (MENUFIX Q1 = B): after GEOLITE a registered broker opening /welcome lands on the hub, so
    # the loading skeleton takes the hub's shape (Hôm nay + navigation rows, pages-hub.js:75-76), read live
    # from the hub's own loading snapshot, not pinned. blocks: M4.5 keep UI.skRows(3,'av'); a card-shaped
    # skeleton (option A).
    hub = h.run_page("/", {}, [], uid=7801)["snapshots"][0]["html"]
    hub_sig = _row_sig(hub)
    assert len(hub_sig) >= 3, hub[:1500]          # guard: the hub skeleton really has rows
    loading, _ = _loading(h, STRANGER)
    assert _row_sig(loading) == hub_sig, loading[:1500]
    assert "Hôm nay" in loading, loading[:1500]


def test_mf4b_welcome_skeleton_has_no_avatar_rows(h):
    # The welcome screen has no list and no avatar; a list skeleton promises content that never comes
    # (shots6 welcome-loading: 3 avatar rows). blocks: M4.5 and M4.6 (add the card but keep the rows).
    loading, _ = _loading(h, STRANGER)
    # (Q1 = B: the hub skeleton itself is a tn-rows list of tile rows, so only avatar rows are forbidden.)
    assert "tn-row--av" not in loading, loading[:1500]


def test_mf4b_unregistered_broker_still_gets_the_welcome_card(h):
    # must-stay (green on main): after loading, the welcome card with the bot button is shown (UI.load
    # replaces the skeleton; the node stub keeps the parent's first HTML, so only presence is checked).
    assert db.get_broker(STRANGER) is None
    _, settled = _loading(h, STRANGER)
    assert "Mở chat bot" in settled and "data-open-bot" in settled, settled[:1500]
