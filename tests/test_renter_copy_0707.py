"""RENTERCOPY 07/12 (Khanh duyệt cả bảng 07/12/2026, review-06-12/review-renter-copy-2026-12-07.md):
the "Mình đã hiểu" line, the move-in question on the typed road, numbers from the live settings, ru/zh/ko untouched."""
import datetime as dt
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "clientbot"))
from cb_harness import U1, FULL_VI, FULL_EN, data_with, datas, env, prod  # noqa: E402,F401

ADMIN = 777


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _real_move_in_step(env):
    env.auto_move_in = False        # these tests look at the date step itself


def _text(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def _put(monkeypatch, key, value):
    from core import config
    from db import settings
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == ADMIN)
    settings._cache.clear()
    settings.set(key, value, ADMIN)
    settings._cache.clear()


def test_typed_text_missing_budget_says_back_what_was_read(env):
    out = env.say(U1, "Cần thuê căn 2 phòng ngủ ở Sơn Trà")
    body = _text(out)
    # renter_text _COPY0707 vi: understood_prefix + ask_budget_missing (A5), the fields in the summary words
    assert "Mình đã hiểu: 2 phòng ngủ · Sơn Trà." in body
    assert "Còn thiếu ngân sách: bạn thuê tối đa bao nhiêu mỗi tháng?" in body
    assert data_with(out, "rb:bud:")


def test_button_road_keeps_the_plain_budget_question(env):
    out = env.cmd(U1, "start")
    out = env.tap(U1, data_with(out, "rb:mode:").rsplit(":", 1)[0] + ":ask")
    body = _text(out)
    assert "Mình đã hiểu" not in body
    assert prod("renter.renter_text").get("ask_budget", "vi") in body


def test_typed_text_without_date_asks_move_in_then_confirms(env):
    out = env.say(U1, FULL_VI)
    text = prod("renter.renter_text")
    body = _text(out)
    assert text.get("ask_move_in", "vi") in body                  # Khanh 07/12: the typed road asks it too
    assert "Mình đã hiểu: 2 phòng ngủ · Sơn Trà · tối đa 15 triệu/tháng." in body
    assert data_with(out, "rb:ok:") is None
    unsure = [d for d in datas(out, "rb:mi:") if d.endswith(":unsure")][0]
    out = env.tap(U1, unsure)
    body = _text(out)
    assert "Mình đã hiểu nhu cầu của bạn như sau:\n🏠 2 phòng ngủ · Sơn Trà · tối đa 15 triệu/tháng" in body
    assert "Bấm <b>Gửi nhu cầu</b> để mình gửi tới các môi giới có căn khớp." in body
    assert data_with(out, "rb:ok:")
    # "not sure" is asked once: another typed detail goes straight back to the confirm card
    rules = prod("renter.renter_rules")
    # RBOTFREE 14/12: the free question comes after the date; with it answered ("kho_free_asked") the card follows
    parsed = {"max_price": 15_000_000, "bedrooms": 2, "district": "Sơn Trà", "move_in": None, "kho_free_asked": True,
              "kho_ptype_asked": True}      # EMBERSTEPS 15/12: the home-type question was answered
    assert rules.next_draft_step(parsed, FULL_VI) == "confirm"
    assert rules.next_draft_step(dict(parsed, move_in="2027-02-01"), FULL_VI) == "confirm"
    parsed.pop("move_in")
    assert rules.next_draft_step(parsed, FULL_VI) == "move_in"


def test_ai_read_without_a_date_also_asks_move_in(env):
    # the AI reader answers move_in null (production road): the key never lands in the draft, so the date is asked
    env.ai({"max_price_vnd": 15000000, "bedrooms": [2], "districts": ["Sơn Trà"], "move_in": None, "off_topic": False})
    out = env.say(U1, FULL_VI)
    assert [d for d in datas(out, "rb:mi:") if d.endswith(":unsure")], _text(out)
    assert "Mình đã hiểu: 2 phòng ngủ · Sơn Trà · tối đa 15 triệu/tháng." in _text(out)


def test_typed_text_with_date_skips_move_in(env):
    out = env.say(U1, FULL_VI + ", vào ở 01/02")
    assert data_with(out, "rb:ok:")
    assert "vào ở 01/02" in _text(out)


def test_unreadable_text_at_move_in_step_asks_the_date_again(env):
    env.say(U1, FULL_VI)
    out = env.say(U1, "hmm")
    assert datas(out, "rb:mi:"), "the move-in buttons (with «not sure») stay; no dead end"


def test_english_typed_road(env):
    out = env.say(U1, FULL_EN, code="en")
    body = _text(out)
    assert "I got: " in body and "When would you like to move in?" in body


