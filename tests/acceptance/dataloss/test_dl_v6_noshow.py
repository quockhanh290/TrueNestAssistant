"""DATALOSS V6: "Khách không đến" on the bot asks once (as the mini app does),
and a client who did not come is put on the follow-up list.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Source (rule R8): E2E check V6 (TrueNestE2E docs/e2e-checks/R_V.md:350-364),
run C:\\tmp\\e2e_run\\latest-report.json: "mã đóng lịch ngay, chỉ 1 tin kết
quả" and "khách vắng mặt vào danh sách theo dõi: hiện có 0 mục".

Measured on main f030ddc:
  - bot: feat_viewings.vw_noshow (560-568) and vw_cancelrem (570-578) close
    the viewing on the first tap; write_core.close_viewing (277-321) never
    reopens a closed viewing, so one stray tap cannot be undone.  The mini
    app asks first: pages-lists.js:353-354 PF.confirm('Ghi khách không
    đến? ...') and PF.confirm('Huỷ lịch xem này? ...').  bot != app.
  - follow-up: db.today.followup_clients_for (49-77) takes urgent clients and
    clients silent > 3 days (owner 18/10).  A no-show changes nothing on the
    client, so a client contacted today stays off the list for 3 days.
    Owner question Q4; the follow-up tests follow the recommendation.
"""
import pytest

import db
from listings import write_core
from dl_harness import OWNER, Harness, buttons, followup_ids, to_user, viewing_row

BACK = ("quay lại", "giữ")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _setup(h):
    lid = h.listing()
    cid = h.client()
    vid = h.viewing(cid, lid)
    assert viewing_row(vid)["status"] == "scheduled"
    assert cid not in followup_ids(), "setup: a client contacted just now is not a follow-up"
    return lid, cid, vid


def _split(out):
    for entry in reversed(to_user(out)):
        bs = buttons(entry)
        back = [b for b in bs if any(w in (b.text or "").lower() for w in BACK)]
        go = [b for b in bs if b not in back]
        if back and go:
            return go, back[0]
    return [], None


@pytest.mark.parametrize("act", ["noshow", "cancelrem"])
def test_bot_reminder_close_asks_once_first(h, act):
    _lid, _cid, vid = _setup(h)
    out = h.tap(OWNER, f"vw:{act}:{vid}")
    assert viewing_row(vid)["status"] == "scheduled", f"vw:{act} closed the viewing on the first tap"
    go, back = _split(out)
    assert go and back, f"no confirm/back buttons: {[e.get('text') for e in to_user(out)]}"


def test_bot_noshow_back_keeps_and_confirm_records_once(h):
    _lid, _cid, vid = _setup(h)
    go, back = _split(h.tap(OWNER, f"vw:noshow:{vid}"))
    assert back, "no back button"
    h.tap(OWNER, back.callback_data)
    assert viewing_row(vid)["status"] == "scheduled", "back closed the viewing"
    go, _back = _split(h.tap(OWNER, f"vw:noshow:{vid}"))
    confirm = [b for b in go if "không đến" in (b.text or "").lower()] or go
    h.tap(OWNER, confirm[0].callback_data)
    row = viewing_row(vid)
    assert row["status"] == "cancelled"
    assert (row.get("notes") or "").splitlines().count(write_core.NO_SHOW_NOTE) == 1
    h.tap(OWNER, confirm[0].callback_data)                   # old button again
    assert (viewing_row(vid).get("notes") or "").splitlines().count(write_core.NO_SHOW_NOTE) == 1


@pytest.mark.parametrize("path", ["bot", "web"])
def test_noshow_client_is_a_followup_until_next_contact(h, path):
    _lid, cid, vid = _setup(h)
    if path == "bot":
        write_core.close_viewing(OWNER, vid, "no_show")      # bot handler's writer
    else:
        status, body = h.web("POST", f"/api/viewing/{vid}/cancel", {"no_show": True})
        assert status == 200, body
    assert viewing_row(vid)["status"] == "cancelled"
    assert cid in followup_ids(), f"{path}: a no-show client is not on the follow-up list"
    status, today = h.web("GET", "/api/today")
    assert status == 200
    assert cid in [f["id"] for f in today.get("followups") or []], "GET /api/today does not show the no-show client"
    db.touch_contact(cid, broker_id=OWNER)                   # broker called the client back
    assert cid not in followup_ids(), "a client contacted after the no-show is still listed"


# ----------------------------------------------------------------- controls
# Not xfail: pass on main and must stay green.

def test_control_plain_cancel_is_not_a_followup(h):
    _lid, cid, vid = _setup(h)
    status, body = h.web("POST", f"/api/viewing/{vid}/cancel", {})
    assert status == 200, body
    assert viewing_row(vid)["status"] == "cancelled"
    assert cid not in followup_ids(), "a plain cancel must not add a follow-up"


def test_control_web_noshow_is_idempotent(h):
    _lid, _cid, vid = _setup(h)
    s1, b1 = h.web("POST", f"/api/viewing/{vid}/cancel", {"no_show": True})
    s2, b2 = h.web("POST", f"/api/viewing/{vid}/cancel", {"no_show": True})
    assert (s1, s2) == (200, 200), (b1, b2)
    assert b1.get("changed") is True and b2.get("changed") is False
    assert (viewing_row(vid).get("notes") or "").splitlines().count(write_core.NO_SHOW_NOTE) == 1


def test_control_closed_client_is_never_a_followup(h):
    _lid, cid, vid = _setup(h)
    write_core.close_viewing(OWNER, vid, "no_show")
    db.update_client(cid, broker_id=OWNER, status="cancelled")
    assert cid not in followup_ids()
