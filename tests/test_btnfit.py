"""BTNFIT: button labels that do not fit are numbered + listed in the message,
and a choice always carries a "view everything in the app" row.

Mutation proof: remove ``with_app_hint`` / ``numbered_label`` from a builder and
the matching test below goes red.
"""
import ast
import asyncio
import logging
import pathlib

import pytest
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from broker_clients import feat_clients, feat_deals, feat_sendclient, feat_shares
from intake import feat_intake
from listings import feat_listings, feat_rented_msg, feat_write
from db import remind_digests
from reminders import feat_remind_backlog
from tgkit import keyboard_policy
from tgkit.keyboard_policy import (
    APP_HINT_TEXT, assert_capped, cap_rows, labels_overflow, numbered_label,
    with_app_hint)

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Capture:
    def __init__(self):
        self.markup = None
        self.text = ""
        self.from_user = type("U", (), {"id": 1})()
        self.data = ""

    async def answer(self, *a, **k):
        return None

    async def reply_text(self, text="", **kwargs):
        self.text, self.markup = text, kwargs.get("reply_markup")

    async def edit_message_text(self, text="", **kwargs):
        self.text, self.markup = text, kwargs.get("reply_markup")


def flat(markup):
    return [b for row in markup.inline_keyboard for b in row]


def app_urls(markup):
    return [b.web_app.url for b in flat(markup) if b.web_app]


def hint_buttons(markup):
    return [b for b in flat(markup) if b.web_app and b.text == APP_HINT_TEXT]


def listings(n=8):
    return [{"id": f"tg:{i}", "title": f"Căn hộ Mỹ Khê Tower số {i} view biển rất dài",
             "parsed": {"building_name": f"Nhà {i}", "bedrooms": 2,
                        "price_vnd": 12_000_000},
             "view_count": 0, "status": "active"} for i in range(n)]


def b(text, cb="x"):
    return InlineKeyboardButton(text, callback_data=cb)


# ------------------------------------------------------------ shared helpers

def test_numbered_label_keeps_number_and_cuts_name():
    assert numbered_label(3, "An Thượng 2 căn hộ rất dài dòng tên", 12) == "3. An Thượng 2…"
    assert numbered_label(1, "Ngắn") == "1. Ngắn"


def test_with_app_hint_added_when_label_overflows_and_goes_before_tail():
    rows = [[b("Một nhãn dài hơn hai mươi tám ký tự rất nhiều")], [b("⬅️ Quay lại")]]
    assert labels_overflow(rows)
    out = with_app_hint(rows, "https://x/v2/a", keep_tail=1)
    assert out[1][0].text == APP_HINT_TEXT
    assert out[1][0].web_app.url == "https://x/v2/a"
    assert out[2][0].text == "⬅️ Quay lại"


def test_with_app_hint_not_added_when_short_and_not_forced():
    rows = [[b("1. A")], [b("2. B")]]
    assert with_app_hint(rows, "https://x/v2/a") == rows
    assert len(with_app_hint(rows, "https://x/v2/a", force=True)) == 3


def test_with_app_hint_never_drops_working_buttons_and_logs(caplog):
    rows = [[b(f"{i}. x")] for i in range(9)] + [[b("Back")]]
    with caplog.at_level(logging.WARNING, logger="linh"):
        out = with_app_hint(rows, "https://x/v2/a", keep_tail=1)
    assert out == rows and "no free slot" in caplog.text


def test_with_app_hint_full_keyboard_keeps_working_buttons(caplog):
    rows = [[b(f"{i}. x")] for i in range(6)]
    with caplog.at_level(logging.WARNING, logger="linh"):
        out = with_app_hint(rows, "https://x/v2/a", force=True)
    assert out == rows and "no free slot" in caplog.text


def test_cap_rows_logs_when_it_cuts(caplog):
    rows = [[b(f"{i}")] for i in range(9)]
    with caplog.at_level(logging.WARNING, logger="linh"):
        out = cap_rows(rows, more_url="https://x/v2/a")
    assert sum(len(r) for r in out) == 6
    assert "cut" in caplog.text


# ------------------------------------------------------------ the 12 places

