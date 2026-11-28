"""ACCEPTANCE BRIDGEOPEN bổ sung (Khanh 26/11, nguyên văn qua điều phối):
 - "Nếu có căn nào chưa xử lý xong thì bot báo là có các căn đang chờ hoàn tất, mở miniapp để coi"
 - "Nếu chỉ có 1 căn thì gởi link vào mini app luôn"
Viết trước code, Codex không sửa.

Câu nhắc trên cầu Zalo khi số trơn không chọn được câu nào (need_quote) thay danh sách "Đang có các câu hỏi chờ: • …".
N đếm theo BÀI (khoá tg:/pd:/ph: trong nút, nối các câu chung khoá), không theo câu hỏi; câu không có khoá bài tính là một bài.
Từ 2 bài: không link (luật BRIDGEFIX). Đúng 1 bài: kèm link t.me/<bot>?startapp=cx — ngoại lệ Khanh duyệt 26/11.
Chưa có mã startapp mở thẳng /canxem/:kind/:id (webapp/static/v2/router.js fromStartParam chỉ có cx -> /canxem), nên link mở Cần xem.
Câu cầu hiện chỉ tiếng Việt (môi giới), đại từ theo broker_pronoun -> không có 5 ngôn ngữ.
WhatsApp giữ nhắc từng câu có trích (F2b, test_bridgefix_25_11) — chỉ thay bản Zalo.
"""
import json
import time
from contextlib import closing

import pytest

import bridge_save
import db
from core import config
from db import bridge as B
from db import whatsapp as wam
from db import zalo as zdb

UID = 7_261_002
BOT = "truenest_test_bot"
L1, L2 = "tg:0a1b2c3d4e5f", "tg:9f8e7d6c5b4a"
PD_A, PD_B, PH = "pd:00aa11bb22cc33dd", "pd:44ee55ff66aa77bb", "ph:0123456789abcdef"
OLD = 3600   # câu mới nhất cũ hơn 10 phút: luật 3 không chọn


def multi(n, pn):
    return (f"Đang có {n} căn chờ hoàn tất. {pn} mở mini app TrueNest, mục Cần xem, để xem và làm tiếp nhé.\n"
            "Hoặc trích dẫn đúng câu hỏi rồi gõ số.")


def link_line(pn):
    return f"{pn} mở mini app để làm tiếp căn này: https://t.me/{BOT}?startapp=cx"


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "remind.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "BOT_USERNAME", BOT)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_remind", "Anh Nhac")
    db.update_broker(UID, pronoun="anh")
    B.open_session(UID, "zalo")
    return UID


def _sql(query, args=()):
    with closing(db.core.connect()) as c:
        cur = c.execute(query, args)
        c.commit()
        return [tuple(r) for r in cur.fetchall()] if cur.description else []


def _add(text, datas, mid, *, ago=OLD, channel="zalo"):
    opts = [{"n": i, "label": f"chọn {i}", "data": d} for i, d in enumerate(datas, 1)]
    assert B.add_relay(UID, channel, text, opts, mid, now=time.time() - ago)


def _ans(text, quote_ids=None, channel="zalo"):
    return bridge_save.answer_to_bot(UID, text, channel, quote_ids=quote_ids)


def _answers():
    return [json.loads(r[0]) for r in _sql(
        "SELECT payload FROM outbox_notifications WHERE ntype='bridge_answer' ORDER BY id")]


def _reminders(channel="zalo"):
    return [r[0] for r in _sql("SELECT text FROM bridge_relay_out WHERE broker_id=? AND channel=?"
                               " AND tg_message_id IS NULL ORDER BY id", (UID, channel))]


def _district(listing):
    return [f"editval:{listing}:district:{d}:0:s:a:i" for d in ("cam_le", "hai_chau", "son_tra")]


def _four_posts():
    _add("Anh muốn ghép ảnh này vào bài nào ạ?", [f"paste:pick:{PD_A}:{PH}", f"paste:new:{PH}"], 11)
    _add("Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này nhé.", [f"paste:cancel:{PD_B}"], 14)
    _add("Căn Căn hộ · Sơn Trà 7tr: Căn này mấy phòng ngủ ạ?",
         [f"editval:{L1}:bedrooms:{n}:0:s:a:i" for n in range(4)], 21)
    _add("Em tóm tắt lại tin này nhé:", [f"cfm:save:{L2}"], 23)


