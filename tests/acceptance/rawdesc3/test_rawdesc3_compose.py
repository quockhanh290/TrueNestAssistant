"""RAWDESC3 spec §3: the Mô tả text is built by the MACHINE from the checked features (no free sentence from
the AI), standout amenities first, at most 3 sentences and 400 characters, never repeating the price or the
street/ward/district/building the app already shows. Tests check ideas (order, limits, presence), not the
exact wording of the template (G10)."""
import re

from rawdesc3_harness import (BALCONY, BATHTUB, ELEVATOR, GYM, MARKET, PARKING, POOL, RAW, SAUNA,
                              has_vi_mark, sentences, world)  # noqa: F401


def test_standout_amenities_come_first_whatever_the_ai_order(world):
    out = world.draft([MARKET, BALCONY, PARKING, ELEVATOR, SAUNA, GYM, POOL])
    text = out["text"]
    marks = ["hồ bơi", "phòng gym", "phòng xông hơi", "thang máy", "hầm đậu ô tô", "ban công", "chợ Hàn"]
    pos = [text.find(m) for m in marks]
    assert all(p >= 0 for p in pos), (dict(zip(marks, pos)), text)
    assert pos == sorted(pos), (dict(zip(marks, pos)), text)


def test_text_is_vietnamese_at_most_three_sentences_and_400_chars(world):
    out = world.draft([POOL, GYM, SAUNA, ELEVATOR, PARKING, BALCONY, BATHTUB, MARKET])
    text = out["text"]
    assert out["ok"] is True and text, out
    assert len(text) <= 400, len(text)
    assert 1 <= len(sentences(text)) <= 3, sentences(text)
    assert has_vi_mark(text), text
    assert text.rstrip().endswith("."), text


def test_over_length_cut_keeps_priority_items_and_whole_sentences(world):
    extra = "".join(f"🎨 Hallway {k}: hand painted mural of old Hoi An streets\n" for k in range(1, 10))
    murals = [{"vi": f"tranh tường phố cổ Hội An ở hành lang {k}",
               "quote": f"Hallway {k}: hand painted mural of old Hoi An streets"} for k in range(1, 10)]
    out = world.draft(murals + [POOL], raw=RAW + extra)       # the pool comes LAST from the AI
    text = out["text"]
    assert out["ok"] is True, out
    assert len(text) <= 400, (len(text), text)
    assert "hồ bơi" in text, text
    assert 1 <= len(sentences(text)) <= 3, sentences(text)
    assert text.rstrip().endswith("."), text
    kept = sum(1 for k in range(1, 10) if f"hành lang {k}" in text)
    assert 1 <= kept < 9, (kept, text)   # cut by items, not "drop everything" and not "keep everything"
    for k in range(1, 10):                # an item is never cut in the middle
        assert not re.search(rf"hành lang {k}\d", text), text


def test_free_sentences_from_the_ai_are_never_used(world):
    """The old answer shape {"sentences": [...]} must not reach the listing any more."""
    out = world.draft({"sentences": ["Căn có hồ bơi và ban công rộng nhìn ra sông."]})
    assert out["ok"] is False, out
    assert out["text"] == "", out


def test_known_street_district_and_price_never_repeated(world):
    out = world.draft([
        {"vi": "gần cầu Rồng, đường Bạch Đằng", "quote": "Bach Dang street, near Dragon Bridge"},
        {"vi": "đường Bach Dang gần cầu Rồng", "quote": "Bach Dang street, near Dragon Bridge"},
        {"vi": "khu Sơn Trà", "quote": "SON TRA"},
        {"vi": "giá 14 triệu đã gồm phí quản lý", "quote": "14M VND/month, includes management fee"},
        ELEVATOR,
    ])
    text = out["text"]
    assert "thang máy" in text, out
    for word in ("Bạch Đằng", "Bach Dang", "Sơn Trà", "14"):
        assert word not in text, (word, text)
    assert not re.search(r"\d+\s*(?:tr\b|triệu|million|vnd|đ\b)", text, re.I), text