def test_numbers_come_from_settings(env, monkeypatch):
    text = prod("renter.renter_text")
    _put(monkeypatch, "RENTER_EDITS_MAX", 5)
    _put(monkeypatch, "RENTER_NO_OFFER_INVITE_MINUTES", 90)
    _put(monkeypatch, "RENTER_REQUEST_DAYS", 10)
    _put(monkeypatch, "RENTER_REQUESTS_PER_WEEK", 4)
    saved = text.get("saved_next", "vi", until="16/12")
    assert "nếu sau 90 phút chưa có" in saved and "hiệu lực 10 ngày, tới 16/12" in saved
    assert "within 90 minutes" in text.get("saved_next", "en")
    assert "(tối đa 5 lần)" in text.get("edit_note_miniapp", "vi")
    assert "tối đa 5 lần, trước khi" in text.get("saved_edit_hint", "vi")
    assert "sau 10 ngày" in text.get("notice_expired", "vi")
    assert "đủ 4 nhu cầu" in text.get("limit_7d", "vi", date="09/12")
    settings_default = prod("renter.renter_notify")
    assert f"sau {settings_default.BROKER_SILENT_S // 3600} giờ" in text.get("notice_broker_silent", "vi")
    assert "ít nhất 4 tiếng" in text.get("notice_slots_gone", "vi")
    assert "30 phút trước giờ xem" in text.get("notice_booked_tail", "vi", btn="Xem lịch")


def test_default_numbers_match_the_approved_table(env):
    text = prod("renter.renter_text")
    from db import settings
    settings._cache.clear()
    assert "nếu sau 30 phút chưa có" in text.get("saved_next", "vi") and "hiệu lực 7 ngày" in text.get("saved_next", "vi")
    assert "within 30 minutes" in text.get("saved_next", "en")
    assert "tới 48 giờ" in text.get("notice_broker_silent", "vi")
    assert "trong 48 giờ" in text.get("notice_invite_expired", "vi")


def test_saved_message_says_until_date(env):
    env.say(U1, FULL_VI + ", vào ở 01/02")
    out = env.tap(U1, data_with(env.out, "rb:ok:"))
    body = _text(out)
    rid = env.reqs(U1)[-1]["id"]
    expires = env.reqs(U1)[-1]["expires_at"]
    day = dt.datetime.fromtimestamp(float(expires), dt.timezone(dt.timedelta(hours=7))).strftime("%d/%m")
    assert "Đã gửi nhu cầu thuê của bạn ✅" in body
    assert f"tới {day}." in body and rid


def test_limit_7d_names_the_day(env, monkeypatch):
    rules = prod("renter.renter_rules")
    _put(monkeypatch, "RENTER_REQUESTS_PER_WEEK", 1)
    now = dt.datetime(2026, 12, 7, 10, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    assert rules.limit_7d_until(U1, now) == "—"
    from db import renter
    renter.create_request(U1, "", {"max_price": 15_000_000, "bedrooms": 2, "district": "Sơn Trà"}, "x",
                          language="vi", now=now.timestamp() - 86400)
    assert rules.limit_7d_until(U1, now) == "13/12"


def test_price_changed_names_the_home_once():
    import importlib
    text = importlib.import_module("renter.renter_text")
    line = text.price_changed_text("vi", "Căn hộ Sơn Trà", 12_000_000, 13_000_000)
    assert line.startswith("Giá Căn hộ Sơn Trà vừa đổi") and "căn Căn" not in line
    assert text.price_changed_button("yes", "vi") == "Vẫn xem" and text.price_changed_button("no", "en") == "Skip this home"


def test_followup_ask_never_reads_can_can():
    import importlib
    text = importlib.import_module("renter.renter_text")
    assert text.get("followup_progress_ask", "vi", home="Căn hộ 2PN Mỹ An") == "Căn hộ 2PN Mỹ An: bạn đang ở bước nào rồi?"
    assert text.get("deal_check_ask", "vi", home="Studio An Thượng").startswith("Căn Studio An Thượng bạn đã xem")


def test_other_languages_keep_their_old_lines():
    import importlib
    text = importlib.import_module("renter.renter_text")
    # ru / zh / ko have no reviewed translation yet (Khanh 07/12): the old lines stay
    assert text.get("greeting", "ru").startswith("Здравствуйте! Сервис аренды TrueNest бесплатный.")
    assert text.get("btn_post", "zh") == text._ZH["btn_post"] and text.get("btn_post", "vi") == "Gửi nhu cầu"
    assert text.get("choose_lang", "ko") == "Chọn ngôn ngữ / English / Русский / 中文 / 한국어"
    assert text.get("notice_expired_short", "ru") == text.get("notice_expired", "ru")
    assert "debrief_note_or_request_ask" in text.COPY0707_CHANGED_KEYS
    assert text.get("debrief_note_or_request_ask", "vi").startswith("Tin này giống một yêu cầu thuê mới. Bạn muốn")
