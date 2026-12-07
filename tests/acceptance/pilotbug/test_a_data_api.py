"""PILOTBUG lượt A: tables, core.pilot_progress (T8 measured, broker fields, nudge_pick), broker + admin HTTP API.

Spec: docs/design/pilotbug-spec-2026-12-06.md «Dữ liệu», «core/pilot_progress.py», «API». Wording: cau-chu.md (pb_harness).
Real paths only: db.init_db on a tmp file, core.pilot_progress, the real webapp.server with a signed initData.
NOTE for lượt A: tests/test_pilottrack_06_12.py still asserts «T8 không đo, tổng 14»; Q2 makes it 15, that old test must be
updated by the coder in the same commit (it is not an acceptance file of this folder)."""
import json
import sqlite3
import time
from contextlib import closing

import pytest

import pb_harness as H
from pb_harness import CATEGORIES, STATUSES, TASKS, Q8, OpsSpy, http_call, strings, need
from pb_harness import template_db, pworld, web_server, papp  # noqa: F401
from adminbrokers_harness import ADMIN, BROKER_TOKEN, sign_init_data

B = 9201          # trial broker under test
C = 9202          # another trial broker
B_NAME = "Nguyễn Báo Lỗi"
C_NAME = "Trần Người Khác"


# ---------------------------------------------------------------- helpers
def pilot_on(w, on=True):
    from db import gate
    gate.set_pilot_mode(ADMIN, on, path=w.path)


def member(w, uid):
    from db import group_status
    group_status.record(uid, True, now=time.time(), path=w.path)


def init(uid):
    return sign_init_data(BROKER_TOKEN, uid)


def call(app, method, path, uid=None, body=None):
    return http_call(app.port, method, path, init=init(uid) if uid is not None else None, body=body)


@pytest.fixture
def ops(monkeypatch):
    return OpsSpy(monkeypatch)


@pytest.fixture
def pb(papp, ops):
    w = papp.world
    w.broker(B, B_NAME, username="bao_loi_user", seen=time.time() - 60, created=time.time() - 2 * 86400)
    w.broker(C, C_NAME, username="nguoi_khac_user", seen=time.time() - 60, created=time.time() - 2 * 86400)
    member(w, B)
    member(w, C)
    pilot_on(w)
    papp.ops = ops
    return papp


def post_bug(app, uid=B, category="bot_read", text="Bot đọc giá 8 triệu thành 80 triệu", screen="/report/new", photos=None):
    body = {"category": category, "text": text, "screen": screen, "photos": photos or []}
    return call(app, "POST", "/api/bugs", uid=uid, body=body)


def bug_row(w, bug_id):
    rows = w.sql("SELECT * FROM pilot_bug_reports WHERE id = ?", (bug_id,))
    assert rows, f"không thấy báo lỗi {bug_id} trong pilot_bug_reports"
    return rows[0]


def cols(w, table):
    return {r["name"] for r in w.sql(f"PRAGMA table_info({table})")}


def keys_deep(obj):
    if isinstance(obj, dict):
        return set(obj) | {k for v in obj.values() for k in keys_deep(v)}
    if isinstance(obj, list):
        return {k for v in obj for k in keys_deep(v)}
    return set()


def pp():
    return need("core.pilot_progress")


def marks_with(done):
    return [{"code": c, "status": "done" if c in done else "todo"} for c in TASKS]


def picked(result):
    out = []
    for x in result or []:
        out.append(x if isinstance(x, str) else (x.get("code") if isinstance(x, dict) else getattr(x, "code", x)))
    return out


# ---------------------------------------------------------------- tables
def test_bug_feedback_and_draft_tables_have_spec_columns(pworld):
    world = pworld
    assert {"id", "broker_id", "category", "text", "photos", "source", "screen", "last_bot_msg", "recent_actions",
            "version", "status", "admin_note", "created_at", "updated_at", "notified_at", "notify_error"} <= cols(
        world, "pilot_bug_reports")
    assert {"broker_id", "day", "question", "choice", "text", "asked_at", "answered_at"} <= cols(world, "pilot_feedback")
    assert {"id", "source", "bug_id", "text", "status", "created_at", "sent_at", "error"} <= cols(world, "pilot_group_drafts")


