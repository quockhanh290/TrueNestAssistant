"""ACCEPTANCE BRIDGEOPEN (Khanh chọn 26/11) — dọn câu hỏi treo trên cầu Zalo/WA. Viết trước code, Codex không sửa.

Ca thật (staging 25/11 21:27–21:41 VN, 26/11 07:09): môi giới gõ số trơn -> "Đang có các câu hỏi chờ" liệt kê 8 câu cũ.
Đo DB staging (chỉ đọc) 26/11: khoá "cùng bài" có sẵn trong callback data của nút: căn `tg:<12 hex>`
(cfm:save:tg:…, editval:tg:…:field:…), nháp `pd:<16 hex>` (paste:cancel:pd:…, paste:pick:pd:…:ph:…), ảnh chờ ghép
`ph:<16 hex>`. 8 câu dùng 6 khoá; 3 câu cùng một căn (nhiều giá, quận, mấy PN), 2 câu cùng một nháp.

Luật:
 1. Bot gửi câu hỏi mới (có nút) cùng bài (chung ít nhất một khoá) -> mọi câu mở cũ hơn của bài đó coi như xong.
 2. Tin đã bị sửa thành câu báo hết hạn/mất ("Tin này không còn nữa." và cùng loại) không bao giờ là câu mở.
 3. Gõ số trơn, câu mở mới nhất hỏi trong 10 phút -> trả lời câu đó; số không thuộc câu đó -> nhắc danh sách như cũ.
 4. Trả lời bằng chữ trích đúng một câu mở -> đóng câu đó (chữ không trích không đóng câu nào).
"""
import json
import re
import time
from contextlib import closing
from pathlib import Path

import pytest

import bridge_save
import db
from core import config
from db import bridge as B
from db import whatsapp as wam
from db import zalo as zdb

ROOT = Path(__file__).resolve().parent.parent
UID = 7_261_001
L1, L2 = "tg:0a1b2c3d4e5f", "tg:9f8e7d6c5b4a"
PD_A, PD_B, PH = "pd:00aa11bb22cc33dd", "pd:44ee55ff66aa77bb", "ph:0123456789abcdef"

# Chữ y như ca thật (điều phối 26/11); phần "…" lấy câu đầy đủ trong code.
GIU_BAI = "Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn này nhé."
GHEP = "Anh muốn ghép ảnh này vào bài nào ạ?"
MAT = "Tin này không còn nữa."
NHIEU_GIA = "Em đọc bài này là một tin nhưng có nhiều giá."
QUAN = "Căn Căn hộ 7tr: Căn này ở quận/khu vực nào ạ?"
PN = "Căn Căn hộ · Sơn Trà 7tr: Căn này mấy phòng ngủ ạ?"
TOM_TAT = "Em tóm tắt lại tin này nhé:\n\n🏠 Loại: Căn hộ"


