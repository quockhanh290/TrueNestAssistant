"""KHOREVIEW v2 L2: age of kho copies - ask, remind once, hide, conflicting answers (spec v2 0.2 D25-D28, 9).
Red on main: db/kho_age.py and the /api/admin/khoage, /api/admin/khostock routes do not exist.

Clock: listings are back-dated (created_at = updated_at = now - days, confirmed_at NULL) so that the public stock,
which is read at the real time, sees them as due exactly like kho_age.tick(now=...) does."""
import asyncio
import json
import sqlite3
import re
import time
from collections import defaultdict
from contextlib import closing
from types import SimpleNamespace

import pytest

from khoreview_harness import A, ADMIN, B, C, DAY, NAMES, OPS_TOKEN, BROKER_TOKEN, WEBAPP_URL, app, need, world  # noqa: F401


def ka():
    return need("db.kho_age")


def _age(world, lid, days, confirmed_days=None):
    ts = time.time() - days * DAY
    conf = None if confirmed_days is None else time.time() - confirmed_days * DAY
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=? WHERE id=?",
                     (ts, ts, conf, lid))
        conn.commit()


def _asks(world):
    return world.rows("SELECT listing_id, broker_id, reminded_at IS NOT NULL AS reminded, hidden_at IS NOT NULL AS"
                      " hidden, closed_reason FROM kho_age_asks ORDER BY listing_id")


def _reminders(world):
    rows = world.rows("SELECT ntype, payload FROM outbox_notifications WHERE ntype='kho_stale_remind'"
                      " ORDER BY created_at") if world.rows(
        "SELECT name FROM sqlite_master WHERE name='outbox_notifications'") else []
    return [json.loads(r["payload"]) for r in rows]


class Wire:
    def __init__(self):
        self.calls = []

    def __call__(self, token, method, payload):
        self.calls.append((token, method, payload))
        return {"ok": True, "result": {"message_id": len(self.calls)}}


@pytest.fixture
def wire(monkeypatch, world):
    from core import config
    import tgkit.admin_notify as an
    w = Wire()
    monkeypatch.setattr(an, "_post", w)
    monkeypatch.setattr(config, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    return w


def test_threshold_is_the_shared_refresh_window(world, monkeypatch):
    from db import today
    assert ka().threshold_days() == today.REFRESH_AFTER_DAYS == 14
    monkeypatch.setattr(today, "REFRESH_AFTER_DAYS", 10)
    assert ka().threshold_days() == 10                                  # read at call time (spec v2 9.2)


def test_ask_opens_for_due_copies_only_and_sends_nothing_at_once(world):
    world.add("kx", A, ["X1"])
    world.add("ky", B, ["Y1"])
    _age(world, "kx", 15)
    _age(world, "ky", 3)
    now = time.time()
    ka().tick(path=world.path, now=now)
    assert _asks(world) == [{"listing_id": "kx", "broker_id": A, "reminded": 0, "hidden": 0, "closed_reason": None}]
    assert _reminders(world) == []                                      # the ask = the existing stale flow (9.3.3)
    assert world.stock_ids() == ["kx", "ky"]


def test_remind_once_then_hide_after_three_days(world):
    # KHO-RULE (db/kho_age.py:85-86): a copy silent for >= threshold+5 = 19 days is hidden at once, so the
    # reminder path is only reachable for copies aged 14..18 days when the ask opens (here 15).
    world.add("kx", A, ["X1"])
    world.add("kz", A, ["Z1"])
    world.add("ky", B, ["Y1"])
    for lid in ("kx", "kz"):
        _age(world, lid, 15)
    now = time.time()
    ka().tick(path=world.path, now=now)
    ka().tick(path=world.path, now=now + 1 * DAY)
    assert _reminders(world) == []
    ka().tick(path=world.path, now=now + 2 * DAY)
    reminders = _reminders(world)
    assert len(reminders) == 1                                          # one row per broker, copies grouped
    assert reminders[0]["broker_id"] == A and sorted(reminders[0]["listing_ids"]) == ["kx", "kz"]
    ka().tick(path=world.path, now=now + 3 * DAY)
    assert [r["hidden"] for r in _asks(world)] == [0, 0]                # age 18 days: still under 19
    ka().tick(path=world.path, now=now + 4 * DAY)                       # age 19 days: hidden at once
    assert len(_reminders(world)) == 1                                  # reminded ONCE
    assert [r["hidden"] for r in _asks(world)] == [1, 1]
    assert world.stock_ids() == ["kx", "ky", "kz"]                      # the page reads the real clock: age 15
    for lid in ("kx", "kz"):
        _age(world, lid, 20)                                            # silent >= 19 days on the real clock
    assert world.stock_ids() == ["ky"]


def test_hidden_copy_returns_at_once_after_confirm(world):
    world.add("kx", A, ["X1"])
    _age(world, "kx", 20)
    now = time.time()
    for step in (0, 2, 5):
        ka().tick(path=world.path, now=now + step * DAY)
    assert world.stock_ids() == []
    from db import listing_rules
    result = listing_rules.refresh_listing(A, "kx", "available", source="web")
    assert result.get("ok"), result
    assert world.stock_ids() == ["kx"]                                  # dynamic: no tick needed (9.3.6)
    ka().tick(path=world.path, now=time.time())
    assert _asks(world)[0]["closed_reason"] == "confirmed"


def test_confirm_on_web_or_bot_makes_the_copy_fresh_again(world):
    # bot stale:ok and the web refresh both end in listing_rules.refresh_listing (spec v2 0.3); the ask closes.
    world.add("kx", A, ["X1"])
    _age(world, "kx", 20)
    ka().tick(path=world.path, now=time.time())
    from db import listing_rules
    assert listing_rules.refresh_listing(A, "kx", "available", source="bot").get("ok")
    ka().tick(path=world.path, now=time.time() + 2 * DAY)
    assert _asks(world)[0]["closed_reason"] == "confirmed"
    assert _reminders(world) == []


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id=None, text=None, reply_markup=None, **_kw):
        self.sent.append({"chat_id": chat_id, "text": text, "markup": reply_markup})
        return SimpleNamespace(message_id=len(self.sent), chat_id=chat_id, text=text)

    def __getattr__(self, name):                                         # other Bot API calls are no-ops
        if name.startswith("_"):
            raise AttributeError(name)

        async def noop(*_a, **_k):
            return None
        return noop


