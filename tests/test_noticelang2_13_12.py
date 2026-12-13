"""NOTICELANG2 13/12 (Khanh approved wording verbatim): copy-ready viewing notice in ru/ko/zh, with and without a name."""
import datetime

import pytest

from db import viewings

VN = viewings.VN_TZ
# 2026-12-16 14:00 Vietnam time = a Wednesday
AT = datetime.datetime(2026, 12, 16, 14, 0, tzinfo=VN).timestamp()
HOME = [{"title": "Toa A", "price": "10 trieu", "address_short": "Le Duan"}]
V = {"id": "vw:x", "status": "scheduled", "scheduled_at": AT, "broker_id": 1}


def _ctx(lang, named=True):
    return lambda viewing, path=None: {
        "name": "Anna" if named else "there", "broker": "Khanh", "phone": "0900", "lang": lang,
        "has_name": named}


def _text(monkeypatch, lang, named=True, homes=HOME):
    monkeypatch.setattr(viewings, "_notice_context", _ctx(lang, named))
    return viewings.time_notice_text(V, homes)


CASES = {
    "ru": ("Здравствуйте, Anna! Просмотр подтверждён: 14:00 Ср 16/12.",
           "Здравствуйте! Просмотр подтверждён: 14:00 Ср 16/12.",
           "Вопросы? Звоните: Khanh 0900."),
    "ko": ("Anna님, 안녕하세요. 집 보기 일정이 14:00 (수) 16/12(으)로 확정되었습니다.",
           "안녕하세요. 집 보기 일정이 14:00 (수) 16/12(으)로 확정되었습니다.",
           "문의: Khanh 0900"),
    "zh": ("Anna您好，看房时间已确认：14:00 周三 16/12。",
           "您好，看房时间已确认：14:00 周三 16/12。",
           "如有问题请联系：Khanh 0900。"),
}


@pytest.mark.parametrize("lang", sorted(CASES))
def test_named_and_unnamed(monkeypatch, lang):
    named, unnamed, last = CASES[lang]
    t = _text(monkeypatch, lang, True).split("\n")
    assert t[0] == named and t[-1] == last and t[1] == "🏠 Toa A · 10 trieu" and t[2] == "📍 Le Duan", t
    u = _text(monkeypatch, lang, False).split("\n")
    assert u[0] == unnamed and "there" not in "\n".join(u) and u[-1] == last, u


@pytest.mark.parametrize("lang", sorted(CASES))
def test_weekdays(monkeypatch, lang):
    wk = {"ru": "Пн Вт Ср Чт Пт Сб Вс".split(), "ko": "월 화 수 목 금 토 일".split(),
          "zh": "周一 周二 周三 周四 周五 周六 周日".split()}[lang]
    monkeypatch.setattr(viewings, "_notice_context", _ctx(lang))
    for i in range(7):
        at = datetime.datetime(2026, 12, 14 + i, 9, 5, tzinfo=VN).timestamp()
        first = viewings.time_notice_text(dict(V, scheduled_at=at), HOME).split("\n")[0]
        want = f"09:05 ({wk[i]}) {14 + i}/12" if lang == "ko" else f"09:05 {wk[i]} {14 + i}/12"
        assert want in first, (first, want)


@pytest.mark.parametrize("lang", sorted(CASES))
def test_length_cap(monkeypatch, lang):
    long = [{"title": "T" * 120, "price": "P" * 40, "address_short": "A" * 60}]
    for named in (True, False):
        assert len(_text(monkeypatch, lang, named, long)) <= 256


def test_vi_en_unchanged(monkeypatch):
    vi = _text(monkeypatch, "vi").split("\n")
    assert vi[0] == "Chào Anna, em chốt lịch xem nhà 14:00 Thứ 4 16/12." and vi[-1] == "Có gì Anna gọi em: Khanh 0900."
    en = _text(monkeypatch, "en").split("\n")
    assert en[0] == "Hi Anna, your viewing is confirmed for 14:00 Wed 16/12." and en[-1] == "Questions? Call me: Khanh 0900."
    assert _text(monkeypatch, "en", False).split("\n")[0].startswith("Hi there,")