def test_feedback_is_unique_per_broker_day_question(pworld):
    world = pworld
    world.sql("INSERT INTO pilot_feedback (broker_id, day, question, asked_at) VALUES (?, 1, 'F1', ?)", (B, time.time()))
    with pytest.raises(sqlite3.IntegrityError):
        with closing(sqlite3.connect(world.path)) as conn:
            conn.execute("INSERT INTO pilot_feedback (broker_id, day, question, asked_at) VALUES (?, 1, 'F1', ?)",
                         (B, time.time()))
            conn.commit()


def test_notify_pilot_flag_is_on_by_default_with_its_label(pworld):
    world = pworld
    import db
    assert "notify_pilot" in db.NOTIFY_PREFS
    assert db.NOTIFY_PREF_LABELS["notify_pilot"] == "Nhắc việc dùng thử"
    world.broker(B, B_NAME)
    assert db.get_notify_prefs(B, path=world.path)["notify_pilot"] in (True, 1)


# ---------------------------------------------------------------- pilot_progress
def test_t8_is_measured_by_answered_feedback_and_total_is_15(pworld):
    world = pworld
    world.broker(B, B_NAME)
    member(world, B)
    mod = pp()
    t8 = next(t for t in mod.TASKS if t.code == "T8")
    assert t8.queries and t8.unit == "câu"
    assert len(mod.measured_tasks()) == 15 and mod.progress(world.path)["measured_n"] == 15
    asked = time.time() - 3600
    world.sql("INSERT INTO pilot_feedback (broker_id, day, question, asked_at) VALUES (?, 1, 'F1', ?)", (B, asked))
    one = {t["code"]: t for t in mod.detail(B, path=world.path)["broker"]["tasks"]}
    assert one["T8"]["status"] == "todo", "câu hỏi chưa trả lời không được tính"
    world.sql("UPDATE pilot_feedback SET choice='post_ok', answered_at=? WHERE broker_id=?", (asked + 60, B))
    world.sql("INSERT INTO pilot_feedback (broker_id, day, question, asked_at, answered_at, text) VALUES (?, 1, 'F2', ?, ?, 'x')",
              (B, asked, asked + 120))
    one = {t["code"]: t for t in mod.detail(B, path=world.path)["broker"]["tasks"]}
    assert one["T8"]["status"] == "done" and one["T8"]["count"] == 2
    assert one["T8"]["first_at"] == pytest.approx(asked + 60)


def test_feedback_of_another_broker_does_not_tick_t8(pworld):
    world = pworld
    world.broker(B, B_NAME)
    world.broker(C, C_NAME)
    member(world, B)
    world.sql("INSERT INTO pilot_feedback (broker_id, day, question, asked_at, answered_at) VALUES (?, 1, 'F1', ?, ?)",
              (C, time.time(), time.time()))
    one = {t["code"]: t for t in pp().detail(B, path=world.path)["broker"]["tasks"]}
    assert one["T8"]["status"] == "todo"


def test_each_task_carries_the_broker_wording_of_cau_chu():
    by_code = {t.code: t for t in pp().TASKS}
    for code in TASKS:
        task = by_code[code]
        label, how, action_label, action = TASKS[code]
        # MERGE0607: cau luu voi {you}, dien theo xung ho moi gioi; chua chon = «bạn» ra dung cau duyet
        fill = pp().broker_text
        assert fill(getattr(task, "broker_label", None), "bạn") == label, code
        if how is not None:
            assert fill(task.broker_how, "bạn") == how, code
        else:
            assert task.broker_how, "T13 phải có câu hướng dẫn (giữ câu cũ tới lượt D)"
        assert task.action_label == action_label, code
        assert task.action == action, code


def test_nudge_pick_follows_q8_order_three_at_most():
    pick = need("core.pilot_progress", "nudge_pick")
    assert picked(pick(marks_with(set()))) == ["T1", "T2", "T3"]
    assert picked(pick(marks_with({"T1", "T3"}))) == ["T2", "T4", "T5"]
    assert picked(pick(marks_with({"T1", "T2", "T3", "T4", "T5"}))) == ["T7", "T11", "T6"]
    assert picked(pick(marks_with(set(Q8) - {"T9", "T12"}))) == ["T9", "T12"]


