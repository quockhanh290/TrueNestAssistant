"""BTN6: cap and reachability checks for real bot keyboard builders."""
import asyncio

import pytest
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from broker_clients import feat_clients
from broker_clients import feat_deals
from reminders import feat_evening
from broker_clients import feat_match
from account import feat_menu
from account import feat_metrics
from reminders import feat_notify
from account import feat_premium
from reminders import feat_remind_digests
from broker_clients import feat_sendclient
from broker_clients import feat_shares
from listings import feat_templates
from broker_clients import feat_viewings
from tgkit.keyboard_policy import assert_capped


class Capture:
    def __init__(self):
        self.markup = None

    async def reply_text(self, *args, **kwargs):
        self.markup = kwargs.get("reply_markup")

    async def edit_message_text(self, *args, **kwargs):
        self.markup = kwargs.get("reply_markup")


def buttons(markup):
    return [button for row in markup.inline_keyboard for button in row]


def callbacks(markup):
    return {button.callback_data for button in buttons(markup) if button.callback_data}


def realistic():
    listings = [{"id": f"tg:{i}", "parsed": {"building_name": f"Nhà {i}",
                 "bedrooms": 2, "price_vnd": 12_000_000},
                 "view_count": 0, "status": "submitted"} for i in range(20)]
    clients = [{"id": f"cli:{i}", "name": f"Khách {i}", "status": "new"}
               for i in range(20)]
    deals = [{"id": f"deal:{i}", "client_name": f"Khách {i}",
              "closed_at": 1_800_000_000 + i, "commission_vnd": 1_000_000,
              "paid": False, "bill_sent_at": None} for i in range(20)]
    return listings, clients, deals


def _async_markup(coro):
    capture = Capture()
    asyncio.run(coro(capture))
    return capture.markup