def test_1_send_picker_numbers_items_and_has_app_row(monkeypatch):
    items = listings()
    q = Capture()
    ctx = type("C", (), {"user_data": {"send2client": {"selected": []}}})()
    asyncio.run(feat_sendclient._render_picker(
        q, ctx, 1, {"id": "cli:1", "name": "Khách A"}, items, False))
    assert "1. " in q.text
    assert app_urls(q.markup) and app_urls(q.markup)[0].endswith("/clients/cli:1/matches")
    assert any(x.text.startswith("⬜ 1. ") for x in flat(q.markup))
    assert all(len(x.text) <= keyboard_policy.ROW_LABEL_LIMIT[1] for x in flat(q.markup) if (x.callback_data or "").startswith("send2client:toggle"))


def test_2_followup_numbers_items_and_has_app_row(monkeypatch):
    items = listings(3)

    async def owned(*a, **k):
        return {"id": "cli:1", "name": "Khách A",
                "sent_listings": [{"id": l["id"]} for l in items]}
    monkeypatch.setattr(feat_sendclient, "require_owned_client", owned)
    monkeypatch.setattr(feat_sendclient.db, "get_listing",
                        lambda lid: next(l for l in items if l["id"] == lid))
    q = Capture(); q.data = "send2client:followup:cli:1:0"
    ctx = type("C", (), {"user_data": {}})()
    asyncio.run(feat_sendclient.s2c_followup.__wrapped__(
        type("U", (), {"callback_query": q})(), ctx)
        if hasattr(feat_sendclient.s2c_followup, "__wrapped__")
        else feat_sendclient.s2c_followup(type("U", (), {"callback_query": q})(), ctx))
    assert "1. " in q.text and "2. " in q.text
    assert app_urls(q.markup)


def test_3_manual_picker_lists_items_and_has_app_row(monkeypatch):
    items = listings()
    monkeypatch.setattr(feat_clients.db, "search_listings", lambda *a, **k: items)
    monkeypatch.setattr(feat_clients.db, "list_broker_listings", lambda *a, **k: items)
    text, markup = feat_clients._manual_picker_content(
        1, "cli:1", {"id": "cli:1", "name": "Khách A"}, "anh", 0)
    assert "1. " in text and "2. " in text
    assert hint_buttons(markup)
    assert any(x.text.startswith("🏠 1. ") for x in flat(markup))
    assert_capped(markup)


def test_4_write_post_picker_lists_items_and_has_app_row(monkeypatch):
    items = listings(5)
    monkeypatch.setattr(feat_write.db, "list_broker_listings_with_posts",
                        lambda uid, limit=5, **k: items[:limit])
    monkeypatch.setattr(feat_write.db, "get_saved_post_langs", lambda lid: ["vi"])
    monkeypatch.setattr(feat_write, "get_pronoun", lambda uid: "anh")

    async def no_delay(*a, **k):
        return None
    monkeypatch.setattr(feat_write, "natural_delay", no_delay)
    q = Capture(); q.data = "write:prompt"
    asyncio.run(feat_write.on_write_post_prompt(type("U", (), {"callback_query": q})(), None))
    assert "1. " in q.text and "4. " in q.text
    assert hint_buttons(q.markup)
    assert_capped(q.markup)


def test_5_edit_picker_lists_items_and_has_app_row(monkeypatch):
    items = listings(5)
    monkeypatch.setattr(feat_listings.db, "get_or_create_broker", lambda *a, **k: None)
    monkeypatch.setattr(feat_listings.db, "get_broker", lambda *a, **k: {"user_id": 1})  # MENUGATE: broker da dang ky
    monkeypatch.setattr(feat_listings.db, "list_broker_listings", lambda *a, **k: items)
    monkeypatch.setattr(feat_listings, "usable_listing", lambda *a, **k: True)
    monkeypatch.setattr(feat_listings, "get_pronoun", lambda uid: "anh")

    async def no_delay(*a, **k):
        return None
    monkeypatch.setattr(feat_listings, "natural_delay", no_delay)
    msg = Capture()
    update = type("U", (), {"effective_user": type("E", (), {
        "id": 1, "username": "u", "full_name": "U"})(), "message": msg})()
    asyncio.run(feat_listings.cmd_edit(update, None))
    assert "1. " in msg.text and "5. " in msg.text
    assert hint_buttons(msg.markup)
    assert_capped(msg.markup)


