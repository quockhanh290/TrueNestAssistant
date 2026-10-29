"""GUESSASK round 2 (coordinator review of round 1)."""
import pathlib

from test_guessask import GUESS_AI, GUESS_TEXT, OWNER, _ai, _area_button, _paste, _summary, h  # noqa: F401

ROOT = pathlib.Path(__file__).resolve().parents[3]


def _shown(h, entries):
    text = " ".join((e.get("text") or "") for e in entries)
    msg = getattr(h.last_query, "message", None)
    return text + " " + (getattr(msg, "text", None) or "")


def test_change_area_prompt_speaks_to_the_broker(h, monkeypatch):
    _ai(monkeypatch, GUESS_AI)
    lid, entries = _paste(h, GUESS_TEXT)
    (_, data), = _area_button(_summary(entries, lid))
    shown = _shown(h, h.tap(OWNER, data)).strip()
    assert "anh" in shown.lower()                    # broker OWNER chose "anh"
    assert not shown.lower().startswith("em muốn")


def test_unknown_area_reply_is_readable_vietnamese(h, monkeypatch):
    _ai(monkeypatch, GUESS_AI)
    lid, entries = _paste(h, GUESS_TEXT)
    (_, data), = _area_button(_summary(entries, lid))
    h.tap(OWNER, data)
    out = h.text(OWNER, "xyz abc")
    text = " ".join((e.get("text") or "") for e in out)
    assert text.strip()
    assert chr(92) + "u" not in text                 # no raw \uXXXX escapes shown to the broker
    assert "quận" in text.lower() or "khu vực" in text.lower()


def test_guess_chip_style_lives_outside_tokens_file():
    tokens = (ROOT / "webapp" / "static" / "v2" / "tokens.css").read_text(encoding="utf-8")
    assert "tn-fr__guess" not in tokens
    css = (ROOT / "webapp" / "static" / "v2" / "app2.css").read_text(encoding="utf-8")
    assert "tn-fr__guess" in css
