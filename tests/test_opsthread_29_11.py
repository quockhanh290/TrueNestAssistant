"""OPSTHREAD 29/11: chu de (topic) trong chat bot ops. Spec: ui/mock-opsthread-2026-11-29 (Khanh duyet 29/11).

Khong goi mang that: admin_notify._post, _post_photo va ops_topics._api bi thay bang ban ghi lai.
"""
import asyncio
import importlib.util
import io
import json
import sys
import time
import types
import urllib.error
from pathlib import Path
from types import SimpleNamespace

import pytest

from core import config
from tgkit import admin_notify, ops_report, ops_topics

ADMIN = 555
OPS_TOKEN = "111111:OPSOPSOPSOPSOPSOPSOPSOPSOPSOPSOPSOPS"
BROKER_TOKEN = "222222:BRKBRKBRKBRKBRKBRKBRKBRKBRKBRKBRKBRK"
THREADS = {"can_xu_ly": 101, "he_thong": 102, "bao_cao": 103, "cung": 104, "cau": 105, "sweep": 106, "ho_tro": 107}
NOT_FOUND = {"ok": False, "description": "Bad Request: message thread not found"}


@pytest.fixture
def chat(tmp_path, monkeypatch):
    """Fake network: records every (token, method, payload) of admin_notify._post and of ops_topics._api."""
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path / "alerts"))
    monkeypatch.setenv("OPS_BOT_TOKEN", OPS_TOKEN)
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.delenv("OPS_TOPICS", raising=False)
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN, raising=False)
    state = SimpleNamespace(posts=[], api=[], post_answers=[], api_answers={}, next_thread=900)

    def fake_post(token, method, payload):
        state.posts.append((token, method, dict(payload)))
        if state.post_answers:
            answer = state.post_answers.pop(0)
            if isinstance(answer, BaseException):
                raise answer
            return answer
        return {"ok": True, "result": {"message_id": 1}}

    def fake_api(token, method, payload=None):
        state.api.append((token, method, dict(payload or {})))
        if method in state.api_answers:
            return state.api_answers[method]
        if method == "createForumTopic":
            state.next_thread += 1
            return {"ok": True, "result": {"message_thread_id": state.next_thread, "name": payload["name"]}}
        return {"ok": True, "result": {"has_topics_enabled": True}}

    monkeypatch.setattr(admin_notify, "_post", fake_post)
    monkeypatch.setattr(ops_topics, "_api", fake_api)
    state.alerts = tmp_path / "alerts"
    state.enable = lambda topics=None: ops_topics._save({"enabled": True, "topics": dict(topics or THREADS)})
    state.sent = lambda: [p for p in state.posts if p[1] == "sendMessage"]
    return state


# ---------------------------------------------------------------- chua bat -> nhu cu

def test_topics_off_payload_has_no_thread_id(chat):
    assert "message_thread_id" not in admin_notify._payload("x", topic="can_xu_ly")
    assert admin_notify.send_ops_sync("a", [[("Nut", "cb:1")]]) is True
    assert admin_notify.send_sync("b") is True
    assert admin_notify.send_sync("c", topic="bao_cao") is True
    sent = chat.sent()
    assert len(sent) == 3 and all("message_thread_id" not in p for _, _, p in sent)
    assert chat.api == []                   # khong goi mang de tim thread khi chua bat


def test_state_without_enabled_or_kill_switch_stays_off(chat, monkeypatch):
    ops_topics._save({"enabled": False, "topics": dict(THREADS)})       # getMe bao chua bat Threaded mode
    assert ops_topics.thread_id("can_xu_ly") is None
    chat.enable()
    assert ops_topics.thread_id("can_xu_ly") == 101
    monkeypatch.setenv("OPS_TOPICS", "0")                                # cong tat khan cap
    assert ops_topics.thread_id("can_xu_ly") is None
    admin_notify.send_sync("x")
    assert "message_thread_id" not in chat.sent()[-1][2]


