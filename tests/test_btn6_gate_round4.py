"""Các contract BTN6 còn thiếu; mỗi mutation được kiểm tra đỏ ngay trong process."""
import asyncio
from types import SimpleNamespace
import datetime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import bot
from core import config
import db
from broker_clients import feat_clients
from broker_clients import feat_deals
from reminders import feat_evening
from broker_clients import feat_viewings
from db import vntime
from tgkit.keyboard_policy import assert_capped
from parity_helpers import bot_call


class Q:
    def __init__(self, data="", uid=1):
        self.data, self.from_user, self.markup, self.text, self.kw = data, SimpleNamespace(id=uid), None, "", {}
    async def answer(self): pass
    async def edit_message_text(self, text, **kw): self.text, self.kw, self.markup = text, kw, kw.get("reply_markup")
    async def reply_text(self, text, **kw): self.text, self.kw, self.markup = text, kw, kw.get("reply_markup")


def bs(m): return [b for row in m.inline_keyboard for b in row]
def cb(m): return {b.callback_data for b in bs(m) if b.callback_data}
def web(m): return [b.web_app.url for b in bs(m) if b.web_app]


def clients(n=20): return [{"id": f"cli:{i}", "name": f"Khách {i}", "status": "new"} for i in range(n)]
def listings(n=20): return [{"id": f"tg:{i}", "broker_id": 1, "view_count": 0, "status": "active", "parsed": {"building_name": f"Nhà {i}", "bedrooms": 2, "price_vnd": 12000000}} for i in range(n)]


def test_r1_r3_r4_client_list_and_more(monkeypatch):
    cs = clients()
    monkeypatch.setattr(feat_clients.db, "count_clients", lambda *a, **k: 20)
    monkeypatch.setattr(feat_clients.db, "list_clients", lambda *a, **k: cs)
    q = Q(); asyncio.run(feat_clients._send_client_list(q, 1, 0, "a", "a", False))
    assert sum(1 for x in bs(q.markup) if x.callback_data and x.callback_data.startswith("client:cli:")) <= 4
    assert "clients:more:a:a" in cb(q.markup)
    more = feat_clients._client_more_kb(cs[0])
    assert "client:note:cli:0" in cb(more)
    assert_capped(q.markup); assert_capped(more)


def test_r6_r7_viewing_list_app_and_more(monkeypatch):
    monkeypatch.setattr(feat_viewings, "_viewing_records", lambda uid: [("upcoming", {"id": f"vw:{i}", "client_name": "C", "scheduled_at": 1_800_000_000, "status": "scheduled"}) for i in range(20)])
    m = feat_viewings._viewings_list(1)[1]
    assert any("/viewings" in u for u in web(m)); assert "vw:more" in cb(m); assert_capped(m)


def test_r12_r13_commission_app_and_more(monkeypatch):
    ds = [{"id": f"deal:{i}", "client_name": "C", "closed_at": 1_800_000_000, "commission_vnd": 1_000_000} for i in range(20)]
    monkeypatch.setattr(feat_deals.deal_rules, "month_summary", lambda *a: {"deals": ds, "total_commission_vnd": 1, "fee_paid_vnd": 0, "fee_owed_vnd": 1})
    q = Q(); asyncio.run(feat_deals._send_commission(q, 1, "202610", False))
    assert any("/deals" in u for u in web(q.markup)); assert "cms:more:202610" in cb(q.markup); assert_capped(q.markup)
    # feat_deals.py:705 numbers each visible edit label with its deal row.
    assert [b.text for b in bs(q.markup) if b.callback_data and b.callback_data.startswith("deal:ed:")] == [
        "1. ✏️ Sửa / xóa giao dịch", "2. ✏️ Sửa / xóa giao dịch",
        "3. ✏️ Sửa / xóa giao dịch", "4. ✏️ Sửa / xóa giao dịch"]
    more = Q("cms:more:202610"); asyncio.run(feat_deals.cms_more(SimpleNamespace(callback_query=more), None))
    assert "deal:new" in cb(more.markup)


