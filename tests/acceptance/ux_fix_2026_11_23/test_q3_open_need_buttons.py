"""Q3 (Khanh 23/11/2026): when a renter with an open request types text, the two replies that today carry at
most "Đóng nhu cầu" (open_need_first, renter/feat_renter.py:551-553) or nothing (cannot_answer, :549-550) also
offer the mini app doors: Mở yêu cầu (/me), Đề xuất (/offers/<rid>), Lịch xem (/schedule/<rid>), opened with
web_app buttons like renter/feat_renter.py:165-194 _open_view.

Spec: docs/specs/ux-fix-2026-11-23.md section 2. Rule R21: Codex must not edit this file.
Fixed by the spec: new text keys btn_open_request and btn_schedule (5 languages); the existing btn_offers is
reused; each app door sits on its own row; every label is at most 24 characters (labels are never cut).
"""
import pathlib
import sys
from urllib.parse import urlparse

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("clientbot",):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from cb_harness import FULL_EN, FULL_VI, data_with, env, lang_ok, markup_buttons, prod  # noqa: E402,F401

LANGS5 = ("vi", "en", "ru", "zh", "ko")
QUESTIONS = {"vi": "Thị trường thuê nhà Đà Nẵng dạo này thế nào?",          # same as salefix B3
             "en": "How is the rental market in Da Nang these days?"}
FIRST = {"vi": FULL_VI, "en": FULL_EN}
MAX_LABEL = 24


@pytest.fixture
def app_env(env, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "WEBAPP_URL", "https://app.example.test")
    return env


def _key(name, lang):
    try:
        return prod("renter.renter_text").get(name, lang)
    except KeyError:
        raise AssertionError(f"text key {name} does not exist yet (Q3)") from None


def _doors(out, rid):
    """{door: (label, row length)} for the web_app buttons of the replies."""
    found = {}
    for entry in out:
        rows = getattr(entry["markup"], "inline_keyboard", None) or []
        for row in rows:
            for b in row:
                app = getattr(b, "web_app", None)
                if not app:
                    continue
                path = urlparse(app.url).path
                for door, tail in (("request", "/me"), ("offers", "/offers/" + rid), ("schedule", "/schedule/" + rid)):
                    if path.endswith(tail):
                        found[door] = (b.text, len(row))
    return found


@pytest.mark.parametrize("lang", LANGS5)
@pytest.mark.parametrize("name", ("btn_open_request", "btn_schedule"))
def test_new_button_keys_exist_short_and_in_language(name, lang):
    value = _key(name, lang)
    assert value.strip() and "{" not in value and lang_ok(value, lang), (lang, value)
    assert len(value) <= MAX_LABEL, f"{name}/{lang} is {len(value)} chars, would be cut: {value!r}"


def _check(out, rid, lang, close=True):
    if close:
        assert data_with(out, "rb:close:" + rid), "the Close request button is gone"
    doors = _doors(out, rid)
    assert set(doors) == {"request", "offers", "schedule"}, f"missing app doors: {sorted(doors)}"
    for door, (label, row_len) in doors.items():
        assert row_len == 1, f"{door} shares a row ({row_len} buttons): label would be cut"
        assert len(label) <= MAX_LABEL and lang_ok(label, lang), (door, label)
    assert doors["request"][0] == _key("btn_open_request", lang)
    assert doors["schedule"][0] == _key("btn_schedule", lang)


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_new_need_with_an_open_one_offers_the_app_doors(app_env, lang):
    uid = 88231001
    rid = app_env.post(uid, FIRST[lang], code=lang)
    out = app_env.say(uid, FIRST[lang], code=lang)
    body = "\n".join(e["text"] or "" for e in out)
    # RENTERCOPY 07/12 (747e1702): the approved copy carries the open need's summary, so check the fixed text
    # before and after the {summary} slot instead of the whole sentence with the "—" placeholder.
    head, tail = prod("renter.renter_text").get("open_need_first", lang, summary="@@SUM@@").split("@@SUM@@")
    assert head in body and tail in body
    _check(out, rid, lang)


@pytest.mark.parametrize("lang", ("vi", "en"))
def test_question_with_an_open_need_offers_the_app_doors(app_env, lang):
    uid = 88231002
    rid = app_env.post(uid, FIRST[lang], code=lang)
    out = app_env.say(uid, QUESTIONS[lang], code=lang)
    body = "\n".join(e["text"] or "" for e in out)
    assert prod("renter.renter_text").get("cannot_answer", lang) in body
    _check(out, rid, lang, close=False)          # spec 2.2: Close is not required on a question
