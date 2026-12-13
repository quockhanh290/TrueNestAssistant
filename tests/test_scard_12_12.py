"""SCARD 12/12 (Khanh): a renter who opens /s/ from the renter bot's button sees the card of HIS booking for that page.

The bot button carries the booking code (/s/<token>?lang=..&b=<code>, the same 256-bit code /lich/ and
/s/<token>/booking-status already take). The server checks the code belongs to this page and the page is open, then
puts the visit's bookings on the app frame (data-bk-seed); the page's existing booking card code draws them from
/booking-status. A wrong code, another page's code, a closed page or no code = the page as before, nothing leaked.
Real paths: the server routes on a local port, handle_booking, feat_renter.on_start, the broker's tap and the renter
bot job feat_share_guest.share_guest_tick with a fake bot.
"""
import html
import json
import pathlib
import re
import sys
from contextlib import closing

import pytest

_FIX2 = str(pathlib.Path(__file__).resolve().parent / "acceptance" / "ux_fix2_2026_11_24")
if _FIX2 not in sys.path:
    sys.path.insert(0, _FIX2)

from fix2_harness import BROKER, Web, listing, post_book, share_page  # noqa: E402
import db  # noqa: E402

from test_webnotify_12_12 import BOT, TG, _start, _tick, _web_book, _web_book_many  # noqa: E402,F401


@pytest.fixture
def h(monkeypatch, tmp_path):
    from fix2_harness import world
    monkeypatch.setenv("RENTER_BOT_USERNAME", BOT)
    return world(monkeypatch, tmp_path, hour=8)


def _seed(page):
    m = re.search(r'data-bk-seed="([^"]*)"', page)
    return json.loads(html.unescape(m.group(1))) if m else None


def _get(path):
    with Web() as w:
        return w.call("GET", path)


# ---- the bot button --------------------------------------------------------------------------------------------------

def test_bot_button_carries_the_booking_code(h):
    b = _web_book()
    _start(TG, b["raw"]["web_notify"]["start"])
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    sent = _tick(h)
    assert len(sent) == 1, [m["text"] for m in sent]
    url = sent[0]["markup"].inline_keyboard[0][0].web_app.url
    assert f"/s/{b['token']}?lang=vi&b={b['code']}" in url, url
    assert url.endswith(b["code"]), url


def test_old_booking_without_id_keeps_the_old_url(h):
    from renter import feat_share_guest
    _text, url, _label = feat_share_guest.content({"token": "tok", "listing_id": None},
                                                  {"event": "cancelled", "lang": "en"})
    assert url.endswith("/s/tok?lang=en"), url


# ---- the page with the code ------------------------------------------------------------------------------------------

def test_page_with_the_code_seeds_this_renters_booking_and_status_answers(h):
    b = _web_book()
    status, page = _get(f"/s/{b['token']}?lang=vi&b={b['code']}")
    assert status == 200
    seed = _seed(page)
    assert seed == [{"l": b["lid"], "c": b["code"], "v": b["viewing_id"]}], seed
    with Web() as w:
        st, out = w.call("POST", f"/s/{b['token']}/booking-status", {"code": b["code"], "lang": "vi"})
    assert st == 200 and out["state"] == "pending" and out["text"], out
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    with Web() as w:
        st, out = w.call("POST", f"/s/{b['token']}/booking-status", {"code": b["code"], "lang": "vi"})
    assert st == 200 and out["state"] == "confirmed" and out["scheduled_at"], out


def test_many_homes_visit_seeds_every_home_of_the_visit(h):
    token, out = _web_book_many(2)
    codes = {x["booking_code"] for x in out["bookings"]}
    status, page = _get(f"/s/{token}?b={out['bookings'][0]['booking_code']}")
    assert status == 200
    seed = _seed(page)
    assert seed and {s["c"] for s in seed} == codes and len({s["l"] for s in seed}) == 2, seed


# ---- nothing leaks ---------------------------------------------------------------------------------------------------

