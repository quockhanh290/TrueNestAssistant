"""H7: the morning brief block «👀 Khách xem căn hôm qua» (spec 3, 5.2; Khanh 8: Free + Premium, totals only, no
client names). Yesterday = 00:00-24:00 Vietnam time. Lines (approved draft 5.2, verbatim):
  👀 Khách xem căn hôm qua
  • {n} lượt mở link · {n} lượt bấm liên hệ · {n} lịch hẹn
  • Xem nhiều, chưa ai đặt lịch: {tên căn} ({n} lượt mở / 7 ngày) — {gợi ý}
Buttons: «Xem phễu» (Dashboard, seen=brief); with the hot line one more: «Sửa giá» / «Thêm ảnh» / «Gửi cho khách hợp».
Runs the real reminders.feat_remind_digests.run with a fake bot at 08:00 VN on Mon 07/12/2026."""
import asyncio
import datetime as dt
import re

import pytest

from h7_harness import (  # noqa: F401
    DAY, F, P, booking, click, client, listing, market, need, no_market, share, sql, vn, world,
)

MORNING = dt.datetime(2026, 12, 7, 8, 0)
YDAY = vn(2026, 12, 6, 15, 0)
HEAD = "👀 Khách xem căn hôm qua"
HOT_HEAD = "• Xem nhiều, chưa ai đặt lịch: "
HINT_BUTTONS = ("Sửa giá", "Thêm ảnh", "Gửi cho khách hợp")


def _active(world, *uids):
    for uid in uids:
        sql(world, "UPDATE brokers SET last_seen_at = ? WHERE user_id = ?", (vn(2026, 12, 6, 20, 0), uid))


def _brief(world, uid):
    from db import vntime
    from reminders import feat_remind_digests
    from reminders.feat_reminders import ReminderSender
    from reminder_helpers import FakeBot
    bot = FakeBot()
    now = MORNING.replace(tzinfo=vntime.VN_TZ)
    asyncio.run(feat_remind_digests.run(ReminderSender(bot), now))
    mine = [c for c in bot.calls if c[0] == uid]
    return mine


def _one(world, uid):
    mine = _brief(world, uid)
    assert len(mine) == 1, f"MG {uid} phải nhận đúng 1 bản tin sáng, nhận {len(mine)}"
    _chat, text, markup, _mode, _kw = mine[0]
    buttons = [b for row in (markup.inline_keyboard if markup else ()) for b in row]
    return text, buttons


def _web(button):
    return getattr(getattr(button, "web_app", None), "url", "") or ""


def _opens(world, token, broker, n, at, listing_id=None, prefix="v"):
    rec = need("db.funnel", "record_open")
    for i in range(n):
        assert rec(token, broker, listing_id=listing_id, visitor_key=f"{prefix}{i}", now=at + i * 60,
                   path=world.path) is True


@pytest.mark.parametrize("uid", [P, F], ids=["premium", "free"])
def test_yesterday_totals_block_for_free_and_premium(world, monkeypatch, uid):
    no_market(monkeypatch)
    _active(world, uid)
    listing(world, "LA", uid)
    listing(world, "LB", uid)
    share(world, "tMulti", uid, ["LA", "LB"])
    _opens(world, "tMulti", uid, 2, YDAY)
    _opens(world, "tMulti", uid, 1, vn(2026, 12, 5, 10, 0), prefix="old")      # two days ago
    _opens(world, "tMulti", uid, 1, vn(2026, 12, 7, 7, 30), prefix="today")    # this morning
    click(world, "tMulti", uid, "phone", YDAY + 600)
    booking(world, "tMulti", uid, "LA", YDAY + 1200)
    text, buttons = _one(world, uid)
    assert HEAD in text
    lines = text.splitlines()
    i = lines.index(HEAD) if HEAD in lines else next(k for k, ln in enumerate(lines) if HEAD in ln)
    assert lines[i + 1].strip() == "• 2 lượt mở link · 1 lượt bấm liên hệ · 1 lịch hẹn", lines[i:i + 3]
    assert HOT_HEAD not in text
    labels = [b.text for b in buttons]
    assert "Xem phễu" in labels, labels
    funnel_btn = next(b for b in buttons if b.text == "Xem phễu")
    url = _web(funnel_btn)
    assert "dashboard" in url and "seen=brief" in url, url
    assert not any(t in labels for t in HINT_BUTTONS), labels


def test_no_open_yesterday_means_no_block(world, monkeypatch):
    no_market(monkeypatch)
    _active(world, P)
    from db import vntime
    from reminder_helpers import create_viewing
    create_viewing(world.path, P, MORNING.replace(hour=10, tzinfo=vntime.VN_TZ))   # something else to say today
    listing(world, "LA", P)
    share(world, "tA", P, ["LA"])
    _opens(world, "tA", P, 3, vn(2026, 12, 5, 10, 0))
    click(world, "tA", P, "zalo", YDAY)                                         # a tap alone is not enough
    text, buttons = _one(world, P)
    assert "Khách xem căn" not in text
    assert "Xem phễu" not in [b.text for b in buttons]


def test_nothing_else_and_no_open_stays_silent(world, monkeypatch):
    no_market(monkeypatch)
    _active(world, P)
    assert _brief(world, P) == []


@pytest.mark.parametrize("case", ["price", "photos", "send"])
def test_hot_listing_line_and_its_button(world, monkeypatch, case):
    if case == "price":
        market(monkeypatch, 10_000_000, 5)
        listing(world, "LH", P, price=11_000_000, photos=6)
        hint, button = "Giá cao hơn thị trường ~10%", "Sửa giá"
    elif case == "photos":
        no_market(monkeypatch)
        listing(world, "LH", P, photos=3)
        hint, button = "Mới có 3 ảnh", "Thêm ảnh"
    else:
        no_market(monkeypatch)
        listing(world, "LH", P, photos=6)
        hint, button = "Khách mở nhưng chưa hẹn", "Gửi cho khách hợp"
    _active(world, P)
    share(world, "tH", P, ["LH"])
    _opens(world, "tH", P, 3, YDAY)
    _opens(world, "tH", P, 2, vn(2026, 12, 3, 10, 0), prefix="w")
    text, buttons = _one(world, P)
    assert HEAD in text
    hot_lines = [ln for ln in text.splitlines() if ln.startswith(HOT_HEAD)]
    assert len(hot_lines) == 1, text
    assert re.fullmatch(re.escape(HOT_HEAD) + r".+ \(5 lượt mở / 7 ngày\) — " + re.escape(hint), hot_lines[0].strip()), \
        hot_lines[0]
    labels = [b.text for b in buttons]
    assert "Xem phễu" in labels and button in labels, labels
    assert [t for t in HINT_BUTTONS if t in labels] == [button], labels


def test_brief_never_names_the_client(world, monkeypatch):
    no_market(monkeypatch)
    _active(world, P)
    listing(world, "LA", P)
    client(world, "CMINE", P, "Chị Mai Riêng")
    share(world, "tMine", P, ["LA"], client_id="CMINE")
    _opens(world, "tMine", P, 2, YDAY)
    click(world, "tMine", P, "phone", YDAY + 600, client_id="CMINE")
    text, _buttons = _one(world, P)
    assert HEAD in text
    # Only the funnel block is checked: the existing follow-up section of the brief names the broker's own
    # clients by design (not part of H7).
    block = text[text.index(HEAD):].split(chr(10) * 2)[0]
    assert block.strip() and "lượt mở link" in block, block
    assert "Mai Riêng" not in block, block