def test_nudge_pick_never_names_t8_t13_t14():
    pick = need("core.pilot_progress", "nudge_pick")
    only_left = marks_with(set(TASKS) - {"T8", "T13", "T14"})
    assert picked(pick(only_left)) == []
    assert picked(pick(marks_with(set(TASKS)))) == []
    for done in (set(), {"T1"}, set(Q8[:9])):
        assert not {"T8", "T13", "T14"} & set(picked(pick(marks_with(done))))


# ---------------------------------------------------------------- /api/pilot/me
def test_pilot_me_needs_initdata(pb):
    assert call(pb, "GET", "/api/pilot/me")[0] == 401


def test_pilot_me_when_trial_mode_off_says_off_only(pb):
    pilot_on(pb.world, False)
    status, data, raw = call(pb, "GET", "/api/pilot/me", uid=B)
    assert status == 200, raw[:300]
    assert data.get("on") is False and "tasks" not in data, data


def test_pilot_me_returns_own_progress_with_broker_wording(pb):
    pb.world.listing(C)                       # C did T1; B did not
    pb.world.client(B)                        # B did T3
    status, data, raw = call(pb, "GET", "/api/pilot/me", uid=B)
    assert status == 200, raw[:300]
    assert data["on"] is True and data["total"] == 15 and data["done"] == 1
    assert "checked_at" in data
    tasks = {t["code"]: t for t in data["tasks"]}
    assert list(tasks) == ["T%d" % i for i in range(1, 16)]
    for code, t in tasks.items():
        assert {"code", "label", "how", "action_label", "action", "status", "count", "unit", "first_at"} <= set(t), t
        label, how, action_label, action = TASKS[code]
        assert t["label"] == label and t["action_label"] == action_label and t["action"] == action
        if how is not None:
            assert t["how"] == how
    assert tasks["T1"]["status"] == "todo" and tasks["T3"]["status"] == "done" and tasks["T3"]["count"] == 1


def test_pilot_me_leaks_nothing_of_others_or_of_the_admin_view(pb):
    pb.world.listing(C)
    status, data, raw = call(pb, "GET", "/api/pilot/me", uid=B)
    assert status == 200, raw[:300]
    assert not keys_deep(data) & {"errors", "replies", "funnel", "username", "brokers"}, keys_deep(data)
    for secret in (C_NAME, "nguoi_khac_user", "bao_loi_user", str(C)):
        assert secret not in raw


def test_hub_gets_pilot_counter_from_an_existing_api(pb):
    pb.world.client(B)
    found = None
    for path in ("/api/today", "/api/profile"):
        status, data, _ = call(pb, "GET", path, uid=B)
        if status == 200 and isinstance(data, dict) and isinstance(data.get("pilot"), dict):
            found = data["pilot"]
    assert found is not None, "thiếu khoá pilot trong /api/today hoặc /api/profile (Q1)"
    assert found["on"] is True and found["total"] == 15 and found["done"] == 1


# ---------------------------------------------------------------- /api/bugs (broker)
def test_bug_meta_lists_nine_categories_and_four_statuses(pb):
    status, data, raw = call(pb, "GET", "/api/bugs/meta", uid=B)
    assert status == 200, raw[:300]
    # Chốt 06/12: {categories: [{key, name, sub}], statuses: [{key, name}]}
    assert [(c["key"], c["name"], c["sub"]) for c in data["categories"]] == CATEGORIES
    assert [(x["key"], x["name"]) for x in data["statuses"]] == STATUSES