def test_6_rented_notice_lists_cards_and_has_app_row(monkeypatch):
    monkeypatch.setattr(feat_rented_msg, "get_pronoun", lambda uid: "anh")
    live = [{"id": f"tg:{i}", "parsed": {"building_name": f"Tòa nhà số {i} Mỹ Khê",
                                          "price_vnd": 10_000_000}} for i in range(3)]
    text, markup = feat_rented_msg.compose(
        1, {"status": "rented"}, {"live": live, "already": []})
    assert "1. " in text and "3. " in text
    assert hint_buttons(markup)
    assert_capped(markup)


def test_7_morning_buttons_are_numbered():
    assert feat_remind_backlog._client_button("cli:1", "Nguyễn Văn A rất dài", 2).text == "2. Mở"


def test_8_deal_pairs_numbered_with_app_row(monkeypatch):
    pairs = [{"client": {"id": f"cli:{i}", "name": f"Khách hàng tên rất dài số {i}",
                         "status": "rented"},
              "listing": {"id": f"tg:{i}", "parsed": {"building_name": f"Nhà {i}"}}}
             for i in range(5)]
    monkeypatch.setattr(feat_deals.db, "suggested_deal_pairs", lambda uid: pairs)
    monkeypatch.setattr(feat_deals, "get_pronoun", lambda uid: "anh")
    q = Capture(); q.data = "deal:new"
    asyncio.run(feat_deals.deal_new(type("U", (), {"callback_query": q})(), None))
    assert hint_buttons(q.markup)
    assert any(x.text.startswith("1. ") for x in flat(q.markup))
    assert_capped(q.markup)


def test_11_shares_lists_links_and_has_app_row(monkeypatch):
    monkeypatch.setattr(feat_shares.send_rules, "share_list", lambda uid: [
        {"page": {"token": f"tok{i}", "title": f"Trang chia sẻ rất dài số {i}"},
         "cancelled": False, "expired": False, "views": 3, "bookings": 1}
        for i in range(8)])
    msg = Capture()
    update = type("U", (), {"effective_user": type("E", (), {"id": 1})(), "message": msg})()
    asyncio.run(feat_shares.cmd_shares(update, None))
    assert "1. Trang chia sẻ rất dài số 0" in msg.text and "5. " in msg.text
    assert hint_buttons(msg.markup)
    assert_capped(msg.markup)
    assert all(len(x.text) <= 12 for x in flat(msg.markup) if x.callback_data)


def test_12_duplicate_keyboard_keeps_prefix_and_text_lists_old_homes():
    old_rows = [{"id": f"tg:{i}", "parsed": {"building_name": f"Tòa {i}"}}
                for i in range(2)]
    markup = feat_intake._duplicate_keyboard({"token": "t"}, old_rows)
    # DUPUPDATE2 L3 (Khanh 19/11): the update button reads "Cập nhật tất cả".
    updates = [x.text for x in flat(markup) if x.text.startswith("🔄 Cập nhật tất cả")]
    assert updates == ["🔄 Cập nhật tất cả 1", "🔄 Cập nhật tất cả 2"]
    lines = feat_intake._duplicate_candidate_lines(old_rows)
    assert "1. " in lines and "2. " in lines
    assert feat_intake._duplicate_candidate_lines(old_rows[:1]) == ""


def test_10_photo_choice_buttons_numbered_and_text_lists_full_label():
    targets = [{"kind": "draft", "id": f"d{i}",
                "label": f"Căn hộ Ocean View Tower tầng {i} · 15tr"} for i in range(3)]
    rows, body = feat_intake._photo_choice_rows(targets, "h1")
    assert [r[0].text[:3] for r in rows] == ["1. ", "2. ", "3. "]
    assert all(len(r[0].text) <= keyboard_policy.ROW_LABEL_LIMIT[1] for r in rows)
    assert "1. Căn hộ Ocean View Tower tầng 0 · 15tr" in body


# ------------------------------------------------------------ BTNFIT2