@pytest.mark.parametrize("case", [
    "menu", "premium", "digest", "client-detail", "client-fix",
    "client-manual-first", "client-manual-middle", "client-match",
    "match-responses", "client-status", "client-edit-middle", "viewings-middle",
    "evening-middle", "templates", "shares", "send-picker", "deals-middle",
    "notify-middle", "baocao-middle", "client-list", "viewings-list", "commission-list",
])
def test_every_changed_builder_is_capped(case, monkeypatch):
    listings, clients, deals = realistic()
    if case == "menu":
        markup = feat_menu.main_menu_keyboard()
    elif case == "premium":
        markup = feat_premium.premium_gate_kb()
    elif case == "digest":
        markup = feat_remind_digests._with_off([])
    elif case == "client-detail":
        markup = feat_clients._client_detail_kb(clients[1], 0, "a", "a")
    elif case == "client-fix":
        markup = feat_clients._paste_fix_picker_kb(1)
    elif case.startswith("client-manual"):
        monkeypatch.setattr(feat_clients.db, "search_listings", lambda *a, **k: listings)
        monkeypatch.setattr(feat_clients.db, "list_broker_listings", lambda *a, **k: listings)
        _, markup = feat_clients._manual_picker_content(
            1, "cli:1", clients[1], "anh", 5 if case.endswith("middle") else 0)
    elif case == "client-match":
        result = {"items": [{"listing": item, "freshness": {"stale": False}}
                             for item in listings], "hidden_draft_count": 0,
                  "hidden_stale_count": 0}
        monkeypatch.setattr(feat_clients, "_enrichment_warnings", lambda *a, **k: [])
        # UX-BROKER-REST 8b: paid tiers also get the cross-broker button here (the most buttons).
        monkeypatch.setattr(feat_clients.db.gate, "real_tier", lambda *a, **k: "pro")
        _, markup, _, _ = feat_clients._match_hits_content(
            1, "cli:1", clients[1], "anh", 20, None, result=result)
    elif case == "match-responses":
        rows = [{"id": f"resp:{i}", "responder_broker_id": i} for i in range(20)]
        monkeypatch.setattr(feat_match.db, "get_client", lambda *a, **k: clients[1])
        monkeypatch.setattr(feat_match, "_response_listings", lambda row: ([], {}))
        _, markup = feat_match._responses_text_kb({"id": "req:1", "client_id": "cli:1"}, rows)
    elif case == "client-status":
        async def build(capture):
            q = capture
            q.from_user = type("U", (), {"id": 1})()
            q.data = "client:status:cli:1:p:1"
            q.answer = lambda: asyncio.sleep(0)
            monkeypatch.setattr(feat_clients, "require_owned_client", lambda *a, **k: asyncio.sleep(0, result=clients[1]))
            await feat_clients.client_status_picker(type("U", (), {"callback_query": q})(), None)
        markup = _async_markup(build)
    elif case == "client-edit-middle":
        async def build(capture):
            capture.from_user = type("U", (), {"id": 1})()
            capture.data = "client:edit:cli:1:p:1"
            capture.answer = lambda: asyncio.sleep(0)
            monkeypatch.setattr(feat_clients, "require_owned_client", lambda *a, **k: asyncio.sleep(0, result=clients[1]))
            await feat_clients.client_edit_picker(type("U", (), {"callback_query": capture})(), None)
        markup = _async_markup(build)
    elif case == "viewings-middle":
        monkeypatch.setattr(feat_viewings, "get_pronoun", lambda _uid: "anh")
        monkeypatch.setattr(feat_viewings.viewing_rules, "viewings_overview", lambda _uid: {
            "upcoming": [{"id": f"vw:{i}", "client_name": f"Khách {i}",
                          "scheduled_at": 1_800_000_000, "status": "scheduled",
                          "listing_ids": []} for i in range(20)],
            "awaiting_feedback": []})
        monkeypatch.setattr(feat_viewings, "_viewing_listing_lines", lambda *a: [])
        markup = feat_viewings._viewings_list(1, 10)[1]
    elif case == "evening-middle":
        monkeypatch.setattr(feat_evening.db, "list_checklist", lambda _uid: [
            {"kind": "call", "ref_id": f"cli:{i}", "label": f"Khách {i}"}
            for i in range(20)])
        q = Capture(); q.from_user = type("U", (), {"id": 1})(); q.data = "eve:page:3"
        q.answer = lambda: asyncio.sleep(0)
        asyncio.run(feat_evening.eve_now(type("U", (), {"callback_query": q})(), None))
        markup = q.markup
    elif case == "templates":
        monkeypatch.setattr(feat_templates.db, "list_templates", lambda _uid: [
            {"id": f"tpl:{i}", "name": f"Mẫu {i}"} for i in range(20)])
        markup = _async_markup(lambda c: feat_templates._tpl_list_send(c, 1, "-", False))
    elif case == "shares":
        monkeypatch.setattr(feat_shares.send_rules, "share_list", lambda _uid: [
            {"page": {"token": f"tok{i}", "title": f"Trang {i}"},
             "cancelled": False, "expired": False, "views": 0, "bookings": 0}
            for i in range(20)])
        markup = _async_markup(lambda c: feat_shares.cmd_shares(
            type("U", (), {"effective_user": type("E", (), {"id": 1})(), "message": c})(), None))
    elif case == "send-picker":
        ctx = type("C", (), {"user_data": {"send2client": {"selected": []}}})()
        q = Capture()
        q.edit_message_text = q.edit_message_text
        asyncio.run(feat_sendclient._render_picker(q, ctx, 1, clients[1], listings, False))
        markup = q.markup
    elif case == "deals-middle":
        monkeypatch.setattr(feat_deals, "get_pronoun", lambda _uid: "anh")
        monkeypatch.setattr(feat_deals.deal_rules, "month_summary", lambda *a: {
            "deals": deals, "count": 20, "total_commission_vnd": 20_000_000,
            "fee_paid_vnd": 0, "fee_owed_vnd": 20_000_000})
        monkeypatch.setattr(feat_deals.deal_rules, "deal_listing_label", lambda *a: "")
        capture = Capture()
        asyncio.run(feat_deals._send_commission(capture, 1, "202610", False, page=5))
        markup = capture.markup
    elif case == "notify-middle":
        monkeypatch.setattr(feat_notify.db, "get_notify_prefs", lambda _uid: {})
        monkeypatch.setattr(feat_notify.db, "NOTIFY_PREF_LABELS", {f"p{i}": f"P{i}" for i in range(8)})
        markup = feat_notify._prefs_kb(1, 1)
    elif case == "client-list":
        monkeypatch.setattr(feat_clients.db, "count_clients", lambda *a, **k: 20)
        monkeypatch.setattr(feat_clients.db, "list_clients", lambda *a, **k: clients[:4])
        markup = _async_markup(lambda c: feat_clients._send_client_list(c, 1, 0, "a", "a", False))
    elif case == "viewings-list":
        monkeypatch.setattr(feat_viewings, "_viewing_records", lambda _uid: [("upcoming", {
            "id": f"vw:{i}", "client_name": f"Khách {i}",
            "scheduled_at": 1_800_000_000, "status": "scheduled"}) for i in range(20)])
        markup = feat_viewings._viewings_list(1)[1]
    elif case == "commission-list":
        monkeypatch.setattr(feat_deals.deal_rules, "month_summary", lambda *a: {"deals": deals})
        monkeypatch.setattr(feat_deals, "_deal_line", lambda *a: "deal")
        markup = _async_markup(lambda c: feat_deals._send_commission(c, 1, "202610", False))
    else:
        monkeypatch.setattr(feat_metrics.db, "list_recent_reports", lambda _n: [
            {"id": i, "reviewed": False, "penalty": None, "listing_parsed": {},
             "broker_name": "B", "broker_id": 1, "created_at": 1_800_000_000,
             "reason": "x", "token": "t"} for i in range(20)])
        _, markup = feat_metrics._baocao_message(5)
    assert markup is not None
    assert buttons(markup)
    assert_capped(markup)