# ---------------------------------------------------------------- bat -> dung chu de theo loai

def test_kind_table_routes_each_message_kind(chat):
    chat.enable()
    expected = {"act": 101, "bill": 101, "premium": 101, "kho_review": 101,
                "incident": 102, "recovery": 102, "bot_health": 102, "public_health": 102, "disk": 102,
                "backup": 102, "restore": 102, "bridge": 102, "ssh": 102, "ai_budget": 102, "tunnel": 102,
                "report_daily": 103, "report_weekly": 103, "ai_cost": 103, "supply": 104, "demand": 105,
                "sweep": 106, "support": 107, "bug_report": 107, "group_draft": 107}   # HOTRO 07/12
    assert len(expected) == 24 and set(expected) == set(ops_topics.KIND_TOPIC)    # bang khong co loai thua/thieu
    for kind, thread in expected.items():
        assert ops_topics.thread_id(kind) == thread, kind
    assert ops_topics.thread_id("khong_co_loai_nay") is None


def test_default_and_scoped_topics_in_payloads(chat):
    chat.enable()
    admin_notify.send_ops_sync("viec", [[("Lam", "act:prod:1:ok")]])                  # mac dinh Can xu ly
    admin_notify.send_sync("su co")                                                   # mac dinh He thong
    with admin_notify.topic_scope("report_daily"):
        admin_notify.send_sync("bao cao")
    admin_notify.send_sync("cung", topic="supply")
    got = [p["message_thread_id"] for _, _, p in chat.sent()]
    assert got == [101, 102, 103, 104]
    assert {t for t, _, _ in chat.sent()} == {OPS_TOKEN}


def test_callback_message_goes_to_broker_bot_without_thread(chat):
    """Tin co nut callback van di bot moi gioi (quy tac cu); chat voi bot moi gioi khong co chu de."""
    chat.enable()
    admin_notify.send_sync("co nut", reply_markup={"inline_keyboard": [[{"text": "A", "callback_data": "x:1"}]]})
    token, _, payload = chat.sent()[-1]
    assert token == BROKER_TOKEN and "message_thread_id" not in payload


def test_ops_failure_falls_back_to_broker_without_thread(chat):
    chat.enable()
    chat.post_answers = [{"ok": False, "description": "Bad Request: chat not found"}]
    assert admin_notify.send_sync("su co") is True
    (t1, _, p1), (t2, _, p2) = chat.sent()
    assert (t1, p1["message_thread_id"]) == (OPS_TOKEN, 102)
    assert t2 == BROKER_TOKEN and "message_thread_id" not in p2


def test_async_send_and_photo_use_topic(chat, monkeypatch):
    chat.enable()
    asyncio.run(admin_notify.send("tin", topic="bot_health"))
    assert chat.sent()[-1][2]["message_thread_id"] == 102
    photos = []
    monkeypatch.setattr(admin_notify, "_post_photo",
                        lambda token, payload, photo: photos.append(dict(payload)) or {"ok": True})
    assert asyncio.run(admin_notify.send_photo(b"x", "bill", buttons=[[("Nhan", "bill:prod:confirm:1.a")]])) is True
    assert photos[0]["message_thread_id"] == 101


# ---------------------------------------------------------------- thread not found -> tao lai dung 1 lan

def test_thread_not_found_recreates_topic_once_and_retries(chat):
    chat.enable()
    chat.post_answers = [NOT_FOUND]
    assert admin_notify.send_ops_sync("viec", [[("Lam", "act:prod:1:ok")]]) is True
    first, second = chat.sent()
    assert first[2]["message_thread_id"] == 101 and second[2]["message_thread_id"] == 901
    creates = [a for a in chat.api if a[1] == "createForumTopic"]
    assert len(creates) == 1 and creates[0][2]["name"] == "Cần xử lý" and creates[0][2]["chat_id"] == ADMIN
    assert ops_topics.thread_id("can_xu_ly") == 901 and ops_topics.thread_id("he_thong") == 102
    chat.posts.clear()
    admin_notify.send_ops_sync("viec 2", [])                                  # lan sau dung id moi, khong tao nua
    assert chat.sent()[0][2]["message_thread_id"] == 901
    assert len([a for a in chat.api if a[1] == "createForumTopic"]) == 1


