"""TGFIX 07/12 mục 3: yêu cầu hỗ trợ #2 hiện HAI tin ops (một tin có nút Trả lời/Đang xử lý/Đóng/Mở, một tin trong
«Cần xử lý» chỉ có «Xem chi tiết / Bỏ qua»).

Gốc: support_alert / pilot_alert chèn dòng ops_alerts status='open', notified_at NULL; vòng gửi của ops_act.scan (timer
truenest-ops-act@<env>) gửi mọi dòng như vậy bằng _buttons() — signal support/pilot_* có LABELS rỗng nên chỉ còn
«Xem chi tiết» + «Bỏ qua», chủ đề mặc định «Cần xử lý». Đặc tả HOTRO 2.3: chỉ O1 kèm 4 nút, không có tin thứ hai.
Đường thật: db.support.create_ticket / db.pilot_bugs.create_report -> sender -> send_ops_sync (mạng giả), rồi scan thật.
"""
import pytest

from core import config
import db

from test_opsthread_29_11 import chat, THREADS  # noqa: F401


@pytest.fixture
def base(chat, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "dup.db"))
    db.init_db()
    db.get_or_create_broker(7782, "b7782", "Bình")
    from account import ops_act
    monkeypatch.setattr(ops_act, "MODULES", ())          # không tín hiệu hệ thống nào khác: chỉ đo dòng HOTRO/PILOTBUG
    chat.enable()
    return chat


def _scan_sends():
    from account import ops_act
    sent = []
    out = ops_act.scan(send=lambda text, buttons: sent.append((text, buttons)) or True)
    return out, sent


def test_support_ticket_is_sent_once_and_scan_does_not_resend(base):
    from account import ops_act
    from db import support
    support.create_ticket(7782, "khac", "Cho mình hỏi cách đổi gói", source="webapp",
                          notify_ops=ops_act.support_ops_sender())
    assert len(base.sent()) == 1                                        # O1 có nút
    labels = [b["text"] for row in base.sent()[0][2]["reply_markup"]["inline_keyboard"] for b in row]
    assert support.OPS_REPLY in labels and support.OPS_CLOSE in labels
    out, sent = _scan_sends()
    assert sent == [] and out["sent"] == 0, sent                        # trước sửa: 1 tin «Xem chi tiết / Bỏ qua»


def test_pilot_bug_report_is_not_resent_by_scan(base):
    from account import ops_act
    from db import pilot_bugs
    pilot_bugs.create_report(7782, "app", "Màn Dashboard ghi 0 căn", source="bot",
                             notify_ops=ops_act.pilot_ops_sender("bug_report"))
    assert len(base.sent()) == 1
    out, sent = _scan_sends()
    assert sent == [] and out["sent"] == 0, sent
