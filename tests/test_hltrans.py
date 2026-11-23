"""HLTRANS 23/11: the AI translator is told which lines are highlights of a home for rent.

Measured on staging 23/11 (33 stored AI translations, 142 highlight items): "Sáng" and "Sáng, nhiều ánh sáng"
came back as "Morning" / "아침" / "上午" / "Утро" (8 items) and ko "Nhiều ánh sáng" as "다양한 조명" (1 item):
alone on a line the model had no clue the word describes the flat. The highlight items below are the real
staging items (no phone numbers in them) plus the one-word labels the parser writes (Thoáng mát, Yên tĩnh).
The meaning itself is checked with the real AI outside this file; here the request is checked offline.
"""
import json
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent / "acceptance"
for _sub in ("slang2", "slang", "ruifix12"):
    _p = str(_HERE / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import slang_harness as S  # noqa: E402
from slang_harness import Harness, set_vn_clock, setup_broker  # noqa: E402

REAL_HL = ["Sáng", "Sáng, nhiều ánh sáng", "Nhiều ánh sáng", "Gần biển Mỹ Khê", "Khu yên tĩnh", "Yên tĩnh",
           "Thoáng mát", "Vào ở ngay"]


class _Resp:
    status = 200

    def __init__(self, text):
        self._b = json.dumps({"usage": {"input_tokens": 5, "output_tokens": 5},
                              "content": [{"type": "text", "text": text}]}).encode()

    def read(self):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


from ai import translate as _t  # noqa: E402
_REAL_ANTHROPIC = _t._anthropic      # the real prompt builder; only urlopen below it is faked


@pytest.fixture
def h(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    S.no_network(monkeypatch)
    monkeypatch.setattr(_t, "_anthropic", _REAL_ANTHROPIC)
    set_vn_clock(h, 2026, 11, 23, 8, 0)
    setup_broker(h)
    return h


def _fake_ai(monkeypatch):
    """Answer with the harness FakeAI (keeps the layout, target script); record each request."""
    from ai import translate
    seen = []

    def urlopen(req, timeout=None):
        body = json.loads(req.data.decode("utf-8"))
        seen.append(body)
        text = body["messages"][0]["content"].split("\n\n", 1)[1].rsplit("\n</source>", 1)[0]
        lang = body["messages"][0]["content"].split(" to ", 1)[1].split(".", 1)[0]
        return _Resp(S.FakeAI()(text, lang))
    monkeypatch.setattr(translate.urllib.request, "urlopen", urlopen)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")
    return seen


@pytest.mark.parametrize("lang", ["en", "ko", "zh", "ru"])
def test_the_translator_is_told_the_last_lines_are_highlights_of_a_rental_home(h, monkeypatch, lang):
    from ai import translate
    from db import translations
    seen = _fake_ai(monkeypatch)
    lid = S.listing("Azura Gold", price=12_500_000, highlights=REAL_HL, **S.FULL)
    translate.translate_listing(lid, lang, include_extras=True)
    assert len(seen) == 1, len(seen)
    system = seen[0]["system"]
    assert f"last {len(REAL_HL)} non-empty lines" in system, system
    assert "home for rent" in system and "feature of the home" in system, system
    row = translations.get_content_translation(lid, lang)
    assert row and row["highlights"] == [S.FakeAI.expect(x, lang) for x in REAL_HL], row and row["highlights"]


def test_a_description_only_request_carries_no_highlight_sentence(h, monkeypatch):
    from ai import translate
    seen = _fake_ai(monkeypatch)
    lid = S.listing("Azura Gold", price=12_500_000, highlights=REAL_HL, **S.FULL)
    translate.translate_listing(lid, "en", include_extras=False)
    assert len(seen) == 1
    assert "highlights of a home" not in seen[0]["system"]


def test_the_highlight_count_does_not_leak_into_a_plain_translation(h, monkeypatch):
    from ai import translate
    seen = _fake_ai(monkeypatch)
    translate._anthropic("Sáng", "en")
    assert "highlights of a home" not in seen[0]["system"]


# HLTRANS2 23/11: after the context sentence, staging still gave en "Morning" (x2) and ru "Утром" for "Sáng":
# the request carries a short note for that ambiguous word, only when a highlight line holds it.
_NOTE = '"Sáng" in these lines means bright'


@pytest.mark.parametrize("hl", [["Gần biển Mỹ Khê", "Sáng", "Yên tĩnh"], ["Sáng, nhiều ánh sáng", "Khu yên tĩnh"]])
@pytest.mark.parametrize("lang", ["en", "ru"])
def test_a_highlight_with_sang_brings_the_bright_not_morning_note(h, monkeypatch, hl, lang):
    from ai import translate
    seen = _fake_ai(monkeypatch)
    lid = S.listing("Azura Gold", price=12_500_000, highlights=hl, **S.FULL)
    translate.translate_listing(lid, lang, include_extras=True)
    assert len(seen) == 1
    system = seen[0]["system"]
    assert _NOTE in system and "not morning" in system, system


def test_no_note_when_no_highlight_holds_the_word(h, monkeypatch):
    from ai import translate
    seen = _fake_ai(monkeypatch)
    lid = S.listing("Azura Gold", price=12_500_000, highlights=["Gần biển Mỹ Khê", "Yên tĩnh"], **S.FULL)
    translate.translate_listing(lid, "en", include_extras=True)
    assert _NOTE not in seen[0]["system"]


def test_no_note_for_a_description_only_request(h, monkeypatch):
    from ai import translate
    seen = _fake_ai(monkeypatch)
    lid = S.listing("Azura Gold", price=12_500_000, highlights=["Sáng"], **S.FULL)
    translate.translate_listing(lid, "en", include_extras=False)
    assert _NOTE not in seen[0]["system"]
    translate._anthropic("Sáng", "en")
    assert _NOTE not in seen[-1]["system"]
