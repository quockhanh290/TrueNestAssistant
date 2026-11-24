"""CANXEM2 (Khanh 18/11): "Ảnh lạc" tách đôi, nháp cũ + nhắc 7 ngày, mục "Chờ trả lời" (câu hỏi 5 bài).

Hành vi, không câu chữ: nhóm (`group`) của mỗi mục do máy chủ quyết, bot và web dùng cùng một luật.
Dùng harness CANXEM (máy chủ HTTP thật, SQLite tạm). Không import tệp này ngoài pytest.
"""
import asyncio
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))

import db  # noqa: E402
from db import paste_drafts  # noqa: E402
from intake import feat_intake, review_queue  # noqa: E402
from cx_harness import DAY, OWNER, POST, Harness, now  # noqa: E402

V2 = ROOT / "webapp" / "static" / "v2"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _groups(h, uid=OWNER):
    out = {}
    for it in h.items(uid):
        out.setdefault(it.get("group"), []).append(it)
    return out


def _fill_five(h, uid=OWNER):
    t0 = now() - 1000
    for i in range(5):
        db.create_paste_draft(uid, uid, f"Cho thuê căn {2 + i % 2}PN An Hải Bắc giá {10 + i}tr, 60m2, liên hệ 09051234{50 + i}",
                              [], source="text", now=t0 + i)


def _park(h, uid=OWNER):
    _fill_five(h, uid)
    row, _ = db.create_paste_draft(uid, uid, POST, [], source="text")
    assert paste_drafts.is_cap_pending(row)
    return row["id"]


# ---------------------------------------------------------------- 1. ảnh lạc tách đôi
def test_stray_splits_into_pick_and_attach(h):
    hold = h.choice_hold()
    lid = h.listing(status="submitted")
    h.stray_question(lid)
    g = _groups(h)
    assert [i["id"] for i in g["straypick"]] == [hold]
    assert len(g["strayattach"]) == 1 and g["strayattach"][0]["kind"] == "stray"
    assert "stray" not in g
    st, body = h.act("stray", hold, "cancel")  # kind cũ vẫn dẫn đường cho hành động
    assert st == 200 and body.get("ok"), (st, body)


def _huy(h, uid=OWNER):
    cursor = len(h.outbox)
    asyncio.run(feat_intake.offer_cancel_all_held(h.ctx(uid), uid, uid))
    return h.outbox[cursor:]


def test_bot_huy_counts_by_the_same_groups_as_web(h):
    h.kept_text()
    h.kept_photos()
    h.choice_hold()
    lid = h.listing(status="submitted")
    h.stray_question(lid)
    web = {k: len(v) for k, v in _groups(h).items()}
    sent = _huy(h)[-1]
    text = sent["text"]
    assert "1 ảnh chờ chọn bài" in text and "1 ảnh thêm cho căn đã lưu" in text, text
    assert "1 bài chờ ảnh" in text and "1 ảnh chờ chữ" in text, text
    n = sum(web[k] for k in ("hold", "photohold", "straypick", "strayattach"))
    assert f"Còn {n} tin chờ" in text
    data = [b.callback_data for r in sent["markup"].inline_keyboard for b in r]
    assert "paste:cancelkind:straypick" in data and "paste:cancelkind:strayattach" in data, data
    h.tap(OWNER, "paste:cancelkind:strayattach")   # BTNLOCK P2 (24/11): yes acts only on a question asked first
    h.tap(OWNER, "paste:cancelkindyes:strayattach")
    g = _groups(h)
    assert "strayattach" not in g and len(g["straypick"]) == 1 and len(g["hold"]) == 1


# ---------------------------------------------------------------- 2. nháp cũ + nhắc 7 ngày
def _three_drafts(h):
    """Three drafts that are not the same home (different price, street, bedrooms)."""
    return tuple(h.listing(status="draft", photos=0, raw="Cho thuê căn hộ " + s + " " + "y" * 60, street=s, price_vnd=p, bedrooms=b)
                 for s, p, b in (("Đường A", 7_000_000, 1), ("Đường B", 15_000_000, 3), ("Đường C", 22_000_000, 4)))


def _age(h, lid, days):
    h.sql("UPDATE tg_listings SET updated_at=? WHERE id=?", (now() - days * DAY, lid))


def test_draft_groups_by_untouched_age(h):
    fresh, week, old = _three_drafts(h)
    _age(h, fresh, 2)
    _age(h, week, 8)
    _age(h, old, 31)
    g = _groups(h)
    assert {i["id"] for i in g["draft"]} == {fresh, week}
    assert [i["id"] for i in g["draftold"]] == [old]
    st, _ = h.web("GET", f"/api/canxem/draft/{old}")  # vẫn xem được
    assert st == 200
    st, body = h.act("draft", old, "delete")  # vẫn xóa được
    assert st == 200 and body.get("ok"), (st, body)


def test_draft_with_an_old_twin_is_a_dup_group_on_the_server(h):
    h.listing(status="submitted")
    twin = h.listing(status="draft")
    it = [i for i in h.items() if i["id"] == twin][0]
    assert it["kind"] == "draft" and it["group"] == "dup", it