# ------------------------------------------------------------------ từ 2 căn
def test_many_posts_one_short_message_counts_posts_no_list_no_link(broker):
    _four_posts()
    r = _ans("7")
    assert r["kind"] == "remind" and _answers() == []
    rem = _reminders()
    assert rem == [multi(4, "Anh")], rem
    assert "•" not in rem[0] and "http" not in rem[0] and "t.me" not in rem[0]


def test_count_is_by_post_not_by_question(broker):
    # 3 câu, 2 bài: câu quận của L1 bị câu nhiều giá của L1 thay (luật 1) -> nhắc đếm 2, không phải 3
    _add("Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?", _district(L1), 20)
    _add("Em đọc bài này là một tin nhưng có nhiều giá.", [f"cfm:save:{L1}"], 15)
    _add("Em tóm tắt lại tin này nhé:", [f"cfm:save:{L2}"], 23)
    _ans("7")
    assert _reminders() == [multi(2, "Anh")]


def test_questions_without_post_key_each_count_as_one(broker):
    _add("Câu A", ["menu:x", "menu:y"], 6)
    _add("Câu B", ["menu:x", "menu:z"], 7)
    _ans("5")
    assert _reminders() == [multi(2, "Anh")]


def test_pronoun_follows_broker_choice(broker):
    db.update_broker(UID, pronoun="chị")
    _four_posts()
    _ans("7")
    assert _reminders() == [multi(4, "Chị")]


def test_whatsapp_keeps_quoted_reminder_per_question(broker):
    B.open_session(UID, "whatsapp")
    _add("Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?", _district(L1), 20, channel="whatsapp")
    _add("Em tóm tắt lại tin này nhé:", [f"cfm:save:{L2}"], 23, channel="whatsapp")
    r = _ans("7", channel="whatsapp")
    assert r["kind"] == "remind"
    rem = _reminders("whatsapp")
    assert len(rem) == 2 and all("Đang có" not in x for x in rem), rem


# ------------------------------------------------------------------ đúng 1 căn
def test_one_post_number_not_in_it_keeps_options_and_adds_the_link(broker):
    _add("Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?", _district(L1), 20)
    r = _ans("9")
    assert r["kind"] == "remind" and _answers() == []
    text = _reminders()[-1]
    lines = text.splitlines()
    assert lines[0] == "Số 9 không thuộc câu hỏi này."
    assert "1️⃣ chọn 1" in lines and "3️⃣ chọn 3" in lines, "vẫn liệt kê lựa chọn của câu đó"
    assert lines[-1] == link_line("Anh"), text
    assert text.count("http") == 1


def test_one_post_quoted_number_not_in_it_also_gets_the_link(broker):
    _add("Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?", _district(L1), 20)
    rid = _sql("SELECT id FROM bridge_relay_out WHERE tg_message_id=20")[0][0]
    B.mark_relay_sent(rid, ext_msg_id="7020")
    r = _ans("9", quote_ids=["7020"])
    assert r["kind"] == "remind"
    assert _reminders()[-1].splitlines()[-1] == link_line("Anh")


def test_one_post_without_bot_username_sends_no_broken_link(broker, monkeypatch):
    monkeypatch.setattr(config, "BOT_USERNAME", "")
    _add("Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?", _district(L1), 20)
    _ans("9")
    text = _reminders()[-1]
    assert "t.me" not in text and "startapp" not in text and "http" not in text
    assert "mini app" in text, "vẫn chỉ dẫn mở mini app bằng chữ"


def test_link_carries_no_listing_or_draft_id(broker):
    _add("Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này nhé.", [f"paste:cancel:{PD_B}"], 14)
    _ans("9")
    text = _reminders()[-1]
    assert "startapp=cx" in text
    for secret in (PD_B, PD_B[3:], L1[3:]):
        assert secret not in text


def test_one_post_on_whatsapp_also_gets_the_link(broker):
    B.open_session(UID, "whatsapp")
    _add("Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?", _district(L1), 20, channel="whatsapp")
    _ans("9", channel="whatsapp")
    assert _reminders("whatsapp")[-1].splitlines()[-1] == link_line("Anh")


def test_quoted_number_not_in_it_with_two_posts_has_no_link(broker):
    _add("Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?", _district(L1), 20)
    _add("Em tóm tắt lại tin này nhé:", [f"cfm:save:{L2}"], 23)
    rid = _sql("SELECT id FROM bridge_relay_out WHERE tg_message_id=20")[0][0]
    B.mark_relay_sent(rid, ext_msg_id="7020")
    r = _ans("9", quote_ids=["7020"])
    assert r["kind"] == "remind"
    text = _reminders()[-1]
    assert text.splitlines()[0] == "Số 9 không thuộc câu hỏi này." and "http" not in text
