"""Tin tổng hợp: nút «Xem» của yêu cầu liên môi giới (x2) mở bảng đề xuất trong mini app, không dùng mresp:view."""
import db
from reminders import feat_remind_backlog as fb
from broker_clients import feat_match


def _row():
    return {"id": "mr:abc123", "client_id": "cli:1", "n_resp": 2}


def test_digest_x2_request_opens_board(monkeypatch):
    monkeypatch.setattr(db, "get_client", lambda cid, broker_id=None: {"id": cid, "name": "Anna"})
    monkeypatch.setattr(db.xbroker, "is_xbroker_request", lambda rid: True)
    _, text, btn = fb._line("response", _row(), 1, 1)
    assert "Anna" in text and btn.text == "1. Xem"
    assert btn.callback_data is None and btn.web_app.url.endswith("/xbroker/board/mr:abc123")


def test_digest_legacy_request_keeps_callback(monkeypatch):
    monkeypatch.setattr(db, "get_client", lambda cid, broker_id=None: {"id": cid, "name": "Anna"})
    monkeypatch.setattr(db.xbroker, "is_xbroker_request", lambda rid: False)
    _, _, btn = fb._line("response", _row(), 1, 1)
    assert btn.callback_data == "mresp:view:mr:abc123" and btn.web_app is None


def test_open_requests_button_follows_request_kind(monkeypatch):
    monkeypatch.setattr(db.xbroker, "is_xbroker_request", lambda rid: rid == "mr:x2")
    assert feat_match._responses_button("1. 👀 Xem phản hồi", "mr:x2").web_app.url.endswith("/xbroker/board/mr:x2")
    assert feat_match._responses_button("1. 👀 Xem phản hồi", "mr:old").callback_data == "mresp:view:mr:old"