def test_post_bug_saves_what_the_machine_attaches(pb):
    from db import pilot_log
    w = pb.world
    now = time.time()
    pilot_log.record_reply(B, B, "text", "Em đã lưu căn 2PN Hải Châu", at=now - 120, path=w.path)
    pilot_log.record_reply(C, C, "text", "Tin của người khác", at=now - 10, path=w.path)
    for i in range(7):
        w.sql("INSERT INTO intake_events (broker_id, chat_id, kind, received_at, text, purge_after) VALUES (?, ?, 'text', ?, ?, ?)",
              (B, B, now - 60 * (i + 1), f"bài {i}", now + 86400))
    w.sql("INSERT INTO intake_events (broker_id, chat_id, kind, received_at, text, purge_after) VALUES (?, ?, 'text', ?, 'cũ', ?)",
          (B, B, now - 3600, now + 86400))
    status, data, raw = post_bug(pb)
    assert status == 200, raw[:300]
    row = bug_row(w, data["id"])
    assert row["broker_id"] == B and row["category"] == "bot_read" and row["source"] == "webapp"
    assert row["screen"] == "/report/new" and row["status"] == "new"
    assert row["text"] == "Bot đọc giá 8 triệu thành 80 triệu"
    assert (row["version"] or "").strip()
    last = json.loads(row["last_bot_msg"])
    assert last["text"] == "Em đã lưu căn 2PN Hải Châu" and last["at"] == pytest.approx(now - 120, abs=1)
    acts = json.loads(row["recent_actions"])
    assert 1 <= len(acts) <= 5
    assert all({"at", "what"} <= set(a) and a["at"] >= now - 30 * 60 - 5 for a in acts), acts


BAD_BODIES = [
    {"category": "khong_co", "text": "Bot đọc sai giá"},
    {"category": "bot_read", "text": "  abcd  "},
    {"category": "bot_read", "text": "x" * 2001},
    {"category": "bot_read", "text": "Bot đọc sai giá", "photos": ["p1", "p2", "p3", "p4"]},
]


def test_post_bug_refuses_bad_input_with_vietnamese_error(pb):
    for body in BAD_BODIES:
        body = dict({"screen": "/report/new", "photos": []}, **body)
        status, data, raw = call(pb, "POST", "/api/bugs", uid=B, body=body)
        assert status == 400, (body.get("category"), len(body.get("text", "")), raw[:300])
        assert data.get("error_vi"), data
    assert pb.world.sql("SELECT COUNT(*) AS n FROM pilot_bug_reports")[0]["n"] == 0


def test_post_bug_text_limits_are_inclusive_after_strip(pb):
    for text in ("abcde", "y" * 2000, "   abcdf   "):
        status, data, raw = post_bug(pb, text=text)
        assert status == 200, (len(text), raw[:300])
        assert bug_row(pb.world, data["id"])["text"] == text.strip()


def test_post_bug_caps_at_twenty_a_vn_day(pb):
    for i in range(20):
        status, _, raw = post_bug(pb, text=f"Lỗi số {i:02d} xảy ra")
        assert status == 200, (i, raw[:200])
    status, data, raw = post_bug(pb, text="Lỗi thứ hai mươi mốt")
    assert status == 429, raw[:300]
    assert data.get("error_vi")
    assert post_bug(pb, uid=C)[0] == 200, "trần tính theo từng môi giới"
    pb.world.sql("UPDATE pilot_bug_reports SET created_at = created_at - 86400 WHERE broker_id = ?", (B,))
    assert post_bug(pb, text="Sang ngày mới gửi được")[0] == 200


def test_post_bug_needs_initdata(pb):
    assert call(pb, "POST", "/api/bugs", body={"category": "app", "text": "Màn trống trơn"})[0] == 401


def test_new_web_bug_is_told_to_ops_with_o1(pb):
    status, data, _ = post_bug(pb)
    bid = data["id"]
    head = (f"🐞 Báo lỗi mới #{bid} · Bot đọc tin sai\n{B_NAME} · mã {B}\nTừ: mini app, màn /report/new\n"
            f"«Bot đọc giá 8 triệu thành 80 triệu»")
    msgs = pb.ops.wait(lambda m: m["text"].startswith(f"🐞 Báo lỗi mới #{bid} "))
    assert len(msgs) == 1, pb.ops.sent
    assert msgs[0]["text"].startswith(head), msgs[0]["text"]
    labels = OpsSpy.labels(msgs[0])
    assert "Mở báo lỗi" in labels and "Đang xử lý" in labels
    assert f"/v3/admin/bugs/{bid}" in json.dumps(OpsSpy.button(msgs[0], "Mở báo lỗi"))