def _markup_data(markup):
    if markup is None:
        return []
    value = markup.to_dict() if hasattr(markup, "to_dict") else markup
    rows = value.get("inline_keyboard", []) if isinstance(value, dict) else []
    return [b.get("callback_data") or "" for row in rows for b in row]


def test_remind_dispatch_sends_each_broker_only_his_own_listings(world):
    world.add("kx", A, ["X1"])
    world.add("ky", B, ["Y1"], price_vnd=9_000_000)
    for lid in ("kx", "ky"):
        _age(world, lid, 15)                                            # 19+ days would hide at once (kho_age.py:85)
    now = time.time()
    ka().tick(path=world.path, now=now)
    ka().tick(path=world.path, now=now + 2 * DAY)
    assert len(_reminders(world)) == 2
    from broker_clients import feat_match
    bot = _Bot()
    app_ns = SimpleNamespace(user_data=defaultdict(dict), chat_data=defaultdict(dict), bot_data={}, bot=bot)
    ctx = SimpleNamespace(bot=bot, application=app_ns, user_data={}, chat_data={}, bot_data=app_ns.bot_data,
                          job_queue=None)
    asyncio.run(feat_match.process_outbox_notifications(ctx, _release_expired=False))
    to_a = [m for m in bot.sent if m["chat_id"] == A]
    to_b = [m for m in bot.sent if m["chat_id"] == B]
    assert len(to_a) == 1 and len(to_b) == 1, bot.sent
    first = to_a[0]["text"].splitlines()[0]
    assert first.startswith("1 tin của ")   # feat_match.py:1337 head
    assert first.endswith(" đã quá 14 ngày chưa xác nhận. Căn còn trống không?")
    assert any(d.startswith("stale:") for d in _markup_data(to_a[0]["markup"]))       # existing stale buttons
    assert NAMES[B] not in to_a[0]["text"] and "9tr" not in to_a[0]["text"]
    assert _reminders(world) and world.rows(
        "SELECT COUNT(*) AS n FROM outbox_notifications WHERE ntype='kho_stale_remind' AND sent_at IS NULL") == [{"n": 0}]


def _conflict(world):
    world.add("kA", A, ["S1", "S2", "Ua"])
    world.add("kB", B, ["S1", "S2", "Ub"], price_vnd=11_500_000)
    from db import same_unit
    assert same_unit.same_unit_groups(["kA", "kB"], world.path) == [["kA", "kB"]]   # rule F: one home
    assert world.stock_ids() == ["kB"]
    world.set_status("kA", "rented")                                   # A: "Đã thuê" today
    _age(world, "kA", 0)
    _age(world, "kB", 5, confirmed_days=1)                             # B: "Còn trống" yesterday