@pytest.mark.parametrize("page,stale", [(0, 0), (0, 3), (3, 0), (3, 3), (7, 3)])
def test_b2_1_picker_always_keeps_app_row_within_btn6(page, stale, caplog):
    items = listings(8)
    q = Capture()
    ctx = type("C", (), {"user_data": {"send2client": {
        "selected": [], "page": page, "stale_count": stale}}})()
    with caplog.at_level(logging.WARNING, logger="linh"):
        asyncio.run(feat_sendclient._render_picker(
            q, ctx, 1, {"id": "cli:1", "name": "Khách A"}, items, False))
    assert hint_buttons(q.markup)
    assert_capped(q.markup)
    assert "no free slot" not in caplog.text and "cut" not in caplog.text
    assert f"{page + 1}. " in q.text


def test_b2_1_picker_two_items_with_stale_keeps_app_row():
    q = Capture()
    ctx = type("C", (), {"user_data": {"send2client": {
        "selected": [], "stale_count": 2}}})()
    asyncio.run(feat_sendclient._render_picker(
        q, ctx, 1, {"id": "cli:1", "name": "Khách A"}, listings(2), False))
    assert hint_buttons(q.markup)
    assert_capped(q.markup)
    assert "1. " in q.text and "2. " in q.text


def _drafts(n):
    return [{"id": f"d{i}", "created_at": 100 + i,
             "raw_text": f"Cho thuê căn hộ Ocean View Tower tầng {i} 2PN giá 15tr"}
            for i in range(n)]


def test_b2_2_forward_text_choice_lists_posts_in_text(monkeypatch):
    monkeypatch.setattr(feat_intake.db, "hold_photos_for_choice", lambda *a, **k: 5)
    monkeypatch.setattr(feat_intake, "_forward_state", lambda *a, **k: None)
    monkeypatch.setattr(feat_intake, "get_pronoun", lambda uid: "anh")
    msg = Capture()
    update = type("U", (), {"message": msg})()
    asyncio.run(feat_intake._ask_forward_text_choice(update, None, 1, _drafts(3), ["f"]))
    texts = [x.text for x in flat(msg.markup)]
    assert not any(t.startswith("Bài ") for t in texts)
    assert all(f"{n}. " in msg.text for n in (1, 2, 3))
    assert [t[:3] for t in texts[:3]] == ["1. ", "2. ", "3. "]
    assert "Căn mới" in texts


def test_b2_2_remaining_photo_choice_lists_posts_in_text(monkeypatch):
    monkeypatch.setattr(feat_intake, "_late_photo_drafts", lambda uid, c: _drafts(2))
    markup, body = feat_intake._remaining_photo_choice(1, "tg:1", 9)
    texts = [x.text for x in flat(markup)]
    assert not any(t.startswith("Bài ") for t in texts)
    assert "1. " in body and "2. " in body
    assert [t[:3] for t in texts[:2]] == ["1. ", "2. "]
    assert [x.text for x in flat(feat_intake._remaining_photo_choice_markup(1, "tg:1", 9))] == texts


def _pick_ids(markup):
    return [x.callback_data.split(":")[2] for x in flat(markup)
            if x.callback_data.startswith("paste:pick:")]


def _page_markup(markup, hold):
    """Press the ▸ button of `markup` through the real callback."""
    nxt = [x for x in flat(markup) if x.text == "▸"][0]
    q = Capture()
    q.data = nxt.callback_data
    q.edit_message_reply_markup = lambda reply_markup=None: _set(q, reply_markup)
    update = type("U", (), {"callback_query": q})()
    asyncio.run(feat_intake.kept_paste_callback(update, type("C", (), {"user_data": {}})()))
    return q.markup


async def _set(q, markup):
    q.markup = markup


@pytest.mark.parametrize("n", [5, 6, 7, 10])
def test_btnfit3_forward_choice_every_post_pickable_within_btn6(monkeypatch, n):
    monkeypatch.setattr(feat_intake.db, "hold_photos_for_choice", lambda *a, **k: "ph:h" + str(n))
    monkeypatch.setattr(feat_intake, "_forward_state", lambda *a, **k: None)
    monkeypatch.setattr(feat_intake, "get_pronoun", lambda uid: "anh")
    msg = Capture()
    update = type("U", (), {"message": msg})()
    asyncio.run(feat_intake._ask_forward_text_choice(update, None, 1, _drafts(n), ["f"]))
    assert all(f"{k}. " in msg.text for k in range(1, n + 1))
    assert_capped(msg.markup)
    assert "Căn mới" in [x.text for x in flat(msg.markup)]
    seen, markup = set(), msg.markup
    for _ in range(n + 1):
        assert_capped(markup)
        assert "Căn mới" in [x.text for x in flat(markup)]
        seen |= set(_pick_ids(markup))
        if not [x for x in flat(markup) if x.text == "▸"]:
            break
        markup = _page_markup(markup, "ph:h" + str(n))
    assert seen == {f"d{i}" for i in range(n)}
    assert (n > 5) == (feat_intake.PHOTO_CHOICE_MORE_HINT in msg.text)