def test_r14_r15_r16_r17_and_r18_r19_r20_picker_contracts(monkeypatch):
    cs, ls = clients(), listings()
    monkeypatch.setattr(feat_viewings, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_deals, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_viewings.db, "get_listing", lambda lid: ls[0])
    monkeypatch.setattr(feat_viewings.db, "list_clients", lambda *a, **k: cs)
    q = Q("vw:lc:tg:0"); ctx = SimpleNamespace(user_data={})
    asyncio.run(feat_viewings.vw_from_listing(SimpleNamespace(callback_query=q), ctx))
    assert sum(bool(x.callback_data and x.callback_data.startswith("vw:cc:")) for x in bs(q.markup)) <= 4
    assert any("listing_id=tg%3A0" in u for u in web(q.markup))
    monkeypatch.setattr(feat_deals.db, "suggested_deal_pairs", lambda *a, **k: [])
    monkeypatch.setattr(
        feat_deals.db, "list_clients",
        lambda *a, **k: cs[:k.get("limit", len(cs))])
    q2 = Q("deal:new"); asyncio.run(feat_deals.deal_new(SimpleNamespace(callback_query=q2), SimpleNamespace(user_data={})))
    # feat_deals.py:346 caps the client query at four and preserves the app escape hatch.
    assert sum(bool(x.callback_data and x.callback_data.startswith("deal:mc:")) for x in bs(q2.markup)) <= 4
    assert any("/deals/new" in u for u in web(q2.markup))
    monkeypatch.setattr(feat_deals, "require_owned_client", lambda *a, **k: asyncio.sleep(0, result=cs[0]))
    monkeypatch.setattr(feat_deals.db, "search_listings", lambda *a, **k: ls)
    # BWFIX2 A: deal_pick_client also reads the client's sent/viewed/booked homes (no DB in this test).
    monkeypatch.setattr(feat_deals.deal_rules, "client_listing_links", lambda *a, **k: {})
    q3 = Q("deal:mc:cli:0"); c3 = SimpleNamespace(user_data={})
    asyncio.run(feat_deals.deal_pick_client(SimpleNamespace(callback_query=q3), c3))
    assert sum(bool(x.callback_data and x.callback_data.startswith("deal:ml:") and not x.callback_data.endswith(":none")) for x in bs(q3.markup)) <= 3
    assert any("client_id=cli%3A0" in u for u in web(q3.markup))
    q4 = Q(); c4 = SimpleNamespace(user_data={"scheduling": {"client_id": "cli:0", "listing_ids": []}})
    monkeypatch.setattr(feat_viewings, "_picker_candidates", lambda *a: ls)
    asyncio.run(feat_viewings._send_listing_picker(q4, c4, 1, c4.user_data["scheduling"]))
    assert sum(bool(x.callback_data and x.callback_data.startswith("vw:lpick:toggle:")) for x in bs(q4.markup)) <= 3
    assert any("client_id=cli%3A0" in u for u in web(q4.markup))
    # feat_viewings.py:293-301 lists only the three listings that have bot buttons.
    assert sum(1 for line in q4.text.splitlines() if line.startswith(("✅ ", "⬜ "))) == 3
    assert "Nhà 3" not in q4.text


def test_r21_r22_paste_budget_and_next(monkeypatch):
    q0, q1 = Q(), Q(); asyncio.run(feat_clients._paste_choice_page(q0, "budget", 0)); asyncio.run(feat_clients._paste_choice_page(q1, "budget", 1))
    assert "Trên 30tr" in {b.text for b in bs(q1.markup)}; assert any("clients:fixchoice:budget:1" == x for x in cb(q0.markup))
    assert_capped(q0.markup); assert_capped(q1.markup)


def test_r23_r24_r25_r26_date_time_all_reachable(monkeypatch):
    dates, times = set(), set()
    for page in (0, 1):
        q = Q(); asyncio.run(feat_viewings._send_date_picker(q, None, page)); assert_capped(q.markup); dates |= {x for x in cb(q.markup) if x.startswith("vw:date:")}
    for page in (0, 1):
        q = Q(); asyncio.run(feat_viewings._send_time_picker(q, None, page)); assert_capped(q.markup); times |= {x for x in cb(q.markup) if x.startswith("vw:time:")}
    assert len(dates) == 7 and len(times) == 8


def test_r27_r28_evening_html(monkeypatch):
    monkeypatch.setattr(feat_evening.db, "list_checklist", lambda uid: [{"kind": "call", "ref_id": "cli:1", "label": "A & <B>"}])
    q = Q(); asyncio.run(feat_evening.eve_now(SimpleNamespace(callback_query=q), None))
    assert "A &amp; &lt;B&gt;" in q.text and "A & <B>" in bs(q.markup)[0].text and q.kw.get("parse_mode") == "HTML"


def test_r29_digit_listing_id_is_not_page(monkeypatch):
    seen = {}
    monkeypatch.setattr(feat_clients, "_listing_clients_content", lambda uid, lid, page: (seen.update(lid=lid, page=page) or ("x", InlineKeyboardMarkup([]))))
    q = Q("lclients:tg:123456789012"); asyncio.run(feat_clients.listing_clients_cb(SimpleNamespace(callback_query=q), None))
    assert seen == {"lid": "tg:123456789012", "page": 0}


def test_r31_r32_client_more_actions():
    m = feat_clients._client_more_kb(clients(1)[0])
    assert "client:delete:cli:0" in cb(m) and "client:status:cli:0" in cb(m)
    assert "client:note:cli:0" in cb(m)