def test_another_pages_code_is_not_drawn(h):
    mine = _web_book()
    lid = listing("SCARD Toa khac")
    other_token = share_page([lid])
    st, other = post_book(other_token, lid, lang="vi")
    assert st == 200
    status, page = _get(f"/s/{mine['token']}?b={other['booking_code']}")
    assert status == 200 and _seed(page) is None and other["booking_code"] not in page


@pytest.mark.parametrize("bad", ["A" * 43, "../../x", "", "x" * 200])
def test_wrong_or_malformed_code_gives_the_page_as_before(h, bad):
    b = _web_book()
    status, page = _get(f"/s/{b['token']}?b={bad}")
    assert status == 200 and _seed(page) is None and 'data-bk-seed="' not in page


def test_closed_page_with_a_code_is_the_expired_page(h):
    b = _web_book()
    with closing(db.connect()) as conn:
        conn.execute("UPDATE share_pages SET expires_at=1 WHERE token=?", (b["token"],))
        conn.commit()
    status, page = _get(f"/s/{b['token']}?b={b['code']}")
    assert status == 410 and b["code"] not in page and 'data-bk-seed="' not in page


def test_page_without_a_code_is_as_before(h):
    b = _web_book()
    status, page = _get(f"/s/{b['token']}?lang=vi")
    assert status == 200 and 'data-bk-seed="' not in page and b["code"] not in page


def test_page_script_merges_the_seed_into_the_booking_list():
    from webapp import share
    js = share.PAGE_JS
    assert "data-bk-seed" in js and "add.concat(a)" in js and "bkSeedGone" in js
    for word in ("fetch(", "window.Telegram"):
        assert word not in js.split("var bkSeed", 1)[1].split("function bkHost", 1)[0]


def test_scard2_card_look_default_is_pa4b(h):
    """SCARD2 12/12: Khanh chose «PA4b + thẻ chờ hiện giờ»: share.BK_LOOK = "4" is on every /s/ page."""
    from webapp import share
    assert share.BK_LOOK == "4"
    b = _web_book()
    status, page = _get(f"/s/{b['token']}?lang=vi&b={b['code']}")
    assert status == 200 and re.search(r'class="rt-app"[^>]*data-bk-look="4"', page)


def test_scard2_pending_status_carries_the_booked_day_and_band(h):
    """The «chờ» card shows the day + part of day the renter booked, in the booking form's words; no bare hour."""
    from webapp import share
    from db import share as share_db
    b = _web_book()
    st = share_db.booking_status(b["token"], b["code"])
    assert st["state"] == "pending" and st["pending_at"] and st["band"] in ("morning", "afternoon", "evening")
    out = share._status_reply(st, "vi")
    assert out["at_time"].startswith("từ ") and re.fullmatch(r"từ \d\d:\d\d", out["at_time"]), out
    assert out["at_day"].split(" · ")[0] in ("Sáng", "Chiều", "Tối") and re.search(r"\d\d/\d\d$", out["at_day"]), out
    assert "at_label" not in out and out["text"] == "Yêu cầu đang chờ môi giới xác nhận."


def test_scard2_look_css_uses_tokens_only_and_no_left_bar():
    from webapp import share
    css = "\n".join(line for line in share.PAGE_CSS.splitlines() if "bk-look" in line or "bk-card__ic" in line
                    or "bk-card__hd" in line)
    assert css.count('[data-bk-look="1"]') and css.count('[data-bk-look="2"]') and css.count('[data-bk-look="3"]') and css.count('[data-bk-look="4"]')
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", css)
    assert "border-left" not in css      # SHAREFIX 05/12 took the left colour bar off this card
    for tok in re.findall(r"var\((--[a-z0-9-]+)\)", css):
        assert tok.startswith(("--b-soon", "--b-open", "--st-soon", "--st-open", "--b-surface", "--b-primary", "--b-on-primary", "--bk-", "--f-body", "--f-num",
                               "--s-")), tok