def test_my_bugs_lists_only_mine_and_others_are_404(pb):
    mine = post_bug(pb, text="Lỗi của tôi đây")[1]["id"]
    theirs = post_bug(pb, uid=C, text="Lỗi của người khác")[1]["id"]
    status, data, raw = call(pb, "GET", "/api/bugs/mine", uid=B)
    assert status == 200, raw[:300]
    ids = [x["id"] for x in data["items"]]               # chốt 06/12: {items: [...]}
    assert ids == [mine] and "Lỗi của người khác" not in raw
    one = data["items"][0]
    assert {"id", "category", "category_name", "text", "status", "status_name", "source", "created_at", "photos"} <= set(one)
    assert (one["category"], one["category_name"], one["status"], one["status_name"], one["source"]) == (
        "bot_read", "Bot đọc tin sai", "new", "Mới", "webapp")
    assert "broker_name" not in one, "broker_name chỉ cho quản trị"
    status, data, raw = call(pb, "GET", f"/api/bugs/mine/{mine}", uid=B)
    assert status == 200 and "Lỗi của tôi đây" in strings(data), raw[:300]
    assert call(pb, "GET", f"/api/bugs/mine/{theirs}", uid=B)[0] == 404
    assert call(pb, "GET", "/api/bugs/mine/999999", uid=B)[0] == 404


# ---------------------------------------------------------------- admin
def test_admin_bug_routes_refuse_non_admin(pb):
    bid = post_bug(pb)[1]["id"]
    for method, path, body in (("GET", "/api/admin/bugs", None), ("GET", f"/api/admin/bugs/{bid}", None),
                               ("PUT", f"/api/admin/bugs/{bid}", {"status": "doing", "note": ""})):
        assert call(pb, method, path, uid=B, body=body)[0] == 403, path
        assert call(pb, method, path, body=body)[0] == 401, path
    assert bug_row(pb.world, bid)["status"] == "new"


def test_admin_list_filters_by_status_and_shows_detail(pb):
    a = post_bug(pb, text="Lỗi mới thứ nhất")[1]["id"]
    b = post_bug(pb, uid=C, category="photo", text="Mất ảnh khi gửi album")[1]["id"]
    assert call(pb, "PUT", f"/api/admin/bugs/{b}", uid=ADMIN, body={"status": "doing", "note": ""})[0] == 200
    status, data, raw = call(pb, "GET", "/api/admin/bugs?status=new", uid=ADMIN)
    assert status == 200, raw[:300]
    assert [x["id"] for x in data["items"]] == [a]
    assert data["counts"] == {"new": 1, "doing": 1, "fixed": 0, "notbug": 0, "all": 2}
    status, data, _ = call(pb, "GET", "/api/admin/bugs?status=doing", uid=ADMIN)
    assert [x["id"] for x in data["items"]] == [b]
    item = data["items"][0]
    assert (item["broker_id"], item["broker_name"], item["category_name"], item["status_name"]) == (
        C, C_NAME, "Ảnh", "Đang xử lý")
    status, data, _ = call(pb, "GET", "/api/admin/bugs", uid=ADMIN)
    assert sorted(x["id"] for x in data["items"]) == sorted([a, b])
    status, data, raw = call(pb, "GET", f"/api/admin/bugs/{b}", uid=ADMIN)
    assert status == 200 and "Mất ảnh khi gửi album" in strings(data), raw[:300]
    assert call(pb, "GET", "/api/admin/bugs/999999", uid=ADMIN)[0] == 404


def test_admin_put_rejects_unknown_status(pb):
    bid = post_bug(pb)[1]["id"]
    assert call(pb, "PUT", f"/api/admin/bugs/{bid}", uid=ADMIN, body={"status": "xong", "note": ""})[0] == 400
    assert bug_row(pb.world, bid)["status"] == "new"


def _outbox_n(w):
    return w.sql("SELECT COUNT(*) AS n FROM outbox_notifications")[0]["n"]


