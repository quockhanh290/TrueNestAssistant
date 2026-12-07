"""HOTRO phần 2 (Khanh 07/12): bot ops có chủ đề «Hỗ trợ» (khoá ho_tro); tin Báo lỗi + phiếu hỗ trợ về chủ đề này.

Đường thật: db.pilot_bugs.create_report(notify_ops=account.ops_act.pilot_ops_sender("bug_report")) ->
tgkit.admin_notify.send_ops_sync -> _send_message (mạng giả từ test_opsthread_29_11.chat)."""
import pytest

from core import config
import db
from tgkit import ops_topics

from test_opsthread_29_11 import chat, THREADS  # noqa: F401  (fixture mạng giả + bảng thread)


@pytest.fixture
def base(chat, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "topic.db"))
    db.init_db()
    db.get_or_create_broker(7781, "b7781", "Bình")
    chat.enable()
    return chat


def test_ho_tro_is_a_topic_named_ho_tro():
    assert ops_topics.HO_TRO == "ho_tro" and ops_topics.HO_TRO in ops_topics.KEYS
    assert ops_topics.NAMES[ops_topics.HO_TRO] == "Hỗ trợ"            # quyết định 07/12: tên chủ đề «Hỗ trợ»


def test_pilot_bug_report_goes_to_the_ho_tro_thread(base):
    from account import ops_act
    from db import pilot_bugs
    out = pilot_bugs.create_report(7781, "app", "Màn Dashboard ghi 0 căn", source="bot",
                                   notify_ops=ops_act.pilot_ops_sender("bug_report"))
    sent = base.sent()
    assert len(sent) == 1
    assert sent[0][2]["message_thread_id"] == THREADS["ho_tro"]
    assert sent[0][2]["text"].startswith(f"🐞 Báo lỗi mới #{out['id']} · Mini app hiển thị sai")   # db/pilot_bugs.py o1_payload


def test_support_kind_routes_to_ho_tro(base):
    assert ops_topics.thread_id("support") == THREADS["ho_tro"]
    assert ops_topics.thread_id("bug_report") == THREADS["ho_tro"]
    assert ops_topics.thread_id("group_draft") == THREADS["ho_tro"]
