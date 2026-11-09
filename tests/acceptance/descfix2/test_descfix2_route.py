"""DESCFIX2 §1 (owner popup 09/11): every post goes to the AI. No language branch in draft_from_source.

The model (desc_ai.call_model) is mocked by the World fixture; it records what it receives. Order of the gates is
the RAWDESC3 one, now for every language: off -> no_source -> no_key -> cap -> AI."""
import pytest

from descfix2_harness import (PARSED, RAW_EN, RAW_VI_ONE_LINE, TODO, F, leaks, load_holdout4, load_holdout5, need,
                              settings_reset, world)  # noqa: F401

RAW_NO_MARKS = (
    "Cho thue can ho 2 phong ngu duong Ha Bong, Son Tra. Co ho boi tren san thuong, phong gym, "
    "ban cong rong nhin ra bien, may giat rieng. Gia 12 trieu/thang. Lien he Zalo 0905 123 456 chi Hanh"
)
EN_REPLY = [F("hồ bơi trên sân thượng", "Rooftop swimming pool")]
CONTACT_ONLY_EN = ("Contact Mr. Long via WhatsApp +84 905 123 456 or Telegram @longhomes, "
                   "message me to book a viewing")


def filtered(raw):
    return need("db.rawdesc", "filtered_source")(raw)


@pytest.mark.xfail(strict=True, reason=TODO)
def test_english_post_goes_to_the_ai_with_the_filtered_source(world):
    out = world.draft(RAW_EN, reply=EN_REPLY)
    assert len(world.calls) == 1, f"English post must call the AI once, got {len(world.calls)}: {out}"
    sent = world.calls[0]["source"]
    assert sent == filtered(RAW_EN)
    assert not leaks(sent, RAW_EN), leaks(sent, RAW_EN)
    assert out["ok"] is True and out.get("route") == "ai", out
    assert "hồ bơi" in out["text"], out
    assert world.call_rows() == 1, "an AI call on an English post is recorded like any other"


@pytest.mark.xfail(strict=True, reason=TODO)
def test_english_post_never_uses_the_machine_lexicon(world, monkeypatch):
    rawdesc = need("db.rawdesc")

    def boom(*a, **k):
        raise AssertionError("machine_features must not write descriptions any more (DESCFIX2)")
    monkeypatch.setattr(rawdesc, "machine_features", boom, raising=False)
    out = world.draft(RAW_EN, reply=EN_REPLY)
    assert out["ok"] is True and out["kind"] == "ok" and out.get("route") == "ai", out


@pytest.mark.xfail(strict=True, reason=TODO)
def test_unaccented_vietnamese_post_goes_to_the_ai(world):
    out = world.draft(RAW_NO_MARKS, reply=[F("hồ bơi trên sân thượng", "Co ho boi tren san thuong")])
    assert len(world.calls) == 1, out
    assert world.calls[0]["source"] == filtered(RAW_NO_MARKS)
    assert out.get("route") == "ai", out


@pytest.mark.xfail(strict=True, reason=TODO)
def test_english_post_without_key_is_no_key(world, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = world.draft(RAW_EN, reply=EN_REPLY)
    assert out["ok"] is False and out["kind"] == "no_key" and out["text"] == "", out
    assert world.calls == []


@pytest.mark.xfail(strict=True, reason=TODO)
def test_english_post_over_the_daily_cap_is_cap(world, monkeypatch):
    monkeypatch.setenv("DESC_AI_DAILY_CAP", "0")
    settings_reset(world.path)
    out = world.draft(RAW_EN, reply=EN_REPLY)
    assert out["ok"] is False and out["kind"] == "cap" and out["text"] == "", out
    assert world.calls == []


@pytest.mark.xfail(strict=True, reason=TODO)
def test_english_post_ai_failure_is_ai_failed_and_recorded(world, monkeypatch):
    import desc_ai
    monkeypatch.setattr(desc_ai, "call_model", lambda source, known, *a, **k: None)
    out = world.draft(RAW_EN)
    assert out["ok"] is False and out["kind"] == "ai_failed", out
    assert world.call_rows() == 1


@pytest.mark.xfail(strict=True, reason=TODO)
def test_english_post_with_nothing_kept_is_empty_on_the_ai_road(world):
    out = world.draft(RAW_EN, reply=[])
    assert len(world.calls) == 1
    assert out["ok"] is False and out["kind"] == "empty" and out.get("route") == "ai", out


# --- controls: green now, must stay green -------------------------------------------------------------------------
def test_control_switch_off_stops_every_language(world, monkeypatch):
    monkeypatch.setenv("DESC_AI", "0")
    settings_reset(world.path)
    assert world.draft(RAW_EN, reply=EN_REPLY)["kind"] == "off"
    assert world.draft(RAW_VI_ONE_LINE, reply=EN_REPLY)["kind"] == "off"
    assert world.calls == []


@pytest.mark.parametrize("raw", [CONTACT_ONLY_EN, "Zalo 0905 123 456 - liên hệ anh Minh để xem nhà"])
def test_control_contact_only_post_is_no_source(world, raw):
    out = world.draft(raw, reply=EN_REPLY)
    assert out["ok"] is False and out["kind"] == "no_source", out
    assert world.calls == []


def test_control_vietnamese_post_unchanged(world):
    out = world.draft(RAW_VI_ONE_LINE, reply=[F("hồ bơi vô cực", "hồ bơi vô cực trên tầng thượng")])
    assert len(world.calls) == 1 and world.calls[0]["source"] == filtered(RAW_VI_ONE_LINE)
    assert out["ok"] is True and out.get("route") == "ai" and "hồ bơi" in out["text"], out


# --- the 120 seen posts: every post with a source reaches the AI once, with a clean source ---------------------------
@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("which", ["holdout4", "holdout5"])
def test_every_seen_post_with_a_source_reaches_the_ai_once(world, which):
    rawdesc = need("db.rawdesc")
    items = load_holdout4() if which == "holdout4" else load_holdout5()
    wrong, dirty = [], []
    for n, item in items.items():
        raw = item["raw_text"]
        before = len(world.calls)
        out = world.draft(raw, parsed={}, reply=[])
        made = len(world.calls) - before
        if rawdesc.has_source({"raw_text": raw}):
            if made != 1 or out["kind"] != "empty" or out.get("route") != "ai":
                wrong.append((n, made, out["kind"], out.get("route")))
                continue
            sent = world.calls[-1]["source"]
            if sent != rawdesc.filtered_source(raw) or leaks(sent, raw):
                dirty.append((n, leaks(sent, raw)))
        elif made != 0 or out["kind"] != "no_source":
            wrong.append((n, made, out["kind"], "no_source expected"))
    assert wrong == [], wrong
    assert dirty == [], dirty