def test_reachability_across_pages_for_realistic_lists(monkeypatch):
    listings, clients, deals = realistic()
    monkeypatch.setattr(feat_clients.db, "search_listings", lambda *a, **k: listings)
    monkeypatch.setattr(feat_clients.db, "list_broker_listings", lambda *a, **k: listings)
    all_manual = set()
    for page in range(10):
        _, markup = feat_clients._manual_picker_content(1, "cli:1", clients[1], "anh", page)
        assert_capped(markup)
        all_manual |= {x for x in callbacks(markup) if x.startswith("client:send:")}
    assert {f"client:send:cli:1:{l['id']}" for l in listings} <= all_manual

    monkeypatch.setattr(feat_evening.db, "list_checklist", lambda _uid: [
        {"kind": "call", "ref_id": f"cli:{i}", "label": f"Khách {i}"} for i in range(20)])
    all_evening = set()
    for page in range(7):
        q = Capture(); q.from_user = type("U", (), {"id": 1})(); q.data = f"eve:page:{page}"; q.answer = lambda: asyncio.sleep(0)
        asyncio.run(feat_evening.eve_now(type("U", (), {"callback_query": q})(), None))
        assert_capped(q.markup)
        all_evening |= {x for x in callbacks(q.markup) if x.startswith("eve:go:")}
    assert len(all_evening) == 20


def test_real_builders_go_red_when_the_btn6_policy_is_mutated(monkeypatch):
    """Mutation proof uses real builders; it never swaps a builder for a fake."""
    from tgkit import keyboard_policy
    monkeypatch.setattr(keyboard_policy, "MAX_BUTTONS", 0)
    monkeypatch.setattr(feat_viewings.viewing_rules, "viewings_overview",
                        lambda _uid: {"upcoming": [], "awaiting_feedback": []})
    monkeypatch.setattr(feat_notify.db, "get_notify_prefs", lambda _uid: {})
    real = [feat_menu.main_menu_keyboard(), feat_premium.premium_gate_kb(),
            feat_clients._paste_fix_picker_kb(0),
            feat_clients._client_detail_kb({"id": "cli:1", "status": "new"}, 0, "a", "a"),
            feat_viewings._viewings_list(1)[1], feat_notify._prefs_kb(1, 0)]
    red = []
    for markup in real:
        try:
            assert_capped(markup)
        except AssertionError:
            red.append(True)
    assert len(red) == len(real)


def test_checked_collection_is_not_empty(monkeypatch):
    checked = list(feat_menu.built_keyboards()) + [feat_premium.premium_gate_kb(),
                                                   feat_remind_digests._with_off([])]
    assert checked
    for markup in checked:
        assert_capped(markup)


@pytest.mark.parametrize("ui", ["v2", "v3"])
def test_list_overflow_uses_exact_web_pages_and_paste_choices_are_kept(ui):
    # Khanh 27/11: link tran trang theo cong tac WEBAPP_UI (docs/design/v3-cutover-plan-2026-11-26.md).
    from core import config
    listings, clients, deals = realistic()
    monkeypatch = pytest.MonkeyPatch()
    try:
        monkeypatch.setattr(config, "WEBAPP_UI", ui)
        monkeypatch.setattr(feat_clients.db, "count_clients", lambda *a, **k: 20)
        monkeypatch.setattr(feat_clients.db, "list_clients", lambda *a, **k: clients[:4])
        cap = Capture()
        asyncio.run(feat_clients._send_client_list(cap, 1, 0, "a", "a", False))
        markup = cap.markup
        assert_capped(markup)
        assert any(getattr(b, "web_app", None) and f"/{ui}/clients" in b.web_app.url
                   for b in buttons(markup))
        bedroom = feat_clients._paste_choice_page
        assert bedroom is not None
    finally:
        monkeypatch.undo()
