"""RENTERFIX4 (1): every renter is told when a request expires, with a way to start a new one."""
import pathlib
import sys

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("cb3", "contactlog", "clientbot", "compare", "s9"):
    sys.path.insert(0, str(_ACC / _sub))

import pytest  # noqa: E402

from cb3_harness import RENTER_TG, app, prod, rw  # noqa: E402,F401


def _expire(rw, rid):
    row = rw.q("SELECT expires_at FROM renter_requests WHERE id=?", rid)[0]
    rw.clock.t = row["expires_at"] + 60
    prod("db.renter_owner").sync_closed(now=rw.clock.t, path=rw.path)
    assert rw.q("SELECT status FROM renter_requests WHERE id=?", rid)[0]["status"] == "expired"


def _datas(call):
    markup = call["kw"].get("reply_markup")
    return [b.callback_data for row in (getattr(markup, "inline_keyboard", None) or []) for b in row
            if getattr(b, "callback_data", None)]


@pytest.mark.parametrize("lang", ["en", "vi", "ko", "zh", "ru"])
def test_expired_renter_without_any_liked_home_is_told_with_new_request_button(rw, lang):
    rid = rw.request(lang=lang)
    assert not rw.shortlist(rid)
    _expire(rw, rid)
    bot = rw.tick()
    calls = rw.told_calls(bot)
    t = prod("renter.renter_text")
    assert len(calls) == 1, [c["text"] for c in calls]
    assert "rb:new:go" in _datas(calls[0])
    assert t.get("btn_new_request", lang) in [
        b.text for row in calls[0]["kw"]["reply_markup"].inline_keyboard for b in row]


def test_expired_renter_is_told_only_once(rw):
    rid = rw.request(lang="en")
    _expire(rw, rid)
    bot = rw.tick()
    rw.clock.advance(hours=30)
    rw.tick(bot)
    assert len(rw.told(bot)) == 1