def test_thread_not_found_http_error_variant_and_no_second_retry(chat):
    chat.enable()
    body = io.BytesIO(json.dumps(NOT_FOUND).encode())
    err = urllib.error.HTTPError("u", 400, "Bad Request", {}, body)
    chat.post_answers = [err, NOT_FOUND]                 # ca lan thu hai cung loi: khong lap lai lan thu ba
    assert admin_notify.send_sync("su co") is True          # bot ops that bai 2 lan -> roi ve bot moi gioi, khong thread
    sent = chat.sent()
    assert [(t, p.get("message_thread_id")) for t, _, p in sent] == [(OPS_TOKEN, 102), (OPS_TOKEN, 901), (BROKER_TOKEN, None)]
    assert len([a for a in chat.api if a[1] == "createForumTopic"]) == 1


def test_recreate_failure_sends_without_thread(chat):
    chat.enable()
    chat.api_answers["createForumTopic"] = {"ok": False, "description": "Bad Request: topics not enabled"}
    chat.post_answers = [NOT_FOUND]
    assert admin_notify.send_sync("su co") is True
    assert "message_thread_id" not in chat.sent()[1][2]
    assert ops_topics.thread_id("he_thong") is None and ops_topics.thread_id("can_xu_ly") == 101


def test_other_errors_do_not_recreate(chat):
    chat.enable()
    chat.post_answers = [{"ok": False, "description": "Bad Request: chat not found"},
                         {"ok": False, "description": "Bad Request: chat not found"}]
    admin_notify.send_ops_sync("viec", [])
    assert [a for a in chat.api if a[1] == "createForumTopic"] == []
    assert ops_topics.thread_id("can_xu_ly") == 101


# ---------------------------------------------------------------- ensure + CLI

def test_ensure_requires_threaded_mode(chat):
    chat.api_answers["getMe"] = {"ok": True, "result": {"has_topics_enabled": False}}
    state = ops_topics.ensure(OPS_TOKEN, ADMIN)
    assert state["enabled"] is False
    assert [a[1] for a in chat.api] == ["getMe"]                 # khong tao chu de khi chua bat Threaded mode
    assert ops_topics.thread_id("he_thong") is None


def test_ensure_creates_seven_named_topics_and_cli_prints_thread_ids_without_token(chat, capsys):
    assert ops_topics.main(["ensure"]) == 0
    out = capsys.readouterr().out
    created = [a[2]["name"] for a in chat.api if a[1] == "createForumTopic"]
    assert created == ["Cần xử lý", "Hệ thống", "Báo cáo", "Cung", "Cầu", "Sweep", "Hỗ trợ"]   # HOTRO 07/12: + «Hỗ trợ»
    topics = ops_topics.load()["topics"]
    assert f"OPS_TOPIC_HE_THONG={topics['he_thong']}" in out and f"OPS_TOPIC_SWEEP={topics['sweep']}" in out
    assert OPS_TOKEN not in out and "OPSOPS" not in out
    chat.api.clear()
    assert ops_topics.main(["ensure"]) == 0                      # chay lai khong tao trung
    assert [a for a in chat.api if a[1] == "createForumTopic"] == []


def test_cli_without_threaded_mode_exits_nonzero_and_says_so(chat, capsys):
    chat.api_answers["getMe"] = {"ok": True, "result": {"has_topics_enabled": False}}
    assert ops_topics.main(["ensure"]) == 1
    assert "Threaded mode" in capsys.readouterr().out


# ---------------------------------------------------------------- ops_act: tin khoi phuc