@pytest.fixture
def broker(tmp_path, monkeypatch):
    path = str(tmp_path / "open.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    zdb.init_zalo_tables()
    wam.init_whatsapp_tables()
    db.get_or_create_broker(UID, "cau_open", "Anh Mo")
    db.update_broker(UID, pronoun="anh")
    B.open_session(UID, "zalo")
    return UID


def _sql(query, args=()):
    with closing(db.core.connect()) as c:
        cur = c.execute(query, args)
        c.commit()
        return [tuple(r) for r in cur.fetchall()] if cur.description else []


def _add(text, datas, mid, *, ago=0.0, channel="zalo"):
    opts = [{"n": i, "label": f"chọn {i}", "data": d} for i, d in enumerate(datas, 1)]
    assert B.add_relay(UID, channel, text, opts, mid, now=time.time() - ago)
    return _sql("SELECT id FROM bridge_relay_out WHERE broker_id=? AND channel=? AND tg_message_id=?"
                " ORDER BY id DESC LIMIT 1", (UID, channel, mid))[0][0]


def _open_texts(channel="zalo"):
    return [r["text"] for r in B.open_relays(UID, channel)]


def _ans(text, quote_ids=None):
    return bridge_save.answer_to_bot(UID, text, "zalo", quote_ids=quote_ids)


def _answers():
    rows = _sql("SELECT payload FROM outbox_notifications WHERE ntype='bridge_answer' ORDER BY id")
    return [json.loads(r[0]) for r in rows]


def _reminders():
    return [r[0] for r in _sql("SELECT text FROM bridge_relay_out WHERE broker_id=? AND tg_message_id IS NULL"
                               " ORDER BY id", (UID,))]


def _district(listing):
    return [f"editval:{listing}:district:{d}:0:s:a:i" for d in ("cam_le", "hai_chau", "son_tra")]


def _bedrooms(listing):
    return [f"editval:{listing}:bedrooms:{n}:0:s:a:i" for n in range(4)]


def _replay_staging(ago_last=0.0):
    """8 câu treo của ca thật, cùng cấu trúc nút đo trên staging (mã đổi giả). Trả id theo tên."""
    h = 3600
    ids = {}
    ids["giu1"] = _add(GIU_BAI, [f"paste:cancel:{PD_A}"], 9, ago=13.5 * h)
    _add("Đã nhận ảnh, em đang đọc tin của anh…", [], 10, ago=13.5 * h)
    ids["ghep"] = _add(GHEP + "\n1. 2PN · Sơn Trà", [f"paste:pick:{PD_A}:{PH}", f"paste:new:{PH}"], 11, ago=13.5 * h)
    ids["mat"] = _add(MAT, ["menu:home"], 12, ago=13.4 * h)
    ids["giu2"] = _add(GIU_BAI, [f"paste:cancel:{PD_B}"], 14, ago=13.3 * h)
    ids["gia"] = _add(NHIEU_GIA, [f"cfm:save:{L1}"], 15, ago=2 * h)
    ids["quan"] = _add(QUAN, _district(L1), 20, ago=1.6 * h)
    ids["pn"] = _add(PN, _bedrooms(L1), 21, ago=1.5 * h)
    ids["tom"] = _add(TOM_TAT, [f"cfm:save:{L2}"], 23, ago=ago_last)
    return ids


# ------------------------------------------------------------------ ca thật
def test_staging_replay_leaves_only_the_questions_still_waiting(broker):
    _replay_staging(ago_last=11 * 3600)
    # Luật 1 đóng: giữ bài A (nháp A có câu ghép ảnh mới hơn), nhiều giá + quận (căn L1 có câu mấy PN mới hơn).
    # Luật 2 bỏ: "Tin này không còn nữa." Còn lại 4 câu thật sự chờ (staging: nháp và căn đều còn).
    assert _open_texts() == [TOM_TAT, PN, GIU_BAI, GHEP + "\n1. 2PN · Sơn Trà"]


def test_staging_replay_plain_number_lists_four_not_eight(broker):
    _replay_staging(ago_last=11 * 3600)                 # câu mới nhất đã quá 10 phút
    r = _ans("1")
    assert r["kind"] == "remind" and _answers() == []
    text = _reminders()[-1]
    assert text.startswith("Đang có các câu hỏi chờ:")
    bullets = [ln for ln in text.splitlines() if ln.startswith("• ")]
    assert len(bullets) == 4, text
    for gone in (MAT, NHIEU_GIA, QUAN):
        assert all(not b[2:].startswith(gone[:30]) for b in bullets), gone


def test_staging_replay_number_right_after_the_summary_card_answers_it(broker):
    ids = _replay_staging(ago_last=30)                  # thẻ tóm tắt vừa gửi
    r = _ans("1")
    assert r["kind"] == "callback", r
    a = _answers()[-1]
    assert (a["data"], a["tg_message_id"]) == (f"cfm:save:{L2}", 23)
    assert ids["tom"] not in [x["id"] for x in B.open_relays(UID, "zalo")]


# ------------------------------------------------------------------ luật 1
def test_rule1_new_question_for_same_listing_closes_older_ones_any_option_shape(broker):
    a = _add(NHIEU_GIA, [f"cfm:save:{L1}"], 15)
    b = _add(QUAN, _district(L1), 20)
    other = _add(TOM_TAT, [f"cfm:save:{L2}"], 23)
    c = _add(PN, _bedrooms(L1), 21)
    open_ids = [x["id"] for x in B.open_relays(UID, "zalo")]
    assert open_ids == [c, other]
    assert a not in open_ids and b not in open_ids


def test_rule1_shared_draft_key_closes_and_answered_newer_question_still_supersedes(broker):
    a = _add(GIU_BAI, [f"paste:cancel:{PD_A}"], 9)
    b = _add(GHEP, [f"paste:pick:{PD_A}:{PH}", f"paste:new:{PH}"], 11)
    B.mark_row_answered(b)                              # môi giới đã trả lời câu mới hơn
    assert _open_texts() == [], "câu cũ cùng nháp không sống lại khi câu mới hơn đã xong"
    assert a


def test_rule1_statement_without_buttons_does_not_close_and_other_broker_or_channel_untouched(broker):
    a = _add(QUAN, _district(L1), 20)
    _add("Đã ghép 1 ảnh vào bài 1PN", [], 18)            # câu báo, không phải câu hỏi
    B.open_session(UID, "whatsapp")
    _add(PN, _bedrooms(L1), 21, channel="whatsapp")      # kênh khác không đóng câu Zalo
    assert [x["id"] for x in B.open_relays(UID, "zalo")] == [a]


def test_rule1_buttons_without_post_key_keep_old_behaviour(broker):
    a = _add("Câu A", ["menu:x", "menu:y"], 6)
    b = _add("Câu B", ["menu:x", "menu:z"], 7)
    assert [x["id"] for x in B.open_relays(UID, "zalo")] == [b, a], "chỉ khoá bài (tg:/pd:/ph:) mới gộp"


# ------------------------------------------------------------------ luật 2
def test_rule2_gone_notice_is_never_open_even_with_buttons(broker):
    _add(MAT, ["menu:home"], 12)
    _add("Tin này không còn nữa ạ.", ["menu:home"], 13)
    _add("Bài này đã hết hạn hoặc đã được xử lý.", ["menu:home"], 16)
    _add("Câu hỏi này đã hết hạn hoặc đã được trả lời rồi ạ.", ["menu:home"], 17)
    assert _open_texts() == []
    assert _ans("1")["kind"] == "text", "không còn câu mở thì số là chữ như trước"


def test_rule2_covers_every_gone_notice_the_bot_writes(broker):
    """Câu báo mất/hết hạn mà bot sửa vào tin (edit_message_text) đều không được tính là câu mở."""
    src = (ROOT / "intake" / "feat_intake.py").read_text(encoding="utf-8")
    found = set(re.findall(r'edit_message_text\(\s*"([^"]*(?:không còn nữa|hết hạn)[^"]*)"', src))
    assert len(found) >= 3, found
    for i, text in enumerate(sorted(found)):
        _add(text, ["menu:home"], 100 + i)
    assert _open_texts() == [], found


def test_rule2_edit_to_gone_notice_closes_the_original_question(broker):
    _add(GHEP, [f"paste:pick:{PD_A}:{PH}", f"paste:new:{PH}"], 11)
    _add(MAT, ["menu:home"], 11)                         # bot sửa đúng tin đó thành câu báo mất
    assert _open_texts() == []


# ------------------------------------------------------------------ luật 3
def test_rule3_plain_number_answers_newest_question_asked_within_10_minutes(broker):
    old = _add(TOM_TAT, [f"cfm:save:{L2}"], 23, ago=3600)
    new = _add(QUAN, _district(L1), 20, ago=9 * 60)
    r = _ans("2")
    assert r["kind"] == "callback"
    a = _answers()[-1]
    assert (a["data"], a["tg_message_id"]) == (_district(L1)[1], 20)
    assert [x["id"] for x in B.open_relays(UID, "zalo")] == [old]
    assert new


def test_rule3_newest_older_than_10_minutes_still_asks_to_quote(broker):
    _add(TOM_TAT, [f"cfm:save:{L2}"], 23, ago=3600)
    _add(QUAN, _district(L1), 20, ago=11 * 60)
    assert _ans("2")["kind"] == "remind" and _answers() == []
    assert _reminders()[-1].startswith("Đang có các câu hỏi chờ:")


def test_rule3_number_not_in_newest_question_lists_all_like_before(broker):
    _add(QUAN, _district(L1), 20, ago=3600)
    _add(TOM_TAT, [f"cfm:save:{L2}"], 23, ago=60)        # câu mới nhất chỉ có 1 lựa chọn
    assert _ans("3")["kind"] == "remind" and _answers() == []
    assert _reminders()[-1].startswith("Đang có các câu hỏi chờ:")


def test_rule3_quote_still_wins_over_the_newest_question(broker):
    a = _add(QUAN, _district(L1), 20, ago=3600)
    _add(TOM_TAT, [f"cfm:save:{L2}"], 23, ago=60)
    B.mark_relay_sent(a, ext_msg_id="7020")
    assert _ans("1", quote_ids=["7020"])["kind"] == "callback"
    assert _answers()[-1]["data"] == _district(L1)[0]


# ------------------------------------------------------------------ luật 4
def test_rule4_quoted_text_answer_closes_that_question_only(broker):
    a = _add(QUAN, _district(L1), 20, ago=3600)
    b = _add(TOM_TAT, [f"cfm:save:{L2}"], 23, ago=3600)
    B.mark_relay_sent(a, ext_msg_id="7020")
    r = _ans("Ngũ Hành Sơn", quote_ids=["7020"])
    assert r["kind"] == "text" and _answers()[-1]["tg_message_id"] == 20
    assert [x["id"] for x in B.open_relays(UID, "zalo")] == [b]


def test_rule4_unquoted_text_closes_nothing(broker):
    _add(QUAN, _district(L1), 20, ago=3600)
    _add(TOM_TAT, [f"cfm:save:{L2}"], 23, ago=3600)
    assert _ans("Ngũ Hành Sơn")["kind"] == "text"
    assert len(B.open_relays(UID, "zalo")) == 2


def test_rule4_wrong_text_answer_then_bot_reasks_keeps_a_question_open(broker):
    a = _add(QUAN, _district(L1), 20, ago=3600)
    B.mark_relay_sent(a, ext_msg_id="7020")
    _ans("xyz", quote_ids=["7020"])                      # đóng câu đó
    again = _add("Anh chọn quận hợp lệ giúp em nhé?", _district(L1), 31)   # bot hỏi lại (ask_field)
    assert [x["id"] for x in B.open_relays(UID, "zalo")] == [again]
    r = _ans("2")
    assert r["kind"] == "callback" and _answers()[-1]["tg_message_id"] == 31


def test_rule2_real_question_mentioning_expiry_stays_open(broker):
    a = _add("Căn này hết hạn hợp đồng thuê tháng mấy ạ?", _district(L1), 40)
    assert [x["id"] for x in B.open_relays(UID, "zalo")] == [a]