def test_fixed_queues_b7_and_sends_g1_draft_to_ops(pb):
    bid = post_bug(pb)[1]["id"]
    before = _outbox_n(pb.world)
    status, _, raw = call(pb, "PUT", f"/api/admin/bugs/{bid}", uid=ADMIN,
                          body={"status": "fixed", "note": "Đã sửa cách đọc giá kiểu 8tr\nChi tiết: hàm đọc giá"})
    assert status == 200, raw[:300]
    row = bug_row(pb.world, bid)
    assert row["status"] == "fixed" and row["admin_note"] == "Đã sửa cách đọc giá kiểu 8tr\nChi tiết: hàm đọc giá"
    assert _outbox_n(pb.world) == before + 1, "B7 phải được xếp vào đường tin web→bot (outbox)"
    drafts = pb.world.sql("SELECT * FROM pilot_group_drafts WHERE bug_id = ?", (bid,))
    assert len(drafts) == 1 and drafts[0]["source"] == "bug" and drafts[0]["status"] == "draft"
    text = drafts[0]["text"]
    assert text == ("🔧 TrueNest vừa sửa: Bot đọc tin sai — Đã sửa cách đọc giá kiểu 8tr. Cảm ơn anh chị đã báo lỗi. "
                    "Gặp lỗi khác cứ gõ /baoloi trong chat với Daisy nhé."), text   # tóm tắt = dòng đầu ghi chú
    for secret in (B_NAME, str(B), "bao_loi_user"):
        assert secret not in text, "Q11: tin nhóm không nêu người báo"
    msgs = pb.ops.wait(lambda m: m["text"].startswith("📝 Nháp tin cho nhóm thử nghiệm:"))
    assert len(msgs) == 1
    assert msgs[0]["text"] == "📝 Nháp tin cho nhóm thử nghiệm:\n\n" + text
    assert OpsSpy.labels(msgs[0]) == ["Gửi vào nhóm", "Sửa chữ", "Bỏ"]


def test_notbug_queues_b8_without_group_draft(pb):
    bid = post_bug(pb)[1]["id"]
    before = _outbox_n(pb.world)
    assert call(pb, "PUT", f"/api/admin/bugs/{bid}", uid=ADMIN, body={"status": "notbug", "note": ""})[0] == 200
    assert bug_row(pb.world, bid)["status"] == "notbug"
    assert _outbox_n(pb.world) == before + 1
    assert pb.world.sql("SELECT COUNT(*) AS n FROM pilot_group_drafts")[0]["n"] == 0


def test_doing_sends_nothing_to_the_broker(pb):
    bid = post_bug(pb)[1]["id"]
    before = _outbox_n(pb.world)
    assert call(pb, "PUT", f"/api/admin/bugs/{bid}", uid=ADMIN, body={"status": "doing", "note": ""})[0] == 200
    assert _outbox_n(pb.world) == before


def test_admin_pilot_detail_has_bug_reports_and_feedback(pb):
    bid = post_bug(pb)[1]["id"]
    pb.world.sql("INSERT INTO pilot_feedback (broker_id, day, question, choice, asked_at, answered_at) "
                 "VALUES (?, 1, 'F1', 'post_ok', ?, ?)", (B, time.time() - 99, time.time() - 50))
    status, data, raw = call(pb, "GET", f"/api/admin/pilot/{B}", uid=ADMIN)
    assert status == 200, raw[:300]
    assert [x["id"] for x in data["bug_reports"]] == [bid]
    assert len(data["feedback"]) == 1 and data["feedback"][0]["question"] == "F1"


G1_TAIL = ". Cảm ơn anh chị đã báo lỗi. Gặp lỗi khác cứ gõ /baoloi trong chat với Daisy nhé."


def _draft_after_fixed(pb, note):
    bid = post_bug(pb)[1]["id"]
    assert call(pb, "PUT", f"/api/admin/bugs/{bid}", uid=ADMIN, body={"status": "fixed", "note": note})[0] == 200
    drafts = pb.world.sql("SELECT text FROM pilot_group_drafts WHERE bug_id = ?", (bid,))
    assert len(drafts) == 1
    return drafts[0]["text"]