def test_resolved_system_signal_goes_to_he_thong_and_others_to_can_xu_ly(chat, tmp_path, monkeypatch):
    from account import ops_act
    from db import ops_act as store
    chat.enable()
    db = str(tmp_path / "ops.db")
    mod = types.ModuleType("fake_signals_opsthread")

    def bridge_conn(now, path=None):
        return []

    def spam_lock(now, path=None):
        return []

    mod.READERS = (bridge_conn, spam_lock)
    mod.TEXTS = {}
    mod.RESOLVED = {"bridge_conn": lambda d, now, path: "Cầu Zalo đã chạy lại", "spam_lock": lambda d, now, path: "Hết khoá"}
    monkeypatch.setitem(sys.modules, "fake_signals_opsthread", mod)
    monkeypatch.setattr(ops_act, "MODULES", ("fake_signals_opsthread",))
    store.ensure_tables(db)
    from contextlib import closing
    from db.core import connect
    with closing(connect(db)) as conn:
        for key, signal in (("k1", "bridge_conn"), ("k2", "spam_lock")):
            conn.execute("INSERT INTO ops_alerts (key, signal, target, data, created_at, notified_at) "
                         "VALUES (?, ?, 't', '{}', ?, ?)", (key, signal, time.time() - 100, time.time() - 50))
        conn.commit()
    res = ops_act.scan(now=time.time(), path=db)
    assert res["sent"] == 2
    by_text = {p["text"]: p["message_thread_id"] for _, _, p in chat.sent()}
    assert by_text["Cầu Zalo đã chạy lại"] == 102 and by_text["Hết khoá"] == 101


# ---------------------------------------------------------------- bot ops tra loi dung chu de

