"""Sửa theo báo cáo đi thử luồng môi giới 16/11 (.coord/broker-ux-walk-2026-11-16).

V1: bài dán của môi giới mới không bị lấy số trong bài làm SĐT (cả hai đường
onboarding / onboarding2). V2: bỏ chữ chung "Khách" khỏi tên khách.
"""
import asyncio

import pytest

import bot
import db
from core import config
from db import client_rules
from test_flows import MockChat, MockContext, MockMessage, MockUpdate, MockUser

POST = ("CHO THUÊ NHÀ MỚI 100% 3 PHÒNG NGỦ - HÒA XUÂN\nNhà 3 tầng | Mới 100%\n"
        "3 phòng ngủ | 3 WC\nGiá : 40 triệu/ tháng\n"
        "Liên hệ : 0900.025.001. Zalo WhatsApp")


def _run_on_text(tmp_path, monkeypatch, key, text):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "walk.db"))
    db.init_db()
    uid = 7701
    db.get_or_create_broker(uid, "walker", "Walker")
    outbox = []
    ctx = MockContext(outbox)
    ctx.user_data[key] = {"step": "phone"}
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=text)
    asyncio.run(bot.on_text(MockUpdate(message=msg), ctx))
    return uid, ctx, outbox


@pytest.mark.parametrize("key", ["onboarding", "onboarding2"])
def test_pasted_post_is_not_taken_as_phone(tmp_path, monkeypatch, key):
    uid, ctx, outbox = _run_on_text(
        tmp_path, monkeypatch, key, POST + " Mã thử " + key)  # mỗi ca một nội dung, tránh chặn trùng
    assert not (db.get_broker(uid) or {}).get("phone")
    # ZALO-GATEFIX G3 (onboarding) + PENDSKIP P4 (onboarding2, Khanh 04/12 K2): giữ bước SĐT để hỏi lại
    # một lần sau thẻ tin, không còn xoá im lặng; bài dán vẫn không bị lấy làm SĐT (dòng trên).
    assert ctx.user_data.get(key) == {"step": "phone"}
    if key == "onboarding2":
        assert ctx.user_data.get("pending_reask", "").startswith("Số điện thoại của")
    said = " ".join(str(o) for o in outbox)
    assert "Em lưu SĐT" not in said
    # Bài được xử lý như bài thường: sau V4 tin nhận bài được SỬA thành tin giữ bài (chờ ảnh),
    # nên chạy bước xử lý bộ đệm rồi kiểm bài đã được giữ.
    from core.utils import _buffers
    from intake import feat_intake
    buf = _buffers.pop(uid)
    asyncio.run(feat_intake._process_buffer(uid, buf, ctx))
    assert db.list_paste_drafts(uid), "bài dán phải được giữ lại, không bị bỏ"
    assert any("ảnh" in str(e[0]) for e in ctx.bot.edits)


@pytest.mark.parametrize("key", ["onboarding", "onboarding2"])
def test_plain_phone_is_still_saved(tmp_path, monkeypatch, key):
    uid, ctx, outbox = _run_on_text(tmp_path, monkeypatch, key, "0905123456")
    assert (db.get_broker(uid) or {}).get("phone") == "0905123456"


def test_helper_phone_vs_post():
    assert bot._looks_like_post_not_phone(POST) is True
    for ok in ("0905123456", "0905 123 456", "+84 905 123 456", "090.512.3456",
               "bỏ qua"):
        assert bot._looks_like_post_not_phone(ok) is False


def test_client_name_drops_generic_word_khach():
    text = "Khách John Smith cần thuê 2PN khu Sơn Trà, ngân sách 15 triệu. Zalo 0900111222"
    assert client_rules.extract_client_name(text, "0900111222") == "John Smith"
    assert client_rules.extract_client_name("Khách cần 2pn khu Sơn Trà", "x") == "Khách"


def test_client_name_keeps_title_names():
    assert client_rules.extract_client_name(
        "Anh Tuấn 0901234567 cần 2PN dưới 15tr", "0901234567") == "Anh Tuấn"


def test_client_name_hang_and_khach_as_real_names():
    # "Hằng"/"Hang" là tên người; chỉ "khách"/"khách hàng" là chữ chung.
    assert client_rules.extract_client_name(
        "Hang cần thuê 2PN Sơn Trà 15tr 0905123456", "0905123456") == "Hang"
    assert client_rules.extract_client_name(
        "Khach Hang Nguyen 0905123456 cần 2PN", "0905123456") == "Nguyen"
    assert client_rules.extract_client_name(
        "Hằng 0905123456 cần 2PN", "0905123456") == "Hằng"

