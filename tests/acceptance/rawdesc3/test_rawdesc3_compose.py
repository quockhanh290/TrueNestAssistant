"""RAWDESC3 spec §3: the Mô tả text is built by the MACHINE from the checked features (no free sentence from
the AI), standout amenities first, at most 3 sentences and 400 characters, never repeating the price or the
street/ward/district/building the app already shows. Tests check ideas (order, limits, presence), not the
exact wording of the template (G10)."""
import re

import pytest

from rawdesc3_harness import (BALCONY, BATHTUB, ELEVATOR, GYM, MARKET, PARKING, POOL, RAW, SAUNA,
                              has_vi_mark, sentences, world)  # noqa: F401


def test_standout_amenities_come_first_whatever_the_ai_order(world):
    out = world.draft([MARKET, BALCONY, PARKING, ELEVATOR, SAUNA, GYM, POOL])
    text = out["text"]
    marks = ["hồ bơi", "phòng gym", "phòng xông hơi", "thang máy", "hầm đậu ô tô", "ban công", "chợ Hàn"]
    pos = [text.find(m) for m in marks]
    assert all(p >= 0 for p in pos), (dict(zip(marks, pos)), text)
    assert pos == sorted(pos), (dict(zip(marks, pos)), text)


# DESCFIX2 (owner 09/11): limit raised from 400 characters / 3 sentences to 700 characters, no sentence limit.
def test_text_is_vietnamese_at_most_700_chars(world):
    out = world.draft([POOL, GYM, SAUNA, ELEVATOR, PARKING, BALCONY, BATHTUB, MARKET])
    text = out["text"]
    assert out["ok"] is True and text, out
    assert len(text) <= 700, len(text)
    assert len(sentences(text)) >= 1, sentences(text)
    assert has_vi_mark(text), text
    assert text.rstrip().endswith("."), text


# DESCFIX2 (owner 09/11): the cut is now at 700 characters. 17 murals + the pool are > 700 characters, so the cut
# still happens; with 400 characters and 12 input features (main 9988efe) the pool never got in -> red until coded.
@pytest.mark.xfail(strict=True, reason="DESCFIX2 chưa code")
def test_over_length_cut_keeps_priority_items_and_whole_sentences(world):
    ks = range(10, 27)
    extra = "".join(f"🎨 Hallway {k}: hand painted mural of old Hoi An streets\n" for k in ks)
    murals = [{"vi": f"tranh tường phố cổ Hội An ở hành lang {k}",
               "quote": f"Hallway {k}: hand painted mural of old Hoi An streets"} for k in ks]
    out = world.draft(murals + [POOL], raw=RAW + extra)       # the pool comes LAST from the AI
    text = out["text"]
    assert out["ok"] is True, out
    assert 400 < len(text) <= 700, (len(text), text)
    assert "hồ bơi" in text, text
    assert text.rstrip().endswith("."), text
    shown = [int(m) for m in re.findall(r"hành lang (\d+)", text)]
    assert 1 <= len(shown) < len(ks), (shown, text)   # cut by items, not "drop everything" nor "keep everything"
    assert all(k in ks for k in shown), (shown, text)  # an item is never cut in the middle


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