def test_btnfit3_remaining_choice_paged_and_stale_page_is_told(monkeypatch):
    monkeypatch.setattr(feat_intake, "_late_photo_drafts", lambda uid, c: _drafts(8))
    markup, body = feat_intake._remaining_photo_choice(1, "tg:1", "ph:rem")
    assert_capped(markup)
    assert all(f"{k}. " in body for k in range(1, 9))
    feat_intake._CHOICE_PAGES.clear()
    q = Capture()
    q.data = "paste:pg:ph:rem:4"
    asyncio.run(feat_intake.kept_paste_callback(
        type("U", (), {"callback_query": q})(), type("C", (), {"user_data": {}})()))
    assert "đã cũ" in q.text


def _task_brief(n, long=False):
    pad = "rất dài " * 100 if long else ""
    lines = [f"{i}. Khách {i} {pad}đã hơn 3 ngày chưa được liên lạc." for i in range(1, n + 1)]
    buttons = [InlineKeyboardButton(f"{i}. Mở", callback_data=f"client:c{i}:0:a:a")
               for i in range(1, n + 1)]
    today = [f"• Hôm nay việc {'x' * 300} {k}" for k in range(8)] if long else ["• Một việc"]
    return remind_digests.build_morning_brief(
        "anh", today, [("📌 Việc khách hàng", lines)], buttons,
        notify_followup=False, notify_digest=False)


@pytest.mark.parametrize("n", [3, 6, 7, 10])
def test_btnfit4_lone_photo_choice_within_btn6_every_post_pickable(monkeypatch, n):
    """Branch "anh le" (route_photo kind=ask) uses the shared numbered/paged rows."""
    monkeypatch.setattr(feat_intake.db, "hold_photos_for_choice", lambda *a, **k: "ph:l" + str(n))
    monkeypatch.setattr(feat_intake, "get_pronoun", lambda uid: "anh")
    monkeypatch.setattr(feat_intake, "_quote_kwargs", lambda *a, **k: {})
    monkeypatch.setattr(feat_intake.db, "route_photo",
                        lambda uid, fids, cap: {"kind": "ask", "rows": _drafts(n)})
    monkeypatch.setattr(feat_intake, "_buffers", {})
    monkeypatch.setattr(feat_intake.db, "list_broker_listings", lambda *a, **k: [])
    sent = Capture()

    async def send_message(chat_id, text, reply_markup=None, **k):
        sent.text, sent.markup = text, reply_markup

    ctx = type("C", (), {"bot": type("B", (), {"send_message": staticmethod(send_message)})(),
                         "user_data": {}})()
    msg = type("M", (), {"chat": type("Ch", (), {"id": 1})(), "message_id": 5,
                         "forward_origin": None})()
    async def go():
        await feat_intake._handle_single_photo(
            type("U", (), {"message": Capture()})(), ctx, 1, msg, "f1")
        # FIX5 (Khanh 29/11): the photo is held quietly; the question comes when 5 minutes pass without text.
        entry = feat_intake._quiet_photos.get(1)
        assert entry is not None
        entry["timer"].cancel()
        await feat_intake._quiet_photos_expired(1, ctx, entry)
    asyncio.run(go())
    assert all(f"{k}. " in sent.text for k in range(1, n + 1))
    assert "•" not in sent.text
    seen, markup = set(), sent.markup
    for _ in range(n + 1):
        assert_capped(markup)
        seen |= set(_pick_ids(markup))
        if not [x for x in flat(markup) if x.text == "▸"]:
            break
        markup = _page_markup(markup, "ph:l" + str(n))
    assert seen == {f"d{i}" for i in range(n)}
    # L5-E (Khanh 30/11): "Căn mới" is the 6th button of this question, so 6 posts now page too (was n > 6).
    assert (n > 5) == (feat_intake.PHOTO_CHOICE_MORE_HINT in sent.text)


