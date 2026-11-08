"""RAWDESC3 owner decision Q1 (Khanh 08/11, spec §8): the Mô tả DOES name amenities again even when the
listing's amenities field (dòng Tiện ích) already has them. The machine filter of known values (§2.5-2.6)
covers price and street/ward/district/building only, never amenities.

Paired probe (R17): in the same answer a feature naming the known street is still dropped, so a filter
that keeps everything fails as surely as one that drops the amenities."""
from rawdesc3_harness import ELEVATOR, GYM, PARSED, POOL, world  # noqa: F401

AMENITIES = ["Hồ bơi", "Gym", "Thang máy"]
STREET = {"vi": "gần đường Bạch Đằng", "quote": "Bach Dang street"}


def test_amenities_already_in_the_listing_are_still_named(world):
    parsed = dict(PARSED, amenities=list(AMENITIES))
    out = world.draft([POOL, GYM, ELEVATOR, STREET], parsed=parsed)
    text = out["text"]
    assert out["ok"] is True and out["kind"] == "ok", out
    for mark in ("hồ bơi", "phòng gym", "thang máy"):
        assert mark in text, (mark, text)
    assert "Bạch Đằng" not in text, text


def test_amenities_field_still_reaches_the_ai(world):
    """The AI sees what the app knows (RAWDESC 08/11); Q1 changes what it may repeat, not what it is told."""
    parsed = dict(PARSED, amenities=list(AMENITIES))
    world.draft([POOL], parsed=parsed)
    import json
    sent = json.dumps(world.ai.calls[-1], ensure_ascii=False)
    assert "Thang máy" in sent, sent[:400]
