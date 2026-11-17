"""DATALOSS E5: deleting a listing photo asks once first, on the bot and in
the mini app, and the last photo follows the owner rule of 19/10.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Source (rule R8): E2E check E5 (TrueNestE2E scripts/e2e/scenarios/e.py,
docs/e2e-checks/E_S.md:70-81), run C:\\tmp\\e2e_run\\latest-report.json:
"gõ số là xóa ngay, không hỏi lại".  Code on main f030ddc:
  - bot: feat_listings._handle_photo_delete_answer (658-704) deletes the typed
    numbers at once and answers "còn 0 ảnh" + "Cần có ít nhất 1 ảnh để lưu
    tin." although it did save the listing with no photo;
  - web: api.delete_listing_photo (webapp/api.py:523-535) refuses the last
    photo with 400 while the bot deletes it: bot != web;
  - mini app: pages-forms.js photoPicker.remove (369-378) sends DELETE on the
    first tap of x, with no PF.confirm.  No automatic test here: the node page
    runner (clientbr_web/cbw_page.js) only fires addEventListener handlers and
    the picker uses host.onclick; gate round 1 adds that test (spec 6.3).
Owner rule 19/10 (memory project-photo-required-19-10): deleting down to the
last photo IS allowed, the listing keeps its status and is hidden from sending
until a photo is added ("Nháp · thiếu ảnh"), bot and web the same.  The E2E
check that wants the bot to refuse the last photo is wrong on that point
(see _spec_dataloss.md, question Q1).
"""
import pytest

import db
from media import photo_rules
from dl_harness import (OWNER, Harness, buttons, find_button, photo_total,
                        to_user)

KEEP = ("giữ",)
CONFIRM = ("xóa", "xóa")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _open_photos(h, lid):
    h.tap(OWNER, f"photos:{lid}:0:s:a")
    assert h.ctx(OWNER).user_data.get("photo_delete"), "setup: photo delete prompt not open"


def _confirm_button(out):
    for entry in reversed(to_user(out)):
        bs = buttons(entry)
        keep = [b for b in bs if any(w in (b.text or "").lower() for w in KEEP)]
        go = [b for b in bs if b not in keep and any(w in (b.text or "").lower() for w in CONFIRM)]
        if keep and go:
            return go[0], keep[0]
    return None, None


def test_bot_typed_number_asks_before_deleting(h):
    lid = h.listing(photos=3)
    _open_photos(h, lid)
    out = h.text(OWNER, "1")
    assert photo_total(lid) == 3, "photo deleted on the typed number, before any confirmation"
    go, keep = _confirm_button(out)
    assert go and keep, f"no confirm/keep buttons after typing a number: {[e.get('text') for e in to_user(out)]}"


def test_bot_keep_button_keeps_and_confirm_button_deletes(h):
    lid = h.listing(photos=3)
    _open_photos(h, lid)
    _go, keep = _confirm_button(h.text(OWNER, "1"))
    assert keep, "no keep button"
    h.tap(OWNER, keep.callback_data)
    assert photo_total(lid) == 3, "keep button deleted the photo"
    _open_photos(h, lid)
    go, _keep = _confirm_button(h.text(OWNER, "1, 2"))
    assert go, "no confirm button"
    h.tap(OWNER, go.callback_data)
    assert photo_total(lid) == 1, "confirm must delete exactly the two typed photos"
    # a second tap on the same (now old) confirm button deletes nothing more
    h.tap(OWNER, go.callback_data)
    assert photo_total(lid) == 1, "an old confirm button deleted again"


def test_bot_confirm_question_uses_the_broker_word(h):
    h.broker(OWNER, pronoun="chị")
    lid = h.listing(photos=2)
    _open_photos(h, lid)
    out = h.text(OWNER, "1")
    assert photo_total(lid) == 2, "deleted without asking: there is no question to read"
    texts = " ".join(e.get("text") or "" for e in to_user(out))
    assert texts, "no question"
    assert "anh" not in texts.lower().split(), f"broker chose 'chị' but the question says 'anh': {texts!r}"


def test_bot_last_photo_follows_owner_rule_19_10(h):
    lid = h.listing(photos=1)
    _open_photos(h, lid)
    out1 = h.text(OWNER, "1")
    go, _keep = _confirm_button(out1)
    assert go, "no confirm for the last photo"
    out2 = h.tap(OWNER, go.callback_data)
    row = db.get_listing(lid)
    assert photo_total(lid) == 0, "owner 19/10: the last photo may be deleted"
    assert row["status"] == "submitted", "owner 19/10: photo deletion never changes the status"
    assert not photo_rules.sendable(row["status"], 0)
    after = " ".join(e.get("text") or "" for e in to_user(out2))
    # the old sentence says the listing cannot be saved, but it was saved
    assert photo_rules.REASON_MESSAGES["no_photo"] not in after, (
        f"result still claims the listing cannot be saved: {after!r}")


def test_bot_last_photo_question_warns_more_than_a_normal_one(h):
    """The last photo hides the listing from sending: the question must say
    something the question for a non-last photo does not."""
    many = h.listing(photos=3)
    _open_photos(h, many)
    normal = " ".join(e.get("text") or "" for e in to_user(h.text(OWNER, "1")))
    h.ctx(OWNER).user_data.clear()
    one = h.listing(photos=1)
    _open_photos(h, one)
    last = " ".join(e.get("text") or "" for e in to_user(h.text(OWNER, "1")))
    assert photo_total(many) == 3 and photo_total(one) == 1, (
        "deleted without asking: these are result messages, not questions")
    assert normal and last, "no question text"
    extra = set(last.lower().split()) - set(normal.lower().split())
    assert len(extra) >= 3, f"last-photo question is not stronger: {last!r} vs {normal!r}"


def test_web_last_photo_delete_matches_the_bot(h):
    lid = h.listing(photos=1)
    entry = db.get_listing(lid)
    from media import listing_photos
    eid = listing_photos.list_entries(entry)[0]["id"]
    status, body = h.web("DELETE", f"/api/listing/{lid}/photo/{eid}")
    assert status == 200, f"web refuses the last photo ({status} {body}); the bot deletes it (owner 19/10: allowed)"
    assert photo_total(lid) == 0
    assert db.get_listing(lid)["status"] == "submitted"


# ----------------------------------------------------------------- controls
# Not xfail: pass on main and must stay green.

def test_control_skip_keeps_every_photo(h):
    lid = h.listing(photos=3)
    _open_photos(h, lid)
    h.text(OWNER, "bỏ qua")
    assert photo_total(lid) == 3
    assert not h.ctx(OWNER).user_data.get("photo_delete")


def test_control_web_delete_one_of_three(h):
    lid = h.listing(photos=3)
    from media import listing_photos
    eid = listing_photos.list_entries(db.get_listing(lid))[1]["id"]
    status, _body = h.web("DELETE", f"/api/listing/{lid}/photo/{eid}")
    assert status == 200
    assert photo_total(lid) == 2