def test_rented_vs_available_hides_the_home_and_tells_khanh_once(world, wire):
    _conflict(world)
    assert world.stock_ids() == ["kB"]
    ka().tick(path=world.path, now=time.time())
    assert world.stock_ids() == []                                     # the whole home leaves the kho (D27)
    sends = [c for c in wire.calls if c[1] == "sendMessage"]
    assert len(sends) == 1
    token, _, payload = sends[0]
    assert token == OPS_TOKEN and payload["chat_id"] == ADMIN
    assert payload["text"] == ("Danh mục: một căn bị báo trái nhau (11,5tr · 2PN · 65m² · Hải Châu). 1 môi giới báo Đã "
                               "thuê, 1 môi giới báo Còn trống. Căn đã ẩn khỏi danh mục.")
    # OPSLOG 06/12 (Khanh): every ops message starts with one «Xem chi tiết» row -> /v3/admin/ops/<id>; the old row stays as is.
    rows = payload["reply_markup"]["inline_keyboard"]
    assert len(rows) == 2 and len(rows[0]) == 1 and rows[0][0]["text"] == "Xem chi tiết"
    assert re.fullmatch(re.escape(WEBAPP_URL) + r"/v3/admin/ops/[^/]+", rows[0][0]["web_app"]["url"])
    assert rows[1] == [{"text": "Xem tin cũ", "web_app": {"url": f"{WEBAPP_URL}/v2/admin/khoage"}}]
    ka().tick(path=world.path, now=time.time() + 60)
    assert len([c for c in wire.calls if c[1] == "sendMessage"]) == 1  # once
    assert world.stock_ids() == []


def test_admin_show_ends_the_hold(app, wire):
    w = app.world
    _conflict(w)
    ka().tick(path=w.path, now=time.time())
    status, data, _ = app.call("GET", "/api/admin/khoage", uid=ADMIN)
    assert status == 200, data
    [hold] = data["holds"]
    assert data["held_homes"] == 1 and data["held_30d"] == 1
    status, data, _ = app.call("POST", "/api/admin/khoage/hold", uid=ADMIN, body={"id": hold["id"], "action": "x"})
    assert status == 400 and data.get("error_vi")
    status, data, _ = app.call("POST", "/api/admin/khoage/hold", uid=ADMIN, body={"id": hold["id"], "action": "show"})
    assert status == 200, data
    assert w.stock_ids() == ["kB"]
    ka().tick(path=w.path, now=time.time() + 60)
    assert w.stock_ids() == ["kB"]                                     # not held again for the same answers
    assert app.call("POST", "/api/admin/khoage/hold", uid=9101, body={"id": hold["id"], "action": "show"})[0] == 403


def test_age_dashboard_counts(app):
    w = app.world
    for lid, days in (("k3", 3), ("k8", 8), ("k20", 15), ("k40", 40)):
        w.add(lid, A, [f"P{lid}"])
        _age(w, lid, days)
    now = time.time()
    ka().tick(path=w.path, now=now)
    status, data, raw = app.call("GET", "/api/admin/khoage", uid=ADMIN)
    assert status == 200, data
    assert data["threshold_days"] == 14
    assert data["buckets"] == {"le7": 1, "d8_14": 1, "d15_30": 1, "gt30": 1}
    assert (data["waiting"], data["will_hide"], data["hidden_stale"], data["held_homes"]) == (2, 0, 0, 0)
    assert {r["state"] for r in data["asking"]} == {"new"} and len(data["asking"]) == 2
    ka().tick(path=w.path, now=now + 2 * DAY)
    _, data, _ = app.call("GET", "/api/admin/khoage", uid=ADMIN)
    # 19+ days silent hides at once (kho_age.py:85): k40 is hidden, k20 (age 17) is reminded.
    assert (data["waiting"], data["will_hide"], data["hidden_stale"]) == (0, 1, 1)
    ka().tick(path=w.path, now=now + 5 * DAY)
    _, data, _ = app.call("GET", "/api/admin/khoage", uid=ADMIN)
    assert (data["waiting"], data["will_hide"], data["hidden_stale"]) == (0, 0, 2)
    assert data["buckets"] == {"le7": 1, "d8_14": 1, "d15_30": 1, "gt30": 1}          # hidden copies still counted
    assert "0909999999" not in raw and "Bach Dang" not in raw
    assert app.call("GET", "/api/admin/khoage", uid=9101)[0] == 403


def test_stock_numbers_follow_the_merge_formula(app):
    w = app.world
    w.add("kA", A, ["S1", "S2", "Ua"])
    w.add("kB", B, ["S1", "S2", "Ub"])
    w.add("kC", C, ["Uc"])
    status, data, raw = app.call("GET", "/api/admin/khostock", uid=ADMIN)
    assert status == 200, data
    assert (data["copies"], data["merged_groups"], data["merged_copies"], data["homes"]) == (3, 1, 2, 2)
    assert data["merge_rate"] == 0.67                                  # round(2 / 3, 2)
    assert len(data["new_14d"]) == 14 and sum(data["new_14d"]) == 3
    assert OPS_TOKEN not in raw
    assert app.call("GET", "/api/admin/khostock", uid=9101)[0] == 403