def test_b2_3_morning_buttons_match_lines_when_text_is_cut():
    text, specs = _task_brief(3)
    assert [s["text"] for s in specs] == ["1. Mở", "2. Mở", "3. Mở"]
    text, specs = _task_brief(3, long=True)
    shown = remind_digests._shown_task_numbers(text)
    assert len(shown) < 3, "fixture must cut at least one line"
    numbers = [int(s["text"].split(".")[0]) for s in specs]
    assert numbers and set(numbers) <= shown
    assert len(numbers) == len(shown)


# ------------------------------------------------------------ static scan (c)

_RISK_CALLS = {"listing_line", "photo_target_label", "listing_display_name"}
_SHARED = {"with_app_hint", "numbered_label"}

# (file, function): reason it may keep a long dynamic label without the shared helper.
EXEMPT = {
    ("broker_clients/feat_clients.py", "show_open_clients"):
        "text lists every client with the same name; button is the client name only, 1/row, one chạm sends",
    ("broker_clients/feat_clients.py", "_listing_clients_content"):
        "already '{i}. Gửi cho ...' with the numbered match lines above (BTN6 round)",
    ("intake/feat_intake.py", "_guided_step_content"):
        "guided form option names (landmark/building); the option IS the name, no app screen picks them",
    ("intake/feat_intake.py", "handle_guided_text"):
        "guided form option names (building search results); same as above",
    ("listings/feat_rented_by.py", "ask_after_rented"):
        "text names the same clients; separate follow-up (rented-by) not in BTNFIT",
    ("reminders/feat_evening.py", "eve_now"):
        "'{i}. kind: label' plus the numbered list in the text",
    ("reminders/feat_remind_digests.py", "_checklist_button"):
        "'{i}. label' mirrors the numbered checklist line in the brief",
}


def _risky(expr):
    for node in ast.walk(expr):
        if (isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice)
                and isinstance(node.slice.upper, ast.Constant)
                and isinstance(node.slice.upper.value, int)
                and node.slice.upper.value >= 20):
            return True
        if isinstance(node, ast.Call):
            name = getattr(node.func, "id", getattr(node.func, "attr", ""))
            if name in _RISK_CALLS:
                return True
    return False


def _risky_buttons():
    found = []
    from scan_paths import py_files   # never walks .claude/ (agent worktrees)
    for path in py_files(ROOT):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("tests", ".coord", "scripts", "venv", ".venv", ".git",
                           "node_modules")) or rel == "tgkit/keyboard_policy.py":
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf8"))
        except (SyntaxError, UnicodeDecodeError):
            continue
        for fn in ast.walk(tree):
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            names = {getattr(n, "id", getattr(n, "attr", None)) for n in ast.walk(fn)
                     if isinstance(n, (ast.Name, ast.Attribute))}
            for node in ast.walk(fn):
                if not (isinstance(node, ast.Call) and getattr(
                        node.func, "id", getattr(node.func, "attr", "")) == "InlineKeyboardButton"):
                    continue
                label = node.args[0] if node.args else next(
                    (k.value for k in node.keywords if k.arg == "text"), None)
                if label is not None and _risky(label):
                    found.append((rel, fn.name, bool(names & _SHARED)))
    return found


def test_dynamic_labels_go_through_the_shared_helper_or_are_exempt():
    bad = sorted({(rel, fn) for rel, fn, shared in _risky_buttons()
                  if not shared and (rel, fn) not in EXEMPT})
    assert not bad, (
        "InlineKeyboardButton with a long/entity label must use numbered_label/"
        f"with_app_hint (tgkit.keyboard_policy) or be listed in EXEMPT with a reason: {bad}")


def test_exempt_list_has_no_stale_entries():
    live = {(rel, fn) for rel, fn, shared in _risky_buttons() if not shared}
    assert set(EXEMPT) <= live, sorted(set(EXEMPT) - live)
    assert all(reason.strip() for reason in EXEMPT.values())