def test_stale_drafts_are_nudged_once_in_one_message(h):
    a, b, c = _three_drafts(h)
    _age(h, a, 8)
    _age(h, b, 9)
    _age(h, c, 3)
    due = review_queue.draft_nudges_due(now=now())
    assert len(due) == 1 and due[0]["broker_id"] == OWNER and due[0]["count"] == 2, due
    assert "2 căn nháp" in review_queue.draft_nudge_text(2)
    assert review_queue.draft_nudges_due(now=now()) == [], "chỉ nhắc một lần"
    h.sql("DELETE FROM tg_listings WHERE id=?", (c,))  # c chưa tới hạn lúc nhắc; bỏ đi để thử riêng a, b
    assert review_queue.draft_nudges_due(now=now() + 40 * DAY) == [], "không lặp lại, kể cả khi lên Nháp cũ"


def test_nudge_ignores_fresh_drafts(h):
    a = h.listing(status="draft")
    _age(h, a, 1)
    assert review_queue.draft_nudges_due(now=now()) == []


# ---------------------------------------------------------------- 3. chờ trả lời (câu hỏi 5 bài)
def test_cap_question_is_listed_with_its_two_answers(h):
    pid = _park(h)
    cap = _groups(h)["cap"]
    assert [i["id"] for i in cap] == [pid] and cap[0]["kind"] == "cap"
    assert 0 < cap[0]["expires_at"] - now() <= paste_drafts.CAP_PENDING_TTL + 5
    st, detail = h.web("GET", f"/api/canxem/cap/{pid}")
    assert st == 200 and detail["question_vi"] and detail["new_label"] and detail["old_label"], detail
    assert pid not in [i["id"] for i in _groups(h).get("hold", [])]


def test_web_yes_drops_the_oldest_and_keeps_the_new_post(h):
    pid = _park(h)
    oldest = paste_drafts.oldest_kept(OWNER)["id"]
    st, body = h.act("cap", pid, "capyes")
    assert st == 200 and body.get("ok"), (st, body)
    live = [r["id"] for r in db.list_paste_drafts(OWNER)]
    assert pid in live and oldest not in live and len(live) == 5
    assert "cap" not in _groups(h)
    st, again = h.act("cap", pid, "capyes")
    assert st in (404, 409), (st, again)


def test_web_no_keeps_the_five(h):
    pid = _park(h)
    before = [r["id"] for r in db.list_paste_drafts(OWNER)]
    st, body = h.act("cap", pid, "capno")
    assert st == 200 and body.get("ok")
    assert [r["id"] for r in db.list_paste_drafts(OWNER)] == before and "cap" not in _groups(h)


def test_cap_item_disappears_after_ten_minutes(h):
    pid = _park(h)
    assert not [i for i in review_queue.list_items(OWNER, now=now() + 601) if i["kind"] == "cap"]
    st, _ = h.act("cap", pid, "capyes")
    assert st == 200


def test_cap_cannot_be_cancelled_from_the_web(h):
    _park(h)
    st, _ = h.act("cap", "x", "cancel")
    assert st == 404


def test_cap_belongs_to_its_owner(h):
    pid = _park(h)
    st, _ = h.act("cap", pid, "capyes", uid=7302)
    assert st in (404, 409)
    assert "cap" in _groups(h)


def test_web_answer_queues_closing_the_bot_message(h):
    pid = _park(h)
    paste_drafts.record_cap_message(pid, OWNER, 555, "Câu hỏi 5 bài")
    st, _ = h.act("cap", pid, "capno")
    assert st == 200
    rows = h.rows("SELECT ntype, payload FROM outbox_notifications WHERE ntype='cap_question_closed'")
    assert rows and '"message_id": 555' in rows[0]["payload"], rows


def test_bot_answer_removes_it_from_web(h):
    pid = _park(h)
    h.tap(OWNER, f"paste:capno:{pid}")
    assert "cap" not in _groups(h)


def test_bot_records_the_message_that_asks_the_cap_question(h):
    _fill_five(h)
    row, _ = db.create_paste_draft(OWNER, OWNER, POST, [], source="text")
    asyncio.run(feat_intake._ask_cap(h.ctx(OWNER), OWNER, row, OWNER))
    msgs = h.rows("SELECT msgs FROM paste_drafts WHERE id=?", (row["id"],))[0]["msgs"]
    assert msgs and '"message_id"' in msgs, msgs


# ---------------------------------------------------------------- 4. trang
def test_page_names_every_group_and_has_the_cap_buttons():
    src = (V2 / "pages-canxem.js").read_text(encoding="utf-8")
    for name in ("Ảnh chờ chọn bài", "Ảnh thêm cho căn đã lưu", "Chờ trả lời", "Nháp cũ",
                 "Bỏ bài cũ, giữ bài mới", "Giữ như cũ, không lưu bài mới"):
        assert name in src, name
    assert "Ảnh lạc" not in src
    assert "it.kind === 'draft' && it.old_id" not in src, "luật dup chuyển về máy chủ"
