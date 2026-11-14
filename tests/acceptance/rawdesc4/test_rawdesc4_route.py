"""RAWDESC4 spec §2: one function picks the road. Vietnamese -> AI (RAWDESC3, unchanged); anything else -> machine,
which never calls the API, needs no key, is not limited by the daily AI cap and writes no desc_ai_calls row."""
import pytest

from rawdesc4_harness import (EXPECTED_EN, RAW_EN, RAW_EN_PLAIN, RAW_VI, VI_POOL, load_holdout3, need,
                              world)  # noqa: F401


def is_vi(text):
    return need("db.rawdesc", "is_vietnamese")(text)


# --- §2.1 the language rule -----------------------------------------------------------------------------------
@pytest.mark.parametrize("text,expected", [
    ("Cho thuê căn hộ 2 phòng ngủ gần biển Mỹ Khê, nội thất đầy đủ, có hồ bơi và thang máy", True),
    ("2BR apartment on Châu Thị Vĩnh Tế street, fully furnished, balcony, pool, gym, elevator", False),
    # Facebook Marketplace header in Vietnamese on top of an English post (holdout-3 #6/#46/#47 shape).
    ("2 phòng ngủ 1 phòng tắm Căn hộ/Chung cư cao cấp\n₫11,000,000\n\n2 Bedroom Apartment\n"
     "Street: Ton That Dam street, Thanh Khe\n- High floor\n- New apartment building with elevator\n"
     "- Fully furnished, big balcony\n- Near the market and the supermarket", False),
    # Fancy-font Vietnamese (holdout-3 #39 shape) is Vietnamese once NFKC-normalised.
    ("𝗖𝗛𝗢 𝗧𝗛𝗨𝗘̂ 𝗖𝗔̆𝗡 𝗛𝗢̣̂ 𝟭𝗣𝗡 𝗙𝗨𝗟𝗟 𝗡𝗢̣̂𝗜 𝗧𝗛𝗔̂́𝗧 Đ𝗘̣𝗣 𝗖𝗔𝗢 𝗖𝗔̂́𝗣", True),
    ("", False),
])
def test_language_rule(text, expected):
    assert is_vi(text) is expected, text[:80]


def test_holdout3_routes_measured_on_the_spec():
    """Spec §2.1 table: these holdout-3 posts and their road (English body under a Vietnamese header -> machine)."""
    rows = {o["n"]: o for o in load_holdout3()}
    for n in (2, 3, 39, 41, 42, 43):
        assert is_vi(rows[n]["text"]) is True, n
    for n in (6, 20, 46, 47, 55, 7, 26, 54, 0):
        assert is_vi(rows[n]["text"]) is False, n


# --- §2.2 the English road ------------------------------------------------------------------------------------
@pytest.mark.skip(reason="DESCFIX2 Khanh 09/11: mọi tin qua AI, bỏ đường máy (draft_from_source không còn route machine); đường mới kiểm ở descfix2/test_descfix2_route.py")
def test_english_post_is_written_by_the_machine_without_api(world):
    out = world.draft(raw=RAW_EN)
    assert out["ok"] is True and out["kind"] == "ok", out
    assert out["text"] == EXPECTED_EN, out["text"]
    assert out.get("route") == "machine", out
    assert world.ai.calls == [], "the English road must not call the API"
    assert world.call_rows() == 0, "the English road is not an AI call: no desc_ai_calls row"


@pytest.mark.skip(reason="DESCFIX2 Khanh 09/11: mọi tin qua AI, bỏ đường máy (draft_from_source không còn route machine); đường mới kiểm ở descfix2/test_descfix2_route.py")
def test_english_road_needs_no_key(world, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    out = world.draft(raw=RAW_EN)
    assert out["ok"] is True and out["text"] == EXPECTED_EN, out
    assert world.ai.calls == []


@pytest.mark.skip(reason="DESCFIX2 Khanh 09/11: mọi tin qua AI, bỏ đường máy (draft_from_source không còn route machine); đường mới kiểm ở descfix2/test_descfix2_route.py")
def test_english_road_is_not_blocked_by_the_ai_cap(world, monkeypatch):
    monkeypatch.setenv("AI_DAILY_BUDGET_USD", "0")   # SEC3a: budget used up -> kind "cap"
    world.settings_reset()
    out = world.draft(raw=RAW_EN)
    assert out["ok"] is True and out["text"] == EXPECTED_EN, out
    vi = world.draft(raw=RAW_VI, reply=[VI_POOL])
    assert vi["ok"] is False and vi["kind"] == "cap", vi


@pytest.mark.skip(reason="DESCFIX2 Khanh 09/11: mọi tin qua AI, bỏ đường máy (draft_from_source không còn route machine); đường mới kiểm ở descfix2/test_descfix2_route.py")
def test_english_post_with_nothing_found_is_empty_and_free(world):
    out = world.draft(raw=RAW_EN_PLAIN)
    assert out["ok"] is False and out["kind"] == "empty" and out["text"] == "", out
    assert world.ai.calls == []


def test_switch_off_still_stops_both_roads(world, monkeypatch):
    monkeypatch.setenv("DESC_AI", "0")
    world.settings_reset()
    assert world.draft(raw=RAW_EN)["kind"] == "off"
    assert world.draft(raw=RAW_VI)["kind"] == "off"
    assert world.ai.calls == []


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: auto-fill removed (Q3); machine road still tested via draft_from_source")
def test_english_autofill_writes_the_machine_text(world):
    rawdesc = need("db.rawdesc")
    listing = world.listing(raw=RAW_EN)
    result = rawdesc.autofill_if_empty(listing["id"], path=world.path)
    assert result.get("written") is True, result
    saved = world.db.get_listing(listing["id"], world.path)
    assert (saved["parsed"] or {}).get("description") == EXPECTED_EN
    assert world.ai.calls == []


# --- §2.3 the Vietnamese road is RAWDESC3 unchanged ------------------------------------------------------------
def test_vietnamese_post_still_goes_to_the_ai(world):
    out = world.draft(raw=RAW_VI, reply=[VI_POOL])
    # SEC8 (Khanh 12/11): count only the description-writing call; the line keeper ({"lines": ...}) is one more
    desc = [c for c in world.ai.calls if not str((c.get("messages") or [{}])[0].get("content", "")).startswith('{"lines":')]
    assert len(desc) == 1, "Vietnamese posts keep the AI road"
    assert len(world.ai.calls) == 2, "plus exactly one line_ai call"
    assert out["ok"] is True and out["text"] == "Tiện ích: hồ bơi vô cực.", out
    assert out.get("route") == "ai", out
    assert world.call_rows() == 1
