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
    assert key not in ctx.user_data
    said = " ".join(str(o) for o in outbox)
    assert "Em lưu SĐT" not in said
    assert "ảnh" in said  # bài được xử lý như bài thường (đang giữ chờ ảnh)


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