def _load_ops_bot():
    path = Path(__file__).resolve().parent.parent / "deploy" / "vps" / "ops_bot" / "ops_bot.py"
    spec = importlib.util.spec_from_file_location("ops_bot_opsthread", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules["ops_bot_opsthread"] = mod
    spec.loader.exec_module(mod)
    return mod


class _Msg:
    def __init__(self, thread=None):
        self.message_thread_id = thread
        self.replies = []

    async def reply_text(self, text, reply_markup=None, **kw):
        self.replies.append({"text": text, "kw": kw})


def test_ops_bot_replies_in_the_topic_of_the_command(monkeypatch):
    ob = _load_ops_bot()
    ob.CFG = ob.Config(admin_id=ADMIN, opsctl=["x"], deploy=["x"], backup=["x"], restore=["x"])
    in_topic, plain = _Msg(thread=104), _Msg(thread=None)
    for msg in (in_topic, plain):
        update = SimpleNamespace(effective_user=SimpleNamespace(id=ADMIN), message=msg, callback_query=None)
        asyncio.run(ob.cmd_help(update, SimpleNamespace(args=[])))
    assert in_topic.replies[0]["kw"] == {"message_thread_id": 104}          # tra loi trong chu de Cung
    assert plain.replies[0]["kw"] == {}                                    # tin khong o chu de: nhu cu
    stranger = _Msg(thread=104)
    update = SimpleNamespace(effective_user=SimpleNamespace(id=1), message=stranger, callback_query=None)
    asyncio.run(ob.cmd_help(update, SimpleNamespace(args=[])))
    assert stranger.replies == []


def test_ops_bot_mutation_without_thread_helper_is_detected(monkeypatch):
    """Cung kich ban voi ban 'khong gui thread' phai khac: chung minh assert tren co the do."""
    ob = _load_ops_bot()
    ob.CFG = ob.Config(admin_id=ADMIN, opsctl=["x"], deploy=["x"], backup=["x"], restore=["x"])
    monkeypatch.setattr(ob, "_thread_kw", lambda message: {})
    msg = _Msg(thread=104)
    update = SimpleNamespace(effective_user=SimpleNamespace(id=ADMIN), message=msg, callback_query=None)
    asyncio.run(ob.cmd_help(update, SimpleNamespace(args=[])))
    assert msg.replies[0]["kw"] != {"message_thread_id": 104}


# ---------------------------------------------------------------- Cung / Cau tren DB thu

NOW = 1795000000.0          # 2026-11-18 ... gia tri co dinh; moi moc tinh tuong doi


@pytest.fixture
def stock_db(tmp_path):
    from contextlib import closing
    import db
    from db.core import connect
    from db.renter import PLATFORM_BROKER_ID
    path = str(tmp_path / "stock.db")
    db.init_db(path)
    with closing(connect(path)) as conn:
        for uid, name in ((11, "An"), (12, "Binh"), (13, "Chi"), (14, "Dung"), (15, "Em")):
            conn.execute("INSERT INTO brokers (user_id, display_name, name, created_at, updated_at) "
                         "VALUES (?, ?, ?, ?, ?)", (uid, name, name, NOW - 99999, NOW - 10))

        def listing(lid, broker, district, age_h, status="submitted"):
            parsed = json.dumps({"district": district} if district else {})
            conn.execute("INSERT INTO tg_listings (id, broker_id, parsed, status, created_at, updated_at) "
                         "VALUES (?, ?, ?, ?, ?, ?)", (lid, broker, parsed, status, NOW - age_h * 3600, NOW - age_h * 3600))

        # 24 gio qua: 6 can moi (Hai Chau 3, Son Tra 2, khong ghi khu 1); An 3, Binh 2, Chi 1
        for i, (b, d) in enumerate([(11, "Hải Châu"), (11, "Hải Châu"), (11, "Hải Châu"),
                                    (12, "Sơn Trà"), (12, "Sơn Trà"), (13, None)]):
            listing(f"new{i}", b, d, 1 + i)
        # 24 gio truoc do: 2 can; ngoai ca hai cua so: 1 can cu hon 30 ngay; 1 can da xoa (khong dem)
        listing("prev0", 14, "Hải Châu", 30)
        listing("prev1", 14, "Hải Châu", 40)
        listing("old0", 15, "Sơn Trà", 24 * 40)
        listing("gone0", 15, "Sơn Trà", 2, status="deleted")
        for lid, new_status, hours in (("new0", "rented", 2), ("prev0", "expired", 3), ("prev1", "expired", 4),
                                       ("old0", "deleted", 5), ("prev0", "expired", 6), ("old0", "rented", 50)):
            conn.execute("INSERT INTO tg_events (listing_id, old_status, new_status, changed_by, created_at) "
                         "VALUES (?, 'submitted', ?, 'test', ?)", (lid, new_status, NOW - hours * 3600))
        # Cau: 5 yeu cau khach trong 24 gio; 3 co mon gioi tra loi bang can, 2 khong (1 duoi 6 trieu o Son Tra x2)
        def request(rid, district, budget, answered, age_h=1, broker=PLATFORM_BROKER_ID):
            cid = "c" + rid
            conn.execute("INSERT INTO clients (id, broker_id, district, budget_max, created_at, updated_at) "
                         "VALUES (?, ?, ?, ?, ?, ?)", (cid, broker, district, budget, NOW, NOW))
            conn.execute("INSERT INTO match_requests (id, broker_id, client_id, created_at, updated_at) "
                         "VALUES (?, ?, ?, ?, ?)", (rid, broker, cid, NOW - age_h * 3600, NOW))
            if answered:
                conn.execute("INSERT INTO match_responses (id, request_id, responder_broker_id, listing_id, "
                             "created_at, updated_at) VALUES (?, ?, 11, 'new0', ?, ?)", ("r" + rid, rid, NOW, NOW))
        request("q1", "Hải Châu", 12_000_000, True)
        request("q2", "Hải Châu", 8_000_000, True)
        request("q3", "Sơn Trà", 5_000_000, False)
        request("q4", "Sơn Trà", 4_500_000, False)
        request("q5", "Ngũ Hành Sơn", 9_000_000, True)
        request("q6", "Hải Châu", 7_000_000, True, age_h=30)       # ngoai cua so
        request("q7", "Hải Châu", 7_000_000, False, broker=11)      # yeu cau cua moi gioi, khong phai khach
        conn.commit()
    return path


def test_supply_counts_new_listings_by_district_and_broker(stock_db):
    from db import ops_stats
    s = ops_stats.supply_24h(NOW, path=stock_db)
    assert s["new"] == 6 and s["prev"] == 2
    assert s["by_district"] == [("Hải Châu", 3), ("Sơn Trà", 2), ("chưa rõ khu", 1)]
    assert s["by_broker"] == [("An", 3), ("Binh", 2), ("Chi", 1)]
    assert s["old_30d"] == 1                                    # 'gone0' da xoa khong tinh
    assert (s["expired"], s["deleted"], s["rented"]) == (2, 1, 1)      # prev0 hai lan chi tinh 1 can; su kien 50 gio truoc ngoai cua so
    assert ops_stats.supply_24h(NOW + 5 * 86400, path=stock_db)["new"] == 0


def test_supply_folds_tail_into_khac(stock_db):
    from contextlib import closing
    from db import ops_stats
    from db.core import connect
    with closing(connect(stock_db)) as conn:
        for i, d in enumerate(["A", "B", "C", "D", "E"]):
            conn.execute("INSERT INTO tg_listings (id, broker_id, parsed, status, created_at, updated_at) "
                         "VALUES (?, 15, ?, 'submitted', ?, ?)", (f"x{i}", json.dumps({"district": d}), NOW - 600, NOW - 600))
        conn.commit()
    s = ops_stats.supply_24h(NOW, path=stock_db)
    assert len(s["by_district"]) == 5 and s["by_district"][-1] == ("khác", 4)      # 4 khu dau (Hai Chau, Son Tra, A, B) + C, D, E, chua ro khu


def test_demand_counts_matched_unmatched_and_top_unmatched(stock_db, monkeypatch):
    from db import ops_stats
    monkeypatch.setattr(ops_stats, "radar_demand", lambda path=None: None)
    d = ops_stats.demand_24h(NOW, path=stock_db)
    assert (d["new"], d["matched"], d["unmatched"]) == (5, 3, 2)
    assert d["by_district"] == [("Hải Châu", 2), ("Sơn Trà", 2), ("Ngũ Hành Sơn", 1)]
    assert d["top_unmatched"] == {"budget": "dưới 6 triệu", "district": "Sơn Trà", "n": 2}
    assert d["radar"] is None


def test_radar_demand_reads_export_file_and_ignores_bad_files(tmp_path, monkeypatch):
    from db import ops_stats
    good = tmp_path / "demand_counts.json"
    good.write_text(json.dumps({"schema": 1, "windows": {"24h": {"people_total": 46, "people_with_district": 32,
                                                                  "cells": []}}}), encoding="utf-8")
    assert ops_stats.radar_demand(str(good)) == {"people_total": 46, "people_with_district": 32}
    assert ops_stats.radar_demand(str(tmp_path / "missing.json")) is None
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert ops_stats.radar_demand(str(bad)) is None
    monkeypatch.setenv("DEMAND_COUNTS_PATH", str(good))
    assert ops_stats.radar_demand()["people_total"] == 46


def test_missing_tables_read_as_zero(tmp_path):
    from db import ops_stats
    empty = str(tmp_path / "empty.db")
    s = ops_stats.supply_24h(NOW, path=empty)
    d = ops_stats.demand_24h(NOW, path=empty)
    assert s["new"] == 0 and d["new"] == 0 and d["top_unmatched"] is None


def test_report_texts_and_vn_date(stock_db, monkeypatch):
    from db import ops_stats
    monkeypatch.setattr(ops_stats, "radar_demand", lambda path=None: {"people_total": 46, "people_with_district": 32})
    real_supply, real_demand = ops_stats.supply_24h, ops_stats.demand_24h
    monkeypatch.setattr(ops_stats, "supply_24h", lambda now, path=None: real_supply(now, path=stock_db))
    monkeypatch.setattr(ops_stats, "demand_24h", lambda now, path=None: real_demand(now, path=stock_db))
    supply = ops_report.build_supply(NOW)
    assert "Căn mới: 6 (tăng 4 so với hôm trước)" in supply
    assert "Theo khu: Hải Châu 3 · Sơn Trà 2 · chưa rõ khu 1" in supply
    assert "Theo môi giới: An 3 · Binh 2 · Chi 1" in supply
    assert "hết hạn 2 · đã thuê 1 · đã xóa 1" in supply and "Tin cũ hơn 30 ngày: 1" in supply
    demand = ops_report.build_demand(NOW)
    assert "Nhu cầu thuê mới: 5 · khớp ít nhất 1 căn: 3 · không khớp: 2" in demand
    assert "Không khớp nhiều nhất: dưới 6 triệu ở Sơn Trà (2)" in demand
    assert "Radar: 46 người tìm thuê, 32 người có khu vực xác định" in demand
    # ngay VN: 18:30 UTC ngay 29/11 la 01:30 ngay 30/11 gio VN (may chu o ngay khac)
    import datetime as dt
    late = dt.datetime(2026, 11, 29, 18, 30, tzinfo=dt.timezone.utc).timestamp()
    text = ops_report.build_supply(late)
    assert "tính đến 01:30 30/11/2026, giờ VN" in text and "29/11/2026" not in text


def test_morning_send_supply_demand_only_when_topics_on(chat, stock_db, monkeypatch):
    from db import ops_stats
    real_supply, real_demand = ops_stats.supply_24h, ops_stats.demand_24h
    monkeypatch.setattr(ops_stats, "supply_24h", lambda now, path=None: real_supply(now, path=stock_db))
    monkeypatch.setattr(ops_stats, "demand_24h", lambda now, path=None: real_demand(now, path=stock_db))
    monkeypatch.setattr(ops_stats, "radar_demand", lambda path=None: None)
    assert ops_report._send_supply_demand(NOW, "prod", "2026-11-29", False) is False
    assert chat.sent() == []                                              # chua bat chu de: bao cao sang giu nguyen
    chat.enable()
    assert ops_report._send_supply_demand(NOW, "prod", "2026-11-29", False) is False
    threads = {p["text"][:1]: p["message_thread_id"] for _, _, p in chat.sent()}
    assert threads == {"🏠": 104, "🎯": 105}
    chat.posts.clear()
    assert ops_report._send_supply_demand(NOW, "prod", "2026-11-29", False) is False
    assert chat.sent() == []                                              # moi ngay chi mot lan (dau vet da dat)
    assert ops_report._send_supply_demand(NOW, "prod", "2026-11-29", True) is False
    assert len(chat.sent()) == 2                                          # --force gui lai


def test_cmd_report_sends_report_to_bao_cao_and_tasks_to_can_xu_ly(chat, monkeypatch):
    chat.enable()
    monkeypatch.setattr(ops_report, "build_report", lambda *a, **k: ("📋 Báo cáo sáng", None))
    monkeypatch.setattr(ops_report, "_tasks", lambda now, limit=3: [("🧾 Bill", [[("Nhận", "act:prod:1:ok")]])])
    monkeypatch.setattr(ops_report, "_send_supply_demand", lambda *a, **k: False)
    args = SimpleNamespace(env="prod", kind="daily", force=True, registry="r", var="v")
    assert ops_report.cmd_report(args, NOW) == 0
    got = [(p["text"][:1], p["message_thread_id"]) for _, _, p in chat.sent()]
    assert got == [("📋", 103), ("🧾", 101)]