def test_g1_without_note_drops_the_summary_part(pb):
    assert _draft_after_fixed(pb, "   ") == "🔧 TrueNest vừa sửa: Bot đọc tin sai" + G1_TAIL


def test_g1_summary_is_at_most_120_chars_of_the_first_line(pb):
    first = "Sửa đọc giá " + "rất dài " * 30
    text = _draft_after_fixed(pb, first + "\ndòng hai không vào tóm tắt")
    head = "🔧 TrueNest vừa sửa: Bot đọc tin sai — "
    assert text.startswith(head) and text.endswith(G1_TAIL), text
    summary = text[len(head):-len(G1_TAIL)]
    assert 0 < len(summary) <= 120, len(summary)
    assert first.startswith(summary.rstrip("…").rstrip()), summary
    assert "dòng hai" not in text


def test_pilot_me_does_not_require_group_membership(pb):
    """Chốt 06/12: on = chế độ dùng thử bật; không xét thành viên nhóm."""
    outsider = 9203
    pb.world.broker(outsider, "Ngoài Danh Sách", seen=time.time() - 60)
    status, data, raw = call(pb, "GET", "/api/pilot/me", uid=outsider)
    assert status == 200, raw[:300]
    assert data["on"] is True and data["total"] == 15 and len(data["tasks"]) == 15 and data["done"] == 0


# ---------------------------------------------------------------- O3 (bản tin sáng ops)
def _morning_report(monkeypatch):
    """tgkit.ops_report.build_report('daily', …) with the machine parts stubbed (services, AI, business, kho):
    only the pilot/bug part runs for real on the test database."""
    from tgkit import ops_report
    from db import ops_stats
    from account import ops_signals_data
    monkeypatch.setattr(ops_report, "_ops_block", lambda *a, **k: (["⚙️ Vận hành"], None))
    monkeypatch.setattr(ops_stats, "ai_days", lambda days: [{"calls": 0, "failed": 0, "cost_usd": 0.0, "budget_usd": 1.0,
                                                           "system_cap": False, "users_capped": 0} for _ in days])
    monkeypatch.setattr(ops_stats, "business", lambda since: {})
    monkeypatch.setattr(ops_signals_data, "fee_revenue", lambda since: 0)
    monkeypatch.setattr(ops_report, "_business_lines", lambda *a, **k: [])
    monkeypatch.setattr(ops_report, "_kho_lines", lambda *a, **k: [])
    text, _ = ops_report.build_report("daily", "staging", None, ".", time.time())
    return [line for line in text.splitlines() if "Báo lỗi:" in line or "Hỗ trợ:" in line]


def post_ticket(app, uid=B, category="dang_can", text="Bot đọc giá 8 triệu thành 80 triệu"):
    """HOTRO 07/12: báo lỗi gộp vào yêu cầu hỗ trợ; dòng O3 của bản tin sáng thành dòng «Hỗ trợ:» (O7)."""
    status, data, raw = call(app, "POST", "/api/support", uid=uid,
                             body={"category": category, "text": text, "screen": "/support/new", "photos": []})
    assert status == 201, raw[:300]
    return data["id"]


def admin_status(app, tid, status, outcome=None):
    code, data, raw = call(app, "POST", f"/api/admin/support/{tid}", uid=ADMIN, body={"status": status, "outcome": outcome})
    assert code == 200, raw[:300]
    return data


def test_o3_line_counts_new_and_doing(pb, monkeypatch):
    ids = [post_ticket(pb, text=f"Lỗi số {i} xảy ra") for i in range(4)]
    admin_status(pb, ids[0], "doing")
    admin_status(pb, ids[1], "closed", "fixed")
    lines = _morning_report(monkeypatch)
    assert len(lines) == 1 and lines[0].endswith("Hỗ trợ: 2 mới · 1 đang xử lý · 0 chưa báo được"), lines
    assert not any("Báo lỗi:" in line for line in lines), "dòng Báo lỗi cũ đã gộp vào Hỗ trợ"


def test_o3_line_absent_without_open_bugs(pb, monkeypatch):
    tid = post_ticket(pb)
    admin_status(pb, tid, "closed", "notbug")
    assert _morning_report(monkeypatch) == []