def test_vw_new_fresh_session_and_card_callback_use_right_client(monkeypatch):
    cs = clients(2)
    monkeypatch.setattr(feat_viewings, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_viewings.db, "list_clients", lambda *a, **k: cs)
    q = Q("vw:c:new"); ctx = SimpleNamespace(user_data={})
    asyncio.run(feat_viewings.vw_new_from_more(SimpleNamespace(callback_query=q), ctx))
    assert "vw:c:cli:0" in cb(q.markup)
    monkeypatch.setattr(feat_viewings, "require_owned_client", lambda *a, **k: asyncio.sleep(0, result=cs[0]))
    # GROUPC-2 ranks listings by fit from the database; this test has no database.
    monkeypatch.setattr(feat_viewings.viewing_rules, "viewing_listing_candidates", lambda *a, **k: [])
    pick = Q("vw:c:cli:0"); asyncio.run(feat_viewings.vw_from_client(SimpleNamespace(callback_query=pick), ctx))
    assert ctx.user_data["scheduling"]["client_id"] == "cli:0"
    # feat_viewings.py:716 reads the selected name from scheduling state.
    assert "Khách 0" in pick.text

    monkeypatch.setattr(feat_viewings.viewing_rules, "viewings_overview", lambda uid: {"upcoming": [{"id": "vw:1", "client_id": "cli:1", "client_name": "Khách 1", "scheduled_at": 1_800_000_000, "status": "scheduled", "listing_ids": []}], "awaiting_feedback": []})
    card = Q("vw:card:vw:1"); asyncio.run(feat_viewings.vw_card(SimpleNamespace(callback_query=card), SimpleNamespace(user_data={})))
    assert "vw:c:cli:1" in cb(card.markup)


def _router_cb(data, user_data, uid=1):
    def handler(update, ctx):
        ctx.user_data = user_data
        return bot.on_callback(update, ctx)
    return asyncio.run(bot_call(handler, uid, callback=data))


def test_vw_c_new_uses_real_callback_router(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "vw-new-router.db"))
    db.init_db()
    db.get_or_create_broker(1, "b1", "Broker 1")
    db.update_broker(1, tier="pro")
    cid = db.create_client(1, name="Lan")
    outbox = _router_cb("vw:c:new", {})
    callbacks = cb(outbox[-1]["markup"])
    # bot.py:1124 routes the literal payload "new" to the fresh client picker.
    assert f"vw:c:{cid}" in callbacks
    assert any(button.web_app and "/viewings/new" in button.web_app.url
               for button in bs(outbox[-1]["markup"]))


def test_r35_router_uses_tapped_client_not_stale_scheduling(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "vw-client-source.db"))
    db.init_db()
    db.get_or_create_broker(1, "b1", "Broker 1")
    db.update_broker(1, tier="pro")
    client_x = db.create_client(1, name="Khách X")
    client_y = db.create_client(1, name="Khách Y")
    state = {"scheduling": {"client_id": client_y, "client_name": "Khách Y"}}
    _router_cb(f"vw:c:{client_x}", state)
    day = vntime.today() + datetime.timedelta(days=1)
    _router_cb(f"vw:date:{day:%Y%m%d}", state)
    _router_cb("vw:time:0800", state)
    _router_cb("vw:lpick:done", state)
    _router_cb("vw:ok", state)
    saved = db.list_viewings(1, upcoming_only=False)
    # feat_viewings.py:94-100 makes the callback payload authoritative.
    assert len(saved) == 1
    assert saved[0]["client_id"] == client_x


def test_pending_then_feedback_then_rest_with_sixteen_scheduled(monkeypatch):
    scheduled = [{"id": f"scheduled:{i}", "status": "scheduled",
                  "client_name": f"S{i}", "scheduled_at": 1_800_000_000 + i}
                 for i in range(16)]
    pending = [{"id": f"pending:{i}", "status": "pending",
                "client_name": f"P{i}", "scheduled_at": 1_800_000_100 + i}
               for i in range(2)]
    feedback = [{"id": f"feedback:{i}", "status": "scheduled",
                 "client_name": f"F{i}", "scheduled_at": 1_700_000_000 + i}
                for i in range(2)]
    monkeypatch.setattr(feat_viewings.viewing_rules, "viewings_overview",
                        lambda uid: {"upcoming": scheduled + pending,
                                     "awaiting_feedback": feedback})
    records = feat_viewings._viewing_records(1)
    # feat_viewings.py:749-757 defines the required urgency order.
    assert [v["id"] for _, v in records[:4]] == [
        "pending:0", "pending:1", "feedback:0", "feedback:1"]
    text, markup = feat_viewings._viewings_list(1)
    assert [b.callback_data for b in bs(markup)[:4]] == [
        "vw:card:pending:0", "vw:card:pending:1",
        "vw:card:feedback:0", "vw:card:feedback:1"]
    assert text.index("P0") < text.index("F0")


def assert_in(value, values):
    assert value in values
